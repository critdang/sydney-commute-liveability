"""
Comprehensive Greater Sydney Workplace & Destination Directory + Dynamic Commute Builder.

Allows users to search ANY major Sydney suburb, employment hub, university, hospital,
or industrial precinct (e.g., Cabramatta, Liverpool, Bankstown, Fairfield, Campbelltown,
Blacktown, Penrith, Parramatta, Westmead, UNSW, USYD, UTS, Brookvale, Manly, etc.)
and dynamically computes delay-adjusted rail/metro/light-rail/bus commute estimates
from all 56 scored suburbs using live line telemetry from Supabase.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

ALL_SYDNEY_SUBURBS_PATH = Path(__file__).resolve().parent / "model_artifacts" / "sydney_all_suburbs.json"
_ALL_SYDNEY_CACHE: list[dict[str, Any]] | None = None


def _load_all_sydney_suburbs() -> list[dict[str, Any]]:
    global _ALL_SYDNEY_CACHE
    if _ALL_SYDNEY_CACHE is None:
        if ALL_SYDNEY_SUBURBS_PATH.exists():
            try:
                _ALL_SYDNEY_CACHE = json.loads(ALL_SYDNEY_SUBURBS_PATH.read_text(encoding="utf-8"))
            except Exception:
                _ALL_SYDNEY_CACHE = []
        else:
            _ALL_SYDNEY_CACHE = []
    return _ALL_SYDNEY_CACHE

# Curated Greater Sydney employment hubs, town centres, industrial parks, hospitals & universities.
# Merged dynamically with all 56 Supabase suburbs and all 825 Greater Sydney suburbs from sydney_all_suburbs.json.
EXTRA_SYDNEY_HUBS: list[dict[str, Any]] = [
    # South West & Western Sydney
    {"workplace_id": "cabramatta", "workplace_name": "Cabramatta", "hub_station": "Cabramatta Station", "postcode": "2166", "region": "South West", "lat": -33.8944, "lng": 150.9372, "sector_focus": "Retail, Food & South-West Hub", "lines": ["T2", "T3", "T5"], "is_featured": False},
    {"workplace_id": "fairfield", "workplace_name": "Fairfield", "hub_station": "Fairfield Station", "postcode": "2165", "region": "South West", "lat": -33.8705, "lng": 150.9562, "sector_focus": "Commercial, Health & Logistics", "lines": ["T2", "T5"], "is_featured": False},
    {"workplace_id": "canley-vale", "workplace_name": "Canley Vale", "hub_station": "Canley Vale Station", "postcode": "2166", "region": "South West", "lat": -33.8866, "lng": 150.9436, "sector_focus": "Local Retail & Rail Corridor", "lines": ["T2", "T5"], "is_featured": False},
    {"workplace_id": "bankstown", "workplace_name": "Bankstown", "hub_station": "Bankstown Station / Metro Interchange", "postcode": "2200", "region": "South West", "lat": -33.9173, "lng": 151.0345, "sector_focus": "Aerotropolis Gateway, Aviation & Health", "lines": ["M1", "T3"], "is_featured": False},
    {"workplace_id": "campsie", "workplace_name": "Campsie", "hub_station": "Campsie Station", "postcode": "2194", "region": "Inner South West", "lat": -33.9102, "lng": 151.1031, "sector_focus": "Canterbury Health & Civic Hub", "lines": ["M1", "T3"], "is_featured": False},
    {"workplace_id": "lakemba", "workplace_name": "Lakemba", "hub_station": "Lakemba Station", "postcode": "2195", "region": "Inner South West", "lat": -33.9203, "lng": 151.0757, "sector_focus": "Retail & Metro Corridor", "lines": ["M1", "T3"], "is_featured": False},
    {"workplace_id": "campbelltown", "workplace_name": "Campbelltown", "hub_station": "Campbelltown Station", "postcode": "2560", "region": "Macarthur", "lat": -34.0650, "lng": 150.8142, "sector_focus": "Hospital, WSU Campus & Regional Hub", "lines": ["T8"], "is_featured": False},
    {"workplace_id": "leppington", "workplace_name": "Leppington", "hub_station": "Leppington Station", "postcode": "2179", "region": "South West", "lat": -33.9565, "lng": 150.8087, "sector_focus": "Western Sydney Airport Corridor", "lines": ["T2", "T5"], "is_featured": False},
    {"workplace_id": "edmondson-park", "workplace_name": "Edmondson Park", "hub_station": "Edmondson Park Station", "postcode": "2174", "region": "South West", "lat": -33.9647, "lng": 150.8587, "sector_focus": "Ed.Square Retail & Town Centre", "lines": ["T2", "T5"], "is_featured": False},
    {"workplace_id": "moorebank", "workplace_name": "Moorebank", "hub_station": "Liverpool / Holsworthy Bus", "postcode": "2170", "region": "South West", "lat": -33.9369, "lng": 150.9469, "sector_focus": "Intermodal Logistics & Defence", "lines": ["T2", "T3", "T5", "T8"], "is_featured": False},
    {"workplace_id": "wetherill-park", "workplace_name": "Wetherill Park", "hub_station": "Fairfield / T-Way Bus", "postcode": "2164", "region": "Western Sydney", "lat": -33.8520, "lng": 150.9032, "sector_focus": "Major Industrial & Manufacturing Precinct", "lines": ["T2", "T5", "BUS"], "is_featured": False},
    {"workplace_id": "eastern-creek", "workplace_name": "Eastern Creek", "hub_station": "Rooty Hill / Blacktown Bus", "postcode": "2766", "region": "Western Sydney", "lat": -33.8039, "lng": 150.8524, "sector_focus": "Logistics, Warehousing & Motorsport", "lines": ["T1", "BUS"], "is_featured": False},
    {"workplace_id": "st-marys", "workplace_name": "St Marys", "hub_station": "St Marys Interchange", "postcode": "2760", "region": "Outer West", "lat": -33.7623, "lng": 150.7747, "sector_focus": "Western Sydney Metro Airport Interchange", "lines": ["T1"], "is_featured": False},
    {"workplace_id": "mount-druitt", "workplace_name": "Mount Druitt", "hub_station": "Mount Druitt Station", "postcode": "2770", "region": "Western Sydney", "lat": -33.7690, "lng": 150.8203, "sector_focus": "Westfield Hub & Health Services", "lines": ["T1"], "is_featured": False},
    {"workplace_id": "seven-hills", "workplace_name": "Seven Hills", "hub_station": "Seven Hills Station", "postcode": "2147", "region": "Western Sydney", "lat": -33.7747, "lng": 150.9354, "sector_focus": "Commercial & Express Rail Interchange", "lines": ["T1", "T5"], "is_featured": False},
    {"workplace_id": "merrylands", "workplace_name": "Merrylands", "hub_station": "Merrylands Station", "postcode": "2160", "region": "Western Sydney", "lat": -33.8364, "lng": 150.9922, "sector_focus": "Stockland Retail & West Hub", "lines": ["T2", "T5"], "is_featured": False},
    {"workplace_id": "granville", "workplace_name": "Granville", "hub_station": "Granville Junction", "postcode": "2142", "region": "Western Sydney", "lat": -33.8330, "lng": 151.0117, "sector_focus": "TAFE, Rail Junction & Trades", "lines": ["T1", "T2"], "is_featured": False},
    {"workplace_id": "chester-hill", "workplace_name": "Chester Hill", "hub_station": "Chester Hill Station", "postcode": "2162", "region": "South West", "lat": -33.8809, "lng": 150.9974, "sector_focus": "Suburban Retail & Logistics", "lines": ["T3"], "is_featured": False},
    # Inner City, Universities & Hospitals
    {"workplace_id": "ultimo-uts", "workplace_name": "Ultimo (UTS / Darling Square)", "hub_station": "Central Station / Paddy's Market LR", "postcode": "2007", "region": "Inner City", "lat": -33.8832, "lng": 151.2005, "sector_focus": "University Tech, Media (ABC) & Startups", "lines": ["T1", "T2", "T4", "M1", "L1"], "is_featured": False},
    {"workplace_id": "camperdown-usyd", "workplace_name": "Camperdown (USYD / RPA Hospital)", "hub_station": "Redfern / Newtown Station", "postcode": "2050", "region": "Inner West", "lat": -33.8886, "lng": 151.1873, "sector_focus": "University Research & Major Teaching Hospital", "lines": ["T1", "T2", "T4", "T8", "T9"], "is_featured": False},
    {"workplace_id": "unsw-kensington", "workplace_name": "UNSW Sydney (Kensington)", "hub_station": "UNSW High Street L2 / Anzac Parade L3", "postcode": "2052", "region": "Eastern Suburbs", "lat": -33.9173, "lng": 151.2313, "sector_focus": "University Research, AI & Engineering", "lines": ["L2", "L3"], "is_featured": False},
    {"workplace_id": "alexandria", "workplace_name": "Alexandria / Green Square", "hub_station": "Green Square Station", "postcode": "2015", "region": "Inner South", "lat": -33.9082, "lng": 151.1997, "sector_focus": "Design Studios, Showrooms & Tech Lofts", "lines": ["T8", "M1"], "is_featured": False},
    {"workplace_id": "botany", "workplace_name": "Botany / Port Botany", "hub_station": "Mascot / Express Bus", "postcode": "2019", "region": "Eastern Suburbs", "lat": -33.9465, "lng": 151.1965, "sector_focus": "Port Freight, Customs & Manufacturing", "lines": ["T8", "BUS"], "is_featured": False},
    # North & Northern Beaches
    {"workplace_id": "brookvale", "workplace_name": "Brookvale (Northern Beaches)", "hub_station": "B-Line Brookvale", "postcode": "2100", "region": "Northern Beaches", "lat": -33.7628, "lng": 151.2695, "sector_focus": "Warringah Mall, Breweries & B-Line Hub", "lines": ["BUS"], "is_featured": False},
    {"workplace_id": "manly", "workplace_name": "Manly", "hub_station": "Manly Wharf Ferry / B-Line", "postcode": "2095", "region": "Northern Beaches", "lat": -33.7969, "lng": 151.2877, "sector_focus": "Hospitality, Tourism & Coastal Offices", "lines": ["BUS"], "is_featured": False},
    {"workplace_id": "dee-why", "workplace_name": "Dee Why", "hub_station": "B-Line Dee Why", "postcode": "2099", "region": "Northern Beaches", "lat": -33.7523, "lng": 151.2870, "sector_focus": "Northern Beaches Commercial & Town Centre", "lines": ["BUS"], "is_featured": False},
    {"workplace_id": "frenchs-forest", "workplace_name": "Frenchs Forest", "hub_station": "Northern Beaches Hospital Bus", "postcode": "2086", "region": "Northern Beaches", "lat": -33.7510, "lng": 151.2356, "sector_focus": "Hospital, MedTech & Corporate Park", "lines": ["BUS"], "is_featured": False},
    {"workplace_id": "bella-vista", "workplace_name": "Bella Vista", "hub_station": "Bella Vista Metro", "postcode": "2153", "region": "Hills District", "lat": -33.7302, "lng": 150.9445, "sector_focus": "Norwest Business Park & Corporate HQ", "lines": ["M1"], "is_featured": False},
    # South & St George / Shire
    {"workplace_id": "miranda", "workplace_name": "Miranda", "hub_station": "Miranda Station", "postcode": "2228", "region": "Sutherland Shire", "lat": -34.0357, "lng": 151.1023, "sector_focus": "Westfield Shire & Health Precinct", "lines": ["T4"], "is_featured": False},
    {"workplace_id": "caringbah", "workplace_name": "Caringbah", "hub_station": "Caringbah Station", "postcode": "2229", "region": "Sutherland Shire", "lat": -34.0419, "lng": 151.1232, "sector_focus": "Sutherland Hospital & Commercial", "lines": ["T4"], "is_featured": False},
    {"workplace_id": "campsie-canterbury", "workplace_name": "Canterbury", "hub_station": "Canterbury Station", "postcode": "2193", "region": "Inner South West", "lat": -33.9125, "lng": 151.1191, "sector_focus": "Metro Bankstown Corridor", "lines": ["M1", "T3"], "is_featured": False},
]

FEATURED_IDS = {
    "barangaroo",
    "sydney-cbd",
    "parramatta",
    "macquarie-park",
    "north-sydney",
    "chatswood",
    "sydney-airport",
    "liverpool",
    "cabramatta",
}

MODE_SPEED_KMH = {"Metro": 52.0, "Train": 44.0, "Light Rail": 23.0, "Bus": 26.0}
EXPRESS_SUBURBS = {
    "parramatta", "strathfield", "burwood", "ashfield", "hurstville",
    "sutherland", "blacktown", "penrith", "hornsby", "gordon",
    "epping", "revesby", "lidcombe", "wolli-creek", "chatswood",
}


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def build_unified_workplace_catalog(
    db_workplaces: list[dict[str, Any]],
    suburbs: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Combine precomputed Supabase hubs, curated Sydney precincts, and all 56 suburbs."""
    catalog: dict[str, dict[str, Any]] = {}

    for w in db_workplaces:
        wid = w["workplace_id"]
        sub_match = next((s for s in suburbs if s["suburb_slug"] == wid), None)
        catalog[wid] = {
            "workplace_id": wid,
            "workplace_name": w["workplace_name"],
            "hub_station": w["hub_station"],
            "postcode": sub_match["postcode"] if sub_match else ("2000" if wid in {"sydney-cbd", "barangaroo"} else ""),
            "region": sub_match["region"] if sub_match else "Sydney Metro",
            "lat": float(w["lat"]),
            "lng": float(w["lng"]),
            "sector_focus": w.get("sector_focus", "Major Employment Hub"),
            "lines": (
                [sub_match["primary_line"], *sub_match.get("secondary_lines", [])]
                if sub_match
                else (["M1", "T1", "T2", "T4", "T8", "T9"] if wid in {"sydney-cbd", "barangaroo"} else ["T1"])
            ),
            "is_featured": wid in FEATURED_IDS,
            "is_precomputed": True,
        }

    for extra in EXTRA_SYDNEY_HUBS:
        wid = extra["workplace_id"]
        if wid not in catalog:
            catalog[wid] = {**extra, "is_precomputed": False}

    for s in suburbs:
        wid = s["suburb_slug"]
        if wid not in catalog:
            lines = [s["primary_line"], *s.get("secondary_lines", [])]
            catalog[wid] = {
                "workplace_id": wid,
                "workplace_name": s["suburb_name"],
                "hub_station": s["nearest_station"],
                "postcode": s["postcode"],
                "region": s["region"],
                "lat": float(s["lat"]),
                "lng": float(s["lng"]),
                "sector_focus": s.get("highlight_tag", "Sydney Suburb"),
                "lines": lines,
                "is_featured": wid in FEATURED_IDS,
                "is_precomputed": False,
            }

    for ext in _load_all_sydney_suburbs():
        wid = ext["workplace_id"]
        if wid not in catalog:
            catalog[wid] = {
                **ext,
                "is_featured": wid in FEATURED_IDS,
                "is_precomputed": False,
            }

    return sorted(
        catalog.values(),
        key=lambda item: (0 if item.get("is_featured") else 1, item["workplace_name"]),
    )


