"""Domain services for upload processing.

These functions hold business rules so API views remain orchestration-only.
"""

import hashlib
import math
from typing import Sequence

from PIL import Image, UnidentifiedImageError
from rest_framework.exceptions import ValidationError

from apps.uploads.models import ProcessingStatus, UploadRecord, UploadType


ALLOWED_IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024
MIN_SIGNAL_VALUES = 10
MAX_SIGNAL_VALUES = 100000
SIGNAL_METRICS_DECIMALS = 6


def _round_metric(value: float) -> float:
    """Apply a single rounding policy for all signal metrics."""
    return round(value, SIGNAL_METRICS_DECIMALS)


def validate_image_file(uploaded_file):
    """Validate image payload bounds before any expensive processing."""
    if uploaded_file.size > MAX_IMAGE_SIZE_BYTES:
        raise ValidationError(
            {
                "image": (
                    f"Image is too large. Maximum supported size is "
                    f"{MAX_IMAGE_SIZE_BYTES // (1024 * 1024)} MB."
                )
            }
        )

    content_type = (uploaded_file.content_type or "").lower()
    if content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
        allowed = ", ".join(sorted(ALLOWED_IMAGE_CONTENT_TYPES))
        raise ValidationError(
            {"image": f"Unsupported file type '{content_type}'. Allowed: {allowed}."}
        )


def compute_sha256(uploaded_file):
    """Return content hash for dedup/debug/audit use cases."""

    # Keep stream pointer stable so hashing does not affect later file storage reads.
    uploaded_file.seek(0)
    hasher = hashlib.sha256()
    for chunk in uploaded_file.chunks():
        hasher.update(chunk)
    uploaded_file.seek(0)
    return hasher.hexdigest()


def extract_image_metadata(uploaded_file):
    """Extract basic image metadata used by clients and debugging workflows."""
    try:
        uploaded_file.seek(0)
        with Image.open(uploaded_file) as image:
            width, height = image.size
            image_format = (image.format or "").upper()
            mode = image.mode
        # Rewind because Pillow consumes bytes from the same input stream.
        uploaded_file.seek(0)
        return {
            "width": width,
            "height": height,
            "format": image_format,
            "mode": mode,
        }
    except UnidentifiedImageError as exc:
        raise ValidationError({"image": "Uploaded file is not a valid image."}) from exc


def process_image_upload(uploaded_file):
    """Run image upload pipeline and persist final result atomically."""
    validate_image_file(uploaded_file)

    checksum_sha256 = compute_sha256(uploaded_file)
    image_metadata = extract_image_metadata(uploaded_file)

    record = UploadRecord.objects.create(
        upload_type=UploadType.IMAGE,
        original_filename=uploaded_file.name,
        file=uploaded_file,
        content_type=uploaded_file.content_type or "",
        size_bytes=uploaded_file.size,
        checksum_sha256=checksum_sha256,
        processing_status=ProcessingStatus.COMPLETED,
        result=image_metadata,
    )
    return record


def validate_signal_values(values: Sequence[float]):
    """Validate signal sample count and numeric integrity."""
    if len(values) < MIN_SIGNAL_VALUES:
        raise ValidationError(
            {"values": f"At least {MIN_SIGNAL_VALUES} values are required."}
        )

    if len(values) > MAX_SIGNAL_VALUES:
        raise ValidationError(
            {"values": f"At most {MAX_SIGNAL_VALUES} values are allowed."}
        )

    for index, value in enumerate(values):
        if not math.isfinite(value):
            raise ValidationError(
                {
                    "values": (
                        f"Invalid numeric value at index {index}. "
                        "Only finite float values are allowed."
                    )
                }
            )


def compute_signal_metrics(values: Sequence[float], sampling_rate_hz: float):
    """Compute lightweight statistical metrics for quick signal inspection."""
    count = len(values)
    total = sum(values)
    mean = total / count
    variance = sum((value - mean) ** 2 for value in values) / count
    std_dev = math.sqrt(variance)
    rms = math.sqrt(sum(value * value for value in values) / count)
    minimum = min(values)
    maximum = max(values)

    zero_crossings = 0
    # Count sign changes between adjacent samples as a simple waveform feature.
    for previous, current in zip(values, values[1:]):
        if (previous <= 0 < current) or (previous >= 0 > current):
            zero_crossings += 1

    return {
        "count": count,
        "duration_seconds": _round_metric(count / sampling_rate_hz),
        "min": _round_metric(minimum),
        "max": _round_metric(maximum),
        "mean": _round_metric(mean),
        "std_dev": _round_metric(std_dev),
        "rms": _round_metric(rms),
        "peak_to_peak": _round_metric(maximum - minimum),
        "zero_crossings": zero_crossings,
    }


def process_signal_upload(*, signal_name: str, sampling_rate_hz: float, values):
    """Run signal validation + metric pipeline and persist the result."""
    validate_signal_values(values)

    metrics = compute_signal_metrics(values, sampling_rate_hz)

    record = UploadRecord.objects.create(
        upload_type=UploadType.SIGNAL,
        signal_name=signal_name,
        sampling_rate_hz=sampling_rate_hz,
        signal_values=values,
        content_type="application/json",
        # For JSON signals we store sample count as a payload size indicator.
        size_bytes=len(values),
        processing_status=ProcessingStatus.COMPLETED,
        result=metrics,
    )
    return record
