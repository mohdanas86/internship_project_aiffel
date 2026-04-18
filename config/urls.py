from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from django.urls import include, path


def health_check(_request):
    return JsonResponse(
        {
            "success": True,
            "message": "Service healthy",
            "data": {"status": "ok"},
        }
    )


urlpatterns = [
    path("health", health_check, name="health"),
    path("", include("apps.uploads.api.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
