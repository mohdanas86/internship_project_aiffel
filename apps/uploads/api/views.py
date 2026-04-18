"""HTTP layer for upload APIs.

Views stay intentionally thin: validate transport payload, call domain services,
and format the response envelope.
"""

import logging

from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from apps.uploads.api.serializers import (
    UploadImageRequestSerializer,
    UploadSignalRequestSerializer,
)
from apps.uploads.domain.services import process_image_upload, process_signal_upload
from shared.api.responses import success_response


logger = logging.getLogger(__name__)


def _build_image_response_data(request, record):
    """Build a stable response contract for image upload clients."""
    return {
        "upload_id": str(record.id),
        "upload_type": record.upload_type,
        "filename": record.original_filename,
        "content_type": record.content_type,
        "size_bytes": record.size_bytes,
        "checksum_sha256": record.checksum_sha256,
        "file_url": request.build_absolute_uri(record.file.url) if record.file else None,
        "analysis": record.result,
        "created_at": record.created_at.isoformat(),
    }


def _build_signal_response_data(record):
    """Build a stable response contract for signal upload clients."""
    return {
        "upload_id": str(record.id),
        "upload_type": record.upload_type,
        "signal_name": record.signal_name,
        "sampling_rate_hz": record.sampling_rate_hz,
        "metrics": record.result,
        "created_at": record.created_at.isoformat(),
    }


class UploadImageView(APIView):
    """Handle image ingestion and metadata extraction."""

    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        # Serializer enforces request schema and file-level validation rules.
        serializer = UploadImageRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Domain service owns business logic and persistence side effects.
        image_file = serializer.validated_data["image"]
        record = process_image_upload(image_file)

        data = _build_image_response_data(request, record)
        logger.info("Image upload completed upload_id=%s", record.id)
        return success_response(
            data=data,
            message="Image uploaded successfully",
            status_code=status.HTTP_201_CREATED,
        )


class UploadSignalView(APIView):
    """Handle signal ingestion and baseline metric computation."""

    permission_classes = [AllowAny]
    parser_classes = [JSONParser]

    def post(self, request):
        # Keep validation at the boundary before entering domain processing.
        serializer = UploadSignalRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        record = process_signal_upload(**serializer.validated_data)

        data = _build_signal_response_data(record)
        logger.info("Signal upload processed upload_id=%s", record.id)
        return success_response(
            data=data,
            message="Signal uploaded and processed successfully",
            status_code=status.HTTP_201_CREATED,
        )
