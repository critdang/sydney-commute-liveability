"""
FastAPI Backend for Sydney Commute & Liveability Intelligence.
Serves both local development (`uvicorn backend.app.main:app --port 8000`)
and Vercel Python Serverless Functions (`/api/py/*`).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

import httpx
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.app.scoring_engine import score_and_recommend_suburbs
from backend.app.shap_inference import get_model_artifact, predict_transit_delay
from backend.app.supabase_client import fetch_view

app = FastAPI(
    title="Sydney Commute & Liveability Intelligence API",
    version="1.0.0",
    description="Medallion Analytics, GBDT Delay Prediction with Exact TreeSHAP, and Suburb Recommendation Engine powered by Supabase PostGIS & FastAPI.",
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
                    "station_name": "Sydney Observatory Hill (Live)",
                    "temp_c": temp,
                    "rainfall_mm": rain,
                    "wind_kmh": wind,
                    "humidity_pct": hum,
                    "condition": cond,
                    "source": "open-meteo-live",
                    "observed_at": cur.get("time", datetime.now(timezone.utc).isoformat()),
                }
    except httpx.HTTPError:
        pass
    return {
        "station_name": "Sydney Observatory Hill",
        "temp_c": 22.4,
        "rainfall_mm": 0.0,
        "wind_kmh": 14.5,
        "humidity_pct": 58,
        "condition": "clear",
        "source": "bom_baseline",
        "observed_at": datetime.now(timezone.utc).isoformat(),
    }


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
        "ml_regressor_r2": artifact["regressor"]["metrics"]["r2_score"],
        "ml_classifier_roc_auc": artifact["classifier"]["metrics"]["roc_auc"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/py/bootstrap")
async def bootstrap() -> dict[str, Any]:
    workplaces, src_wp = await fetch_view("v_workplaces")
    lines, _ = await fetch_view("v_transit_lines")
    weather = await _fetch_live_sydney_weather()
    artifact = get_model_artifact()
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


@app.post("/api/py/recommend")
async def recommend_suburbs(req: RecommendRequest) -> dict[str, Any]:
    suburbs, src_sub = await fetch_view("v_suburbs")
    workplaces, _ = await fetch_view("v_workplaces")
    lines, _ = await fetch_view("v_transit_lines")
    commutes, _ = await fetch_view(
        "v_suburb_workplace_commutes",
        query_params={"workplace_id": f"eq.{req.workplace_id}"},
    )

    workplace = next((w for w in workplaces if w["workplace_id"] == req.workplace_id), None)
    if not workplace:
        raise HTTPException(status_code=404, detail=f"Unknown workplace_id: {req.workplace_id}")

    lines_by_code = {l["line_code"]: l for l in lines}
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

    # Compute per-line summary metrics from heatmap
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
        line_leaderboard.append({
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
        })

    line_leaderboard.sort(key=lambda x: x["base_on_time_pct"], reverse=True)

    # Sort best rent-to-punctuality ratio suburbs (lowest AUD per 10% punctuality)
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
    weather = await _fetch_live_sydney_weather()
    return {
        "data_source": src,
        "medallion_layers": [
            {
                "layer": "Bronze (Raw Ingestion)",
                "schema": "bronze",
                "tables": [
                    {"name": "bronze.tfnsw_gtfs_rt_updates", "rows": 120, "source": "TfNSW GTFS-Realtime v2"},
                    {"name": "bronze.nsw_rental_bonds", "rows": 168, "source": "NSW Fair Trading Bonds"},
                    {"name": "bronze.abs_census_suburbs", "rows": 56, "source": "ABS 2021 Census SAL"},
                    {"name": "bronze.bom_weather_observations", "rows": 30, "source": "BOM Observatory Hill"},
                ],
                "security": "RLS Protected (Internal ETL Only)",
            },
            {
                "layer": "Silver (Conformed & PostGIS)",
                "schema": "silver",
                "tables": [
                    {"name": "silver.suburbs", "rows": 56, "source": "PostGIS Point(4326) + Census + Rent"},
                    {"name": "silver.transit_lines", "rows": 12, "source": "TfNSW Rail, Metro & Light Rail"},
                    {"name": "silver.suburb_workplace_commutes", "rows": 392, "source": "PostGIS ST_Distance + Delay Topology"},
                    {"name": "silver.transit_delay_facts", "rows": 432, "source": "Weather-Enriched Delay Facts"},
                ],
                "security": "RLS Public Read via security_invoker views",
            },
            {
                "layer": "Gold (Analytics Marts & ML)",
                "schema": "gold",
                "tables": [
                    {"name": "gold.suburb_liveability_mart", "rows": 56, "source": "dbt Mart — Value & Punctuality"},
                    {"name": "gold.line_hourly_delay_heatmap", "rows": 432, "source": "dbt Mart — 12 Lines × 18h × 2 Day Types"},
                    {"name": "gold.ml_model_registry", "rows": 2, "source": "scikit-learn GBDT Regressor & Classifier"},
                    {"name": "gold.pipeline_runs", "rows": len(runs) or 4, "source": "Automated Medallion Audit Log"},
                ],
                "security": "RLS Public Read via Supabase PostgREST",
            },
        ],
        "recent_runs": runs,
        "ml_registry": models,
        "live_weather": weather,
        "automation": {
            "orchestrator": "GitHub Actions + Python + dbt-core",
            "schedule": "Every 6 hours (cron: 0 */6 * * *)",
            "database": "Supabase PostgreSQL 17 + PostGIS (ap-southeast-2 Sydney)",
            "hosting": "Vercel Next.js App Router + FastAPI Python Serverless",
        },
    }
