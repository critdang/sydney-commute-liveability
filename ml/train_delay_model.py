"""
Trains real scikit-learn Gradient Boosted Decision Tree (GBDT) models on
100% REAL Transport for NSW GTFS-Realtime streamed stop-time observations
joined with real Open-Meteo/BOM Sydney hourly weather and live service alerts
(`ml/data/transit_delays_real_stream.csv`).

Exports:
- backend/app/model_artifacts/delay_model.json (exact serialized tree ensembles
  for pure-Python exact TreeSHAP inference on Vercel Serverless Functions)
- supabase/migrations/004_seed_ml_registry.sql (persists real test metrics to gold.ml_model_registry)
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    f1_score,
    mean_absolute_error,
    r2_score,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import train_test_split

from data_pipeline.sydney_reference_data import TRANSIT_LINES

ROOT = Path(__file__).resolve().parent.parent
LINES_BY_CODE = {l["line_code"]: l for l in TRANSIT_LINES}

FEATURE_SPEC = [
    ("line_base_delay", "Line Baseline Delay (Live)"),
    ("line_rain_sensitivity", "Line Rain Vulnerability"),
    ("is_metro", "Sydney Metro Automation"),
    ("is_light_rail", "Light Rail Street-Running"),
    ("is_bus", "Sydney Bus Street Traffic"),
    ("hour_of_day", "Time of Day (Hour)"),
    ("is_am_peak", "AM Peak Window (07:00–09:59)"),
    ("is_pm_peak", "PM Peak Window (16:00–18:59)"),
    ("is_weekend_or_holiday", "Weekend / NSW Public Holiday"),
    ("rainfall_mm", "BOM Rainfall Intensity (mm/hr)"),
    ("wind_kmh", "Wind Speed (km/h)"),
    ("temp_c", "Ambient Temperature (°C)"),
    ("recent_incidents", "Active TfNSW Service Alerts"),
]
FEATURE_NAMES = [f[0] for f in FEATURE_SPEC]


def build_feature_matrix(df: pd.DataFrame, live_line_stats: dict[str, float]) -> pd.DataFrame:
    out = pd.DataFrame(index=df.index)
    out["line_base_delay"] = df["line_code"].map(
        lambda c: live_line_stats.get(c, LINES_BY_CODE[c]["avg_peak_delay_mins"])
    ).astype(float)
    out["line_rain_sensitivity"] = df["line_code"].map(lambda c: LINES_BY_CODE[c]["rain_delay_multiplier"]).astype(float)
    out["is_metro"] = (df["mode"] == "Metro").astype(float)
    out["is_light_rail"] = (df["mode"] == "Light Rail").astype(float)
    out["is_bus"] = (df["mode"] == "Bus").astype(float)
    out["hour_of_day"] = df["hour_of_day"].astype(float)
    is_wkday = (df["day_of_week"] < 5) & (df["is_public_holiday"] == 0)
    out["is_am_peak"] = (is_wkday & df["hour_of_day"].isin([7, 8, 9])).astype(float)
    out["is_pm_peak"] = (is_wkday & df["hour_of_day"].isin([16, 17, 18])).astype(float)
    out["is_weekend_or_holiday"] = ((df["day_of_week"] >= 5) | (df["is_public_holiday"] == 1)).astype(float)
    out["rainfall_mm"] = df["rainfall_mm"].astype(float)
    out["wind_kmh"] = df["wind_kmh"].astype(float)
    out["temp_c"] = df["temp_c"].astype(float)
    out["recent_incidents"] = df["recent_incidents"].astype(float)
    return out[FEATURE_NAMES]


def serialize_gbdt_trees(model) -> dict:
    """Serialize sklearn GradientBoosting trees into compact JSON arrays for exact pure-Python TreeSHAP."""
    trees = []
    for est_arr in model.estimators_:
        t = est_arr[0].tree_
        trees.append(
            {
                "children_left": t.children_left.tolist(),
                "children_right": t.children_right.tolist(),
                "feature": t.feature.tolist(),
                "threshold": [round(float(x), 6) for x in t.threshold.tolist()],
                "value": [round(float(v[0][0]), 6) for v in t.value],
                "weight": [round(float(w), 4) for w in t.weighted_n_node_samples.tolist()],
            }
        )

    if hasattr(model.init_, "constant_"):
        init_val = float(np.ravel(model.init_.constant_)[0])
    else:
        p = float(np.ravel(model.init_.class_prior_)[1])
        p = max(1e-6, min(1.0 - 1e-6, p))
        init_val = math.log(p / (1.0 - p))

    return {
        "init_value": round(init_val, 6),
        "learning_rate": float(model.learning_rate),
        "n_estimators": len(trees),
        "trees": trees,
    }


def main() -> None:
    csv_path = ROOT / "ml" / "data" / "transit_delays_real_stream.csv"
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Missing real stream dataset at {csv_path}. Run data_pipeline/build_real_medallion.py first."
        )

    df = pd.read_csv(csv_path)
    df = df[df["line_code"].isin(LINES_BY_CODE)].copy()
    live_line_stats = df.groupby("line_code")["delay_mins"].mean().to_dict()

    X = build_feature_matrix(df, live_line_stats)
    y_reg = df["delay_mins"].astype(float).values
    y_cls = df["is_delayed_5m"].astype(int).values

    print(
        f"Training on {len(df):,} REAL TfNSW GTFS-RT observations | "
        f"delayed>=5m positives: {int(y_cls.sum()):,} ({100.0 * y_cls.mean():.2f}%)"
    )

    strat = y_cls if (y_cls.sum() >= 5 and (len(y_cls) - y_cls.sum()) >= 5) else None
    X_train, X_test, y_reg_train, y_reg_test, y_cls_train, y_cls_test = train_test_split(
        X, y_reg, y_cls, test_size=0.2, random_state=42, stratify=strat
    )

    # 1. Delay Minutes Regressor
    reg = GradientBoostingRegressor(
        n_estimators=65,
        max_depth=4,
        learning_rate=0.08,
        subsample=0.85,
        min_samples_leaf=18,
        random_state=42,
    )
    reg.fit(X_train, y_reg_train)
    reg_preds = np.clip(reg.predict(X_test), 0.0, None)
    reg_metrics = {
        "mae_mins": round(float(mean_absolute_error(y_reg_test, reg_preds)), 3),
        "rmse_mins": round(float(root_mean_squared_error(y_reg_test, reg_preds)), 3),
        "r2_score": round(float(r2_score(y_reg_test, reg_preds)), 4),
        "test_samples": int(len(y_reg_test)),
    }
    residuals = y_reg_test - reg_preds
    p90_residual = round(max(0.5, float(np.percentile(residuals, 90))), 3)
    reg_metrics["p90_residual_mins"] = p90_residual

    # 2. Delay >= 5 Min Probability Classifier (TfNSW punctuality threshold)
    clf = GradientBoostingClassifier(
        n_estimators=65,
        max_depth=4,
        learning_rate=0.08,
        subsample=0.85,
        min_samples_leaf=18,
        random_state=42,
    )
    clf.fit(X_train, y_cls_train)
    clf_probs = clf.predict_proba(X_test)[:, 1]
    clf_preds = (clf_probs >= 0.5).astype(int)
    clf_metrics = {
        "roc_auc": round(float(roc_auc_score(y_cls_test, clf_probs)), 4),
        "accuracy": round(float(accuracy_score(y_cls_test, clf_preds)), 4),
        "f1_score": round(float(f1_score(y_cls_test, clf_preds, zero_division=0)), 4),
        "brier_score": round(float(brier_score_loss(y_cls_test, clf_probs)), 4),
        "test_samples": int(len(y_cls_test)),
    }

    reg_importances = [
        {"feature": name, "label": label, "importance": round(float(imp), 4)}
        for (name, label), imp in sorted(
            zip(FEATURE_SPEC, reg.feature_importances_), key=lambda x: x[1], reverse=True
        )
    ]
    clf_importances = [
        {"feature": name, "label": label, "importance": round(float(imp), 4)}
        for (name, label), imp in sorted(
            zip(FEATURE_SPEC, clf.feature_importances_), key=lambda x: x[1], reverse=True
        )
    ]

    trained_at = datetime.now(timezone.utc).isoformat()
    artifact = {
        "version": "2.0.0-real-stream",
        "data_source": "tfnsw_gtfs_rt_live_stream",
        "trained_at": trained_at,
        "training_rows": int(len(df)),
        "features": [{"name": n, "label": l} for n, l in FEATURE_SPEC],
        "p90_residual_mins": p90_residual,
        "regressor": {
            "algorithm": "GradientBoostingRegressor (scikit-learn, real GTFS-RT)",
            "metrics": reg_metrics,
            "feature_importances": reg_importances,
            "model": serialize_gbdt_trees(reg),
        },
        "classifier": {
            "algorithm": "GradientBoostingClassifier (scikit-learn, real GTFS-RT)",
            "metrics": clf_metrics,
            "feature_importances": clf_importances,
            "model": serialize_gbdt_trees(clf),
        },
    }

    out_path = ROOT / "backend" / "app" / "model_artifacts" / "delay_model.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(artifact, separators=(",", ":")), encoding="utf-8")

    # Update Supabase ML registry SQL migration
    mig_path = ROOT / "supabase" / "migrations" / "004_seed_ml_registry.sql"
    reg_m_json = json.dumps(reg_metrics).replace("'", "''")
    reg_i_json = json.dumps(reg_importances).replace("'", "''")
    clf_m_json = json.dumps(clf_metrics).replace("'", "''")
    clf_i_json = json.dumps(clf_importances).replace("'", "''")

    sql = f"""-- Register trained GBDT delay models trained on 100% REAL TfNSW GTFS-RT streamed observations
