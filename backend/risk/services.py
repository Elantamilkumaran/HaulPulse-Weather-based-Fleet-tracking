"""
Weather risk classification, load-based adjustment, and distance-weighted aggregation.

All thresholds strictly follow the Spotter AI specification:
- Wind (mph): <25 Low | 25-<35 Moderate | 35-<45 High | 45-<55 Severe | >=55 No Travel
- Rain (in/hr): <0.10 Low | 0.10-0.25 Moderate | >0.25-0.50 High | >0.50-1.00 Severe | >1.00 No Travel
- Snow (in/hr): <0.5 Low | 0.5-1.0 Moderate | >1.0-2.0 High | >2.0-3.0 Severe | >3.0 No Travel
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

RISK_LOW = "Low"
RISK_MODERATE = "Moderate"
RISK_HIGH = "High"
RISK_SEVERE = "Severe"
RISK_NO_TRAVEL = "No Travel"
RISK_UNAVAILABLE = "Unavailable"

RISK_PRIORITY: dict[str, int] = {
    RISK_LOW: 1,
    RISK_MODERATE: 2,
    RISK_HIGH: 3,
    RISK_SEVERE: 4,
    RISK_NO_TRAVEL: 5,
}


def max_risk(*risks: str | None) -> str:
    """Return the highest severity risk among known risk levels."""
    valid = [r for r in risks if r in RISK_PRIORITY]
    if not valid:
        return RISK_UNAVAILABLE
    return max(valid, key=lambda r: RISK_PRIORITY[r])


def classify_wind_risk(wind_mph: float | None) -> str | None:
    """Classify wind speed in mph."""
    if wind_mph is None:
        return None
    if wind_mph < 25.0:
        return RISK_LOW
    if wind_mph < 35.0:
        return RISK_MODERATE
    if wind_mph < 45.0:
        return RISK_HIGH
    if wind_mph < 55.0:
        return RISK_SEVERE
    return RISK_NO_TRAVEL


def classify_rain_risk(rain_in_hr: float | None) -> str | None:
    """Classify rainfall intensity in inches per hour."""
    if rain_in_hr is None:
        return None
    if rain_in_hr < 0.10:
        return RISK_LOW
    if rain_in_hr <= 0.25:
        return RISK_MODERATE
    if rain_in_hr <= 0.50:
        return RISK_HIGH
    if rain_in_hr <= 1.00:
        return RISK_SEVERE
    return RISK_NO_TRAVEL


def classify_snow_risk(snow_in_hr: float | None) -> str | None:
    """Classify snowfall intensity in inches per hour."""
    if snow_in_hr is None:
        return None
    if snow_in_hr < 0.5:
        return RISK_LOW
    if snow_in_hr <= 1.0:
        return RISK_MODERATE
    if snow_in_hr <= 2.0:
        return RISK_HIGH
    if snow_in_hr <= 3.0:
        return RISK_SEVERE
    return RISK_NO_TRAVEL


def classify_load_adjusted_risk(
    wind_mph: float | None,
    weather_risk: str,
    load_weight_lb: int,
) -> tuple[str, str | None]:
    """
    Apply truck load rules on top of base weather risk.

    Rules:
    1. Wind >= 55 mph -> No Travel for every truck load.
    2. Wind 45 to <55 mph + load > 30,000 lb -> No Travel.
    3. Wind 35 to <45 mph + load > 40,000 lb -> Severe.

    Returns (final_risk, adjustment_reason).
    """
    if weather_risk == RISK_UNAVAILABLE:
        return RISK_UNAVAILABLE, None

    load_rule_risk: str | None = None
    reason: str | None = None

    if wind_mph is not None:
        if wind_mph >= 55.0:
            load_rule_risk = RISK_NO_TRAVEL
            reason = "Wind >= 55 mph requires No Travel for any load."
        elif 45.0 <= wind_mph < 55.0 and load_weight_lb > 30000:
            load_rule_risk = RISK_NO_TRAVEL
            reason = "Wind 45–54 mph with load > 30,000 lb escalates risk to No Travel."
        elif 35.0 <= wind_mph < 45.0 and load_weight_lb > 40000:
            load_rule_risk = RISK_SEVERE
            reason = "Wind 35–44 mph with load > 40,000 lb escalates risk to Severe."

    final = max_risk(weather_risk, load_rule_risk)
    if load_rule_risk and RISK_PRIORITY.get(load_rule_risk, 0) > RISK_PRIORITY.get(weather_risk, 0):
        return final, reason
    return final, None


@dataclass
class CheckpointRiskEvaluation:
    weather_risk: str
    final_risk: str
    load_adjustment_reason: str | None


def evaluate_checkpoint_risk(
    wind_mph: float | None,
    rain_in_hr: float | None,
    snow_in_hr: float | None,
    load_weight_lb: int,
    forecast_available: bool,
) -> CheckpointRiskEvaluation:
    """
    Evaluate both pure weather risk and load-adjusted final risk for a checkpoint.
    Unavailable forecasts are never treated as Low risk.
    """
    if not forecast_available or (wind_mph is None and rain_in_hr is None and snow_in_hr is None):
        return CheckpointRiskEvaluation(
            weather_risk=RISK_UNAVAILABLE,
            final_risk=RISK_UNAVAILABLE,
            load_adjustment_reason=None,
        )

    wind_r = classify_wind_risk(wind_mph)
    rain_r = classify_rain_risk(rain_in_hr)
    snow_r = classify_snow_risk(snow_in_hr)
    weather_r = max_risk(wind_r, rain_r, snow_r)

    final_r, reason = classify_load_adjusted_risk(wind_mph, weather_r, load_weight_lb)
    return CheckpointRiskEvaluation(
        weather_risk=weather_r,
        final_risk=final_r,
        load_adjustment_reason=reason,
    )


def aggregate_route_risk_miles(
    checkpoints: Iterable[dict],
    total_distance_miles: float,
) -> dict[str, float | None]:
    """
    Compute distance-weighted risk miles using midpoint (Voronoi) corridor attribution.

    Each checkpoint i at distance d_i represents the route corridor from the midpoint
    with checkpoint i-1 to the midpoint with checkpoint i+1 (clamped to [0, total_distance_miles]).
    The sum of all checkpoint spans equals total_distance_miles.
    Checkpoints with unavailable weather contribute to `unavailable_miles`, never `low_risk_miles`.
    """
    cps = sorted(list(checkpoints), key=lambda c: float(c["distance_miles"]))
    totals = {
        "low_risk_miles": 0.0,
        "moderate_risk_miles": 0.0,
        "high_risk_miles": 0.0,
        "severe_risk_miles": 0.0,
        "no_travel_miles": 0.0,
        "unavailable_miles": 0.0,
        "average_risk": None,
    }

    if not cps or total_distance_miles <= 0:
        return totals

    bucket_map = {
        RISK_LOW: "low_risk_miles",
        RISK_MODERATE: "moderate_risk_miles",
        RISK_HIGH: "high_risk_miles",
        RISK_SEVERE: "severe_risk_miles",
        RISK_NO_TRAVEL: "no_travel_miles",
        RISK_UNAVAILABLE: "unavailable_miles",
    }

    weighted_score_sum = 0.0
    known_miles = 0.0
    n = len(cps)

    for i, cp in enumerate(cps):
        d_curr = float(cp["distance_miles"])
        start = 0.0 if i == 0 else (float(cps[i - 1]["distance_miles"]) + d_curr) / 2.0
        end = (
            float(total_distance_miles)
            if i == n - 1
            else (d_curr + float(cps[i + 1]["distance_miles"])) / 2.0
        )
        span = max(0.0, end - start)

        is_available = bool(cp.get("forecast_available", False))
        risk_label = cp.get("final_risk", RISK_UNAVAILABLE) if is_available else RISK_UNAVAILABLE
        bucket = bucket_map.get(risk_label, "unavailable_miles")
        totals[bucket] += span

        if risk_label in RISK_PRIORITY:
            weighted_score_sum += RISK_PRIORITY[risk_label] * span
            known_miles += span

    for key in (
        "low_risk_miles",
        "moderate_risk_miles",
        "high_risk_miles",
        "severe_risk_miles",
        "no_travel_miles",
        "unavailable_miles",
    ):
        totals[key] = round(float(totals[key]), 2)

    if known_miles > 0:
        totals["average_risk"] = round(weighted_score_sum / known_miles, 3)

    return totals
