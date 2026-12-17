"""Integration tests for trip creation, ownership isolation, and historical integrity."""

from datetime import datetime, timezone
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

User = get_user_model()


@pytest.mark.django_db
def test_trip_create_ownership_and_historical_integrity():
    user1 = User.objects.create_user(username="u1@test.com", email="u1@test.com", password="Password123!")
    user2 = User.objects.create_user(username="u2@test.com", email="u2@test.com", password="Password123!")

    client1 = APIClient()
    client1.force_authenticate(user=user1)
    client2 = APIClient()
    client2.force_authenticate(user=user2)

    mock_routing = {
        "routes": [
            {
                "route_label": "Route A",
                "distance_miles": 20.0,
                "duration_seconds": 1800,
                "geometry": [[41.8781, -87.6298], [42.0, -87.8]],
            },
            {
                "route_label": "Route B",
                "distance_miles": 22.0,
                "duration_seconds": 2100,
                "geometry": [[41.8781, -87.6298], [41.95, -87.9], [42.0, -87.8]],
            },
        ],
        "note": "OpenRouteService returned 2 genuine route alternatives for this corridor.",
    }

    dep_iso = "2026-12-16T10:00:00Z"

    def fake_open_meteo(coords):
        return [
            {
                "hourly": {
                    "time": ["2026-12-16T10:00", "2026-12-16T11:00"],
                    "wind_speed_10m": [16.0, 20.0],  # ~10-12 mph (Low)
                    "rain": [0.0, 0.0],
                    "snowfall": [0.0, 0.0],
                    "weather_code": [1, 2],
                }
            }
            for _ in coords
        ]

    with patch("trips.services.fetch_driving_routes", return_value=mock_routing), patch(
        "weather.services.fetch_open_meteo_batch", side_effect=fake_open_meteo
    ) as wx_mock:
        create_res = client1.post(
            reverse("trips-list-create"),
            {
                "origin_text": "Chicago, IL",
                "origin_lat": 41.8781,
                "origin_lon": -87.6298,
                "destination_text": "Evanston, IL",
                "destination_lat": 42.0,
                "destination_lon": -87.8,
                "departure_datetime": dep_iso,
                "load_weight_lb": 42000,
                "checkpoint_interval_miles": 10,
            },
            format="json",
        )
        assert create_res.status_code == 201
        trip_id = create_res.data["trip"]["id"]
        assert create_res.data["trip"]["has_safe_route"] is True
        assert len(create_res.data["trip"]["routes"]) == 2
        assert wx_mock.call_count == 2  # Once per route

        # Opening historical report MUST NOT re-call Open-Meteo
        wx_mock.reset_mock()
        detail_res = client1.get(reverse("trips-detail-delete", kwargs={"trip_id": trip_id}))
        assert detail_res.status_code == 200
        assert wx_mock.call_count == 0
        assert detail_res.data["trip"]["origin_text"] == "Chicago, IL"

    # User 2 cannot access or delete User 1's trip
    other_list = client2.get(reverse("trips-list-create"))
    assert other_list.status_code == 200
    assert len(other_list.data["trips"]) == 0

    other_detail = client2.get(reverse("trips-detail-delete", kwargs={"trip_id": trip_id}))
    assert other_detail.status_code == 404

    other_delete = client2.delete(reverse("trips-detail-delete", kwargs={"trip_id": trip_id}))
    assert other_delete.status_code == 404

    # User 1 can delete their own trip
    del_res = client1.delete(reverse("trips-detail-delete", kwargs={"trip_id": trip_id}))
    assert del_res.status_code == 204
