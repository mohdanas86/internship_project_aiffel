import uuid

from django.db import models


class UploadType(models.TextChoices):
    """Supported ingestion workflows exposed by the API."""

    IMAGE = "IMAGE", "Image"
    SIGNAL = "SIGNAL", "Signal"


class ProcessingStatus(models.TextChoices):
    """Lifecycle state of an upload processing operation."""

    PENDING = "PENDING", "Pending"
    COMPLETED = "COMPLETED", "Completed"
    FAILED = "FAILED", "Failed"


class UploadRecord(models.Model):
    """Persistence model for both image and signal upload transactions."""

    # One record schema supports both upload types to keep API audit/query flows consistent.
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    upload_type = models.CharField(max_length=16, choices=UploadType.choices)

    # Image upload metadata.
    original_filename = models.CharField(max_length=255, blank=True)
    file = models.FileField(upload_to="uploads/images/%Y/%m/%d", blank=True, null=True)
    content_type = models.CharField(max_length=120, blank=True)
    size_bytes = models.PositiveBigIntegerField(default=0)
    checksum_sha256 = models.CharField(max_length=64, blank=True)

    # Signal upload metadata and payload.
    signal_name = models.CharField(max_length=120, blank=True)
    sampling_rate_hz = models.FloatField(blank=True, null=True)
    signal_values = models.JSONField(default=list, blank=True)

    # Processing output/state shared by all upload types.
    processing_status = models.CharField(
        max_length=16,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.PENDING,
    )
    result = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "upload_records"
        # These indexes match common query paths in monitoring/admin dashboards.
        indexes = [
            models.Index(
                fields=["upload_type", "created_at"],
                name="upload_reco_upload__535942_idx",
            ),
            models.Index(
                fields=["processing_status", "created_at"],
                name="upload_reco_process_661b0d_idx",
            ),
        ]

    def __str__(self):
        return f"{self.upload_type}:{self.id}"
