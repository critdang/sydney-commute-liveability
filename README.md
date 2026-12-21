# Sydney Commute & Liveability Intelligence

An end-to-end **PropTech & Urban Mobility Intelligence** platform solving Greater Sydney's core trade-off between **weekly rent affordability** and **real delay-adjusted public transit commute times** (Sydney Trains, Sydney Metro, Light Rail, and Sydney Metropolitan Buses).

Powered by **100% real official Australian open data & live streaming** (zero synthetic or seeded rows), backed by **Supabase PostgreSQL 17 + PostGIS** (`ap-southeast-2` Sydney), archived in a **Google Drive Bronze/Silver/Gold Data Lake**, and deployed on **Vercel** (Next.js 15 App Router + FastAPI Python Serverless).

---

## Real Data Sources & Lineage

| Domain | Official Source | Format / Access | Volume & Storage |
| :--- | :--- | :--- | :--- |
| **Live Transit Delays & Alerts** | Transport for NSW GTFS-Realtime (`v2` Trains, Metro, Inner West LR, Alerts; `v1` CBD/SE LR, Buses) | Pure-Python Protobuf Wire Decoder (`backend/app/gtfs_rt_decoder.py`) | **21,344+ real stop-time obs** + **250 live alerts** streamed into Supabase & archived (`jsonl.gz`) on Google Drive |
| **GTFS Static Schedules** | Transport for NSW (`v1/gtfs/schedule/sydneytrains`, `v2/gtfs/schedule/metro`) | ZIP archives (`stops.txt`, `trips.txt`, `stop_times.txt`) | **1,273 stops** indexed (`gtfs_stops_lookup.json`) & **72 direct rail/metro corridors** matched to real timetable minutes |
| **Residential Rental Bonds** | NSW Fair Trading (`nsw.gov.au` official monthly `.xlsx` releases) | Pure-Python XLSX XML parser (`fair_trading_abs.py`) | **75,108 real bonds** (Sep–Nov 2026) + **23,179 YoY bonds** (Nov 2025) archived on Google Drive |
| **Demographics & SEIFA** | ABS 2021 Census & SEIFA IRSAD (`data.api.abs.gov.au`) | SDMX REST API (`C21_G01_POA`, `C21_G02_POA`, `C21_G37_POA`, `ABS_SEIFA2021_POA`) | **50/50 Sydney postcodes** loaded directly via API |
| **Weather & Public Holidays** | Open-Meteo / Sydney Observatory Hill & `data.gov.au` | Hourly JSON + CKAN CSV | **168 hourly real weather rows** + **65 NSW public holidays** |

- **Google Drive Data Lake**: [`Sydney-Commute-Liveability-Data-Lake`](https://drive.google.com/drive/folders/1716-rdJuTRDJn3b96TYLZpO9c25V8bES) (11 archived Bronze/Silver/Gold files linked directly in `gold.data_lake_files`).

---

## Architecture Overview

```text
TfNSW GTFS-RT v2/v1 (Live) ──┐
TfNSW GTFS Static Schedules ─┼─► Pure-Python Streaming & ETL ─► Google Drive Data Lake (Raw/Large Archives)
NSW Fair Trading 2026 XLSX ──┤       └─► Supabase PostGIS (ap-southeast-2)
ABS 2021 Census SDMX API ────┤             ├─► bronze (raw streams, alerts, bonds, census, weather)
Open-Meteo Hourly Weather ───┘             ├─► silver (56 PostGIS suburbs, 13 lines incl. BUS, 392 corridors)
                                           └─► gold (liveability mart, 468-cell heatmap, data_lake_files, ML registry)
                                                      │
                                                      ▼
   Next.js 15 + TypeScript + Leaflet Map ◄──► FastAPI (/api/py/*) + Live Stream + Exact TreeSHAP GBDT v2
```

---

## Five Interactive Dashboards

1. **Suburb Finder & Map (`SWE + DS`)**: Filter by weekly rent or gross annual salary, select any of 7 major Sydney employment hubs (Barangaroo, Sydney CBD, North Sydney, Macquarie Park, Parramatta, Chatswood, Sydney Airport), stress-test weather scenarios, and inspect the interactive OpenStreetMap Leaflet map + Top-5 additive SHAP waterfall breakdowns.
2. **Live GTFS-RT Stream (`LIVE`)**: Auto-polling (20s) real-time protobuf monitor across all 13 lines/modes (`M1`, `T1`–`T9`, `L1`–`L3`, `BUS`), Top 25 most-delayed live trips right now with resolved GTFS station names, active TfNSW service alerts, and a **Sync Stream to Supabase Now** pulse button backed by SHA-256-authenticated `public.ingest_tfnsw_stream_batch` RPC.
3. **Delay & Rent Heatmaps (`DA`)**: Interactive 13-line × 18-hour delay heatmap (weekday/weekend), Rent vs. Delay-Adjusted CBD Commute "Hidden Gems" scatter quadrant, and wet-weather penalty leaderboard.
4. **ML Delay & TreeSHAP (`DS`)**: `scikit-learn` GBDT v2 (`2.0.0-real-stream`) trained on **21,344 real TfNSW GTFS-RT observations** (`MAE = 1.527m`, `RMSE = 2.701m`, `R² = 0.0595` on single clear-afternoon stream window; Classifier `ROC-AUC = 0.6815`, `Accuracy = 91.61%`, `Brier = 0.0729`), served via pure-Python exact Lundberg-Lee TreeSHAP inference (verified additivity error `2.26e-07`).
5. **Medallion Pipeline (`DE`)**: Bronze → Silver → Gold table lineage, live Supabase `gold.pipeline_runs` audit log, and clickable **Google Drive Data Lake** archive links (`gold.data_lake_files`).

---

## Automated 24/7 Streaming & CI/CD

- **Hourly GitHub Actions Sync** ([`.github/workflows/medallion_pipeline.yml`](.github/workflows/medallion_pipeline.yml)): Runs on `cron: '0 * * * *'` and `workflow_dispatch` using repository secrets (`TFNSW_API_KEY`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`) to decode live TfNSW GTFS-RT feeds + Sydney weather and persist directly into Supabase via `public.ingest_tfnsw_stream_batch`.
- **On-Demand Live Pulse**: Users can also trigger immediate ingestion from the **Live GTFS-RT Stream** tab (`POST /api/py/stream/pulse`) on the live Vercel deployment.

---

## Git Workflow

All real-data & streaming upgrades were developed and merged using `--no-ff` feature branches into `main`:
- `feat/real-tfnsw-gtfs-streaming`
- `feat/real-fairtrading-abs-weather-etl`
- `feat/supabase-clean-real-medallion-and-ml`
- `feat/fastapi-and-nextjs-live-streaming-ui`
- `chore/ci-streaming-workflow-and-docs`
- `docs/ci-streaming-automation`
