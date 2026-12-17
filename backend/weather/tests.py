"""Unit tests for weather unit conversions and Open-Meteo parsing."""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

from weather.services import (
    cm_to_inches,
    enrich_checkpoints_with_weather,
    kmh_to_mph,
    mm_to_inches,
)


def test_unit_conversions():
    assert kmh_to_mph(100.0) == pytest.approx(62.14, abs=0.01)
    assert mm_to_inches(25.4) == pytest.approx(1.0, abs=0.001)
    assert cm_to_inches(2.54) == pytest.approx(1.0, abs=0.001)
    assert kmh_to_mph(None) is None
    assert mm_to_inches(None) is None
    assert cm_to_inches(None) is None


def test_enrich_checkpoints_outside_forecast_range():
    dep = datetime(2026, 12, 16, 8, 0, tzinfo=timezone.utc)
    cps = [
        {
            "checkpoint_number": 1,
            "latitude": 41.8,
            "longitude": -87.6,
            "distance_miles": 0.0,
            "estimated_arrival_time": dep,
        }
    ]
    mock_resp = MagicMock()
    mock_resp.ok = True
    # Forecast is for a different week -> outside 60-min match window
    mock_resp.json.return_value = {
        "hourly": {
            "time": ["2026-12-01T00:00"],
            "wind_speed_10m": [10.0],
            "rain": [0.0],
            "snowfall": [0.0],
            "weather_code": [0],
        }
    }

    with patch("weather.services.requests.get", return_value=mock_resp):
        enriched = enrich_checkpoints_with_weather(cps, dep, load_weight_lb=35000)

    assert len(enriched) == 1
    assert enriched[0]["forecast_available"] is False
    assert enriched[0]["final_risk"] == "Unavailable"
