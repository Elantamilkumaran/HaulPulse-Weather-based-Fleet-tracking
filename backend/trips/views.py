"""Trip history, trip generation, and dashboard summary API views."""

from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from routing.services import RoutingConfigurationError, RoutingServiceError
from weather.services import WeatherServiceError

from .models import Trip, TripRoute
from .serializers import TripCreateSerializer, TripDetailSerializer, TripSummarySerializer
from .services import create_trip_analysis


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
def trip_list_create_view(request):
    """
    GET: List the authenticated user's saved trips with optional search and date filters.
    POST: Validate inputs, run routing + weather + risk analysis, and persist the trip.
    """
    if request.method == "GET":
        qs = Trip.objects.filter(user=request.user).prefetch_related("routes")
        search = request.query_params.get("search", "").strip()
        if search:
            qs = qs.filter(Q(origin_text__icontains=search) | Q(destination_text__icontains=search))

        date_from = request.query_params.get("date_from", "").strip()
        if date_from:
            qs = qs.filter(departure_datetime__date__gte=date_from)

        date_to = request.query_params.get("date_to", "").strip()
        if date_to:
            qs = qs.filter(departure_datetime__date__lte=date_to)

        serializer = TripSummarySerializer(qs, many=True)
        return Response({"trips": serializer.data})

    serializer = TripCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        trip = create_trip_analysis(request.user, serializer.validated_data)
    except RoutingConfigurationError as exc:
        return Response(
            {"code": "ORS_NOT_CONFIGURED", "detail": str(exc)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    except (RoutingServiceError, WeatherServiceError) as exc:
        return Response(
            {"code": "EXTERNAL_SERVICE_ERROR", "detail": str(exc)},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    trip = Trip.objects.prefetch_related("routes__checkpoints").get(pk=trip.pk)
    return Response({"trip": TripDetailSerializer(trip).data}, status=status.HTTP_201_CREATED)


@api_view(["GET", "DELETE"])
@permission_classes([IsAuthenticated])
def trip_detail_delete_view(request, trip_id):
    """
    GET: Return the original saved historical trip report (never re-fetches live weather).
    DELETE: Delete a trip owned by the authenticated user.
    """
    trip = get_object_or_404(
        Trip.objects.prefetch_related("routes__checkpoints"),
        pk=trip_id,
        user=request.user,
    )
    if request.method == "GET":
        return Response({"trip": TripDetailSerializer(trip).data})

    trip.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def dashboard_summary_view(request):
    """Return aggregate statistics and recent trips for the user's dashboard."""
    user_trips = Trip.objects.filter(user=request.user).prefetch_related("routes")
    total_trips = user_trips.count()
    recent_trips = TripSummarySerializer(user_trips[:5], many=True).data
    latest_trip = recent_trips[0] if recent_trips else None

    # Aggregate risk miles across recommended (or primary) routes of user's trips
    primary_routes = TripRoute.objects.filter(trip__user=request.user).filter(
        Q(is_recommended=True) | Q(recommendation_rank=1)
    )
    agg = primary_routes.aggregate(
        low=Sum("low_risk_miles"),
        moderate=Sum("moderate_risk_miles"),
        high=Sum("high_risk_miles"),
        severe=Sum("severe_risk_miles"),
        no_travel=Sum("no_travel_miles"),
    )

    return Response(
        {
            "total_trips": total_trips,
            "recent_trips": recent_trips,
            "latest_trip": latest_trip,
            "risk_summary": {
                "low_miles": round(float(agg["low"] or 0.0), 1),
                "moderate_miles": round(float(agg["moderate"] or 0.0), 1),
                "high_miles": round(float(agg["high"] or 0.0), 1),
                "severe_miles": round(float(agg["severe"] or 0.0), 1),
                "no_travel_miles": round(float(agg["no_travel"] or 0.0), 1),
            },
        }
    )
