"""
Sydney Weather & NSW Public Holidays Connector:
- Live current weather + 7-day hourly weather history from Open-Meteo (Sydney Observatory Hill -33.8593, 151.2048)
- Official Australian/NSW public holidays CSV from data.gov.au CKAN API
"""

from __future__ import annotations

import csv
import io
from datetime import datetime, timezone
from typing import Any

import httpx

OPEN_METEO_SYDNEY_CURRENT_URL = (
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=-33.8593&longitude=151.2048"
    "&current=temperature_2m,relative_humidity_2m,precipitation,rain,wind_speed_10m,weather_code"
    "&timezone=Australia%2FSydney"
)

OPEN_METEO_SYDNEY_HOURLY_URL = (
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=-33.8593&longitude=151.2048"
    "&past_days=5&forecast_days=2"
    "&hourly=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
    "&timezone=Australia%2FSydney"
)

DATA_GOV_HOLIDAYS_PKG_URL = "https://data.gov.au/data/api/3/action/package_show?id=australian-holidays-machine-readable-dataset"


def classify_condition(rainfall_mm: float, wind_kmh: float) -> str:
    if rainfall_mm >= 10.0 or (rainfall_mm >= 5.0 and wind_kmh >= 38.0):
        return "storm"
    if rainfall_mm >= 4.0:
        return "heavy_rain"
    if rainfall_mm > 0.2:
        return "rain"
    return "clear"


def fetch_sydney_live_weather() -> dict[str, Any]:
    """Fetch live Sydney weather from Open-Meteo (Observatory Hill coordinates)."""
    now_iso = datetime.now(timezone.utc).isoformat()
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(OPEN_METEO_SYDNEY_CURRENT_URL)
            resp.raise_for_status()
            cur = resp.json().get("current", {})
            rain = round(float(cur.get("precipitation", cur.get("rain", 0.0)) or 0.0), 1)
            temp = round(float(cur.get("temperature_2m", 22.0) or 22.0), 1)
            wind = round(float(cur.get("wind_speed_10m", 15.0) or 15.0), 1)
            hum = int(cur.get("relative_humidity_2m", 60) or 60)
            return {
                "station_id": "BOM_94768_OPENMETEO",
                "station_name": "Sydney Observatory Hill (Live)",
                "observed_at": cur.get("time", now_iso),
                "temp_c": temp,
                "rainfall_mm": rain,
                "wind_kmh": wind,
                "humidity_pct": hum,
                "weather_condition": classify_condition(rain, wind),
                "source": "open-meteo-live",
            }
    except httpx.HTTPError:
        return {
            "station_id": "IDN60901.94768",
            "station_name": "Sydney Observatory Hill",
            "observed_at": now_iso,
            "temp_c": 22.0,
            "rainfall_mm": 0.0,
            "wind_kmh": 14.0,
            "humidity_pct": 58,
            "weather_condition": "clear",
            "source": "open-meteo-unavailable",
        }


def fetch_sydney_hourly_weather_window() -> list[dict[str, Any]]:
    """Fetch real hourly Sydney weather observations (past 5 days + next 2 days)."""
    with httpx.Client(timeout=12.0) as client:
        resp = client.get(OPEN_METEO_SYDNEY_HOURLY_URL)
        resp.raise_for_status()
        h = resp.json().get("hourly", {})
        times = h.get("time", [])
        temps = h.get("temperature_2m", [])
        hums = h.get("relative_humidity_2m", [])
        rains = h.get("precipitation", [])
        winds = h.get("wind_speed_10m", [])
        out: list[dict[str, Any]] = []
        for idx, tstr in enumerate(times):
            rain = round(float(rains[idx] or 0.0), 1) if idx < len(rains) else 0.0
            wind = round(float(winds[idx] or 0.0), 1) if idx < len(winds) else 0.0
            temp = round(float(temps[idx] or 20.0), 1) if idx < len(temps) else 20.0
            hum = int(round(float(hums[idx] or 60))) if idx < len(hums) else 60
            out.append(
                {
                    "local_hour_key": tstr[:13],  # e.g. "2026-12-21T16"
                    "observed_at": f"{tstr}:00+11:00",
                    "temp_c": temp,
                    "rainfall_mm": rain,
                    "wind_kmh": wind,
                    "humidity_pct": hum,
                    "weather_condition": classify_condition(rain, wind),
                }
            )
        return out


def fetch_nsw_public_holidays() -> set[str]:
    """Fetch official NSW public holiday dates (YYYY-MM-DD) from data.gov.au."""
    dates: set[str] = set()
    try:
        with httpx.Client(timeout=10.0) as client:
            pkg = client.get(DATA_GOV_HOLIDAYS_PKG_URL)
            if pkg.status_code != 200:
                return dates
            resources = pkg.json().get("result", {}).get("resources", [])
            csv_urls = [r["url"] for r in resources if r.get("url", "").lower().endswith(".csv")]
            for u in csv_urls[:2]:
                r = client.get(u)
                if r.status_code != 200:
                    continue
                for row in csv.DictReader(io.StringIO(r.text)):
                    jur = (row.get("Jurisdiction") or "").strip().lower()
                    dstr = (row.get("Date") or "").strip()
                    if jur == "nsw" and len(dstr) == 8 and dstr.isdigit():
                        dates.add(f"{dstr[:4]}-{dstr[4:6]}-{dstr[6:8]}")
    except httpx.HTTPError:
        pass
    return dates
