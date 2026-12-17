"""
Open-Meteo Forecast API client, unit conversion, timezone-aware ETA matching,
and 0–48-hour forecast timeline generation.
"""

from __future__ import annotations

import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Any

import requests
from django.conf import settings
from django.core.cache import cache

from risk.services import evaluate_checkpoint_risk

WMO_WEATHER_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow fall",
    73: "Moderate snow fall",
    75: "Heavy snow fall",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


class WeatherServiceError(Exception):
    """Raised when Open-Meteo cannot be reached or returns invalid data."""


def kmh_to_mph(kmh: float | None) -> float | None:
    """Convert kilometers per hour to miles per hour."""
    if kmh is None:
        return None
    return round(float(kmh) * 0.621371, 2)


def mm_to_inches(mm: float | None) -> float | None:
    """Convert millimeters to inches."""
    if mm is None:
        return None
    return round(float(mm) / 25.4, 3)


def cm_to_inches(cm: float | None) -> float | None:
    """Convert centimeters (Open-Meteo snowfall unit) to inches."""
    if cm is None:
        return None
    return round(float(cm) / 2.54, 3)


def describe_wmo_code(code: int | None) -> str:
    """Return human-readable weather condition for a WMO weather code."""
    if code is None:
        return "Unavailable"
    return WMO_WEATHER_CODES.get(int(code), f"Weather code {code}")


def _parse_utc_iso(ts_str: str) -> datetime:
    dt = datetime.fromisoformat(ts_str)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _fetch_met_norway_point(lat: float, lon: float) -> dict[str, Any]:
    """
    Fallback to MET Norway Locationforecast 2.0 (free, no API key/card required)
    and normalize into the Open-Meteo hourly dict structure.
    """
    resp = requests.get(
        "https://api.met.no/weatherapi/locationforecast/2.0/compact",
        params={"lat": round(lat, 4), "lon": round(lon, 4)},
        headers={"User-Agent": "SpotterAI-WeatherRouting/1.0 https://github.com/spotter-ai"},
        timeout=15,
    )
    if not resp.ok:
        raise WeatherServiceError(f"MET Norway returned HTTP {resp.status_code}.")

    timeseries = resp.json().get("properties", {}).get("timeseries", [])
    times: list[str] = []
    winds_kmh: list[float | None] = []
    rains_mm: list[float | None] = []
    snows_cm: list[float | None] = []
    conditions: list[str] = []

    for entry in timeseries:
        ts = entry.get("time")
        if not ts:
            continue
        data = entry.get("data", {})
        instant = data.get("instant", {}).get("details", {})
        wind_ms = instant.get("wind_speed")
        temp_c = instant.get("air_temperature")

        next_1h = data.get("next_1_hours")
        next_6h = data.get("next_6_hours")
        precip_mm: float | None = None
        symbol = ""
        if next_1h:
            precip_mm = next_1h.get("details", {}).get("precipitation_amount")
            symbol = next_1h.get("summary", {}).get("symbol_code", "")
        elif next_6h:
            p6 = next_6h.get("details", {}).get("precipitation_amount")
            precip_mm = (float(p6) / 6.0) if p6 is not None else None
            symbol = next_6h.get("summary", {}).get("symbol_code", "")

        is_snow = "snow" in symbol or (
            "sleet" in symbol and temp_c is not None and float(temp_c) <= 1.0
        )
        rain_val = 0.0 if is_snow else (float(precip_mm) if precip_mm is not None else None)
        snow_val = (float(precip_mm) * 1.0) if (is_snow and precip_mm is not None) else 0.0

        times.append(ts.replace("Z", "+00:00"))
        winds_kmh.append(round(float(wind_ms) * 3.6, 2) if wind_ms is not None else None)
        rains_mm.append(rain_val)
        snows_cm.append(snow_val if precip_mm is not None else None)
        clean_sym = symbol.split("_")[0].replace("and", " & ").title() if symbol else "Clear"
        conditions.append(clean_sym)

    return {
        "hourly": {
            "time": times,
            "wind_speed_10m": winds_kmh,
            "rain": rains_mm,
            "snowfall": snows_cm,
            "weather_code": [None] * len(times),
            "condition_labels": conditions,
        }
    }


