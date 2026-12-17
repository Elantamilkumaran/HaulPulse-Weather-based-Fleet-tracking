"""Unit tests for wind/rain/snow thresholds, exact boundaries, load rules, and aggregation."""

import pytest

from risk.services import (
    RISK_HIGH,
    RISK_LOW,
    RISK_MODERATE,
    RISK_NO_TRAVEL,
    RISK_SEVERE,
    RISK_UNAVAILABLE,
    aggregate_route_risk_miles,
    classify_load_adjusted_risk,
    classify_rain_risk,
    classify_snow_risk,
    classify_wind_risk,
    evaluate_checkpoint_risk,
)


@pytest.mark.parametrize(
    "wind,expected",
    [
        (0.0, RISK_LOW),
        (24.99, RISK_LOW),
        (25.0, RISK_MODERATE),
        (34.99, RISK_MODERATE),
        (35.0, RISK_HIGH),
        (44.99, RISK_HIGH),
        (45.0, RISK_SEVERE),
        (54.99, RISK_SEVERE),
        (55.0, RISK_NO_TRAVEL),
        (80.0, RISK_NO_TRAVEL),
    ],
)
def test_wind_thresholds_and_boundaries(wind, expected):
    assert classify_wind_risk(wind) == expected


@pytest.mark.parametrize(
    "rain,expected",
    [
        (0.0, RISK_LOW),
        (0.09, RISK_LOW),
        (0.10, RISK_MODERATE),
        (0.25, RISK_MODERATE),  # exact boundary -> Moderate
        (0.26, RISK_HIGH),
        (0.50, RISK_HIGH),      # exact boundary -> High
        (0.51, RISK_SEVERE),
        (1.00, RISK_SEVERE),    # exact boundary -> Severe
        (1.01, RISK_NO_TRAVEL),
    ],
)
def test_rain_thresholds_and_boundaries(rain, expected):
    assert classify_rain_risk(rain) == expected


@pytest.mark.parametrize(
    "snow,expected",
    [
        (0.0, RISK_LOW),
        (0.49, RISK_LOW),
        (0.50, RISK_MODERATE),
        (1.00, RISK_MODERATE),  # exact boundary -> Moderate
        (1.01, RISK_HIGH),
        (2.00, RISK_HIGH),      # exact boundary -> High
        (2.01, RISK_SEVERE),
        (3.00, RISK_SEVERE),    # exact boundary -> Severe
        (3.01, RISK_NO_TRAVEL),
    ],
)
def test_snow_thresholds_and_boundaries(snow, expected):
    assert classify_snow_risk(snow) == expected


def test_load_adjustment_rules():
    # Rule 1: >= 55 mph -> No Travel for any load
    final, _ = classify_load_adjusted_risk(55.0, RISK_NO_TRAVEL, 10000)
    assert final == RISK_NO_TRAVEL

    # Rule 2: 45 to <55 mph + >30,000 lb -> No Travel
    final_light, _ = classify_load_adjusted_risk(48.0, RISK_SEVERE, 30000)
    assert final_light == RISK_SEVERE
    final_heavy, reason = classify_load_adjusted_risk(48.0, RISK_SEVERE, 30001)
    assert final_heavy == RISK_NO_TRAVEL
    assert reason is not None

    # Rule 3: 35 to <45 mph + >40,000 lb -> Severe
    final_40k, _ = classify_load_adjusted_risk(38.0, RISK_HIGH, 40000)
    assert final_40k == RISK_HIGH
    final_41k, reason2 = classify_load_adjusted_risk(38.0, RISK_HIGH, 40001)
    assert final_41k == RISK_SEVERE
    assert reason2 is not None


def test_unavailable_weather_never_low():
    res = evaluate_checkpoint_risk(
        wind_mph=None,
        rain_in_hr=None,
        snow_in_hr=None,
        load_weight_lb=45000,
        forecast_available=False,
    )
    assert res.weather_risk == RISK_UNAVAILABLE
    assert res.final_risk == RISK_UNAVAILABLE


def test_distance_weighted_aggregation_with_partial_and_missing():
    # Total 25 miles: checkpoints at 0, 10, 20, 25
    # Spans: cp0 -> [0,5]=5; cp1 -> [5,15]=10; cp2 -> [15,22.5]=7.5; cp3 -> [22.5,25]=2.5
    cps = [
        {"distance_miles": 0.0, "final_risk": RISK_LOW, "forecast_available": True},
        {"distance_miles": 10.0, "final_risk": RISK_HIGH, "forecast_available": True},
        {"distance_miles": 20.0, "final_risk": RISK_UNAVAILABLE, "forecast_available": False},
        {"distance_miles": 25.0, "final_risk": RISK_SEVERE, "forecast_available": True},
    ]
    agg = aggregate_route_risk_miles(cps, 25.0)
    assert agg["low_risk_miles"] == 5.0
    assert agg["high_risk_miles"] == 10.0
    assert agg["unavailable_miles"] == 7.5
    assert agg["severe_risk_miles"] == 2.5
    assert agg["moderate_risk_miles"] == 0.0
    assert agg["no_travel_miles"] == 0.0
    # Average risk over known miles (5*1 + 10*3 + 2.5*4) / 17.5 = 45 / 17.5 = 2.571
    assert agg["average_risk"] == pytest.approx(2.571, abs=0.002)
