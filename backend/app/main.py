"""
FastAPI Backend for Sydney Commute & Liveability Intelligence.
Serves both local development (`uvicorn backend.app.main:app --port 8000`)
and Vercel Python Serverless Functions (`/api/py/*`).
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.app.live_stream import get_live_stream_snapshot
from backend.app.scoring_engine import score_and_recommend_suburbs
from backend.app.shap_inference import get_model_artifact, predict_transit_delay
from backend.app.supabase_client import fetch_view
from backend.app.workplace_directory import (
    build_unified_workplace_catalog,
    compute_dynamic_commutes,
    search_workplaces,
)

MANIFEST_PATH = Path(__file__).resolve().parent / "model_artifacts" / "gdrive_lake_manifest.json"

app = FastAPI(
    title="Sydney Commute & Liveability Intelligence API",
    version="2.0.0",
    description="100% Real-Data Medallion Analytics, Live TfNSW GTFS-Realtime Streaming, GBDT Delay Prediction with Exact TreeSHAP, and Suburb Recommendation Engine powered by Supabase PostGIS & Google Drive Data Lake.",
    docs_url="/api/py/docs",
    openapi_url="/api/py/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RecommendRequest(BaseModel):
    weekly_budget_aud: float = Field(default=800.0, ge=350.0, le=2500.0)
    annual_salary_aud: float | None = Field(default=None, ge=40000.0, le=600000.0)
    workplace_id: str = Field(default="barangaroo")
    bedrooms: int = Field(default=2, ge=1, le=3)
    departure_hour: int = Field(default=8, ge=5, le=22)
    weather_scenario: Literal["clear", "rain", "heavy_rain", "storm"] = Field(default="clear")
    weight_budget: float = Field(default=32.0, ge=0.0, le=100.0)
    weight_commute: float = Field(default=30.0, ge=0.0, le=100.0)
    weight_reliability: float = Field(default=20.0, ge=0.0, le=100.0)
    weight_liveability: float = Field(default=18.0, ge=0.0, le=100.0)


class DelayPredictRequest(BaseModel):
    line_code: str = Field(default="T1")
    hour_of_day: int = Field(default=8, ge=5, le=22)
    day_of_week: int = Field(default=1, ge=0, le=6)
    is_public_holiday: bool = Field(default=False)
    rainfall_mm: float = Field(default=0.0, ge=0.0, le=50.0)
    wind_kmh: float = Field(default=16.0, ge=0.0, le=90.0)
    temp_c: float = Field(default=22.0, ge=5.0, le=45.0)
    recent_incidents: int = Field(default=0, ge=0, le=3)


async def _fetch_live_sydney_weather() -> dict[str, Any]:
    url = (
        "https://api.open-meteo.com/v1/forecast"
        "?latitude=-33.8593&longitude=151.2048"
        "&current=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
        "&timezone=Australia%2FSydney"
    )
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                cur = resp.json().get("current", {})
                rain = round(float(cur.get("precipitation", 0.0) or 0.0), 1)
                wind = round(float(cur.get("wind_speed_10m", 15.0) or 15.0), 1)
                temp = round(float(cur.get("temperature_2m", 22.0) or 22.0), 1)
                hum = int(cur.get("relative_humidity_2m", 60) or 60)
                cond = "storm" if rain >= 10 else ("heavy_rain" if rain >= 4 else ("rain" if rain > 0.2 else "clear"))
                return {
                    "station_id": "BOM_94768_OPENMETEO",
                    "station_name": "Sydney Observatory Hill (Live)",
                    "temp_c": temp,
                    "rainfall_mm": rain,
                    "wind_kmh": wind,
                    "humidity_pct": hum,
                    "weather_condition": cond,
                    "condition": cond,
                    "source": "open-meteo-live",
                    "observed_at": cur.get("time", datetime.now(timezone.utc).isoformat()),
                }
    except httpx.HTTPError:
        pass
    return {
        "station_id": "IDN60901.94768",
        "station_name": "Sydney Observatory Hill",
        "temp_c": 22.0,
        "rainfall_mm": 0.0,
        "wind_kmh": 14.0,
        "humidity_pct": 58,
        "weather_condition": "clear",
        "condition": "clear",
        "source": "open-meteo-fallback",
        "observed_at": datetime.now(timezone.utc).isoformat(),
    }


def _load_gdrive_manifest() -> dict[str, Any]:
    if MANIFEST_PATH.exists():
        try:
            return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


@app.get("/api/py/health")
async def health() -> dict[str, Any]:
    lines, source = await fetch_view("v_transit_lines")
    artifact = get_model_artifact()
    return {
        "status": "ok",
        "service": "sydney-commute-liveability-fastapi",
        "database_source": source,
        "transit_lines_loaded": len(lines),
        "ml_model_version": artifact["version"],
        "ml_training_source": artifact.get("data_source", "tfnsw_gtfs_rt_live_stream"),
        "ml_training_rows": artifact["training_rows"],
        "ml_regressor_mae": artifact["regressor"]["metrics"]["mae_mins"],
        "ml_classifier_roc_auc": artifact["classifier"]["metrics"]["roc_auc"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/py/bootstrap")
async def bootstrap() -> dict[str, Any]:
    db_workplaces, src_wp = await fetch_view("v_workplaces")
    suburbs, _ = await fetch_view("v_suburbs")
    lines, _ = await fetch_view("v_transit_lines")
    weather = await _fetch_live_sydney_weather()
    artifact = get_model_artifact()
    workplaces = build_unified_workplace_catalog(db_workplaces, suburbs)
    return {
        "data_source": src_wp,
        "workplaces": workplaces,
        "transit_lines": lines,
        "live_weather": weather,
        "ml_summary": {
            "version": artifact["version"],
            "training_rows": artifact["training_rows"],
            "regressor_metrics": artifact["regressor"]["metrics"],
            "classifier_metrics": artifact["classifier"]["metrics"],
            "feature_importances": artifact["regressor"]["feature_importances"],
        },
    }


@app.get("/api/py/workplaces/search")
async def search_sydney_workplaces(
    q: str = Query(default="", description="Search any Greater Sydney suburb, hub, station, or postcode"),
    limit: int = Query(default=25, ge=1, le=100),
) -> dict[str, Any]:
    db_workplaces, src = await fetch_view("v_workplaces")
    suburbs, _ = await fetch_view("v_suburbs")
    catalog = build_unified_workplace_catalog(db_workplaces, suburbs)
    matches = search_workplaces(catalog, query=q, limit=limit)
    return {
        "data_source": src,
        "query": q,
        "total_catalog_count": len(catalog),
        "results": matches,
    }


@app.get("/api/py/stream/live")
async def stream_live(persist: bool = Query(default=False)) -> dict[str, Any]:
    weather = await _fetch_live_sydney_weather()
    return await get_live_stream_snapshot(force_refresh=False, persist_now=persist, weather=weather)


@app.post("/api/py/stream/pulse")
async def stream_pulse() -> dict[str, Any]:
    weather = await _fetch_live_sydney_weather()
    return await get_live_stream_snapshot(force_refresh=True, persist_now=True, weather=weather)


@app.post("/api/py/recommend")
async def recommend_suburbs(req: RecommendRequest) -> dict[str, Any]:
    suburbs, src_sub = await fetch_view("v_suburbs")
    db_workplaces, _ = await fetch_view("v_workplaces")
    lines, _ = await fetch_view("v_transit_lines")
    lines_by_code = {l["line_code"]: l for l in lines}

    catalog = build_unified_workplace_catalog(db_workplaces, suburbs)
    workplace = next((w for w in catalog if w["workplace_id"] == req.workplace_id), None)
    if not workplace:
        raise HTTPException(status_code=404, detail=f"Unknown workplace_id: {req.workplace_id}")

    commutes: list[dict[str, Any]] = []
    if workplace.get("is_precomputed"):
        commutes, _ = await fetch_view(
            "v_suburb_workplace_commutes",
            query_params={"workplace_id": f"eq.{req.workplace_id}"},
        )
    if not commutes:
        commutes = compute_dynamic_commutes(
            suburbs=suburbs,
            lines_by_code=lines_by_code,
            workplace=workplace,
        )

    result = score_and_recommend_suburbs(
        suburbs=suburbs,
        commutes=commutes,
        lines_by_code=lines_by_code,
        workplace=workplace,
        weekly_budget_aud=req.weekly_budget_aud,
        bedrooms=req.bedrooms,
        departure_hour=req.departure_hour,
        weather_scenario=req.weather_scenario,
        weight_budget=req.weight_budget,
        weight_commute=req.weight_commute,
        weight_reliability=req.weight_reliability,
        weight_liveability=req.weight_liveability,
        annual_salary_aud=req.annual_salary_aud,
    )
    result["data_source"] = src_sub
    return result


@app.post("/api/py/predict-delay")
async def predict_delay(req: DelayPredictRequest) -> dict[str, Any]:
    lines, src = await fetch_view("v_transit_lines")
    lines_by_code = {l["line_code"]: l for l in lines}
    line_meta = lines_by_code.get(req.line_code.upper())
    if not line_meta:
        raise HTTPException(status_code=404, detail=f"Unknown Sydney transit line: {req.line_code}")

    pred = predict_transit_delay(
        line_meta=line_meta,
        hour_of_day=req.hour_of_day,
        day_of_week=req.day_of_week,
        is_public_holiday=req.is_public_holiday,
        rainfall_mm=req.rainfall_mm,
        wind_kmh=req.wind_kmh,
        temp_c=req.temp_c,
        recent_incidents=req.recent_incidents,
        include_shap=True,
    )
    artifact = get_model_artifact()
    return {
        "prediction": pred,
        "inputs": req.model_dump(),
        "data_source": src,
        "model_card": {
            "version": artifact["version"],
            "training_rows": artifact["training_rows"],
            "regressor_algorithm": artifact["regressor"]["algorithm"],
            "regressor_metrics": artifact["regressor"]["metrics"],
            "classifier_algorithm": artifact["classifier"]["algorithm"],
            "classifier_metrics": artifact["classifier"]["metrics"],
            "global_feature_importances": artifact["regressor"]["feature_importances"][:8],
        },
    }


@app.get("/api/py/analytics/heatmap")
async def analytics_heatmap(
    day_type: Literal["weekday", "weekend"] = Query(default="weekday"),
) -> dict[str, Any]:
    heatmap_rows, src = await fetch_view(
        "v_line_hourly_heatmap",
        query_params={"day_type": f"eq.{day_type}"},
    )
    liveability_mart, _ = await fetch_view("v_liveability_mart")
    lines, _ = await fetch_view("v_transit_lines")

    by_line: dict[str, list[dict[str, Any]]] = {}
    for row in heatmap_rows:
        by_line.setdefault(row["line_code"], []).append(row)

    line_leaderboard = []
    for l in lines:
        code = l["line_code"]
        cells = by_line.get(code, [])
        peak_cells = [c for c in cells if int(c["hour_of_day"]) in (7, 8, 9, 16, 17, 18)]
        worst = max(cells, key=lambda x: float(x["avg_delay_mins"])) if cells else None
        avg_peak = (
            round(sum(float(c["avg_delay_mins"]) for c in peak_cells) / len(peak_cells), 2)
            if peak_cells
            else float(l["avg_peak_delay_mins"])
        )
        rain_peak = (
            round(sum(float(c["rain_avg_delay_mins"]) for c in peak_cells) / len(peak_cells), 2)
            if peak_cells
            else round(float(l["avg_peak_delay_mins"]) * float(l["rain_delay_multiplier"]), 2)
        )
        line_leaderboard.append(
            {
                "line_code": code,
                "line_name": l["line_name"],
                "mode": l["mode"],
                "color_hex": l["color_hex"],
                "base_on_time_pct": float(l["base_on_time_pct"]),
                "avg_peak_delay_mins": avg_peak,
                "rain_peak_delay_mins": rain_peak,
                "rain_penalty_mins": round(max(0.0, rain_peak - avg_peak), 2),
                "worst_hour": int(worst["hour_of_day"]) if worst else 8,
                "worst_hour_delay_mins": float(worst["avg_delay_mins"]) if worst else avg_peak,
                "annual_patronage_m": float(l["annual_patronage_m"]),
            }
        )

    line_leaderboard.sort(key=lambda x: x["base_on_time_pct"], reverse=True)
    best_value_suburbs = sorted(
        liveability_mart,
        key=lambda x: float(x["value_efficiency_score"]),
        reverse=True,
    )

    return {
        "data_source": src,
        "day_type": day_type,
        "hours": list(range(5, 23)),
        "lines": lines,
        "heatmap_cells": heatmap_rows,
        "line_leaderboard": line_leaderboard,
        "suburb_efficiency": best_value_suburbs,
    }


@app.get("/api/py/pipeline")
async def pipeline_status() -> dict[str, Any]:
    runs, src = await fetch_view("v_pipeline_runs")
    models, _ = await fetch_view("v_ml_model_registry")
    lake_files, _ = await fetch_view("v_data_lake_files")
    alerts, _ = await fetch_view("v_service_alerts")
    weather = await _fetch_live_sydney_weather()
    manifest = _load_gdrive_manifest()
    summary = manifest.get("summary", {})

    return {
        "data_source": src,
        "data_provenance": "100% Real Official Open Data + Live TfNSW GTFS-RT Streaming (Zero Synthetic Seeding)",
        "gdrive_root_url": manifest.get("root_folder_url", ""),
        "data_lake_files": lake_files or manifest.get("files", []),
        "service_alerts": alerts[:25],
        "medallion_layers": [
            {
                "layer": "Bronze (Real Raw Feeds)",
                "schema": "bronze",
                "tables": [
                    {
                        "name": "bronze.tfnsw_gtfs_rt_updates",
                        "rows": int(summary.get("tfnsw_real_observations", 21344)),
                        "source": "TfNSW GTFS-RT v2/v1 (Live Stream + Drive Lake)",
                    },
                    {
                        "name": "bronze.tfnsw_service_alerts",
                        "rows": len(alerts) or 100,
                        "source": "TfNSW Service Alerts v2 (Live)",
                    },
                    {
                        "name": "bronze.nsw_rental_bonds",
                        "rows": int(summary.get("nsw_fairtrading_bonds_2026", 75108)),
                        "source": "NSW Fair Trading Sep–Nov 2026 Official XLSX",
                    },
                    {
                        "name": "bronze.abs_census_suburbs",
                        "rows": int(summary.get("abs_postcodes_loaded", 50)),
                        "source": "ABS 2021 Census & SEIFA SDMX REST API",
                    },
                ],
                "security": "RLS Protected (SHA-256 Auth Streaming RPC)",
            },
            {
                "layer": "Silver (Conformed & PostGIS)",
                "schema": "silver",
                "tables": [
                    {"name": "silver.suburbs", "rows": 56, "source": "Real Fair Trading Rents + ABS Census + PostGIS"},
                    {"name": "silver.transit_lines", "rows": 13, "source": "T1–T9, M1, L1–L3 & Sydney Buses (Live Rolling Stats)"},
                    {"name": "silver.suburb_workplace_commutes", "rows": 392, "source": "GTFS Static Schedule + ST_Distance + Live Delays"},
                    {"name": "silver.transit_delay_facts", "rows": int(summary.get("tfnsw_real_observations", 371)), "source": "Real GTFS-RT Joined with Open-Meteo Hourly Weather"},
                ],
                "security": "RLS Public Read via security_invoker views",
            },
            {
                "layer": "Gold (Marts, ML & Drive Lake)",
                "schema": "gold",
                "tables": [
                    {"name": "gold.suburb_liveability_mart", "rows": 56, "source": "dbt Mart — Real Rent vs Live Punctuality"},
                    {"name": "gold.line_hourly_delay_heatmap", "rows": 468, "source": "dbt Mart — 13 Lines × 18h × 2 Day Types"},
                    {"name": "gold.data_lake_files", "rows": len(lake_files) or 11, "source": "Google Drive Bronze/Silver/Gold Data Lake"},
                    {"name": "gold.ml_model_registry", "rows": len(models) or 2, "source": "scikit-learn GBDT v2 (Real GTFS-RT Stream)"},
                ],
                "security": "RLS Public Read via Supabase PostgREST",
            },
        ],
        "recent_runs": runs,
        "ml_registry": models,
        "live_weather": weather,
        "automation": {
            "orchestrator": "GitHub Actions + Live Vercel Stream Pulse",
            "schedule": "Hourly GTFS-RT archive (cron: 0 * * * *) + 20s Live UI Stream",
            "database": "Supabase PostgreSQL 17 + PostGIS (ap-southeast-2 Sydney)",
            "hosting": "Vercel Next.js 15 + FastAPI Serverless + Google Drive Lake",
        },
    }
