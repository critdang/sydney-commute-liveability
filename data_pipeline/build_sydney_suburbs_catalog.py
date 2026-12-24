"""
Generates `backend/app/model_artifacts/sydney_all_suburbs.json` containing ALL real
Greater Sydney suburbs (Delivery Areas only, excluding PO Boxes/LVR codes) from
Matthew Proctor's open Australian Postcodes dataset (CC BY 4.0) enriched with:
- Official postcode, SA3/SA4 region name, precise lat/lng
- Nearest rail/metro/light-rail station & inferred TfNSW transit lines

Compact JSON (~80 KB) so Vercel Python Serverless loads all Sydney suburbs
in milliseconds with zero external API latency.
"""

from __future__ import annotations

import csv
import io
import json
import math
import re
import urllib.request
from pathlib import Path
from typing import Any

from data_pipeline.sydney_reference_data import get_suburb_dicts

ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "backend" / "app" / "model_artifacts" / "sydney_all_suburbs.json"
SOURCE_URL = "https://raw.githubusercontent.com/matthewproctor/australianpostcodes/master/australian_postcodes.csv"


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.strip().lower()).strip("-")


def _clean_region(sa4_name: str, sa3_name: str) -> str:
    if sa3_name:
        return sa3_name.replace("Sydney - ", "").strip()
    if sa4_name:
        return sa4_name.replace("Sydney - ", "").strip()
    return "Greater Sydney"


def main() -> None:
    req = urllib.request.Request(SOURCE_URL, headers={"User-Agent": "SydneyCommuteIntelligence/2.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw_text = resp.read().decode("utf-8-sig", errors="ignore")

    reader = csv.DictReader(io.StringIO(raw_text))
    ref_suburbs = get_suburb_dicts()

    seen_names: set[str] = set()
    all_suburbs: list[dict[str, Any]] = []

    for row in reader:
        if (row.get("state") or "").strip().upper() != "NSW":
            continue
        row_type = (row.get("type") or "").strip().lower()
        if row_type and "delivery" not in row_type:
            continue

        sa4 = (row.get("sa4name") or "").strip()
        sa3 = (row.get("sa3name") or "").strip()
        pc = (row.get("postcode") or "").strip().zfill(4)
        if not pc.isdigit() or len(pc) != 4:
            continue
        # Exclude LVR / PO Box postcode ranges (e.g. 1000-1999)
        pc_num = int(pc)
        if pc_num < 2000 or pc_num > 2799:
            continue

        lat_s = row.get("Lat_precise") or row.get("lat") or ""
        lng_s = row.get("Long_precise") or row.get("long") or ""
        if not lat_s or not lng_s:
            continue
        try:
            lat, lng = float(lat_s), float(lng_s)
        except ValueError:
            continue

        # Must belong to Greater Sydney SA4 (or sit squarely inside Sydney metro bbox)
        is_sydney_sa4 = "sydney" in sa4.lower()
        in_bbox = -34.14 <= lat <= -33.56 and 150.58 <= lng <= 151.35
        if not (is_sydney_sa4 and in_bbox):
            continue

        locality = (row.get("locality") or "").strip()
        if not locality or "unincorporated" in locality.lower():
            continue
        # Fix common title-case quirks
        pretty_name = locality.title().replace("Nsw", "NSW").replace(" Of ", " of ").replace(" The ", " the ")
        key = pretty_name.lower()
        if key in seen_names:
            continue
        seen_names.add(key)

        # Infer nearest transit station & lines from our 56 known Sydney rail/metro/LR hubs
        nearest = min(ref_suburbs, key=lambda s: _haversine_km(lat, lng, float(s["lat"]), float(s["lng"])))
        dist_km = _haversine_km(lat, lng, float(nearest["lat"]), float(nearest["lng"]))
        if dist_km <= 3.5:
            lines = [nearest["primary_line"], *nearest.get("secondary_lines", [])][:4]
            hub_station = nearest["nearest_station"]
        else:
            # Outer suburb served by feeder bus + nearest rail interchange
            lines = [nearest["primary_line"], "BUS"]
            hub_station = f"Bus to {nearest['nearest_station'].split('/')[0].strip()}"

        all_suburbs.append(
            {
                "workplace_id": _slugify(pretty_name),
                "workplace_name": pretty_name,
                "hub_station": hub_station,
                "postcode": pc,
                "region": _clean_region(sa4, sa3),
                "lat": round(lat, 4),
                "lng": round(lng, 4),
                "sector_focus": f"{_clean_region(sa4, sa3)} · Postcode {pc}",
                "lines": lines,
            }
        )

    all_suburbs.sort(key=lambda x: x["workplace_name"])
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(all_suburbs, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"Generated {len(all_suburbs)} real Greater Sydney suburbs -> {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)")
    sample_check = [s["workplace_name"] for s in all_suburbs if s["workplace_name"] in {"Cabramatta", "Liverpool", "Bossley Park", "Wakeley", "Vaucluse", "Kellyville", "Box Hill", "Abbotsford", "Double Bay", "Manly", "Bondi Beach"}]
    print("Spot check:", sample_check)


if __name__ == "__main__":
    main()
