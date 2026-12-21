"""
Async Supabase PostgREST client with short TTL cache and resilient local snapshot fallback.
Reads from public RLS-protected Medallion views (`v_suburbs`, `v_transit_lines`, `v_workplaces`,
`v_suburb_workplace_commutes`, `v_liveability_mart`, `v_line_hourly_heatmap`,
`v_ml_model_registry`, `v_pipeline_runs`).
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

import httpx

ARTIFACTS_DIR = Path(__file__).resolve().parent / "model_artifacts"
SNAPSHOT_PATH = ARTIFACTS_DIR / "reference_snapshot.json"

DEFAULT_SUPABASE_URL = "https://yrkirpfffveckvfptggt.supabase.co"
DEFAULT_SUPABASE_KEY = "sb_publishable_kchYVyWurVF39L3-RyYBhw_YugQRYnR"

_CACHE: dict[str, tuple[float, Any]] = {}
_CACHE_TTL_SECONDS = 300.0
_LOCAL_SNAPSHOT: dict[str, Any] | None = None


def _get_supabase_config() -> tuple[str, str]:
    url = (
        os.getenv("NEXT_PUBLIC_SUPABASE_URL")
        or os.getenv("SUPABASE_URL")
        or DEFAULT_SUPABASE_URL
    ).rstrip("/")
    key = (
        os.getenv("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY")
        or os.getenv("NEXT_PUBLIC_SUPABASE_ANON_KEY")
        or os.getenv("SUPABASE_ANON_KEY")
        or DEFAULT_SUPABASE_KEY
    )
    return url, key


def _load_local_snapshot() -> dict[str, Any]:
    global _LOCAL_SNAPSHOT
    if _LOCAL_SNAPSHOT is None:
        _LOCAL_SNAPSHOT = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    return _LOCAL_SNAPSHOT


async def fetch_view(view_name: str, query_params: dict[str, str] | None = None) -> tuple[list[dict[str, Any]], str]:
    """Fetch rows from a Supabase public view via PostgREST with 5-min in-memory cache."""
    cache_key = f"{view_name}:{json.dumps(query_params or {}, sort_keys=True)}"
    now = time.monotonic()
    cached = _CACHE.get(cache_key)
    if cached and (now - cached[0]) < _CACHE_TTL_SECONDS:
        return cached[1], "supabase_live_cached"

    base_url, api_key = _get_supabase_config()
    endpoint = f"{base_url}/rest/v1/{view_name}"
    headers = {
        "apikey": api_key,
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }
    params = {"select": "*", **(query_params or {})}

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(endpoint, headers=headers, params=params)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list) and len(data) > 0:
                    _CACHE[cache_key] = (now, data)
                    return data, "supabase_live"
    except httpx.HTTPError:
        pass

    # Resilient fallback to local snapshot if network unreachable
    snap = _load_local_snapshot()
    mapping = {
        "v_transit_lines": snap.get("transit_lines", []),
        "v_workplaces": snap.get("workplaces", []),
        "v_suburbs": snap.get("suburbs", []),
        "v_suburb_workplace_commutes": snap.get("commutes", []),
        "v_liveability_mart": snap.get("liveability_mart", []),
        "v_line_hourly_heatmap": snap.get("heatmap", []),
        "v_service_alerts": snap.get("service_alerts", []),
        "v_data_lake_files": snap.get("data_lake_files", []),
    }
    rows = mapping.get(view_name, [])
    if view_name == "v_suburb_workplace_commutes" and query_params and "workplace_id" in query_params:
        wp = query_params["workplace_id"].replace("eq.", "")
        rows = [r for r in rows if r["workplace_id"] == wp]
    return rows, "local_snapshot_fallback"
