"""
Geocoding, OpenRouteService driving directions, polyline decoding,
checkpoint sampling along actual route geometry, and ETA calculation.
"""

from __future__ import annotations

import hashlib
import math
import threading
import time
from datetime import datetime, timedelta
from typing import Any

import requests
from django.conf import settings
from django.core.cache import cache

EARTH_RADIUS_MILES = 3958.7613
METERS_PER_MILE = 1609.344
_nominatim_lock = threading.Lock()
_last_nominatim_call = 0.0


class RoutingConfigurationError(Exception):
    """Raised when OpenRouteService API key is missing."""


class RoutingServiceError(Exception):
    """Raised when an external routing or geocoding provider fails."""


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance between two lat/lon points in miles."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    return 2.0 * EARTH_RADIUS_MILES * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def decode_polyline(encoded: str, precision: int = 5) -> list[tuple[float, float]]:
    """
    Decode a Google/OpenRouteService encoded polyline string into [(lat, lon), ...].
    """
    if not encoded:
        return []
    coordinates: list[tuple[float, float]] = []
    index = 0
    lat = 0
    lon = 0
    factor = 10 ** precision

    while index < len(encoded):
        for coord_idx in range(2):
            shift = 0
            result = 0
            while True:
                if index >= len(encoded):
                    break
                b = ord(encoded[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            delta = ~(result >> 1) if (result & 1) else (result >> 1)
            if coord_idx == 0:
                lat += delta
            else:
                lon += delta
        coordinates.append((lat / factor, lon / factor))
    return coordinates


def _format_photon_label(props: dict[str, Any], fallback: str) -> str:
    parts: list[str] = []
    street_line = " ".join(
        str(props[k]) for k in ("housenumber", "street") if props.get(k)
    ).strip()
    candidates = [
        props.get("name"),
        street_line or None,
        props.get("district"),
        props.get("locality"),
        props.get("city"),
        props.get("county"),
        props.get("state"),
        props.get("postcode"),
        props.get("country"),
    ]
    for val in candidates:
        if val and str(val) not in parts:
            parts.append(str(val))
    return ", ".join(parts) if parts else fallback


def reverse_geocode(lat: float, lon: float) -> dict[str, Any]:
    """
    Convert GPS coordinates (e.g. browser Current Location) into a readable address
    using Photon reverse geocoding (free, no API key/card).
    """
    cache_key = f"revgeo:{lat:.4f},{lon:.4f}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    fallback_label = f"{lat:.5f}, {lon:.5f}"
    try:
        resp = requests.get(
            "https://photon.komoot.io/reverse",
            params={"lat": lat, "lon": lon},
            headers={"User-Agent": "SpotterAI-WeatherRouting/1.0 https://github.com/spotter-ai"},
            timeout=10,
        )
        if resp.ok:
            features = resp.json().get("features", [])
            if features:
                props = features[0].get("properties", {})
                result = {
                    "label": _format_photon_label(props, fallback_label),
                    "lat": float(lat),
                    "lon": float(lon),
                    "provider": "photon",
                }
                cache.set(cache_key, result, timeout=3600)
                return result
    except requests.RequestException:
        pass

    # 2. BigDataCloud free reverse-geocode fallback (reliable from cloud IPs)
    try:
        bdc = requests.get(
            "https://api.bigdatacloud.net/data/reverse-geocode-client",
            params={"latitude": lat, "longitude": lon, "localityLanguage": "en"},
            timeout=10,
        )
        if bdc.ok:
            data = bdc.json()
            parts: list[str] = []
            for key in ("locality", "city", "principalSubdivision", "countryName"):
                val = data.get(key)
                if val and str(val) not in parts:
                    parts.append(str(val))
            if parts:
                result = {
                    "label": ", ".join(parts),
                    "lat": float(lat),
                    "lon": float(lon),
                    "provider": "bigdatacloud",
                }
                cache.set(cache_key, result, timeout=3600)
                return result
    except requests.RequestException:
        pass

    return {
        "label": fallback_label,
        "lat": float(lat),
        "lon": float(lon),
        "provider": "coordinates",
    }


def geocode_autocomplete(
    query: str,
    limit: int = 5,
    bias_lat: float | None = None,
    bias_lon: float | None = None,
) -> list[dict[str, Any]]:
    """
    Geocode a location or specific delivery address into candidate suggestions with coordinates.
    Uses Photon (OpenStreetMap-powered, free, no card/key) with optional location bias,
    progressive comma-trimmed fallback for very specific POI addresses, and Open-Meteo fallback.
    """
    clean_q = query.strip()
    if len(clean_q) < 2:
        return []

    bias_str = f"{bias_lat:.2f},{bias_lon:.2f}" if (bias_lat is not None and bias_lon is not None) else "none"
    cache_key = "geo3:" + hashlib.sha256(f"{clean_q.lower()}:{limit}:{bias_str}".encode()).hexdigest()
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    results: list[dict[str, Any]] = []
    seen_labels: set[str] = set()

    def _query_photon(q_text: str) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"q": q_text, "limit": limit}
        if bias_lat is not None and bias_lon is not None:
            params["lat"] = round(bias_lat, 4)
            params["lon"] = round(bias_lon, 4)
        resp = requests.get(
            "https://photon.komoot.io/api/",
            params=params,
            headers={"User-Agent": "SpotterAI-WeatherRouting/1.0 https://github.com/spotter-ai"},
            timeout=10,
        )
        items: list[dict[str, Any]] = []
        if resp.ok:
            for feat in resp.json().get("features", []):
                coords = feat.get("geometry", {}).get("coordinates", [])
                props = feat.get("properties", {})
                if len(coords) >= 2:
                    lbl = _format_photon_label(props, q_text)
                    items.append(
                        {
                            "label": lbl,
                            "lat": float(coords[1]),
                            "lon": float(coords[0]),
                            "provider": "photon",
                        }
                    )
        return items

    # 1. Photon (OpenStreetMap-based geocoder)
    try:
        for item in _query_photon(clean_q):
            if item["label"] not in seen_labels:
                seen_labels.add(item["label"])
                results.append(item)

        # If a specific multi-part delivery address (e.g. "bajaj showroom, ramanathapuram, coimbatore")
        # yielded fewer than 3 results, also include the locality/city portion so the user can pick it.
        if len(results) < 3 and "," in clean_q:
            parts = [p.strip() for p in clean_q.split(",") if p.strip()]
            if len(parts) >= 2:
                broader_q = ", ".join(parts[1:])
                for item in _query_photon(broader_q):
                    if item["label"] not in seen_labels and len(results) < limit:
                        seen_labels.add(item["label"])
                        results.append(item)

        if results:
            cache.set(cache_key, results, timeout=3600)
            return results
    except requests.RequestException:
        pass

    # 2. Open-Meteo Geocoding API fallback
    try:
        resp = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": clean_q, "count": limit, "language": "en", "format": "json"},
            timeout=10,
        )
        if not resp.ok:
            raise RoutingServiceError(f"Geocoding service returned HTTP {resp.status_code}.")
        for item in resp.json().get("results", []):
            parts = [item.get("name"), item.get("admin1"), item.get("country")]
            label = ", ".join(p for p in parts if p)
            results.append(
                {
                    "label": label or clean_q,
                    "lat": float(item["latitude"]),
                    "lon": float(item["longitude"]),
                    "provider": "open-meteo",
                }
            )
    except requests.RequestException as exc:
        raise RoutingServiceError(f"Unable to reach geocoding service: {exc}") from exc

    cache.set(cache_key, results, timeout=3600)
    return results


