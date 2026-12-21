"""
Pure-Python GTFS-Realtime Protobuf Wire-Format Decoder for Transport for NSW (TfNSW).

Zero external C-extension dependencies (safe for Vercel Python Serverless Functions
alongside FastAPI/httpx/pydantic). Supports:
- Sydney Trains GTFS-RT v2  (/v2/gtfs/realtime/sydneytrains)
- Sydney Metro GTFS-RT v2   (/v2/gtfs/realtime/metro)
- Light Rail CBD & SE v1    (/v1/gtfs/realtime/lightrail/cbdandsoutheast)
- Light Rail Inner West v2  (/v2/gtfs/realtime/lightrail/innerwest)
- Sydney Buses GTFS-RT v1   (/v1/gtfs/realtime/buses)
- NSW Service Alerts v2     (/v2/gtfs/alerts/all)
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

SYD_TZ = ZoneInfo("Australia/Sydney")

TFNSW_RT_ENDPOINTS: dict[str, str] = {
    "sydneytrains": "https://api.transport.nsw.gov.au/v2/gtfs/realtime/sydneytrains",
    "metro": "https://api.transport.nsw.gov.au/v2/gtfs/realtime/metro",
    "lightrail_cbd": "https://api.transport.nsw.gov.au/v1/gtfs/realtime/lightrail/cbdandsoutheast",
    "lightrail_innerwest": "https://api.transport.nsw.gov.au/v2/gtfs/realtime/lightrail/innerwest",
    "buses": "https://api.transport.nsw.gov.au/v1/gtfs/realtime/buses",
}

TFNSW_ALERTS_ENDPOINT = "https://api.transport.nsw.gov.au/v2/gtfs/alerts/all"

# Verified against official TfNSW GTFS Schedule routes.txt
ROUTE_PREFIX_TO_LINE: dict[str, str] = {
    "NSN": "T1",
    "WST": "T1",
    "BMT": "T1",
    "IWL": "T2",
    "T3": "T3",
    "ESI": "T4",
    "SCO": "T4",
    "CMB": "T5",
    "OLY": "T7",
    "APS": "T8",
    "NTH": "T9",
    "CCN": "T9",
}

ALERT_EFFECT_LABELS: dict[int, str] = {
    1: "NO_SERVICE",
    2: "REDUCED_SERVICE",
    3: "SIGNIFICANT_DELAYS",
    4: "DETOUR",
    5: "ADDITIONAL_SERVICE",
    6: "MODIFIED_SERVICE",
    7: "OTHER_EFFECT",
    8: "UNKNOWN_EFFECT",
    9: "STOP_MOVED",
    10: "NO_EFFECT",
    11: "ACCESSIBILITY_ISSUE",
}

STOPS_LOOKUP_PATH = Path(__file__).resolve().parent / "model_artifacts" / "gtfs_stops_lookup.json"
_STOPS_LOOKUP: dict[str, str] | None = None


def normalize_tfnsw_api_key(raw: str | None = None) -> str:
    key = (raw if raw is not None else os.getenv("TFNSW_API_KEY", "")).strip()
    if key.lower().startswith("apikey "):
        key = key[7:].strip()
    return key


def get_stops_lookup() -> dict[str, str]:
    global _STOPS_LOOKUP
    if _STOPS_LOOKUP is None:
        if STOPS_LOOKUP_PATH.exists():
            try:
                _STOPS_LOOKUP = json.loads(STOPS_LOOKUP_PATH.read_text(encoding="utf-8"))
            except Exception:
                _STOPS_LOOKUP = {}
        else:
            _STOPS_LOOKUP = {}
    return _STOPS_LOOKUP


def read_varint(buf: bytes, pos: int, end: int) -> tuple[int, int]:
    res = 0
    shift = 0
    while pos < end:
        b = buf[pos]
        pos += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80):
            return res, pos
        shift += 7
    raise ValueError("Truncated protobuf varint")


def decode_fields(buf: bytes, start: int = 0, end: int | None = None) -> dict[int, list[Any]]:
    if end is None:
        end = len(buf)
    pos = start
    out: dict[int, list[Any]] = {}
    while pos < end:
        try:
            tag, pos = read_varint(buf, pos, end)
        except ValueError:
            break
        field_num = tag >> 3
        wire_type = tag & 0x07
        if field_num == 0:
            break
        if wire_type == 0:  # varint
            val, pos = read_varint(buf, pos, end)
        elif wire_type == 1:  # 64-bit
            if pos + 8 > end:
                break
            val = buf[pos : pos + 8]
            pos += 8
        elif wire_type == 2:  # length-delimited
            length, pos = read_varint(buf, pos, end)
            if pos + length > end:
                break
            val = buf[pos : pos + length]
            pos += length
        elif wire_type == 5:  # 32-bit
            if pos + 4 > end:
                break
            val = buf[pos : pos + 4]
            pos += 4
        else:
            break
        out.setdefault(field_num, []).append(val)
    return out


def signed_int32(val: int) -> int:
    if val >= (1 << 63):
        val -= 1 << 64
    elif (1 << 31) <= val < (1 << 32):
        val -= 1 << 32
    return int(val)


def map_route_to_line_code(route_id: str, feed_name: str = "") -> str:
    rid = (route_id or "").strip()
    upper = rid.upper()
    if feed_name == "metro" or upper.startswith("SMNW") or "M1" == upper or "_M1" in upper:
        return "M1"
    if feed_name == "lightrail_innerwest" or "IWLR" in upper or upper.endswith("_L1"):
        return "L1"
    if "_L2" in upper or upper == "L2":
        return "L2"
    if "_L3" in upper or upper == "L3":
        return "L3"
    if feed_name == "buses":
        return "BUS"

    prefix = upper.split("_")[0]
    if prefix in ROUTE_PREFIX_TO_LINE:
        return ROUTE_PREFIX_TO_LINE[prefix]

    # Bus route patterns seen in alerts/all (e.g. "2501_770", "4T.T.WT27")
    if feed_name == "alerts" and (prefix.isdigit() or prefix.startswith("4T") or "." in prefix):
        return "BUS"
    return ""


def _decode_text(raw: bytes | None) -> str:
    if not raw:
        return ""
    return raw.decode("utf-8", errors="ignore").replace("\xa0", " ").strip()


def _resolve_stop_name(stop_id: str, lookup: dict[str, str]) -> str:
    if not stop_id:
        return "Sydney Network Stop"
    if stop_id in lookup:
        return lookup[stop_id]
    # Try stripping platform suffix or leading zeros
    short = stop_id.lstrip("0")
    if short in lookup:
        return lookup[short]
    return f"Stop {stop_id}"


def decode_trip_updates(
    raw_bytes: bytes,
    feed_name: str,
    max_entities: int | None = None,
    max_stops_per_trip: int = 3,
    stops_lookup: dict[str, str] | None = None,
) -> tuple[int, list[dict[str, Any]]]:
    """
    Decode a GTFS-Realtime FeedMessage containing TripUpdate entities.
    Returns (feed_timestamp_unix, list_of_stop_time_delay_records).
    """
    if not raw_bytes:
        return int(datetime.now(timezone.utc).timestamp()), []

    lookup = stops_lookup if stops_lookup is not None else get_stops_lookup()
    top = decode_fields(raw_bytes)
    hdr = decode_fields(top[1][0]) if 1 in top else {}
    feed_ts = int(hdr.get(3, [int(datetime.now(timezone.utc).timestamp())])[0] or 0)
    if feed_ts <= 0:
        feed_ts = int(datetime.now(timezone.utc).timestamp())

    entities = top.get(2, [])
    if max_entities is not None:
        entities = entities[:max_entities]

    records: list[dict[str, Any]] = []
    for ent_bytes in entities:
        ent = decode_fields(ent_bytes)
        if 3 not in ent:
            continue
        tu = decode_fields(ent[3][0])
        trip = decode_fields(tu[1][0]) if 1 in tu else {}
        trip_id = _decode_text(trip.get(1, [b""])[0]) or _decode_text(ent.get(1, [b""])[0])
        route_id = _decode_text(trip.get(5, [b""])[0])
        sched_rel = int(trip.get(4, [0])[0])
        is_cancelled = sched_rel == 3

        line_code = map_route_to_line_code(route_id, feed_name)
        if not line_code:
            continue

        stu_list = tu.get(2, [])
        if max_stops_per_trip > 0:
            stu_list = stu_list[:max_stops_per_trip]

        for stu_bytes in stu_list:
            stu = decode_fields(stu_bytes)
            stop_id = _decode_text(stu.get(4, [b""])[0])
            # Prefer departure (field 3), fall back to arrival (field 2)
            ev_bytes = stu.get(3, stu.get(2, [None]))[0]
            if not ev_bytes and not is_cancelled:
                continue
            ev = decode_fields(ev_bytes) if ev_bytes else {}
            delay_sec = signed_int32(ev[1][0]) if 1 in ev else 0
            ev_ts = int(ev[2][0]) if 2 in ev else feed_ts
            if ev_ts <= 0:
                ev_ts = feed_ts

            dt_utc = datetime.fromtimestamp(ev_ts, tz=timezone.utc)
            dt_syd = dt_utc.astimezone(SYD_TZ)
            # Clamp extreme corrupt negative/early anomalies to 0 delay for punctuality stats
            clamped_delay_sec = max(0, min(7200, delay_sec))

            records.append(
                {
                    "trip_id": trip_id or f"{feed_name}_{ev_ts}",
                    "route_id": route_id or feed_name,
                    "line_code": line_code,
                    "stop_id": stop_id or "200060",
                    "stop_name": _resolve_stop_name(stop_id, lookup),
                    "direction_id": 0,
                    "scheduled_departure": dt_utc.isoformat(),
                    "event_ts": ev_ts,
                    "sydney_hour": dt_syd.hour,
                    "sydney_dow": dt_syd.weekday(),
                    "sydney_date": dt_syd.date().isoformat(),
                    "delay_seconds": clamped_delay_sec,
                    "delay_mins": round(clamped_delay_sec / 60.0, 2),
                    "is_cancelled": is_cancelled,
                    "source_feed": f"tfnsw_live_{feed_name}",
                }
            )

    return feed_ts, records


def decode_service_alerts(raw_bytes: bytes, max_alerts: int = 200) -> tuple[int, list[dict[str, Any]]]:
    """
    Decode GTFS-Realtime FeedMessage containing Alert entities.
    Returns (feed_timestamp_unix, list_of_alert_dicts).
    """
    if not raw_bytes:
        return int(datetime.now(timezone.utc).timestamp()), []

    top = decode_fields(raw_bytes)
    hdr = decode_fields(top[1][0]) if 1 in top else {}
    feed_ts = int(hdr.get(3, [int(datetime.now(timezone.utc).timestamp())])[0] or 0)
    entities = top.get(2, [])

    alerts: list[dict[str, Any]] = []
    for ent_bytes in entities:
        ent = decode_fields(ent_bytes)
        if 5 not in ent:
            continue
        alert_id = _decode_text(ent.get(1, [b""])[0]) or f"alert_{len(alerts)}"
        al = decode_fields(ent[5][0])
        effect_code = int(al.get(7, [8])[0])
        effect_label = ALERT_EFFECT_LABELS.get(effect_code, "OTHER_EFFECT")

        header_text = ""
        if 10 in al:
            ts = decode_fields(al[10][0])
            for tr_b in ts.get(1, []):
                tr = decode_fields(tr_b)
                txt = _decode_text(tr.get(1, [b""])[0])
                if txt:
                    header_text = txt
                    break
        if not header_text:
            continue

        route_ids: list[str] = []
        matched_line = ""
        for ie_b in al.get(5, []):
            ie = decode_fields(ie_b)
            rid = _decode_text(ie.get(2, [b""])[0])
            if rid and rid not in route_ids:
                route_ids.append(rid)
                if not matched_line:
                    candidate = map_route_to_line_code(rid, "alerts")
                    if candidate and candidate != "BUS":
                        matched_line = candidate
                    elif candidate == "BUS" and not matched_line:
                        matched_line = "BUS"

        alerts.append(
            {
                "alert_id": alert_id,
                "line_code": matched_line or "NETWORK",
                "route_ids": route_ids[:12],
                "header_text": header_text[:320],
                "effect": effect_label,
            }
        )
        if len(alerts) >= max_alerts:
            break

    return feed_ts, alerts
