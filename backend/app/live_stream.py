"""
Real-time Transport for NSW GTFS-Realtime Streaming Engine for FastAPI & Vercel Serverless.

Streams live protobuf feeds directly from `api.transport.nsw.gov.au` with:
- 15-second in-memory micro-cache (respects TfNSW 5 req/sec throttle)
- Automatic best-effort persistence into Supabase via `public.ingest_tfnsw_stream_batch` RPC
  (at most once every 60s during live viewing, or immediately via `POST /api/py/stream/pulse`)
- Real stop name lookup via `model_artifacts/gtfs_stops_lookup.json`
"""

from __future__ import annotations

import hashlib
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo

import httpx

from backend.app.gtfs_rt_decoder import (
    TFNSW_ALERTS_ENDPOINT,
    TFNSW_RT_ENDPOINTS,
    decode_service_alerts,
    decode_trip_updates,
    normalize_tfnsw_api_key,
)
from backend.app.supabase_client import _get_supabase_config, fetch_view

SYD_TZ = ZoneInfo("Australia/Sydney")

_STREAM_CACHE: dict[str, Any] = {"ts": 0.0, "payload": None}
_LAST_PERSIST_TS: float = 0.0
_CACHE_TTL_SEC = 15.0
_AUTO_PERSIST_INTERVAL_SEC = 60.0

LINE_COLORS: dict[str, str] = {
    "T1": "#F99D1C",
    "T2": "#0098CD",
    "T3": "#F37021",
    "T4": "#005AA3",
    "T5": "#C4258F",
    "T7": "#6F818E",
    "T8": "#00954C",
    "T9": "#D11F2F",
    "M1": "#168388",
    "L1": "#BE1622",
    "L2": "#E4022D",
    "L3": "#781140",
    "BUS": "#00B5EF",
}


async def _persist_batch_to_supabase(
    api_key: str,
    trip_updates: list[dict[str, Any]],
    alerts: list[dict[str, Any]],
    weather: dict[str, Any] | None = None,
) -> dict[str, Any]:
    global _LAST_PERSIST_TS
    base_url, anon_key = _get_supabase_config()
    token_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()

    # Select balanced sample up to 240 live trip-stop observations (prioritizing delayed trips)
    by_line: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in trip_updates:
        by_line[r["line_code"]].append(r)

    trips_payload: list[dict[str, Any]] = []
    for _, lst in by_line.items():
        lst_sorted = sorted(lst, key=lambda x: -x["delay_seconds"])
        trips_payload.extend(lst_sorted[:22])

    rpc_url = f"{base_url}/rest/v1/rpc/ingest_tfnsw_stream_batch"
    headers = {
        "apikey": anon_key,
        "Authorization": f"Bearer {anon_key}",
        "Content-Type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                rpc_url,
                headers=headers,
                json={
                    "p_token_sha256": token_hash,
                    "p_trips": trips_payload,
                    "p_alerts": alerts[:100],
                    "p_weather": weather,
                },
            )
            if resp.status_code == 200:
                _LAST_PERSIST_TS = time.monotonic()
                body = resp.json() if resp.content else {}
                return {
                    "persisted": True,
                    "trips_inserted": body.get("trips_inserted", len(trips_payload)),
                    "alerts_upserted": body.get("alerts_upserted", len(alerts[:100])),
                }
            return {"persisted": False, "status_code": resp.status_code, "error": resp.text[:160]}
    except httpx.HTTPError as exc:
        return {"persisted": False, "error": str(exc)[:160]}


