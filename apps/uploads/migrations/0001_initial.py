import uuid

from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="UploadRecord",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                (
                    "upload_type",
                    models.CharField(
                        choices=[("IMAGE", "Image"), ("SIGNAL", "Signal")],
                        max_length=16,
                    ),
                ),
                ("original_filename", models.CharField(blank=True, max_length=255)),
                (
                    "file",
                    models.FileField(
                        blank=True,
                        null=True,
                        upload_to="uploads/images/%Y/%m/%d",
                    ),
                ),
                ("content_type", models.CharField(blank=True, max_length=120)),
                ("size_bytes", models.PositiveBigIntegerField(default=0)),
                ("checksum_sha256", models.CharField(blank=True, max_length=64)),
                ("signal_name", models.CharField(blank=True, max_length=120)),
                ("sampling_rate_hz", models.FloatField(blank=True, null=True)),
                ("signal_values", models.JSONField(blank=True, default=list)),
                (
                    "processing_status",
                    models.CharField(
                        choices=[
                            ("PENDING", "Pending"),
                            ("COMPLETED", "Completed"),
                            ("FAILED", "Failed"),
                        ],
                        default="PENDING",
                        max_length=16,
                    ),
                ),
                ("result", models.JSONField(blank=True, default=dict)),
                ("error_message", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"db_table": "upload_records"},
        ),
        migrations.AddIndex(
            model_name="uploadrecord",
            index=models.Index(
                fields=["upload_type", "created_at"],
                name="upload_reco_upload__535942_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="uploadrecord",
            index=models.Index(
                fields=["processing_status", "created_at"],
                name="upload_reco_process_661b0d_idx",
            ),
        ),
    ]
