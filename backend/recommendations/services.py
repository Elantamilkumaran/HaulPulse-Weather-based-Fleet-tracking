"""
Route recommendation engine using strict lexicographic priority:
1. Fewest Severe-risk miles
2. Fewest High-risk miles
3. Lowest average risk
4. Shortest travel time

Routes with any No-Travel miles are unsafe and cannot be recommended.
"""

from __future__ import annotations

from typing import Any

NO_SAFE_ROUTE_MESSAGE = (
    "No safe route is currently available based on the evaluated weather and load conditions."
)


def _route_sort_key(route: dict[str, Any]) -> tuple:
    has_no_travel = float(route.get("no_travel_miles", 0.0)) > 0.0
    avg_risk = route.get("average_risk")
    avg_risk_key = float(avg_risk) if avg_risk is not None else float("inf")
    return (
        1 if has_no_travel else 0,
        float(route.get("severe_risk_miles", 0.0)),
        float(route.get("high_risk_miles", 0.0)),
        avg_risk_key,
        int(route.get("duration_seconds", 0)),
    )


def rank_and_recommend_routes(routes: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Rank routes and return recommendation summary.

    Mutates/returns routes with `recommendation_rank`, `is_recommended`, and `rank_explanation`.
    """
    if not routes:
        return {
            "routes": [],
            "recommended_index": None,
            "has_safe_route": False,
            "summary_message": "No driving routes were returned for the specified origin and destination.",
        }

    indexed = list(enumerate(routes))
    indexed.sort(key=lambda item: _route_sort_key(item[1]))

    safe_exists = any(float(r.get("no_travel_miles", 0.0)) == 0.0 for r in routes)
    recommended_orig_idx: int | None = indexed[0][0] if safe_exists else None

    for rank_pos, (orig_idx, route) in enumerate(indexed, start=1):
        no_travel_mi = float(route.get("no_travel_miles", 0.0))
        severe_mi = float(route.get("severe_risk_miles", 0.0))
        high_mi = float(route.get("high_risk_miles", 0.0))
        avg_risk = route.get("average_risk")
        dur_min = round(int(route.get("duration_seconds", 0)) / 60.0)

        route["recommendation_rank"] = rank_pos
        route["is_recommended"] = orig_idx == recommended_orig_idx

        avg_str = f"{avg_risk:.2f}" if avg_risk is not None else "N/A"
        if no_travel_mi > 0:
            route["rank_explanation"] = (
                f"Ranked #{rank_pos} (Unsafe — {no_travel_mi:.1f} No-Travel mi). "
                f"Contains No-Travel conditions and cannot be recommended as safe."
            )
        elif route["is_recommended"]:
            route["rank_explanation"] = (
                f"Recommended (#1): 0.0 No-Travel mi, {severe_mi:.1f} Severe mi, "
                f"{high_mi:.1f} High mi, avg risk {avg_str}, est. {dur_min} min."
            )
        else:
            route["rank_explanation"] = (
                f"Ranked #{rank_pos}: {severe_mi:.1f} Severe mi, {high_mi:.1f} High mi, "
                f"avg risk {avg_str}, est. {dur_min} min."
            )

    summary_message = (
        f"Route {routes[recommended_orig_idx].get('route_label', '#1')} is recommended "
        f"based on fewest Severe miles, fewest High miles, lowest average risk, and shortest travel time."
        if safe_exists and recommended_orig_idx is not None
        else NO_SAFE_ROUTE_MESSAGE
    )

    return {
        "routes": routes,
        "recommended_index": recommended_orig_idx,
        "has_safe_route": safe_exists,
        "summary_message": summary_message,
    }
