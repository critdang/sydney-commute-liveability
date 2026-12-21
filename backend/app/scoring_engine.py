"""
Explainable Suburb Recommendation & Scoring Engine for Greater Sydney.

Combines:
1. NSW Fair Trading weekly median rents (by dwelling/bedroom selection)
2. Real ML delay-adjusted commute times to chosen employment hub (using trained GBDT model)
3. Transit punctuality & transfer friction
4. ABS Census & urban liveability composite (walkability, green space, amenities, safety)

Produces exact additive SHAP-style feature attributions relative to the 56-suburb Sydney
baseline mean so every recommendation transparently explains WHY it ranked Top 5.
"""

from __future__ import annotations

from typing import Any

from backend.app.shap_inference import predict_transit_delay

WEATHER_PRESETS = {
    "clear": {"rainfall_mm": 0.0, "wind_kmh": 14.0, "temp_c": 22.0, "incidents": 0, "label": "Clear Sydney Day"},
    "rain": {"rainfall_mm": 6.5, "wind_kmh": 24.0, "temp_c": 19.0, "incidents": 0, "label": "Steady Rain (6.5 mm/hr)"},
    "heavy_rain": {"rainfall_mm": 18.0, "wind_kmh": 34.0, "temp_c": 17.5, "incidents": 1, "label": "Heavy Rain + Signal Fault"},
    "storm": {"rainfall_mm": 28.0, "wind_kmh": 46.0, "temp_c": 16.5, "incidents": 2, "label": "Severe Storm Disruption"},
}


def _select_rent(suburb: dict[str, Any], bedrooms: int) -> int:
    if bedrooms == 1:
        return int(suburb["median_rent_1br_unit"])
    if bedrooms >= 3:
        return int(suburb["median_rent_3br_house"])
    return int(suburb["median_rent_2br_unit"])


