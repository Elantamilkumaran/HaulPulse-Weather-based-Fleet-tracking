"""Routing and geocoding API views."""

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .services import RoutingServiceError, geocode_autocomplete, reverse_geocode


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def geocode_view(request):
    """Return location suggestions for origin/destination autocomplete."""
    query = request.query_params.get("q", "").strip()
    if len(query) < 2:
        return Response({"results": []})

    lat_raw = request.query_params.get("lat")
    lon_raw = request.query_params.get("lon")
    try:
        bias_lat = float(lat_raw) if lat_raw is not None else None
        bias_lon = float(lon_raw) if lon_raw is not None else None
    except ValueError:
        bias_lat = bias_lon = None

    try:
        results = geocode_autocomplete(query, limit=5, bias_lat=bias_lat, bias_lon=bias_lon)
        return Response({"results": results})
    except RoutingServiceError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def reverse_geocode_view(request):
    """Convert GPS lat/lon coordinates into a readable address."""
    try:
        lat = float(request.query_params["lat"])
        lon = float(request.query_params["lon"])
    except (KeyError, ValueError):
        return Response(
            {"detail": "Valid 'lat' and 'lon' query parameters are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
        return Response(
            {"detail": "Coordinates out of valid range."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    result = reverse_geocode(lat, lon)
    return Response({"result": result})