def _call_ors_directions(
    coordinates: list[list[float]],
    with_alternatives: bool = False,
    radiuses: list[int] | None = None,
) -> requests.Response:
    payload: dict[str, Any] = {
        "coordinates": coordinates,
        "instructions": False,
        "elevation": False,
    }
    if radiuses is not None:
        payload["radiuses"] = radiuses
    if with_alternatives:
        payload["alternative_routes"] = {
            "target_count": 3,
            "weight_factor": 1.4,
            "share_factor": 0.6,
        }

    return requests.post(
        "https://api.heigit.org/openrouteservice/v2/directions/driving-hgv",
        json=payload,
        headers={
            "Authorization": settings.ORS_API_KEY,
            "Content-Type": "application/json",
        },
        timeout=25,
    )


def _parse_ors_route(r: dict[str, Any], label: str) -> dict[str, Any] | None:
    summary = r.get("summary", {})
    dist_meters = float(summary.get("distance", 0.0))
    dur_seconds = int(round(float(summary.get("duration", 0.0))))
    geom_raw = r.get("geometry", "")
    if isinstance(geom_raw, str):
        coords = decode_polyline(geom_raw, precision=5)
    elif isinstance(geom_raw, dict) and "coordinates" in geom_raw:
        coords = [(float(c[1]), float(c[0])) for c in geom_raw["coordinates"]]
    else:
        coords = []
    if len(coords) < 2:
        return None
    return {
        "route_label": label,
        "distance_miles": round(dist_meters / METERS_PER_MILE, 2),
        "duration_seconds": dur_seconds,
        "geometry": [[round(lat, 6), round(lon, 6)] for lat, lon in coords],
    }


