-- Register trained GBDT delay models and exact test evaluation metrics
INSERT INTO gold.ml_model_registry (model_name, model_version, algorithm, target_variable, training_rows, metrics, feature_importances, is_active)
VALUES
(
    'sydney_delay_minutes_gbdt',
    '1.0.0',
    'GradientBoostingRegressor (scikit-learn, 65 trees, depth 4)',
    'delay_mins',
    10000,
    '{"mae_mins": 1.872, "rmse_mins": 2.802, "r2_score": 0.6411, "test_samples": 2000, "p90_residual_mins": 2.894}'::jsonb,
    '[{"feature": "recent_incidents", "label": "Active Corridor Incidents", "importance": 0.3843}, {"feature": "rainfall_mm", "label": "BOM Rainfall Intensity (mm/hr)", "importance": 0.2312}, {"feature": "line_rain_sensitivity", "label": "Line Rain Vulnerability", "importance": 0.1095}, {"feature": "is_pm_peak", "label": "PM Peak Window (16:00\u201318:59)", "importance": 0.0736}, {"feature": "is_am_peak", "label": "AM Peak Window (07:00\u201309:59)", "importance": 0.0688}, {"feature": "line_base_delay", "label": "Line Baseline Congestion", "importance": 0.0665}, {"feature": "is_weekend_or_holiday", "label": "Weekend / NSW Public Holiday", "importance": 0.0224}, {"feature": "is_metro", "label": "Sydney Metro Automation", "importance": 0.0214}, {"feature": "hour_of_day", "label": "Time of Day (Hour)", "importance": 0.0099}, {"feature": "wind_kmh", "label": "Wind Speed (km/h)", "importance": 0.0083}, {"feature": "temp_c", "label": "Ambient Temperature (\u00b0C)", "importance": 0.0043}, {"feature": "is_light_rail", "label": "Light Rail Street-Running", "importance": 0.0}]'::jsonb,
    TRUE
),
(
    'sydney_delay_5m_prob_gbdt',
    '1.0.0',
    'GradientBoostingClassifier (scikit-learn, 65 trees, depth 4)',
    'is_delayed_5m (>=5m TfNSW threshold)',
    10000,
    '{"roc_auc": 0.9135, "accuracy": 0.8345, "f1_score": 0.7812, "brier_score": 0.1143, "test_samples": 2000}'::jsonb,
    '[{"feature": "recent_incidents", "label": "Active Corridor Incidents", "importance": 0.3187}, {"feature": "rainfall_mm", "label": "BOM Rainfall Intensity (mm/hr)", "importance": 0.2339}, {"feature": "line_rain_sensitivity", "label": "Line Rain Vulnerability", "importance": 0.1047}, {"feature": "is_pm_peak", "label": "PM Peak Window (16:00\u201318:59)", "importance": 0.1029}, {"feature": "line_base_delay", "label": "Line Baseline Congestion", "importance": 0.1015}, {"feature": "is_am_peak", "label": "AM Peak Window (07:00\u201309:59)", "importance": 0.0848}, {"feature": "hour_of_day", "label": "Time of Day (Hour)", "importance": 0.014}, {"feature": "is_metro", "label": "Sydney Metro Automation", "importance": 0.0135}, {"feature": "is_weekend_or_holiday", "label": "Weekend / NSW Public Holiday", "importance": 0.0111}, {"feature": "wind_kmh", "label": "Wind Speed (km/h)", "importance": 0.0083}, {"feature": "temp_c", "label": "Ambient Temperature (\u00b0C)", "importance": 0.0062}, {"feature": "is_light_rail", "label": "Light Rail Street-Running", "importance": 0.0004}]'::jsonb,
    TRUE
)
ON CONFLICT (model_name) DO UPDATE SET
    model_version = EXCLUDED.model_version,
    metrics = EXCLUDED.metrics,
    feature_importances = EXCLUDED.feature_importances,
    training_rows = EXCLUDED.training_rows,
    trained_at = NOW();