INSERT INTO gold.ml_model_registry (model_name, model_version, algorithm, target_variable, training_rows, metrics, feature_importances, is_active)
VALUES
(
    'sydney_delay_minutes_gbdt',
    '2.0.0-real-stream',
    'GradientBoostingRegressor (scikit-learn, 65 trees, depth 4, real GTFS-RT)',
    'delay_mins',
    {len(df)},
    '{reg_m_json}'::jsonb,
    '{reg_i_json}'::jsonb,
    TRUE
),
(
    'sydney_delay_5m_prob_gbdt',
    '2.0.0-real-stream',
    'GradientBoostingClassifier (scikit-learn, 65 trees, depth 4, real GTFS-RT)',
    'is_delayed_5m (>=5m TfNSW threshold)',
    {len(df)},
    '{clf_m_json}'::jsonb,
    '{clf_i_json}'::jsonb,
    TRUE
)
ON CONFLICT (model_name) DO UPDATE SET
    model_version = EXCLUDED.model_version,
    algorithm = EXCLUDED.algorithm,
    metrics = EXCLUDED.metrics,
    feature_importances = EXCLUDED.feature_importances,
    training_rows = EXCLUDED.training_rows,
    trained_at = NOW();
"""
    mig_path.write_text(sql, encoding="utf-8")

    print("Trained REAL-STREAM GBDT models successfully!")
    print("Regressor metrics:", reg_metrics)
    print("Classifier metrics:", clf_metrics)
    print(f"Serialized artifact size: {out_path.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
