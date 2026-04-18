"""Centralized DRF exception mapping for a consistent response contract."""

import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """Wrap DRF errors in a stable API envelope used by all endpoints."""

    response = exception_handler(exc, context)

    if response is None:
        # Preserve stack trace in logs while returning a safe client message.
        view = context.get("view")
        view_name = view.__class__.__name__ if view else "unknown"
        logger.exception("Unhandled exception in view=%s", view_name, exc_info=exc)
        return Response(
            {
                "success": False,
                "message": "Internal server error",
                "errors": {},
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    # Map technical HTTP codes to user-facing, predictable error messages.
    message = "Request failed"
    if response.status_code == status.HTTP_400_BAD_REQUEST:
        message = "Validation error"
    elif response.status_code == status.HTTP_401_UNAUTHORIZED:
        message = "Authentication required"
    elif response.status_code == status.HTTP_403_FORBIDDEN:
        message = "Permission denied"
    elif response.status_code == status.HTTP_404_NOT_FOUND:
        message = "Resource not found"

    response.data = {
        "success": False,
        "message": message,
        "errors": response.data,
    }
    return response
