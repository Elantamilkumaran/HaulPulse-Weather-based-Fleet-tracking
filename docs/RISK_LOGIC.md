# Risk Classification, Aggregation & Recommendation Logic

## 1. Weather Risk Thresholds

| Condition | Low | Moderate | High | Severe | No Travel |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Wind Speed (mph)** | `< 25` | `25 – < 35` | `35 – < 45` | `45 – < 55` | `>= 55` |
| **Rain Intensity (in/hr)** | `< 0.10` | `0.10 – 0.25` | `> 0.25 – 0.50` | `> 0.50 – 1.00` | `> 1.00` |
| **Snowfall Intensity (in/hr)** | `< 0.5` | `0.5 – 1.0` | `> 1.0 – 2.0` | `> 2.0 – 3.0` | `> 3.0` |

Exact boundary values (e.g., `0.25 in/hr` rain -> `Moderate`, `0.50 in/hr` rain -> `High`, `1.00 in/hr` rain -> `Severe`) are enforced in `backend/risk/services.py`.

## 2. Load-Based Risk Adjustment

1. Wind speed `>= 55 mph` -> **No Travel** for every truck load.
2. Wind speed `45 – < 55 mph` AND load `> 30,000 lb` -> **No Travel**.
3. Wind speed `35 – < 45 mph` AND load `> 40,000 lb` -> **Severe**.

The final checkpoint risk is `max(weather_risk, load_rule_risk)` under the ordering:
`Low (1) < Moderate (2) < High (3) < Severe (4) < No Travel (5)`.

## 3. Unavailable Weather Handling

If a checkpoint's estimated arrival time falls outside Open-Meteo's 7-day forecast window or returns null values, `forecast_available` is set to `False` and its risk is `Unavailable`. Unavailable weather is **never** classified as `Low` risk.

## 4. Distance-Weighted Risk Aggregation

Rather than counting checkpoints, each checkpoint `i` at cumulative distance `d_i` represents a Voronoi corridor span:
- First checkpoint (`i = 0`): `[0, (d_0 + d_1) / 2]`
- Intermediate checkpoints: `[(d_{i-1} + d_i) / 2, (d_i + d_{i+1}) / 2]`
- Final endpoint (`i = n - 1`): `[(d_{n-2} + d_{n-1}) / 2, total_distance_miles]`

The sum of all spans equals `total_distance_miles`. Each span is added to its corresponding risk bucket (`low_risk_miles`, `moderate_risk_miles`, `high_risk_miles`, `severe_risk_miles`, `no_travel_miles`, or `unavailable_miles`). `average_risk` is the distance-weighted mean score over known-weather miles.

## 5. Route Recommendation Priority

Safe routes (`no_travel_miles == 0`) are ranked lexicographically by:
1. Fewest `severe_risk_miles`
2. Fewest `high_risk_miles`
3. Lowest `average_risk`
4. Shortest `duration_seconds`

Any route with `no_travel_miles > 0` is marked unsafe and cannot be recommended. If all routes contain No-Travel conditions, the system reports:
> *"No safe route is currently available based on the evaluated weather and load conditions."*

## 6. Corridor Heatmap Honesty

The map heatmap colors each segment between consecutive checkpoints using the higher risk of its two endpoints (or `Unavailable` if either endpoint lacks forecast data). It is a visualization of sampled checkpoint forecasts, not high-resolution weather radar.
