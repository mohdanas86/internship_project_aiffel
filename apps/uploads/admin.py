from django.contrib import admin

from apps.uploads.models import UploadRecord


@admin.register(UploadRecord)
class UploadRecordAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "upload_type",
        "processing_status",
        "original_filename",
        "size_bytes",
        "created_at",
    )
    list_filter = ("upload_type", "processing_status", "created_at")
    search_fields = ("id", "original_filename", "signal_name", "checksum_sha256")
