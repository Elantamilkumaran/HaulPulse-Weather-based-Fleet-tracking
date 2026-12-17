"""Serializers for creating and reading persistent Trip reports."""

from rest_framework import serializers
from .models import RouteCheckpoint, Trip, TripRoute


class RouteCheckpointSerializer(serializers.ModelSerializer):
    class Meta:
        model = RouteCheckpoint
        fields = [
            "id",
            "checkpoint_number",
            "latitude",
            "longitude",
            "distance_miles",
            "estimated_arrival_time",
            "forecast_timestamp",
            "wind_speed_mph",
            "rain_in_hr",
            "snowfall_in_hr",
            "weather_condition",
            "weather_risk",
            "final_risk",
            "load_adjustment_reason",
            "forecast_available",
            "unavailable_reason",
            "forecast_timeline",
        ]


class TripRouteSerializer(serializers.ModelSerializer):
    checkpoints = RouteCheckpointSerializer(many=True, read_only=True)

    class Meta:
        model = TripRoute
        fields = [
            "id",
            "route_label",
            "distance_miles",
            "duration_seconds",
            "estimated_arrival_time",
            "geometry",
            "low_risk_miles",
            "moderate_risk_miles",
            "high_risk_miles",
            "severe_risk_miles",
            "no_travel_miles",
            "unavailable_miles",
            "average_risk",
            "recommendation_rank",
            "is_recommended",
            "rank_explanation",
            "checkpoints",
        ]


class TripDetailSerializer(serializers.ModelSerializer):
    routes = TripRouteSerializer(many=True, read_only=True)

    class Meta:
        model = Trip
        fields = [
            "id",
            "origin_text",
            "origin_lat",
            "origin_lon",
            "destination_text",
            "destination_lat",
            "destination_lon",
            "departure_datetime",
            "load_weight_lb",
            "checkpoint_interval_miles",
            "has_safe_route",
            "recommended_route_id",
            "recommendation_summary",
            "routing_note",
            "created_at",
            "routes",
        ]


class TripSummarySerializer(serializers.ModelSerializer):
    """Lightweight trip representation for dashboard and history list."""

    route_count = serializers.IntegerField(source="routes.count", read_only=True)
    recommended_route_label = serializers.SerializerMethodField()
    recommended_distance_miles = serializers.SerializerMethodField()
    recommended_duration_seconds = serializers.SerializerMethodField()

    class Meta:
        model = Trip
        fields = [
            "id",
            "origin_text",
            "destination_text",
            "departure_datetime",
            "load_weight_lb",
            "checkpoint_interval_miles",
            "has_safe_route",
            "recommended_route_id",
            "recommendation_summary",
            "route_count",
            "recommended_route_label",
            "recommended_distance_miles",
            "recommended_duration_seconds",
            "created_at",
        ]

    def _get_primary_route(self, obj: Trip):
        rec = obj.routes.filter(is_recommended=True).first()
        return rec or obj.routes.first()

    def get_recommended_route_label(self, obj: Trip) -> str | None:
        r = self._get_primary_route(obj)
        return r.route_label if r else None

    def get_recommended_distance_miles(self, obj: Trip) -> float | None:
        r = self._get_primary_route(obj)
        return r.distance_miles if r else None

    def get_recommended_duration_seconds(self, obj: Trip) -> int | None:
        r = self._get_primary_route(obj)
        return r.duration_seconds if r else None


class TripCreateSerializer(serializers.Serializer):
    """Validates trip planning inputs before calling routing and weather services."""

    origin_text = serializers.CharField(max_length=255)
    origin_lat = serializers.FloatField(required=False, allow_null=True, min_value=-90.0, max_value=90.0)
    origin_lon = serializers.FloatField(required=False, allow_null=True, min_value=-180.0, max_value=180.0)

    destination_text = serializers.CharField(max_length=255)
    destination_lat = serializers.FloatField(required=False, allow_null=True, min_value=-90.0, max_value=90.0)
    destination_lon = serializers.FloatField(required=False, allow_null=True, min_value=-180.0, max_value=180.0)

    departure_datetime = serializers.DateTimeField()
    load_weight_lb = serializers.IntegerField(min_value=1, max_value=200000)
    checkpoint_interval_miles = serializers.ChoiceField(choices=[10, 25, 50])

    def validate_origin_text(self, value: str) -> str:
        clean = value.strip()
        if not clean:
            raise serializers.ValidationError("Origin is required.")
        return clean

    def validate_destination_text(self, value: str) -> str:
        clean = value.strip()
        if not clean:
            raise serializers.ValidationError("Destination is required.")
        return clean