def score_and_recommend_suburbs(
    suburbs: list[dict[str, Any]],
    commutes: list[dict[str, Any]],
    lines_by_code: dict[str, dict[str, Any]],
    workplace: dict[str, Any],
    weekly_budget_aud: float,
    bedrooms: int = 2,
    departure_hour: int = 8,
    weather_scenario: str = "clear",
    weight_budget: float = 0.32,
    weight_commute: float = 0.30,
    weight_reliability: float = 0.20,
    weight_liveability: float = 0.18,
    annual_salary_aud: float | None = None,
) -> dict[str, Any]:
    # Normalize user preference weights to sum to 1.0
    total_w = max(0.01, weight_budget + weight_commute + weight_reliability + weight_liveability)
    w_budget = weight_budget / total_w
    w_commute = weight_commute / total_w
    w_reliab = weight_reliability / total_w
    w_live = weight_liveability / total_w

    weather = WEATHER_PRESETS.get(weather_scenario, WEATHER_PRESETS["clear"])
    commute_by_suburb = {c["suburb_slug"]: c for c in commutes}

    # Pre-compute ML delay prediction per line once (12 fast calls instead of 56)
    line_ml_predictions: dict[str, dict[str, Any]] = {}
    for code, lmeta in lines_by_code.items():
        line_ml_predictions[code] = predict_transit_delay(
            line_meta=lmeta,
            hour_of_day=departure_hour,
            day_of_week=2,  # Typical mid-week peak (Wed)
            is_public_holiday=False,
            rainfall_mm=weather["rainfall_mm"],
            wind_kmh=weather["wind_kmh"],
            temp_c=weather["temp_c"],
            recent_incidents=weather["incidents"],
            include_shap=False,
        )

    evaluated: list[dict[str, Any]] = []
    for s in suburbs:
        c = commute_by_suburb.get(s["suburb_slug"])
        if not c:
            continue

        rent = _select_rent(s, bedrooms)
        line_code = c["primary_line"]
        line_meta = lines_by_code.get(line_code, next(iter(lines_by_code.values())))
        ml_pred = line_ml_predictions[line_code]

        transfers = int(c["transfers"])
        scheduled_mins = float(c["scheduled_mins"])
        # Combine ML predicted line delay with transfer risk
        predicted_delay = round(float(ml_pred["expected_delay_mins"]) + transfers * 1.1, 1)
        p90_delay = round(float(ml_pred["p90_delay_mins"]) + transfers * 2.1, 1)
        effective_mins = round(scheduled_mins + predicted_delay, 1)
        on_time_pct = round(max(45.0, min(99.2, float(ml_pred["on_time_prob_pct"]) - transfers * 3.2)), 1)

        # 1. Budget Fit Sub-score (0–100)
        # Rewards staying under budget with strong savings headroom, smoothly penalizes over-budget
        diff_ratio = (weekly_budget_aud - rent) / max(200.0, weekly_budget_aud)
        if rent <= weekly_budget_aud:
            budget_sub = min(100.0, 74.0 + diff_ratio * 95.0)
        else:
            over_pct = (rent - weekly_budget_aud) / max(150.0, weekly_budget_aud)
            budget_sub = max(5.0, 70.0 - over_pct * 175.0)

        # 2. Delay-Adjusted Commute Speed Sub-score (0–100)
        commute_sub = max(8.0, min(100.0, 100.0 - (effective_mins - 10.0) * 1.55))

        # 3. Rail Reliability & Transfer Sub-score (0–100)
        reliability_sub = max(
            10.0,
            min(100.0, ((on_time_pct - 55.0) / 44.0) * 100.0 - transfers * 8.0),
        )

        # 4. Liveability & Amenities Sub-score (0–100)
        live_idx = float(s["liveability_index"])
        liveability_sub = max(15.0, min(100.0, ((live_idx - 65.0) / 28.0) * 100.0))

        # Weighted components (sum = match_score)
        c_budget = w_budget * budget_sub
        c_commute = w_commute * commute_sub
        c_reliab = w_reliab * reliability_sub
        c_live = w_live * liveability_sub
        match_score = round(c_budget + c_commute + c_reliab + c_live, 1)

        rent_share_pct = (
            round((rent * 52.0 / annual_salary_aud) * 100.0, 1)
            if annual_salary_aud and annual_salary_aud > 0
            else None
        )

        evaluated.append({
            "suburb_slug": s["suburb_slug"],
            "suburb_name": s["suburb_name"],
            "postcode": s["postcode"],
            "region": s["region"],
            "lat": float(s["lat"]),
            "lng": float(s["lng"]),
            "nearest_station": s["nearest_station"],
            "primary_line": line_code,
            "line_name": line_meta["line_name"],
            "line_mode": line_meta["mode"],
            "line_color": line_meta["color_hex"],
            "secondary_lines": s.get("secondary_lines", []),
            "walk_to_station_mins": int(s["walk_to_station_mins"]),
            "weekly_rent_aud": rent,
            "within_budget": rent <= weekly_budget_aud,
            "budget_delta_aud": round(weekly_budget_aud - rent),
            "rent_share_of_salary_pct": rent_share_pct,
            "rent_yoy_pct": float(s["rent_yoy_pct"]),
            "transfers": transfers,
            "scheduled_commute_mins": scheduled_mins,
            "predicted_delay_mins": predicted_delay,
            "p90_delay_mins": p90_delay,
            "effective_commute_mins": effective_mins,
            "on_time_rate_pct": on_time_pct,
            "liveability_index": live_idx,
            "walkability_score": float(s["walkability_score"]),
            "green_space_score": float(s["green_space_score"]),
            "amenity_score": float(s["amenity_score"]),
            "safety_score": float(s["safety_score"]),
            "seifa_irsad": int(s["seifa_irsad"]),
            "commute_by_transit_pct": float(s["commute_by_transit_pct"]),
            "highlight_tag": s["highlight_tag"],
            "match_score": match_score,
            "_raw_components": {
                "budget": c_budget,
                "commute": c_commute,
                "reliability": c_reliab,
                "liveability": c_live,
            },
        })

    # Compute exact Sydney 56-suburb baseline means for additive SHAP explanation
    n = max(1, len(evaluated))
    mean_budget = sum(e["_raw_components"]["budget"] for e in evaluated) / n
    mean_commute = sum(e["_raw_components"]["commute"] for e in evaluated) / n
    mean_reliab = sum(e["_raw_components"]["reliability"] for e in evaluated) / n
    mean_live = sum(e["_raw_components"]["liveability"] for e in evaluated) / n
    baseline_score = round(mean_budget + mean_commute + mean_reliab + mean_live, 1)

    for e in evaluated:
        rc = e.pop("_raw_components")
        budget_phi = round(rc["budget"] - mean_budget, 2)
        commute_phi = round(rc["commute"] - mean_commute, 2)
        reliab_phi = round(rc["reliability"] - mean_reliab, 2)
        live_phi = round(rc["liveability"] - mean_live, 2)

        delta_txt = (
            f"${abs(e['budget_delta_aud'])}/wk under budget"
            if e["within_budget"]
            else f"${abs(e['budget_delta_aud'])}/wk over budget"
        )
        transfer_txt = "direct" if e["transfers"] == 0 else f"{e['transfers']} transfer(s)"

        e["baseline_score"] = baseline_score
        e["shap_breakdown"] = sorted(
            [
                {
                    "feature": "rent_affordability",
                    "label": "Rent vs. Budget Fit",
                    "feature_value": f"${e['weekly_rent_aud']}/wk ({delta_txt})",
                    "contribution": budget_phi,
                    "direction": "positive" if budget_phi >= 0 else "negative",
                },
                {
                    "feature": "effective_commute",
                    "label": "Delay-Adjusted Commute",
                    "feature_value": f"{e['effective_commute_mins']} min ({e['scheduled_commute_mins']}m + {e['predicted_delay_mins']}m delay)",
                    "contribution": commute_phi,
                    "direction": "positive" if commute_phi >= 0 else "negative",
                },
                {
                    "feature": "transit_reliability",
                    "label": "Line Punctuality & Directness",
                    "feature_value": f"{e['primary_line']} {e['on_time_rate_pct']}% on-time ({transfer_txt})",
                    "contribution": reliab_phi,
                    "direction": "positive" if reliab_phi >= 0 else "negative",
                },
                {
                    "feature": "urban_liveability",
                    "label": "Liveability & Amenities",
                    "feature_value": f"{e['liveability_index']}/100 (Walk {int(e['walkability_score'])}, Safe {int(e['safety_score'])})",
                    "contribution": live_phi,
                    "direction": "positive" if live_phi >= 0 else "negative",
                },
            ],
            key=lambda x: abs(x["contribution"]),
            reverse=True,
        )

    evaluated.sort(key=lambda x: x["match_score"], reverse=True)
    for rank, item in enumerate(evaluated, start=1):
        item["rank"] = rank

    # Prefer within-budget suburbs in Top 5 when at least 5 exist; otherwise show highest overall match
    in_budget = [e for e in evaluated if e["within_budget"]]
    top_5 = in_budget[:5] if len(in_budget) >= 5 else evaluated[:5]

    return {
        "workplace": workplace,
        "query_summary": {
            "weekly_budget_aud": weekly_budget_aud,
            "annual_salary_aud": annual_salary_aud,
            "bedrooms": bedrooms,
            "departure_hour": departure_hour,
            "weather_scenario": weather_scenario,
            "weather_label": weather["label"],
            "suburbs_within_budget": len(in_budget),
            "total_suburbs_evaluated": len(evaluated),
            "sydney_baseline_score": baseline_score,
            "normalized_weights": {
                "budget": round(w_budget, 2),
                "commute": round(w_commute, 2),
                "reliability": round(w_reliab, 2),
                "liveability": round(w_live, 2),
            },
        },
        "top_5": top_5,
        "all_suburbs": evaluated,
    }
