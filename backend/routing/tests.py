"""Unit tests for polyline decoding, checkpoint generation, and ETA calculation."""

from datetime import datetime, timedelta, timezone

from routing.services import decode_polyline, generate_checkpoints, haversine_miles


def test_decode_polyline():
    # Known Google/ORS encoded polyline: "_p~iF~ps|U_ulLnnqC_mqNvxq`@"
    coords = decode_polyline("_p~iF~ps|U_ulLnnqC_mqNvxq`@")
    assert len(coords) == 3
    assert abs(coords[0][0] - 38.5) < 0.01
    assert abs(coords[0][1] - (-120.2)) < 0.01


def test_checkpoint_generation_and_etas():
    # ~69 miles per degree of latitude; 0.5 deg ~ 34.5 miles
    geom = [[40.0, -89.0], [40.5, -89.0]]
    total_miles = haversine_miles(40.0, -89.0, 40.5, -89.0)
    dep = datetime(2026, 12, 16, 8, 0, tzinfo=timezone.utc)
    dur_sec = 3600  # 1 hour

    cps = generate_checkpoints(geom, total_miles, dur_sec, dep, interval_miles=10)
    # Expect 0, 10, 20, 30, and final endpoint (~34.55)
    assert len(cps) == 5
    assert cps[0]["distance_miles"] == 0.0
    assert cps[0]["estimated_arrival_time"] == dep
    assert cps[1]["distance_miles"] == 10.0
    assert cps[-1]["distance_miles"] == round(total_miles, 2)
    assert cps[-1]["estimated_arrival_time"] == dep + timedelta(seconds=dur_sec)
    # Strictly increasing distances and no duplicates
    distances = [c["distance_miles"] for c in cps]
    assert distances == sorted(set(distances))
