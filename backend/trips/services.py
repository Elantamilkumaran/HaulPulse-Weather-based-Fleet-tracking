"""Service orchestrating route generation, weather sampling, risk analysis, and persistence."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from django.db import transaction

from recommendations.services import rank_and_recommend_routes
from risk.services import aggregate_route_risk_miles
from routing.services import (
    RoutingServiceError,
    fetch_driving_routes,
    generate_checkpoints,
    geocode_autocomplete,
)
from weather.services import enrich_checkpoints_with_weather

from .models import RouteCheckpoint, Trip, TripRoute


def _resolve_coordinates(
    text: str,
    lat: float | None,
    lon: float | None,
    field_name: str,
) -> tuple[str, float, float]:
    if lat is not None and lon is not None:
        return text, float(lat), float(lon)
    matches = geocode_autocomplete(text, limit=1)
    if not matches:
        raise RoutingServiceError(f"Could not find valid coordinates for {field_name}: '{text}'.")
    top = matches[0]
    return top["label"], float(top["lat"]), float(top["lon"])


def create_trip_analysis(user, data: dict[str, Any]) -> Trip:
    """
    Execute the complete weather-aware truck routing pipeline and persist the trip snapshot.
    """
    origin_text, origin_lat, origin_lon = _resolve_coordinates(
        data["origin_text"],
        data.get("origin_lat"),
        data.get("origin_lon"),
        "origin",
    )
    dest_text, dest_lat, dest_lon = _resolve_coordinates(
        data["destination_text"],
        data.get("destination_lat"),
        data.get("destination_lon"),
        "destination",
    )

    departure_dt = data["departure_datetime"]
    load_weight_lb = int(data["load_weight_lb"])
    interval_miles = int(data["checkpoint_interval_miles"])

    routing_result = fetch_driving_routes(origin_lat, origin_lon, dest_lat, dest_lon)
    raw_routes = routing_result["routes"]
    routing_note = routing_result.get("note") or ""

    evaluated_routes: list[dict[str, Any]] = []
    for r in raw_routes:
        raw_cps = generate_checkpoints(
            geometry=r["geometry"],
            total_distance_miles=r["distance_miles"],
            total_duration_seconds=r["duration_seconds"],
            departure_dt=departure_dt,
            interval_miles=interval_miles,
        )
        enriched_cps = enrich_checkpoints_with_weather(
            checkpoints=raw_cps,
            departure_dt=departure_dt,
            load_weight_lb=load_weight_lb,
        )
        risk_totals = aggregate_route_risk_miles(enriched_cps, r["distance_miles"])
        eta = departure_dt + timedelta(seconds=r["duration_seconds"])
        evaluated_routes.append(
            {
                **r,
                "estimated_arrival_time": eta,
                "checkpoints": enriched_cps,
                **risk_totals,
            }
        )

    ranking = rank_and_recommend_routes(evaluated_routes)

    with transaction.atomic():
        trip = Trip.objects.create(
            user=user,
            origin_text=origin_text,
            origin_lat=origin_lat,
            origin_lon=origin_lon,
            destination_text=dest_text,
            destination_lat=dest_lat,
            destination_lon=dest_lon,
            departure_datetime=departure_dt,
            load_weight_lb=load_weight_lb,
            checkpoint_interval_miles=interval_miles,
            has_safe_route=ranking["has_safe_route"],
            recommendation_summary=ranking["summary_message"],
            routing_note=routing_note,
        )

        recommended_uuid = None
        for r_data in ranking["routes"]:
            route_obj = TripRoute.objects.create(
                trip=trip,
                route_label=r_data["route_label"],
                distance_miles=r_data["distance_miles"],
                duration_seconds=r_data["duration_seconds"],
                estimated_arrival_time=r_data["estimated_arrival_time"],
                geometry=r_data["geometry"],
                low_risk_miles=r_data["low_risk_miles"],
                moderate_risk_miles=r_data["moderate_risk_miles"],
                high_risk_miles=r_data["high_risk_miles"],
                severe_risk_miles=r_data["severe_risk_miles"],
                no_travel_miles=r_data["no_travel_miles"],
                unavailable_miles=r_data["unavailable_miles"],
                average_risk=r_data["average_risk"],
                recommendation_rank=r_data["recommendation_rank"],
                is_recommended=r_data["is_recommended"],
                rank_explanation=r_data["rank_explanation"],
            )
            if r_data["is_recommended"]:
                recommended_uuid = route_obj.id

            cp_objects = [
                RouteCheckpoint(
                    route=route_obj,
                    checkpoint_number=cp["checkpoint_number"],
                    latitude=cp["latitude"],
                    longitude=cp["longitude"],
                    distance_miles=cp["distance_miles"],
                    estimated_arrival_time=cp["estimated_arrival_time"],
                    forecast_timestamp=cp["forecast_timestamp"],
                    wind_speed_mph=cp["wind_speed_mph"],
                    rain_in_hr=cp["rain_in_hr"],
                    snowfall_in_hr=cp["snowfall_in_hr"],
                    weather_condition=cp["weather_condition"],
                    weather_risk=cp["weather_risk"],
                    final_risk=cp["final_risk"],
                    load_adjustment_reason=cp["load_adjustment_reason"],
                    forecast_available=cp["forecast_available"],
                    unavailable_reason=cp["unavailable_reason"],
                    forecast_timeline=cp["forecast_timeline"],
                )
                for cp in r_data["checkpoints"]
            ]
            RouteCheckpoint.objects.bulk_create(cp_objects)

        if recommended_uuid:
            trip.recommended_route_id = recommended_uuid
            trip.save(update_fields=["recommended_route_id"])

    return trip