async def get_live_stream_snapshot(
    force_refresh: bool = False,
    persist_now: bool = False,
    weather: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Stream live GTFS-RT protobufs across Sydney Trains, Metro, Light Rail, Buses (bounded),
    and active TfNSW Service Alerts. Returns real-time telemetry & optional Supabase persistence receipt.
    """
    now_mono = time.monotonic()
    if not force_refresh and not persist_now and _STREAM_CACHE["payload"] is not None:
        if (now_mono - _STREAM_CACHE["ts"]) < _CACHE_TTL_SEC:
            return {**_STREAM_CACHE["payload"], "cached": True}

    api_key = normalize_tfnsw_api_key()
    if not api_key:
        # Transparently report Supabase persisted stream when env key is absent
        alerts_db, src = await fetch_view("v_service_alerts")
        lines_db, _ = await fetch_view("v_transit_lines")
        return {
            "source": "supabase_stream_archive",
            "db_source": src,
            "cached": False,
            "streaming_live": False,
            "feed_timestamp_sydney": datetime.now(SYD_TZ).strftime("%Y-%m-%d %H:%M:%S %Z"),
            "summary": {
                "active_observations": 0,
                "active_trips": 0,
                "network_on_time_pct": round(
                    sum(float(l["base_on_time_pct"]) for l in lines_db) / max(1, len(lines_db)), 1
                ),
                "max_delay_mins": 0.0,
                "active_alerts": len(alerts_db),
            },
            "lines": [
                {
                    "line_code": l["line_code"],
                    "line_name": l["line_name"],
                    "mode": l["mode"],
                    "color_hex": l["color_hex"],
                    "active_trips": 0,
                    "observations": 0,
                    "avg_delay_mins": float(l["avg_peak_delay_mins"]),
                    "max_delay_mins": float(l["avg_peak_delay_mins"]),
                    "on_time_pct": float(l["base_on_time_pct"]),
                    "delayed_5m_count": 0,
                }
                for l in lines_db
            ],
            "top_delayed_trips": [],
            "alerts": alerts_db[:40],
            "persistence": {"persisted": False, "reason": "TFNSW_API_KEY missing in runtime env"},
        }

    headers = {
        "Authorization": f"apikey {api_key}",
        "Accept": "application/x-google-protobuf, application/octet-stream",
    }

    lines_db, _ = await fetch_view("v_transit_lines")
    lines_meta = {l["line_code"]: l for l in lines_db}

    all_updates: list[dict[str, Any]] = []
    alerts: list[dict[str, Any]] = []
    latest_feed_ts = 0
    feed_errors: list[str] = []

    async with httpx.AsyncClient(timeout=8.0) as client:
        for feed_name, url in TFNSW_RT_ENDPOINTS.items():
            try:
                per_timeout = 4.0 if feed_name == "buses" else 6.0
                resp = await client.get(url, headers=headers, timeout=per_timeout)
                if resp.status_code != 200 or not resp.content:
                    feed_errors.append(f"{feed_name}:{resp.status_code}")
                    continue
                cap = 900 if feed_name == "buses" else None
                stops_cap = 3 if feed_name == "buses" else 4
                fts, rows = decode_trip_updates(
                    resp.content,
                    feed_name=feed_name,
                    max_entities=cap,
                    max_stops_per_trip=stops_cap,
                )
                latest_feed_ts = max(latest_feed_ts, fts)
                all_updates.extend(rows)
            except httpx.HTTPError as exc:
                feed_errors.append(f"{feed_name}:{type(exc).__name__}")

        try:
            al_resp = await client.get(TFNSW_ALERTS_ENDPOINT, headers=headers, timeout=6.0)
            if al_resp.status_code == 200 and al_resp.content:
                ats, alerts = decode_service_alerts(al_resp.content, max_alerts=120)
                latest_feed_ts = max(latest_feed_ts, ats)
        except httpx.HTTPError as exc:
            feed_errors.append(f"alerts:{type(exc).__name__}")

    # Aggregate live telemetry per line
    by_line: dict[str, list[dict[str, Any]]] = defaultdict(list)
    unique_trips_all: set[str] = set()
    for r in all_updates:
        by_line[r["line_code"]].append(r)
        unique_trips_all.add(r["trip_id"])

    line_cards = []
    ordered_codes = ["M1", "T1", "T2", "T3", "T4", "T5", "T7", "T8", "T9", "L1", "L2", "L3", "BUS"]
    for code in ordered_codes:
        rows = by_line.get(code, [])
        meta = lines_meta.get(code, {})
        trips_set = {x["trip_id"] for x in rows}
        delayed_cnt = sum(1 for x in rows if x["delay_mins"] >= 5.0 or x["is_cancelled"])
        avg_d = round(sum(x["delay_mins"] for x in rows) / len(rows), 2) if rows else float(meta.get("avg_peak_delay_mins", 0.0))
        max_d = round(max((x["delay_mins"] for x in rows), default=0.0), 1)
        on_time = round(100.0 * (len(rows) - delayed_cnt) / len(rows), 1) if rows else float(meta.get("base_on_time_pct", 100.0))
        line_cards.append(
            {
                "line_code": code,
                "line_name": meta.get("line_name", code),
                "mode": meta.get("mode", "Bus" if code == "BUS" else ("Metro" if code == "M1" else ("Light Rail" if code.startswith("L") else "Train"))),
                "color_hex": meta.get("color_hex", LINE_COLORS.get(code, "#334155")),
                "active_trips": len(trips_set),
                "observations": len(rows),
                "avg_delay_mins": avg_d,
                "max_delay_mins": max_d,
                "on_time_pct": on_time,
                "delayed_5m_count": delayed_cnt,
            }
        )

    # Top 25 most-delayed unique active trips right now
    trip_worst: dict[str, dict[str, Any]] = {}
    for r in all_updates:
        tid = r["trip_id"]
        if tid not in trip_worst or r["delay_seconds"] > trip_worst[tid]["delay_seconds"]:
            trip_worst[tid] = r
    top_delayed = sorted(trip_worst.values(), key=lambda x: -x["delay_seconds"])[:25]
    top_delayed_clean = [
        {
            "trip_id": t["trip_id"],
            "route_id": t["route_id"],
            "line_code": t["line_code"],
            "color_hex": LINE_COLORS.get(t["line_code"], "#334155"),
            "stop_name": t["stop_name"],
            "delay_mins": t["delay_mins"],
            "is_cancelled": t["is_cancelled"],
            "status": "Cancelled" if t["is_cancelled"] else ("Delayed ≥5m" if t["delay_mins"] >= 5.0 else ("Minor Delay" if t["delay_mins"] >= 1.5 else "On Time")),
            "scheduled_sydney": datetime.fromtimestamp(t["event_ts"], SYD_TZ).strftime("%H:%M"),
        }
        for t in top_delayed
    ]

    total_obs = len(all_updates)
    total_delayed = sum(1 for r in all_updates if r["delay_mins"] >= 5.0 or r["is_cancelled"])
    network_on_time = round(100.0 * (total_obs - total_delayed) / max(1, total_obs), 1)
    max_network_delay = round(max((r["delay_mins"] for r in all_updates), default=0.0), 1)

    feed_dt_syd = (
        datetime.fromtimestamp(latest_feed_ts, SYD_TZ).strftime("%Y-%m-%d %H:%M:%S %Z")
        if latest_feed_ts
        else datetime.now(SYD_TZ).strftime("%Y-%m-%d %H:%M:%S %Z")
    )

    persistence_receipt: dict[str, Any] = {"persisted": False, "reason": "throttled"}
    if persist_now or (now_mono - _LAST_PERSIST_TS) >= _AUTO_PERSIST_INTERVAL_SEC:
        if all_updates:
            persistence_receipt = await _persist_batch_to_supabase(
                api_key=api_key,
                trip_updates=all_updates,
                alerts=alerts,
                weather=weather,
            )

    payload = {
        "source": "tfnsw_gtfs_rt_live",
        "cached": False,
        "streaming_live": True,
        "feed_timestamp_unix": latest_feed_ts,
        "feed_timestamp_sydney": feed_dt_syd,
        "feed_errors": feed_errors,
        "summary": {
            "active_observations": total_obs,
            "active_trips": len(unique_trips_all),
            "network_on_time_pct": network_on_time,
            "max_delay_mins": max_network_delay,
            "active_alerts": len(alerts),
        },
        "lines": line_cards,
        "top_delayed_trips": top_delayed_clean,
        "alerts": alerts[:40],
        "persistence": persistence_receipt,
    }
    _STREAM_CACHE["ts"] = now_mono
    _STREAM_CACHE["payload"] = payload
    return payload
