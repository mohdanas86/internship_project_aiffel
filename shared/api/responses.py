"""Shared response helpers to keep API envelopes consistent across views."""

from rest_framework.response import Response


def success_response(*, data=None, message="Success", status_code=200):
    """Return the standard success envelope used by all endpoints."""
    return Response(
        {
            "success": True,
            "message": message,
            "data": data or {},
        },
        status=status_code,
    )


def error_response(*, message="Request failed", errors=None, status_code=400):
    """Return the standard error envelope used by all endpoints."""
    payload = {
        "success": False,
        "message": message,
    }
    if errors is not None:
        payload["errors"] = errors

    return Response(payload, status=status_code)
