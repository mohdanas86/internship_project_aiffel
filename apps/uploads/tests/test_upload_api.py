import io
import shutil
import tempfile

from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.uploads.models import UploadRecord, UploadType


class UploadApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.temp_media_root = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.temp_media_root)
        self.override.enable()

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.temp_media_root, ignore_errors=True)

    @staticmethod
    def _build_png_bytes():
        image = Image.new("RGB", (80, 60), color=(120, 130, 140))
        output = io.BytesIO()
        image.save(output, format="PNG")
        return output.getvalue()

    def test_upload_image_success(self):
        payload = {
            "image": SimpleUploadedFile(
                "sample.png",
                self._build_png_bytes(),
                content_type="image/png",
            )
        }

        response = self.client.post("/upload-image", data=payload, format="multipart")

        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["success"])
        self.assertIn("upload_id", response.data["data"])
        self.assertEqual(
            UploadRecord.objects.filter(upload_type=UploadType.IMAGE).count(),
            1,
        )

    def test_upload_image_rejects_invalid_content_type(self):
        payload = {
            "image": SimpleUploadedFile(
                "sample.txt",
                b"not-an-image",
                content_type="text/plain",
            )
        }

        response = self.client.post("/upload-image", data=payload, format="multipart")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.data["success"])

    def test_upload_signal_success(self):
        payload = {
            "signal_name": "ecg",
            "sampling_rate_hz": 250,
            "values": [0.1, 0.3, -0.2, -0.5, 0.4, 0.6, -0.1, -0.3, 0.2, 0.5],
        }

        response = self.client.post("/upload-signal", data=payload, format="json")

        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data["success"])
        self.assertIn("metrics", response.data["data"])
        self.assertEqual(
            UploadRecord.objects.filter(upload_type=UploadType.SIGNAL).count(),
            1,
        )

    def test_upload_signal_requires_minimum_values(self):
        payload = {
            "signal_name": "ecg",
            "sampling_rate_hz": 250,
            "values": [0.1, 0.3, -0.2],
        }

        response = self.client.post("/upload-signal", data=payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.data["success"])
