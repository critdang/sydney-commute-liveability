"""
Live Transport for NSW (TfNSW) Open Data GTFS-Realtime v2/v1 Connector.

Fetches real live protobuf feeds for:
- Sydney Trains (T1–T9)
- Sydney Metro (M1)
- Light Rail CBD & SE (L2, L3) [v1]
- Light Rail Inner West (L1) [v2]
- Sydney Metropolitan Buses (BUS) [v1]
- NSW Active Service Alerts [v2]

No synthetic or random delay generation.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

from backend.app.gtfs_rt_decoder import (
    TFNSW_ALERTS_ENDPOINT,
    TFNSW_RT_ENDPOINTS,
    decode_service_alerts,
    decode_trip_updates,
    normalize_tfnsw_api_key,
)


def fetch_tfnsw_gtfs_rt(
    api_key: str | None = None,
    include_buses: bool = True,
    max_bus_entities: int = 2500,
    max_stops_per_trip: int = 6,
    save_raw_dir: str | None = None,
) -> dict[str, Any]:
    """Fetch & decode real live TfNSW GTFS-Realtime trip updates and service alerts."""
    key = normalize_tfnsw_api_key(api_key)
    if not key:
        raise RuntimeError(
            "TFNSW_API_KEY is not configured. Set TFNSW_API_KEY to stream real TfNSW GTFS-Realtime data."
        )

    headers = {
        "Authorization": f"apikey {key}",
        "Accept": "application/x-google-protobuf, application/octet-stream",
    }

    all_updates: list[dict[str, Any]] = []
    feed_stats: dict[str, dict[str, Any]] = {}
    raw_saved: list[dict[str, Any]] = []
    latest_feed_ts = 0

    with httpx.Client(timeout=25.0) as client:
        for feed_name, url in TFNSW_RT_ENDPOINTS.items():
            if feed_name == "buses" and not include_buses:
                continue
            resp = client.get(url, headers=headers)
            resp.raise_for_status()
            raw_bytes = resp.content
            if save_raw_dir:
                from pathlib import Path

                out_dir = Path(save_raw_dir)
                out_dir.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
                pb_path = out_dir / f"tfnsw_{feed_name}_{stamp}.pb"
                pb_path.write_bytes(raw_bytes)
                raw_saved.append({"feed": feed_name, "path": str(pb_path), "size_bytes": len(raw_bytes)})

            cap = max_bus_entities if feed_name == "buses" else None
            feed_ts, rows = decode_trip_updates(
                raw_bytes,
                feed_name=feed_name,
                max_entities=cap,
                max_stops_per_trip=max_stops_per_trip if feed_name != "buses" else 12,
            )
            latest_feed_ts = max(latest_feed_ts, feed_ts)
            all_updates.extend(rows)
            feed_stats[feed_name] = {
                "bytes": len(raw_bytes),
                "feed_ts": feed_ts,
                "observations": len(rows),
                "delayed_5m": sum(1 for r in rows if r["delay_mins"] >= 5.0),
            }

        # Fetch live service alerts
        alerts_resp = client.get(TFNSW_ALERTS_ENDPOINT, headers=headers)
        alerts_resp.raise_for_status()
        alerts_raw = alerts_resp.content
        alerts_ts, alerts = decode_service_alerts(alerts_raw, max_alerts=250)
        latest_feed_ts = max(latest_feed_ts, alerts_ts)

        if save_raw_dir:
            from pathlib import Path

            stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            al_path = Path(save_raw_dir) / f"tfnsw_alerts_{stamp}.pb"
            al_path.write_bytes(alerts_raw)
            raw_saved.append({"feed": "alerts", "path": str(al_path), "size_bytes": len(alerts_raw)})

    return {
        "source_mode": "tfnsw_gtfs_rt_live",
        "feed_timestamp": latest_feed_ts,
        "feed_timestamp_iso": datetime.fromtimestamp(latest_feed_ts, tz=timezone.utc).isoformat()
        if latest_feed_ts
        else datetime.now(timezone.utc).isoformat(),
        "trip_updates": all_updates,
        "alerts": alerts,
        "feed_stats": feed_stats,
        "raw_saved": raw_saved,
    }
