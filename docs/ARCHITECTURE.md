# Architecture Overview

## System Topology

```
Cloudflare Pages (React + Vite SPA)
        │  HTTPS + Session Cookies + CSRF
        ▼
Render Free Web Service (Django + DRF + Gunicorn + WhiteNoise)
        ├──► OpenRouteService API (Directions & Autocomplete)
        ├──► Nominatim OSM API (Geocoding fallback)
        ├──► Open-Meteo API (Batched 7-day hourly forecasts)
        ▼
Neon PostgreSQL Free (Persistent Trips, Routes, Checkpoints)
```

## Backend Modules (`backend/`)

- `spotter_backend/`: Settings, root URL routing, WSGI/ASGI entrypoints.
- `core/`: Health check endpoint (`GET /api/health/`) reporting DB connectivity, ORS configuration, and email mode.
- `accounts/`: `UserProfile` model, session auth (`register`, `login`, `logout`, `me`, `csrf`), and password reset with honest console-email detection.
- `routing/`: Geocode autocomplete with caching & Nominatim rate-limiting, ORS `driving-hgv` client, polyline decoder, geodesic checkpoint generator, and ETA calculator.
- `weather/`: Batched Open-Meteo client, unit converters (`kmh_to_mph`, `mm_to_inches`, `cm_to_inches`), WMO code descriptions, and 0–48h timeline builder.
- `risk/`: Pure service functions for wind/rain/snow classification, load-based escalation, and midpoint distance-weighted aggregation.
- `recommendations/`: Strict lexicographic route ranking and No-Travel safety enforcement.
- `trips/`: `Trip`, `TripRoute`, and `RouteCheckpoint` models, atomic persistence service, user-scoped history, search/date filters, and dashboard summary.

## Frontend Modules (`frontend/src/`)

- `api/client.ts`: Axios client with `withCredentials: true` and automatic `X-CSRFToken` injection.
- `context/`: `AuthContext` and `ThemeContext` (persisted `light`/`dark` class).
- `components/`: `DashboardLayout`, `RouteMap`, `ForecastSlider`, `RouteComparisonCard`, `RiskBadge`.
- `pages/`: Auth pages, `DashboardPage`, `NewTripPage`, `TripResultsPage`, `TripHistoryPage`, `ProfilePage`.