def _is_distinct_route(candidate: dict[str, Any], existing: list[dict[str, Any]]) -> bool:
    """Ensure via-waypoint routes represent genuinely different corridors."""
    c_geom = candidate["geometry"]
    c_mid = c_geom[len(c_geom) // 2]
    for r in existing:
        r_geom = r["geometry"]
        r_mid = r_geom[len(r_geom) // 2]
        mid_sep = haversine_miles(c_mid[0], c_mid[1], r_mid[0], r_mid[1])
        dist_diff = abs(candidate["distance_miles"] - r["distance_miles"])
        if mid_sep < 12.0 and dist_diff < max(5.0, r["distance_miles"] * 0.02):
            return False
    return True


def fetch_driving_routes(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
) -> dict[str, Any]:
    """
    Fetch up to 3 genuine driving routes from OpenRouteService.
    For long-distance corridors (>100 km) where ORS disables native `alternative_routes`,
    generates up to 2 additional genuine highway corridors via perpendicular midpoint waypoints.
    """
    if not settings.ORS_API_KEY:
        raise RoutingConfigurationError(
            "OpenRouteService API key (ORS_API_KEY) is not configured on the server. "
            "Set ORS_API_KEY in your environment to generate live driving routes."
        )

    cache_key = "ors2:" + hashlib.sha256(
        f"{origin_lat:.5f},{origin_lon:.5f}->{dest_lat:.5f},{dest_lon:.5f}".encode()
    ).hexdigest()
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    note: str | None = None
    used_via_corridors = False
    base_coords = [[origin_lon, origin_lat], [dest_lon, dest_lat]]

    try:
        resp = _call_ors_directions(base_coords, with_alternatives=True)
        if resp.status_code == 400:
            resp = _call_ors_directions(base_coords, with_alternatives=False)
            used_via_corridors = True
        if not resp.ok:
            msg = resp.text[:300]
            raise RoutingServiceError(f"OpenRouteService returned HTTP {resp.status_code}: {msg}")
        data = resp.json()
    except requests.RequestException as exc:
        raise RoutingServiceError(f"Failed to contact OpenRouteService: {exc}") from exc

    raw_routes = data.get("routes", [])
    if not raw_routes:
        raise RoutingServiceError("OpenRouteService returned no drivable routes between these locations.")

    labels = ["Route A", "Route B", "Route C"]
    parsed_routes: list[dict[str, Any]] = []
    for idx, r in enumerate(raw_routes[:3]):
        parsed = _parse_ors_route(r, labels[idx] if idx < len(labels) else f"Route {idx + 1}")
        if parsed:
            parsed_routes.append(parsed)

    # For long-distance routes where ORS returned <3 routes, query 2 perpendicular highway corridors
    if len(parsed_routes) < 3 and parsed_routes:
        primary_geom = parsed_routes[0]["geometry"]
        mid_lat, mid_lon = primary_geom[len(primary_geom) // 2]
        d_lat = dest_lat - origin_lat
        d_lon = dest_lon - origin_lon
        span = math.hypot(d_lat, d_lon)
        if span > 0.2:
            # Perpendicular unit vector scaled to ~10% of corridor span (clamped)
            offset = max(0.35, min(2.2, span * 0.12))
            perp_lat = (-d_lon / span) * offset
            perp_lon = (d_lat / span) * offset

            for sign in (1.0, -1.0):
                if len(parsed_routes) >= 3:
                    break
                wp_lat = max(-85.0, min(85.0, mid_lat + sign * perp_lat))
                wp_lon = max(-180.0, min(180.0, mid_lon + sign * perp_lon))
                try:
                    alt_resp = _call_ors_directions(
                        [[origin_lon, origin_lat], [wp_lon, wp_lat], [dest_lon, dest_lat]],
                        with_alternatives=False,
                        radiuses=[-1, 80000, -1],
                    )
                    if alt_resp.ok:
                        alt_raw = alt_resp.json().get("routes", [])
                        if alt_raw:
                            next_label = labels[len(parsed_routes)]
                            cand = _parse_ors_route(alt_raw[0], next_label)
                            if cand and _is_distinct_route(cand, parsed_routes):
                                parsed_routes.append(cand)
                                used_via_corridors = True
                except requests.RequestException:
                    continue

    if not parsed_routes:
        raise RoutingServiceError("Route geometry could not be decoded from OpenRouteService response.")

    if len(parsed_routes) < 3 and not note:
        note = (
            f"OpenRouteService returned {len(parsed_routes)} genuine route "
            f"alternative{'s' if len(parsed_routes) > 1 else ''} for this corridor."
        )
    elif used_via_corridors and len(parsed_routes) > 1:
        note = (
            "Long-distance corridor: alternative routes were generated via distinct regional "
            "highway waypoints using OpenRouteService."
        )

    result = {"routes": parsed_routes, "note": note}
    cache.set(cache_key, result, timeout=1800)
    return result


def generate_checkpoints(
    geometry: list[list[float]] | list[tuple[float, float]],
    total_distance_miles: float,
    total_duration_seconds: int,
    departure_dt: datetime,
    interval_miles: int,
) -> list[dict[str, Any]]:
    """
    Sample weather checkpoints along actual route geometry at `interval_miles`
    (10, 25, or 50 miles), including origin (0 mi) and final endpoint.
    """
    if not geometry or len(geometry) < 2:
        return []

    # Build cumulative distance profile along polyline
    cum_miles: list[float] = [0.0]
    for i in range(1, len(geometry)):
        seg = haversine_miles(geometry[i - 1][0], geometry[i - 1][1], geometry[i][0], geometry[i][1])
        cum_miles.append(cum_miles[-1] + seg)

    polyline_total = cum_miles[-1]
    effective_total = total_distance_miles if total_distance_miles > 0 else polyline_total
    scale = (effective_total / polyline_total) if polyline_total > 0 else 1.0
    scaled_cum = [d * scale for d in cum_miles]

    # Target distances: 0, interval, 2*interval, ..., plus endpoint
    targets: list[float] = [0.0]
    curr = float(interval_miles)
    while curr < effective_total - 0.25:
        targets.append(round(curr, 2))
        curr += float(interval_miles)
    if effective_total > 0.25:
        targets.append(round(effective_total, 2))

    checkpoints: list[dict[str, Any]] = []
    seg_idx = 0
    for cp_num, target_d in enumerate(targets, start=1):
        while seg_idx < len(scaled_cum) - 2 and scaled_cum[seg_idx + 1] < target_d:
            seg_idx += 1

        d0 = scaled_cum[seg_idx]
        d1 = scaled_cum[seg_idx + 1]
        lat0, lon0 = geometry[seg_idx][0], geometry[seg_idx][1]
        lat1, lon1 = geometry[seg_idx + 1][0], geometry[seg_idx + 1][1]

        if d1 > d0:
            ratio = max(0.0, min(1.0, (target_d - d0) / (d1 - d0)))
        else:
            ratio = 0.0

        lat = lat0 + ratio * (lat1 - lat0)
        lon = lon0 + ratio * (lon1 - lon0)

        time_fraction = (target_d / effective_total) if effective_total > 0 else 0.0
        eta = departure_dt + timedelta(seconds=round(total_duration_seconds * time_fraction))

        checkpoints.append(
            {
                "checkpoint_number": cp_num,
                "latitude": round(lat, 6),
                "longitude": round(lon, 6),
                "distance_miles": round(target_d, 2),
                "estimated_arrival_time": eta,
            }
        )

    return checkpoints
