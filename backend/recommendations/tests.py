"""Unit tests for route recommendation engine and No-Travel handling."""

from recommendations.services import NO_SAFE_ROUTE_MESSAGE, rank_and_recommend_routes


def test_lexicographic_ranking_priority():
    routes = [
        {
            "route_label": "Route A",
            "severe_risk_miles": 10.0,
            "high_risk_miles": 0.0,
            "no_travel_miles": 0.0,
            "average_risk": 1.2,
            "duration_seconds": 3600,
        },
        {
            "route_label": "Route B",
            "severe_risk_miles": 0.0,
            "high_risk_miles": 15.0,
            "no_travel_miles": 0.0,
            "average_risk": 1.5,
            "duration_seconds": 3000,
        },
        {
            "route_label": "Route C",
            "severe_risk_miles": 0.0,
            "high_risk_miles": 5.0,
            "no_travel_miles": 0.0,
            "average_risk": 1.8,
            "duration_seconds": 4200,
        },
    ]
    res = rank_and_recommend_routes(routes)
    assert res["has_safe_route"] is True
    # Route C has 0 severe and fewest high (5.0 < 15.0) despite longer duration
    assert res["recommended_index"] == 2
    assert routes[2]["recommendation_rank"] == 1
    assert routes[2]["is_recommended"] is True
    assert routes[1]["recommendation_rank"] == 2
    assert routes[0]["recommendation_rank"] == 3


def test_no_travel_route_never_recommended():
    routes = [
        {
            "route_label": "Route A",
            "severe_risk_miles": 0.0,
            "high_risk_miles": 0.0,
            "no_travel_miles": 5.0,
            "average_risk": 1.1,
            "duration_seconds": 1800,
        },
        {
            "route_label": "Route B",
            "severe_risk_miles": 10.0,
            "high_risk_miles": 10.0,
            "no_travel_miles": 0.0,
            "average_risk": 2.8,
            "duration_seconds": 5400,
        },
    ]
    res = rank_and_recommend_routes(routes)
    assert res["has_safe_route"] is True
    assert res["recommended_index"] == 1
    assert routes[1]["is_recommended"] is True
    assert routes[0]["is_recommended"] is False


def test_all_routes_no_travel():
    routes = [
        {
            "route_label": "Route A",
            "severe_risk_miles": 0.0,
            "high_risk_miles": 0.0,
            "no_travel_miles": 12.0,
            "average_risk": 3.0,
            "duration_seconds": 3600,
        },
        {
            "route_label": "Route B",
            "severe_risk_miles": 5.0,
            "high_risk_miles": 5.0,
            "no_travel_miles": 20.0,
            "average_risk": 3.5,
            "duration_seconds": 4000,
        },
    ]
    res = rank_and_recommend_routes(routes)
    assert res["has_safe_route"] is False
    assert res["recommended_index"] is None
    assert res["summary_message"] == NO_SAFE_ROUTE_MESSAGE
    assert all(not r["is_recommended"] for r in routes)
