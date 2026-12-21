"""
Live Streaming & Scheduled ETL Runner for Sydney Commute & Liveability Intelligence.

Pulls REAL Transport for NSW GTFS-Realtime v2/v1 protobuf updates + active alerts
+ live Open-Meteo/BOM Sydney weather, and streams them directly into Supabase via
`public.ingest_tfnsw_stream_batch` RPC (using SHA-256 of TFNSW_API_KEY).
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from collections import defaultdict
from datetime import datetime, timezone

import httpx

from backend.app.gtfs_rt_decoder import normalize_tfnsw_api_key
from data_pipeline.extract.bom_weather import fetch_sydney_live_weather
from data_pipeline.extract.tfnsw_gtfs_rt import fetch_tfnsw_gtfs_rt

DEFAULT_SUPABASE_URL = "https://yrkirpfffveckvfptggt.supabase.co"
DEFAULT_SUPABASE_KEY = "sb_publishable_kchYVyWurVF39L3-RyYBhw_YugQRYnR"


def run_live_stream_sync() -> dict:
    started = time.perf_counter()
    tfnsw_key = normalize_tfnsw_api_key()
    if not tfnsw_key:
        raise RuntimeError("TFNSW_API_KEY is required for live TfNSW GTFS-RT streaming.")

    stream = fetch_tfnsw_gtfs_rt(
        api_key=tfnsw_key,
        include_buses=True,
        max_bus_entities=1000,
        max_stops_per_trip=6,
    )
    weather = fetch_sydney_live_weather()

    by_line: dict[str, list[dict]] = defaultdict(list)
    for r in stream["trip_updates"]:
        by_line[r["line_code"]].append(r)

    trips_payload: list[dict] = []
    for _, lst in by_line.items():
        lst.sort(key=lambda x: -x["delay_seconds"])
        trips_payload.extend(lst[:35])

    sb_url = (os.getenv("NEXT_PUBLIC_SUPABASE_URL") or os.getenv("SUPABASE_URL") or DEFAULT_SUPABASE_URL).rstrip("/")
    sb_key = (
        os.getenv("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY")
        or os.getenv("NEXT_PUBLIC_SUPABASE_ANON_KEY")
        or DEFAULT_SUPABASE_KEY
    )
    token_hash = hashlib.sha256(tfnsw_key.encode("utf-8")).hexdigest()

    rpc_result: dict = {"status": "skipped"}
    with httpx.Client(timeout=20.0) as client:
        resp = client.post(
            f"{sb_url}/rest/v1/rpc/ingest_tfnsw_stream_batch",
            headers={
                "apikey": sb_key,
                "Authorization": f"Bearer {sb_key}",
                "Content-Type": "application/json",
            },
            json={
                "p_token_sha256": token_hash,
                "p_trips": trips_payload,
                "p_alerts": stream["alerts"][:100],
                "p_weather": weather,
            },
        )
        rpc_result = {"http_status": resp.status_code, "body": resp.json() if resp.status_code == 200 else resp.text[:200]}

    summary = {
        "executed_at": datetime.now(timezone.utc).isoformat(),
        "source_mode": stream["source_mode"],
        "feed_timestamp_iso": stream["feed_timestamp_iso"],
        "observations_decoded": len(stream["trip_updates"]),
        "alerts_decoded": len(stream["alerts"]),
        "weather_snapshot": weather,
        "supabase_rpc": rpc_result,
        "duration_seconds": round(time.perf_counter() - started, 2),
    }
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    run_live_stream_sync()
