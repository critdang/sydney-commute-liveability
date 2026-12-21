"""
Pure-Python exact Gradient Boosted Decision Tree (GBDT) inference &
exact Lundberg-Lee TreeSHAP attribution engine.

Loads `model_artifacts/delay_model.json` exported by `ml/train_delay_model.py`
so Vercel Serverless Functions stay ultra-lightweight (~15 MB) while executing
the exact scikit-learn-trained tree ensembles with exact additive TreeSHAP values:
    base_value + sum(shap_values) == model_prediction
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

ARTIFACT_PATH = Path(__file__).resolve().parent / "model_artifacts" / "delay_model.json"
_MODEL_ARTIFACT: dict[str, Any] | None = None


def get_model_artifact() -> dict[str, Any]:
    global _MODEL_ARTIFACT
    if _MODEL_ARTIFACT is None:
        _MODEL_ARTIFACT = json.loads(ARTIFACT_PATH.read_text(encoding="utf-8"))
    return _MODEL_ARTIFACT


def _eval_tree(tree: dict[str, Any], x: list[float]) -> float:
    node = 0
    left = tree["children_left"]
    right = tree["children_right"]
    feat = tree["feature"]
    thresh = tree["threshold"]
    val = tree["value"]
    while left[node] != -1:
        if x[feat[node]] <= thresh[node]:
            node = left[node]
        else:
            node = right[node]
    return val[node]


def _extend_path(
    path: list[tuple[int, float, float, float]],
    pz: float,
    po: float,
    pi: int,
) -> list[tuple[int, float, float, float]]:
    """Lundberg et al. (2020) TreeSHAP EXTEND routine."""
    m = len(path)
    out = [(f, z, o, w) for (f, z, o, w) in path]
    out.append((pi, pz, po, 1.0 if m == 0 else 0.0))
    for i in range(m - 1, -1, -1):
        f_next, z_next, o_next, w_next = out[i + 1]
        f_cur, z_cur, o_cur, w_cur = out[i]
        out[i + 1] = (f_next, z_next, o_next, w_next + po * w_cur * (i + 1) / (m + 1))
        out[i] = (f_cur, z_cur, o_cur, pz * w_cur * (m - i) / (m + 1))
    return out


def _unwind_path(
    path: list[tuple[int, float, float, float]],
    idx: int,
) -> list[tuple[int, float, float, float]]:
    """Lundberg et al. (2020) TreeSHAP UNWIND routine."""
    m = len(path) - 1
    _, pz, po, _ = path[idx]
    out = [(f, z, o, w) for (f, z, o, w) in path[:m]]
    n = path[m][3]
    if po != 0.0:
        for j in range(m - 1, -1, -1):
            t = out[j][3]
            f_j, z_j, o_j, _ = out[j]
            out[j] = (f_j, z_j, o_j, n * (m + 1) / ((j + 1) * po))
            n = t - out[j][3] * pz * (m - j) / (m + 1)
    else:
        for j in range(m - 1, -1, -1):
            f_j, z_j, o_j, w_j = out[j]
            out[j] = (f_j, z_j, o_j, (w_j * (m + 1)) / (pz * (m - j)))
    for j in range(idx, m):
        f_n, z_n, o_n, _ = path[j + 1]
        out[j] = (f_n, z_n, o_n, out[j][3])
    return out


def _unwound_path_sum(path: list[tuple[int, float, float, float]], idx: int) -> float:
    """Compute sum of weights after unwinding feature at idx."""
    m = len(path) - 1
    _, pz, po, _ = path[idx]
    total = 0.0
    n = path[m][3]
    if po != 0.0:
        for j in range(m - 1, -1, -1):
            tmp = n / ((j + 1) * po)
            total += tmp * (m + 1)
            n = path[j][3] - tmp * pz * (m - j)
    else:
        for j in range(m - 1, -1, -1):
            total += (path[j][3] * (m + 1)) / (pz * (m - j))
    return total


def _tree_shap_single(tree: dict[str, Any], x: list[float], n_features: int) -> list[float]:
    """Exact TreeSHAP for a single regression tree (expected value = tree['value'][0])."""
    phi = [0.0] * n_features
    left = tree["children_left"]
    right = tree["children_right"]
    feat = tree["feature"]
    thresh = tree["threshold"]
    val = tree["value"]
    weight = tree["weight"]

    def recurse(node: int, path: list[tuple[int, float, float, float]], pz: float, po: float, pi: int) -> None:
        m_path = _extend_path(path, pz, po, pi)
        if left[node] == -1:
            leaf_val = val[node]
            for i in range(1, len(m_path)):
                w_sum = _unwound_path_sum(m_path, i)
                f_i, z_i, o_i, _ = m_path[i]
                phi[f_i] += w_sum * (o_i - z_i) * leaf_val
            return

        d = feat[node]
        hot = left[node] if x[d] <= thresh[node] else right[node]
        cold = right[node] if hot == left[node] else left[node]

        iz = 1.0
        io = 1.0
        prev_idx = -1
        for i in range(1, len(m_path)):
            if m_path[i][0] == d:
                prev_idx = i
                break
        if prev_idx != -1:
            iz = m_path[prev_idx][1]
            io = m_path[prev_idx][2]
            m_path = _unwind_path(m_path, prev_idx)

        w_node = max(weight[node], 1e-9)
        recurse(hot, m_path, iz * (weight[hot] / w_node), io, d)
        recurse(cold, m_path, iz * (weight[cold] / w_node), 0.0, d)

    recurse(0, [], 1.0, 1.0, -1)
    return phi


def predict_gbdt_with_shap(
    ensemble: dict[str, Any],
    x: list[float],
    n_features: int,
) -> tuple[float, float, list[float]]:
    """
    Returns (raw_prediction, expected_base_value, exact_shap_values).
    Satisfies: expected_base_value + sum(exact_shap_values) == raw_prediction.
    """
    lr = ensemble["learning_rate"]
    init_val = ensemble["init_value"]
    trees = ensemble["trees"]

    raw_pred = init_val
    base_val = init_val
    total_shap = [0.0] * n_features

    for tree in trees:
        raw_pred += lr * _eval_tree(tree, x)
        # Tree root value is the weighted expected prediction of this tree on training set
        base_val += lr * tree["value"][0]
        tree_phi = _tree_shap_single(tree, x, n_features)
        for i in range(n_features):
            total_shap[i] += lr * tree_phi[i]

    return raw_pred, base_val, total_shap


def build_feature_vector(
    line_meta: dict[str, Any],
    hour_of_day: int,
    day_of_week: int,
    is_public_holiday: bool,
    rainfall_mm: float,
    wind_kmh: float,
    temp_c: float,
    recent_incidents: int,
) -> list[float]:
    is_wkday = (day_of_week < 5) and (not is_public_holiday)
    return [
        float(line_meta["avg_peak_delay_mins"]),
        float(line_meta["rain_delay_multiplier"]),
        1.0 if line_meta["mode"] == "Metro" else 0.0,
        1.0 if line_meta["mode"] == "Light Rail" else 0.0,
        1.0 if line_meta["mode"] == "Bus" else 0.0,
        float(hour_of_day),
        1.0 if (is_wkday and hour_of_day in (7, 8, 9)) else 0.0,
        1.0 if (is_wkday and hour_of_day in (16, 17, 18)) else 0.0,
        1.0 if (day_of_week >= 5 or is_public_holiday) else 0.0,
        float(rainfall_mm),
        float(wind_kmh),
        float(temp_c),
        float(recent_incidents),
    ]


def predict_transit_delay(
    line_meta: dict[str, Any],
    hour_of_day: int,
    day_of_week: int = 1,
    is_public_holiday: bool = False,
    rainfall_mm: float = 0.0,
    wind_kmh: float = 15.0,
    temp_c: float = 22.0,
    recent_incidents: int = 0,
    include_shap: bool = True,
) -> dict[str, Any]:
    artifact = get_model_artifact()
    features_meta = artifact["features"]
    n_features = len(features_meta)
    x = build_feature_vector(
        line_meta=line_meta,
        hour_of_day=hour_of_day,
        day_of_week=day_of_week,
        is_public_holiday=is_public_holiday,
        rainfall_mm=rainfall_mm,
        wind_kmh=wind_kmh,
        temp_c=temp_c,
        recent_incidents=recent_incidents,
    )

    reg_ensemble = artifact["regressor"]["model"]
    clf_ensemble = artifact["classifier"]["model"]

    if include_shap:
        raw_mins, base_mins, shap_mins = predict_gbdt_with_shap(reg_ensemble, x, n_features)
    else:
        lr = reg_ensemble["learning_rate"]
        raw_mins = reg_ensemble["init_value"] + sum(lr * _eval_tree(t, x) for t in reg_ensemble["trees"])
        base_mins = reg_ensemble["init_value"]
        shap_mins = [0.0] * n_features

    lr_c = clf_ensemble["learning_rate"]
    raw_logit = clf_ensemble["init_value"] + sum(lr_c * _eval_tree(t, x) for t in clf_ensemble["trees"])
    delay_prob = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, raw_logit))))

    expected_mins = round(max(0.05, raw_mins), 2)
    p90_mins = round(max(expected_mins + 0.5, expected_mins + artifact.get("p90_residual_mins", 1.8)), 1)
    delay_prob_pct = round(delay_prob * 100.0, 1)

    if delay_prob_pct >= 55 or expected_mins >= 6.0:
        risk_tier = "Severe"
    elif delay_prob_pct >= 30 or expected_mins >= 3.5:
        risk_tier = "High"
    elif delay_prob_pct >= 12 or expected_mins >= 1.5:
        risk_tier = "Moderate"
    else:
        risk_tier = "Low"

    day_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    readable_values = [
        f"{line_meta['line_code']} ({line_meta['avg_peak_delay_mins']}m base)",
        f"{line_meta['rain_delay_multiplier']}x sensitivity",
        "Automated Metro" if line_meta["mode"] == "Metro" else "Non-Metro",
        "Light Rail" if line_meta["mode"] == "Light Rail" else "Non-Light Rail",
        "Sydney Bus" if line_meta["mode"] == "Bus" else "Rail/Metro/LR",
        f"{hour_of_day:02d}:00",
        "Yes (AM Peak)" if x[6] > 0.5 else "No",
        "Yes (PM Peak)" if x[7] > 0.5 else "No",
        "Holiday / Weekend" if x[8] > 0.5 else f"Weekday ({day_names[day_of_week % 7]})",
        f"{rainfall_mm:.1f} mm/hr",
        f"{wind_kmh:.0f} km/h",
        f"{temp_c:.1f} °C",
        f"{recent_incidents} active" if recent_incidents > 0 else "None",
    ]

    shap_breakdown = []
    if include_shap:
        for idx, meta in enumerate(features_meta):
            contrib = round(shap_mins[idx], 3)
            if abs(contrib) >= 0.02:
                shap_breakdown.append({
                    "feature": meta["name"],
                    "label": meta["label"],
                    "feature_value": readable_values[idx],
                    "contribution": contrib,
                    "direction": "increases_delay" if contrib > 0 else "reduces_delay",
                })
        shap_breakdown.sort(key=lambda item: abs(item["contribution"]), reverse=True)

    return {
        "line_code": line_meta["line_code"],
        "line_name": line_meta["line_name"],
        "mode": line_meta["mode"],
        "color_hex": line_meta["color_hex"],
        "expected_delay_mins": expected_mins,
        "p90_delay_mins": p90_mins,
        "delay_prob_pct": delay_prob_pct,
        "on_time_prob_pct": round(100.0 - delay_prob_pct, 1),
        "risk_tier": risk_tier,
        "base_delay_mins": round(base_mins, 2),
        "shap_breakdown": shap_breakdown[:8],
        "model_version": artifact["version"],
    }
