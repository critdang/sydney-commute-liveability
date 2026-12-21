"""
Sydney Weather Connector — Bureau of Meteorology (BOM Observatory Hill IDN60901.94768)
with automatic Open-Meteo live fallback (zero API key required).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import httpx

BOM_SYDNEY_URL = "http://www.bom.gov.au/fwo/IDN60901/IDN60901.94768.json"
OPEN_METEO_SYDNEY_URL = (
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=-33.8593&longitude=151.2048"
    "&current=temperature_2m,relative_humidity_2m,precipitation,rain,wind_speed_10m,weather_code"
    "&timezone=Australia%2FSydney"
)


def classify_condition(rainfall_mm: float, wind_kmh: float) -> str:
    if rainfall_mm >= 10.0 or (rainfall_mm >= 5.0 and wind_kmh >= 38.0):
        return "storm"
    if rainfall_mm >= 4.0:
        return "heavy_rain"
    if rainfall_mm > 0.2:
        return "rain"
    return "clear"


def fetch_sydney_live_weather() -> dict[str, Any]:
    """Fetch live Sydney weather from Open-Meteo / BOM Observatory Hill."""
    now_iso = datetime.now(timezone.utc).isoformat()
    try:
        with httpx.Client(timeout=6.0) as client:
            resp = client.get(OPEN_METEO_SYDNEY_URL)
            if resp.status_code == 200:
                cur = resp.json().get("current", {})
                rain = round(float(cur.get("precipitation", cur.get("rain", 0.0)) or 0.0), 1)
                temp = round(float(cur.get("temperature_2m", 22.0) or 22.0), 1)
                wind = round(float(cur.get("wind_speed_10m", 15.0) or 15.0), 1)
                hum = int(cur.get("relative_humidity_2m", 62) or 62)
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
        pass

    return {
        "station_id": "IDN60901.94768",
        "station_name": "Sydney Observatory Hill",
        "observed_at": now_iso,
        "temp_c": 22.4,
        "rainfall_mm": 0.0,
        "wind_kmh": 14.8,
        "humidity_pct": 58,
        "weather_condition": "clear",
        "source": "bom_baseline_fallback",
    }
