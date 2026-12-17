"""Database models for trips, route alternatives, and weather checkpoints."""

import uuid
from django.conf import settings
from django.db import models


class Trip(models.Model):
    """Represents a user's saved weather-aware routing analysis."""

    INTERVAL_CHOICES = [(10, "10 miles"), (25, "25 miles"), (50, "50 miles")]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="trips",
    )
    origin_text = models.CharField(max_length=255)
    origin_lat = models.FloatField()
    origin_lon = models.FloatField()
    destination_text = models.CharField(max_length=255)
    destination_lat = models.FloatField()
    destination_lon = models.FloatField()

    departure_datetime = models.DateTimeField()
    load_weight_lb = models.PositiveIntegerField()
    checkpoint_interval_miles = models.PositiveSmallIntegerField(choices=INTERVAL_CHOICES)

    has_safe_route = models.BooleanField(default=True)
    recommended_route_id = models.UUIDField(null=True, blank=True)
    recommendation_summary = models.TextField(blank=True, default="")
    routing_note = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["user", "departure_datetime"]),
        ]

    def __str__(self) -> str:
        return f"Trip({self.origin_text} -> {self.destination_text})"


class TripRoute(models.Model):
    """A single driving route alternative evaluated for a Trip."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="routes")
    route_label = models.CharField(max_length=50)
    distance_miles = models.FloatField()
    duration_seconds = models.PositiveIntegerField()
    estimated_arrival_time = models.DateTimeField()
    geometry = models.JSONField(help_text="List of [lat, lon] coordinate pairs.")

    low_risk_miles = models.FloatField(default=0.0)
    moderate_risk_miles = models.FloatField(default=0.0)
    high_risk_miles = models.FloatField(default=0.0)
    severe_risk_miles = models.FloatField(default=0.0)
    no_travel_miles = models.FloatField(default=0.0)
    unavailable_miles = models.FloatField(default=0.0)
    average_risk = models.FloatField(null=True, blank=True)

    recommendation_rank = models.PositiveSmallIntegerField(default=1)
    is_recommended = models.BooleanField(default=False)
    rank_explanation = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["recommendation_rank", "duration_seconds"]

    def __str__(self) -> str:
        return f"{self.route_label} ({self.distance_miles} mi)"


class RouteCheckpoint(models.Model):
    """A weather checkpoint sampled along a TripRoute."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    route = models.ForeignKey(TripRoute, on_delete=models.CASCADE, related_name="checkpoints")
    checkpoint_number = models.PositiveIntegerField()
    latitude = models.FloatField()
    longitude = models.FloatField()
    distance_miles = models.FloatField()
    estimated_arrival_time = models.DateTimeField()

    forecast_timestamp = models.DateTimeField(null=True, blank=True)
    wind_speed_mph = models.FloatField(null=True, blank=True)
    rain_in_hr = models.FloatField(null=True, blank=True)
    snowfall_in_hr = models.FloatField(null=True, blank=True)
    weather_condition = models.CharField(max_length=120, default="Unavailable")

    weather_risk = models.CharField(max_length=20, default="Unavailable")
    final_risk = models.CharField(max_length=20, default="Unavailable")
    load_adjustment_reason = models.TextField(null=True, blank=True)
    forecast_available = models.BooleanField(default=False)
    unavailable_reason = models.TextField(null=True, blank=True)

    forecast_timeline = models.JSONField(
        default=list,
        help_text="0-48h hourly forecast snapshots relative to trip departure.",
    )

    class Meta:
        ordering = ["checkpoint_number"]
        unique_together = [("route", "checkpoint_number")]

    def __str__(self) -> str:
        return f"CP#{self.checkpoint_number} ({self.final_risk})"
