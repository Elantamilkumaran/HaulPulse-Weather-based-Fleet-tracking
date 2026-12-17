"""Core health check and configuration status views."""

from django.conf import settings
from django.db import connection
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """Return service health, database connectivity, and API configuration status."""
    db_ok = True
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        db_ok = False

    return Response(
        {
            "status": "ok" if db_ok else "degraded",
            "database": "connected" if db_ok else "error",
            "ors_configured": bool(settings.ORS_API_KEY),
            "email_mode": "console" if settings.IS_CONSOLE_EMAIL else "smtp",
        }
    )
