"""
Downloads official Transport for NSW GTFS Static Schedule ZIP archives:
- Sydney Trains: https://api.transport.nsw.gov.au/v1/gtfs/schedule/sydneytrains
- Sydney Metro:  https://api.transport.nsw.gov.au/v2/gtfs/schedule/metro

Extracts:
1. Compact `stop_id -> stop_name` dictionary saved to
   `backend/app/model_artifacts/gtfs_stops_lookup.json` so live GTFS-RT feeds
   resolve real station & platform names.
2. Real scheduled station-to-station travel minutes between Sydney suburbs
   and employment hub stations derived from `trips.txt` + `stop_times.txt`.
"""

from __future__ import annotations

import csv
import io
import json
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any

import httpx

from backend.app.gtfs_rt_decoder import normalize_tfnsw_api_key

ROOT = Path(__file__).resolve().parent.parent.parent
RAW_DIR = ROOT / "data_pipeline" / "raw_cache"
STOPS_LOOKUP_OUT = ROOT / "backend" / "app" / "model_artifacts" / "gtfs_stops_lookup.json"

GTFS_SCHEDULE_URLS = {
    "sydneytrains": "https://api.transport.nsw.gov.au/v1/gtfs/schedule/sydneytrains",
    "metro": "https://api.transport.nsw.gov.au/v2/gtfs/schedule/metro",
}

# Canonical station name search keys for the 7 workplace hubs
HUB_STATION_KEYS: dict[str, list[str]] = {
    "sydney-cbd": ["Town Hall Station", "Wynyard Station", "Martin Place Station"],
    "barangaroo": ["Barangaroo Station", "Wynyard Station"],
    "north-sydney": ["Victoria Cross Station", "North Sydney Station"],
    "macquarie-park": ["Macquarie Park Station"],
    "parramatta": ["Parramatta Station"],
    "chatswood": ["Chatswood Station"],
    "sydney-airport": ["Mascot Station", "Domestic Airport Station"],
}


def _parse_gtfs_time_mins(tstr: str) -> float | None:
    if not tstr:
        return None
    parts = tstr.strip().split(":")
    if len(parts) != 3:
        return None
    try:
        return int(parts[0]) * 60 + int(parts[1]) + int(parts[2]) / 60.0
    except ValueError:
        return None


def _base_station_name(stop_name: str) -> str:
    idx = stop_name.find(" Platform")
    if idx != -1:
        return stop_name[:idx].strip()
    return stop_name.strip()


def fetch_and_parse_gtfs_schedules(
    api_key: str | None = None,
    save_raw: bool = True,
) -> dict[str, Any]:
    """
    Download official Sydney Trains & Metro GTFS static schedules.
    Returns stops lookup dict, real scheduled station-pair durations (mins),
    and raw archive file paths for Google Drive archival.
    """
    key = normalize_tfnsw_api_key(api_key)
    if not key:
        raise RuntimeError("TFNSW_API_KEY is required to download TfNSW GTFS Static Schedules.")

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    headers = {"Authorization": f"apikey {key}"}

    stops_lookup: dict[str, str] = {}
    # Store min realistic direct travel minutes per (origin_base_name, dest_base_name)
    pair_durations: dict[tuple[str, str], list[float]] = defaultdict(list)
    raw_files: list[dict[str, Any]] = []

    with httpx.Client(timeout=45.0, follow_redirects=True) as client:
        for feed_name, url in GTFS_SCHEDULE_URLS.items():
            cache_path = RAW_DIR / f"tfnsw_gtfs_schedule_{feed_name}.zip"
            resp = client.get(url, headers=headers)
            resp.raise_for_status()
            zbytes = resp.content
            if save_raw:
                cache_path.write_bytes(zbytes)
                raw_files.append(
                    {
                        "name": cache_path.name,
                        "path": str(cache_path),
                        "size_bytes": len(zbytes),
                        "source_url": url,
                    }
                )

            with zipfile.ZipFile(io.BytesIO(zbytes)) as zf:
                stop_to_base: dict[str, str] = {}
                with zf.open("stops.txt") as f:
                    for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                        sid = (row.get("stop_id") or "").strip()
                        sname = (row.get("stop_name") or "").strip()
                        if sid and sname:
                            stops_lookup[sid] = sname
                            stop_to_base[sid] = _base_station_name(sname)

                # Sample up to 600 trips across peak/midday patterns to compute real scheduled travel times
                target_trips: set[str] = set()
                if "trips.txt" in zf.namelist():
                    with zf.open("trips.txt") as f:
                        for i, row in enumerate(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))):
                            if i % 5 == 0 and len(target_trips) < 1200:
                                target_trips.add((row.get("trip_id") or "").strip())

                trip_stops: dict[str, list[tuple[int, str, float]]] = defaultdict(list)
                if "stop_times.txt" in zf.namelist():
                    with zf.open("stop_times.txt") as f:
                        for row in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")):
                            tid = (row.get("trip_id") or "").strip()
                            if tid not in target_trips:
                                continue
                            sid = (row.get("stop_id") or "").strip()
                            base_name = stop_to_base.get(sid)
                            t_mins = _parse_gtfs_time_mins(row.get("departure_time") or row.get("arrival_time") or "")
                            if base_name and t_mins is not None:
                                try:
                                    seq = int(row.get("stop_sequence") or 0)
                                except ValueError:
                                    seq = 0
                                trip_stops[tid].append((seq, base_name, t_mins))

                for tid, seq_list in trip_stops.items():
                    seq_list.sort(key=lambda x: x[0])
                    # Index all hub stops inside this trip
                    hub_positions = [
                        (idx, name, tm)
                        for idx, (_, name, tm) in enumerate(seq_list)
                        if any(hk in name for keys in HUB_STATION_KEYS.values() for hk in keys)
                    ]
                    if not hub_positions:
                        continue
                    for _, orig_name, orig_t in seq_list:
                        for _, dest_name, dest_t in hub_positions:
                            if orig_name == dest_name:
                                continue
                            diff = abs(dest_t - orig_t)
                            if 1.5 <= diff <= 115.0:
                                if len(pair_durations[(orig_name, dest_name)]) < 20:
                                    pair_durations[(orig_name, dest_name)].append(diff)

    # Save compact stops lookup (filter to numeric/GTFS IDs and keep total compact)
    STOPS_LOOKUP_OUT.parent.mkdir(parents=True, exist_ok=True)
    compact_stops = {k: v for k, v in stops_lookup.items() if len(v) < 80}
    STOPS_LOOKUP_OUT.write_text(
        json.dumps(compact_stops, separators=(",", ":"), ensure_ascii=False),
        encoding="utf-8",
    )

    median_pair_mins: dict[tuple[str, str], float] = {}
    for pair, vals in pair_durations.items():
        svals = sorted(vals)
        # Use 35th percentile to reflect typical fast/semi-express scheduled peak trip
        idx = min(len(svals) - 1, max(0, int(0.35 * len(svals))))
        median_pair_mins[pair] = round(svals[idx], 1)

    return {
        "stops_count": len(compact_stops),
        "stops_lookup_path": str(STOPS_LOOKUP_OUT),
        "scheduled_pairs_count": len(median_pair_mins),
        "scheduled_pair_mins": median_pair_mins,
        "raw_files": raw_files,
    }
