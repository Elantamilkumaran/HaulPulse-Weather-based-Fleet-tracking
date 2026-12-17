# Zero-Credit-Card Free Deployment Guide

This guide deploys **Spotter AI** using **Cloudflare Pages (Free) -> Render (Free) -> Neon PostgreSQL (Free)** without entering any credit or debit card information.

## 1. Create a GitHub Repository
1. Create a new repository on GitHub (Free).
2. Push the `D:\Projects\Spotter-Assessment` directory (ensure `.env` and `db.sqlite3` are not committed).

## 2. Create a Neon PostgreSQL Free Project
1. Sign up at [neon.tech](https://neon.tech/) (no credit card required).
2. Create a project and copy the PostgreSQL connection string (`postgresql://USER:PASSWORD@HOST/DBNAME?sslmode=require`).

## 3. Get a Free OpenRouteService API Key
1. Register at [openrouteservice.org](https://openrouteservice.org/) (no credit card required; email verification only).
2. Generate a free Standard Plan API token.

## 4. Deploy Django Backend to Render Free
1. Sign up at [render.com](https://render.com/) using GitHub (no credit card required).
2. Create a **New Web Service** (or Blueprint using `render.yaml`) connected to your GitHub repo, selecting the **Free** instance type:
   - **Root Directory**: `backend`
   - **Build Command**: `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
   - **Start Command**: `gunicorn spotter_backend.wsgi:application --bind 0.0.0.0:$PORT`
3. Configure Environment Variables on Render:
   - `DJANGO_DEBUG=False`
   - `DJANGO_SECRET_KEY=<long-random-string>`
   - `DJANGO_ALLOWED_HOSTS=<your-render-service>.onrender.com`
   - `DATABASE_URL=<neon-postgres-connection-string>`
   - `ORS_API_KEY=<your-openrouteservice-key>`
   - `CORS_ALLOWED_ORIGINS=https://<your-pages-project>.pages.dev`
   - `CSRF_TRUSTED_ORIGINS=https://<your-pages-project>.pages.dev`
   - `FRONTEND_URL=https://<your-pages-project>.pages.dev`
   - `SESSION_COOKIE_SECURE=True`
   - `CSRF_COOKIE_SECURE=True`
   - `SESSION_COOKIE_SAMESITE=None`
   - `CSRF_COOKIE_SAMESITE=None`

## 5. Deploy React Frontend to Cloudflare Pages Free
1. Sign up at [dash.cloudflare.com](https://dash.cloudflare.com/) (no credit card required for Pages).
2. Go to **Workers & Pages -> Create -> Pages -> Connect to Git**.
3. Configure build settings:
   - **Root directory**: `frontend`
   - **Build command**: `npm run build`
   - **Build output directory**: `dist`
4. Add Environment Variable:
   - `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api`

## 6. Verify Deployment
1. Visit `https://<your-render-service>.onrender.com/api/health/` and confirm `"database": "connected"` and `"ors_configured": true`.
2. Open `https://<your-pages-project>.pages.dev`, register a test account, generate a trip, and reopen it from Trip History.

## 7. Free-Tier Limitations & Monitoring
- **Render Free**: Web services spin down after ~15 minutes of inactivity (first request after sleep takes ~30–60s to wake) and include 750 free instance hours/month.
- **Neon Free**: Subject to free-tier storage, compute-hour, and data-transfer quotas.
- **Cloudflare Pages Free**: Subject to monthly build and bandwidth limits.
- **OpenRouteService & Open-Meteo**: Subject to daily/per-minute request quotas and non-commercial usage policies. Free-tier terms can change over time.
