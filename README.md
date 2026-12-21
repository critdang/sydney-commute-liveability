# Sydney Commute & Liveability Intelligence

An end-to-end **PropTech & Urban Mobility Intelligence** platform solving Greater Sydney's core trade-off between **weekly rent affordability** and **real delay-adjusted public transit commute times** (Sydney Trains, Sydney Metro, and Light Rail).

Built across all four modern data & product engineering disciplines (**DE · DA · DS · SWE**), backed by **Supabase PostgreSQL/PostGIS** (`ap-southeast-2` Sydney) and deployed on **Vercel** (Next.js 15 App Router + FastAPI Python Serverless).

---

## Architecture Overview

```text
TfNSW GTFS-RT v2 ──┐
BOM Weather API  ──┼─► GitHub Actions (6h cron) ─► Supabase PostGIS
NSW Fair Trading ──┤      [Bronze Raw Layer]        └─► dbt-core Models
ABS 2021 Census  ──┘                                     ├─► [Silver Conformed + ST_Distance]
                                                         └─► [Gold Analytics Marts + ML Registry]
                                                                    │
                                                                    ▼
  Next.js 15 + TypeScript + Leaflet Map ◄──► FastAPI (/api/py/*) + Exact TreeSHAP GBDT
```

## Four-Pillar Capabilities

### 1. Data Engineering (DE)
- **Medallion Architecture on Supabase PostgreSQL 17 + PostGIS**:
  - `bronze`: Raw ingestion schemas (`tfnsw_gtfs_rt_updates`, `nsw_rental_bonds`, `abs_census_suburbs`, `bom_weather_observations`) with strict RLS isolation.
  - `silver`: Conformed 56 Sydney suburbs with `GEOGRAPHY(Point, 4326)` spatial index, 12 TfNSW rail/metro/light rail lines, 392 suburb-to-hub commute corridors computed with PostGIS `ST_Distance`, and weather-joined delay facts.
  - `gold`: Materialized analytics marts (`suburb_liveability_mart`, `line_hourly_delay_heatmap`), `ml_model_registry`, and `pipeline_runs` audit trail exposed through `security_invoker` views.
- **dbt-core project** under [`dbt/`](dbt/) with staging/mart SQL models and `unique`, `not_null`, and `accepted_values` tests.
- **Automated Orchestration**: [`.github/workflows/medallion_pipeline.yml`](.github/workflows/medallion_pipeline.yml) executes Bronze extraction, Gold refresh, and GBDT model retraining every 6 hours.

### 2. Data Analytics (DA)
- **12 Lines × 18 Hours Peak Delay Heatmap**: Interactive weekday/weekend matrix comparing average delay, wet-weather delay, and delay >5 min probability across `T1`–`T9`, `M1` Metro, and `L1`–`L3` Light Rail.
- **Rent vs. Effective Commute Quadrant Scatter**: Visualizes all 56 suburbs to uncover Sydney "Hidden Gems" (≤ $800/wk 2BR & ≤ 36 min delay-adjusted CBD commute).
- **Network Reliability & Rain Penalty Leaderboard**: Quantifies wet-weather penalties per line.

### 3. Data Science (DS)
- **Delay Prediction (`ml/train_delay_model.py`)**: Trained `scikit-learn` `GradientBoostingRegressor` (expected delay minutes — `MAE 1.87 min`, `R² 0.641`) and `GradientBoostingClassifier` (`>= 5 min` TfNSW peak benchmark — `ROC-AUC 0.914`, `Accuracy 83.5%`).
- **Exact TreeSHAP Inference (`backend/app/shap_inference.py`)**: Pure-Python implementation of Lundberg-Lee TreeSHAP running directly over serialized GBDT trees (mathematical additivity verified to `< 1e-6`), keeping Vercel Serverless cold starts fast.
- **Explainable Suburb Scoring Engine (`backend/app/scoring_engine.py`)**: Dynamically re-scores 56 suburbs for any weekly budget/salary, employment hub (Barangaroo, CBD, Macquarie Park, Parramatta, North Sydney, Chatswood, Airport), weather stress scenario, and user priority weights with additive SHAP breakdowns.

### 4. Software Engineering (SWE - Web)
- **Frontend**: Next.js 15 App Router, React 19, TypeScript, Tailwind CSS v4, interactive Leaflet map with custom Top-5 markers, pulsing workplace hub, and live commute corridors.
- **Backend**: FastAPI deployed on Vercel Python Serverless (`/api/py/*`) with interactive OpenAPI docs at `/api/py/docs`.

---

## Local Development

```bash
# 1. Start FastAPI backend
uv venv .venv && uv pip install --python .venv/bin/python -r requirements.txt uvicorn
PYTHONPATH=. .venv/bin/uvicorn backend.app.main:app --reload --port 8000

# 2. Start Next.js frontend
npm install
npm run dev
```

## Enabling Live TfNSW GTFS-Realtime Ingestion
Register a free API key at [TfNSW Open Data Hub](https://opendata.transport.nsw.gov.au/) and add `TFNSW_API_KEY` (plus `SUPABASE_DATABASE_URL`) to GitHub Repository Secrets. The pipeline automatically upgrades from calibrated open-data snapshots to live GTFS-Realtime protobuf ingestion.
