from django.urls import path

from apps.uploads.api.views import UploadImageView, UploadSignalView


urlpatterns = [
    path("upload-image", UploadImageView.as_view(), name="upload-image"),
    path("upload-signal", UploadSignalView.as_view(), name="upload-signal"),
]
