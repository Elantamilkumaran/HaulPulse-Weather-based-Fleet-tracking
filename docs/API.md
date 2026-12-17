# API Reference

All endpoints are rooted at `/api/`. Protected endpoints require an authenticated Django session cookie and `X-CSRFToken` header on unsafe methods (`POST`, `PATCH`, `DELETE`).

## Health
- `GET /api/health/` — Public. Returns `{ status, database, ors_configured, email_mode }`.

## Authentication (`/api/auth/`)
- `GET /api/auth/csrf/` — Public. Issues CSRF cookie and returns `{ csrfToken }`.
- `POST /api/auth/register/` — Public. Body: `{ email, password, first_name?, last_name?, company_name? }`.
- `POST /api/auth/login/` — Public. Body: `{ email, password }`.
- `POST /api/auth/logout/` — Authenticated. Ends session.
- `GET / PATCH /api/auth/me/` — Authenticated. Reads or updates profile and default trip preferences.
- `POST /api/auth/password-reset/` — Public. Body: `{ email }`. Returns `{ email_sent, delivery_mode, detail }`.
- `POST /api/auth/password-reset-confirm/` — Public. Body: `{ uid, token, new_password }`.

## Routing & Geocoding (`/api/routing/`)
- `GET /api/routing/geocode/?q=<query>` — Authenticated. Returns `{ results: [{ label, lat, lon, provider }] }`.

## Trips (`/api/trips/`)
- `GET /api/trips/dashboard/` — Authenticated. Returns `{ total_trips, recent_trips, latest_trip, risk_summary }`.
- `GET /api/trips/?search=&date_from=&date_to=` — Authenticated. Lists only the current user's saved trips.
- `POST /api/trips/` — Authenticated. Generates routes, fetches weather, evaluates risks, and persists a `Trip` snapshot.
  - Body: `{ origin_text, origin_lat?, origin_lon?, destination_text, destination_lat?, destination_lon?, departure_datetime, load_weight_lb, checkpoint_interval_miles }`
  - Returns `201` with `{ trip }` or `503` (`ORS_NOT_CONFIGURED`) / `502` (`EXTERNAL_SERVICE_ERROR`).
- `GET /api/trips/<trip_id>/` — Authenticated (owner only). Returns the original saved historical `TripDetail` without re-fetching live weather.
- `DELETE /api/trips/<trip_id>/` — Authenticated (owner only). Deletes the trip.