def search_workplaces(
    catalog: list[dict[str, Any]],
    query: str = "",
    limit: int = 25,
) -> list[dict[str, Any]]:
    q = (query or "").strip().lower()
    if not q:
        return catalog[:limit]

    scored: list[tuple[int, dict[str, Any]]] = []
    for item in catalog:
        name = item["workplace_name"].lower()
        station = item.get("hub_station", "").lower()
        pc = str(item.get("postcode", "")).lower()
        region = item.get("region", "").lower()
        sector = item.get("sector_focus", "").lower()

        rank = 99
        if name == q or pc == q:
            rank = 0
        elif name.startswith(q):
            rank = 1
        elif q in name:
            rank = 2
        elif station.startswith(q) or q in station:
            rank = 3
        elif q in pc or q in region or q in sector:
            rank = 4

        if rank < 99:
            scored.append((rank, item))

    scored.sort(key=lambda pair: (pair[0], 0 if pair[1].get("is_featured") else 1, pair[1]["workplace_name"]))
    return [item for _, item in scored[:limit]]


def compute_dynamic_commutes(
    suburbs: list[dict[str, Any]],
    lines_by_code: dict[str, dict[str, Any]],
    workplace: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Dynamically compute realistic door-to-door commute estimates from all 56 suburbs
    to any searched Sydney workplace/suburb using live Supabase transit_lines telemetry.
    """
    target_lines = set(workplace.get("lines") or [])
    wp_id = workplace["workplace_id"]
    wp_lat = float(workplace["lat"])
    wp_lng = float(workplace["lng"])

    commutes: list[dict[str, Any]] = []
    for s in suburbs:
        sub_lines = [s["primary_line"], *s.get("secondary_lines", [])]
        shared = [ln for ln in sub_lines if ln in target_lines and ln in lines_by_code]

        if s["suburb_slug"] == wp_id:
            chosen_line = s["primary_line"]
            transfers = 0
            scheduled_mins = float(max(6, int(s["walk_to_station_mins"]) + 2))
        else:
            dist_km = _haversine_km(float(s["lat"]), float(s["lng"]), wp_lat, wp_lng)
            if dist_km < 1.2:
                chosen_line = s["primary_line"]
                transfers = 0
                scheduled_mins = round(max(6.0, dist_km * 12.0), 1)
            elif shared:
                # Prefer M1 Metro when direct, otherwise first shared rail/light rail line
                if "M1" in shared:
                    chosen_line = "M1"
                else:
                    chosen_line = shared[0]
                transfers = 0
                lm = lines_by_code.get(chosen_line, next(iter(lines_by_code.values())))
                spd = MODE_SPEED_KMH.get(lm["mode"], 44.0)
                if s["suburb_slug"] in EXPRESS_SUBURBS and lm["mode"] == "Train":
                    spd *= 1.15
                wait_m = min(6.0, float(lm["peak_headway_mins"]) * 0.5)
                in_vehicle = (dist_km * 1.22 / spd) * 60.0
                scheduled_mins = round(
                    max(8.0, float(s["walk_to_station_mins"]) + wait_m + in_vehicle + 4.5), 1
                )
            else:
                chosen_line = s["primary_line"] if s["primary_line"] in lines_by_code else next(iter(lines_by_code))
                transfers = 2 if dist_km > 24.0 else 1
                lm = lines_by_code[chosen_line]
                spd = MODE_SPEED_KMH.get(lm["mode"], 44.0)
                wait_m = min(6.0, float(lm["peak_headway_mins"]) * 0.5)
                in_vehicle = (dist_km * 1.28 / spd) * 60.0
                scheduled_mins = round(
                    max(12.0, float(s["walk_to_station_mins"]) + wait_m + in_vehicle + transfers * 7.5 + 5.0),
                    1,
                )

        lm = lines_by_code.get(chosen_line, next(iter(lines_by_code.values())))
        avg_delay = round(float(lm["avg_peak_delay_mins"]) + transfers * 0.85, 2)
        p90_delay = round(avg_delay * 2.1 + 0.5, 1)
        rain_extra = round(max(0.2, avg_delay * (float(lm["rain_delay_multiplier"]) - 1.0)), 1)
        on_time = round(max(50.0, min(100.0, float(lm["base_on_time_pct"]) - transfers * 2.2)), 2)

        commutes.append(
            {
                "suburb_slug": s["suburb_slug"],
                "workplace_id": wp_id,
                "primary_line": chosen_line,
                "transfers": transfers,
                "scheduled_mins": scheduled_mins,
                "avg_peak_delay_mins": avg_delay,
                "p90_delay_mins": p90_delay,
                "rain_extra_delay_mins": rain_extra,
                "on_time_rate_pct": on_time,
                "effective_commute_mins": round(scheduled_mins + avg_delay, 1),
            }
        )

    return commutes
