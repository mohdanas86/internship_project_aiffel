"""Transport-level request schemas for upload endpoints."""

from rest_framework import serializers

from apps.uploads.domain.services import (
    MAX_SIGNAL_VALUES,
    MIN_SIGNAL_VALUES,
    validate_image_file,
    validate_signal_values,
)


class UploadImageRequestSerializer(serializers.Serializer):
    """Contract for multipart image upload requests."""

    image = serializers.ImageField(required=True)

    def validate_image(self, value):
        # Delegate reusable domain constraints (size/type checks) to service layer.
        validate_image_file(value)
        return value


class UploadSignalRequestSerializer(serializers.Serializer):
    """Contract for JSON signal upload requests."""

    signal_name = serializers.CharField(max_length=120)
    sampling_rate_hz = serializers.FloatField(min_value=0.1, max_value=1_000_000)
    values = serializers.ListField(
        child=serializers.FloatField(),
        min_length=MIN_SIGNAL_VALUES,
        max_length=MAX_SIGNAL_VALUES,
    )

    def validate_values(self, value):
        # ListField enforces shape; domain validation enforces numeric quality.
        validate_signal_values(value)
        return value
