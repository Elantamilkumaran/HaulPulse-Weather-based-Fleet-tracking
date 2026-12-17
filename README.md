# Spotter AI — Weather-Aware Truck Routing

Spotter AI is a full-stack web application that helps truck drivers and fleet operators evaluate driving routes against hourly weather forecasts and truck load weights.

## Features

- **Email/Password Authentication**: Registration, session login/logout, CSRF protection, user profile/defaults, and password recovery (SMTP or honest console-email fallback in dev).
- **Up to 3 Genuine Driving Routes**: Powered by OpenRouteService (`driving-hgv`), with polyline decoding and honest explanation when fewer than 3 alternatives are returned.
- **Distance-Sampled Weather Checkpoints**: Samples coordinates along actual route geometry every **10, 25, or 50 miles** plus the final endpoint, estimating truck arrival times at each checkpoint.
- **Open-Meteo Forecast Integration**: Batched hourly weather retrieval with accurate unit conversions (`km/h -> mph`, `mm -> in/hr`, `cm snowfall -> in/hr`), UTC timezone matching, and explicit handling of unavailable forecast windows.
- **Weather & Load Risk Engine**: Exact wind, rain, and snowfall thresholds plus truck-load escalation rules (`>30,000 lb` and `>40,000 lb`), aggregated via distance-weighted midpoint corridor spans.
- **Lexicographic Route Recommendation**: Ranks routes by fewest Severe miles, fewest High miles, lowest average risk, and shortest travel time, while blocking No-Travel routes from being recommended.
- **Interactive Map & 0–48h Heatmap Slider**: Leaflet + OpenStreetMap map with distinguishable route lines, corridor weather-risk heatmap segments, clickable checkpoints, and a 0–48-hour forecast slider.
- **Immutable Trip History**: Persists full trip, route, and checkpoint snapshots to PostgreSQL so historical reports always reflect the original weather and risk evaluation.
- **Light & Dark Themes**: Accessible, responsive logistics SaaS UI with persistent theme preference.

## Tech Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS v4, React Router, Axios, Leaflet / React Leaflet, Vitest
- **Backend**: Python 3.11, Django 5.1, Django REST Framework, django-cors-headers, dj-database-url, psycopg, Gunicorn, WhiteNoise, Pytest
- **Database**: Neon PostgreSQL (Free) for hosted deployment; local PostgreSQL or SQLite fallback for local development
- **External APIs (Zero-Credit-Card Free Tiers)**: OpenRouteService, Open-Meteo, Nominatim / OpenStreetMap

## Local Installation

### 1. Environment Variables
Copy `.env.example` to `.env` at the project root (or `backend/.env`) and set `ORS_API_KEY` from a free [OpenRouteService](https://openrouteservice.org/) account (no credit card required).

### 2. Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
$env:DJANGO_DEBUG="True"
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

### 3. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

## Running Tests

### Backend (41 tests)
```powershell
cd backend
$env:DJANGO_DEBUG="True"
.\.venv\Scripts\pytest.exe -v
```

### Frontend (5 tests + TypeScript build)
```powershell
cd frontend
npm test
npm run build
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API Reference](docs/API.md)
- [Risk & Recommendation Logic](docs/RISK_LOGIC.md)
- [Free-Tier Deployment Guide](docs/DEPLOYMENT.md)