def fetch_open_meteo_batch(coords: list[tuple[float, float]]) -> list[dict[str, Any]]:
    """
    Fetch hourly forecast from Open-Meteo for a batch of (lat, lon) coordinates.
    Caches each rounded coordinate individually and falls back to MET Norway if
    Open-Meteo is rate-limited (HTTP 429) or unavailable.
    """
    if not coords:
        return []

    results: list[dict[str, Any] | None] = [None] * len(coords)
    missing_indices: list[int] = []

    for idx, (lat, lon) in enumerate(coords):
        pt_key = f"wx_pt:{lat:.2f},{lon:.2f}"
        cached = cache.get(pt_key)
        if cached is not None:
            results[idx] = cached
        else:
            missing_indices.append(idx)

    if not missing_indices:
        return [r for r in results if r is not None]

    # Try Open-Meteo first in chunks of 40
    open_meteo_failed = False
    chunk_size = 40
    for start in range(0, len(missing_indices), chunk_size):
        chunk_idxs = missing_indices[start : start + chunk_size]
        lat_str = ",".join(f"{coords[i][0]:.4f}" for i in chunk_idxs)
        lon_str = ",".join(f"{coords[i][1]:.4f}" for i in chunk_idxs)

        try:
            resp = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": lat_str,
                    "longitude": lon_str,
                    "hourly": "wind_speed_10m,rain,snowfall,weather_code",
                    "wind_speed_unit": "kmh",
                    "precipitation_unit": "mm",
                    "timezone": "UTC",
                    "forecast_days": 7,
                },
                timeout=15,
            )
            if not resp.ok:
                open_meteo_failed = True
                break
            payload = resp.json()
            chunk_list = payload if isinstance(payload, list) else [payload]
            if len(chunk_list) != len(chunk_idxs):
                open_meteo_failed = True
                break
            for i, loc_data in zip(chunk_idxs, chunk_list):
                results[i] = loc_data
                lat, lon = coords[i]
                cache.set(f"wx_pt:{lat:.2f},{lon:.2f}", loc_data, timeout=1800)
        except requests.RequestException:
            open_meteo_failed = True
            break

    # Fallback to MET Norway for any remaining unpopulated coordinates
    if open_meteo_failed:
        remaining = [i for i in missing_indices if results[i] is None]
        # Deduplicate rounded coordinates to minimize requests
        unique_pts: dict[str, tuple[float, float]] = {}
        for i in remaining:
            lat, lon = coords[i]
            k = f"{lat:.2f},{lon:.2f}"
            unique_pts[k] = (lat, lon)

        fetched_map: dict[str, dict[str, Any]] = {}
        try:
            with ThreadPoolExecutor(max_workers=4) as pool:
                keys = list(unique_pts.keys())
                futures = [
                    pool.submit(_fetch_met_norway_point, unique_pts[k][0], unique_pts[k][1])
                    for k in keys
                ]
                for k, fut in zip(keys, futures):
                    loc_data = fut.result()
                    fetched_map[k] = loc_data
                    cache.set(f"wx_pt:{k}", loc_data, timeout=1800)
        except Exception as exc:
            raise WeatherServiceError(
                f"Both Open-Meteo and MET Norway weather services failed: {exc}"
            ) from exc

        for i in remaining:
            lat, lon = coords[i]
            results[i] = fetched_map[f"{lat:.2f},{lon:.2f}"]

    return [r for r in results if r is not None]


def _extract_hourly_entry(
    hourly: dict[str, Any],
    parsed_times: list[datetime],
    target_dt: datetime,
    load_weight_lb: int,
) -> dict[str, Any]:
    """Find the closest hourly forecast within 60 minutes of target_dt and classify risk."""
    if not parsed_times:
        return {
            "forecast_timestamp": None,
            "wind_speed_mph": None,
            "rain_in_hr": None,
            "snowfall_in_hr": None,
            "weather_condition": "Unavailable",
            "weather_risk": "Unavailable",
            "final_risk": "Unavailable",
            "load_adjustment_reason": None,
            "forecast_available": False,
            "unavailable_reason": "No hourly forecast timestamps returned.",
        }

    target_utc = target_dt.astimezone(timezone.utc)
    best_idx = min(range(len(parsed_times)), key=lambda i: abs((parsed_times[i] - target_utc).total_seconds()))
    diff_seconds = abs((parsed_times[best_idx] - target_utc).total_seconds())

    if diff_seconds > 3600:
        return {
            "forecast_timestamp": None,
            "wind_speed_mph": None,
            "rain_in_hr": None,
            "snowfall_in_hr": None,
            "weather_condition": "Unavailable",
            "weather_risk": "Unavailable",
            "final_risk": "Unavailable",
            "load_adjustment_reason": None,
            "forecast_available": False,
            "unavailable_reason": "Requested arrival time is outside the 7-day Open-Meteo forecast range.",
        }

    winds = hourly.get("wind_speed_10m", [])
    rains = hourly.get("rain", [])
    snows = hourly.get("snowfall", [])
    codes = hourly.get("weather_code", [])
    cond_labels = hourly.get("condition_labels", [])

    raw_wind = winds[best_idx] if best_idx < len(winds) else None
    raw_rain = rains[best_idx] if best_idx < len(rains) else None
    raw_snow = snows[best_idx] if best_idx < len(snows) else None
    raw_code = codes[best_idx] if best_idx < len(codes) else None
    raw_label = cond_labels[best_idx] if best_idx < len(cond_labels) else None

    wind_mph = kmh_to_mph(raw_wind)
    rain_in_hr = mm_to_inches(raw_rain)
    snow_in_hr = cm_to_inches(raw_snow)
    available = any(v is not None for v in (wind_mph, rain_in_hr, snow_in_hr))

    risk_eval = evaluate_checkpoint_risk(
        wind_mph=wind_mph,
        rain_in_hr=rain_in_hr,
        snow_in_hr=snow_in_hr,
        load_weight_lb=load_weight_lb,
        forecast_available=available,
    )

    condition_str = "Unavailable"
    if available:
        condition_str = raw_label if raw_label else describe_wmo_code(raw_code)

    return {
        "forecast_timestamp": parsed_times[best_idx],
        "wind_speed_mph": wind_mph,
        "rain_in_hr": rain_in_hr,
        "snowfall_in_hr": snow_in_hr,
        "weather_condition": condition_str,
        "weather_risk": risk_eval.weather_risk,
        "final_risk": risk_eval.final_risk,
        "load_adjustment_reason": risk_eval.load_adjustment_reason,
        "forecast_available": available,
        "unavailable_reason": None if available else "Forecast values were null for this timestamp.",
    }


def enrich_checkpoints_with_weather(
    checkpoints: list[dict[str, Any]],
    departure_dt: datetime,
    load_weight_lb: int,
) -> list[dict[str, Any]]:
    """
    Batch-fetch Open-Meteo forecasts for all checkpoints, attach ETA weather + risk,
    and include a 0–48-hour forecast timeline (in 3-hour steps + 0h & 48h) for the slider.
    """
    coords = [(cp["latitude"], cp["longitude"]) for cp in checkpoints]
    raw_locations = fetch_open_meteo_batch(coords)

    # 0 to 48 hours in 1-hour increments for smooth slider playback
    slider_offsets = list(range(0, 49, 2))  # 0, 2, 4, ..., 48 (25 steps, compact & smooth)

    enriched: list[dict[str, Any]] = []
    for cp, loc_data in zip(checkpoints, raw_locations):
        hourly = loc_data.get("hourly", {})
        time_strs = hourly.get("time", [])
        parsed_times = [_parse_utc_iso(t) for t in time_strs]

        eta_entry = _extract_hourly_entry(
            hourly, parsed_times, cp["estimated_arrival_time"], load_weight_lb
        )

        timeline: list[dict[str, Any]] = []
        for offset_hr in slider_offsets:
            target_dt = departure_dt + timedelta(hours=offset_hr)
            slot = _extract_hourly_entry(hourly, parsed_times, target_dt, load_weight_lb)
            timeline.append(
                {
                    "offset_hour": offset_hr,
                    "timestamp": target_dt.astimezone(timezone.utc).isoformat(),
                    "wind_speed_mph": slot["wind_speed_mph"],
                    "rain_in_hr": slot["rain_in_hr"],
                    "snowfall_in_hr": slot["snowfall_in_hr"],
                    "weather_condition": slot["weather_condition"],
                    "weather_risk": slot["weather_risk"],
                    "final_risk": slot["final_risk"],
                    "forecast_available": slot["forecast_available"],
                }
            )

        enriched.append({**cp, **eta_entry, "forecast_timeline": timeline})

    return enriched
