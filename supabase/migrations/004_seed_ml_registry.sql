-- Register trained GBDT delay models trained on 100% REAL TfNSW GTFS-RT streamed observations
INSERT INTO gold.ml_model_registry (model_name, model_version, algorithm, target_variable, training_rows, metrics, feature_importances, is_active)
VALUES
(
    'sydney_delay_minutes_gbdt',
    '2.0.0-real-stream',
    'GradientBoostingRegressor (scikit-learn, 65 trees, depth 4, real GTFS-RT)',
    'delay_mins',
    21344,
    '{"mae_mins": 1.527, "rmse_mins": 2.701, "r2_score": 0.0595, "test_samples": 4269, "p90_residual_mins": 2.36}'::jsonb,
    '[{"feature": "line_base_delay", "label": "Line Baseline Delay (Live)", "importance": 0.5624}, {"feature": "temp_c", "label": "Ambient Temperature (\u00b0C)", "importance": 0.3398}, {"feature": "wind_kmh", "label": "Wind Speed (km/h)", "importance": 0.0422}, {"feature": "hour_of_day", "label": "Time of Day (Hour)", "importance": 0.0213}, {"feature": "is_pm_peak", "label": "PM Peak Window (16:00\u201318:59)", "importance": 0.0132}, {"feature": "line_rain_sensitivity", "label": "Line Rain Vulnerability", "importance": 0.0083}, {"feature": "recent_incidents", "label": "Active TfNSW Service Alerts", "importance": 0.0071}, {"feature": "is_light_rail", "label": "Light Rail Street-Running", "importance": 0.0032}, {"feature": "is_bus", "label": "Sydney Bus Street Traffic", "importance": 0.0026}, {"feature": "is_am_peak", "label": "AM Peak Window (07:00\u201309:59)", "importance": 0.0}, {"feature": "is_metro", "label": "Sydney Metro Automation", "importance": 0.0}, {"feature": "is_weekend_or_holiday", "label": "Weekend / NSW Public Holiday", "importance": 0.0}, {"feature": "rainfall_mm", "label": "BOM Rainfall Intensity (mm/hr)", "importance": 0.0}]'::jsonb,
    TRUE
),
(
    'sydney_delay_5m_prob_gbdt',
    '2.0.0-real-stream',
    'GradientBoostingClassifier (scikit-learn, 65 trees, depth 4, real GTFS-RT)',
    'is_delayed_5m (>=5m TfNSW threshold)',
    21344,
    '{"roc_auc": 0.6815, "accuracy": 0.9161, "f1_score": 0.0, "brier_score": 0.0729, "test_samples": 4269}'::jsonb,
    '[{"feature": "line_base_delay", "label": "Line Baseline Delay (Live)", "importance": 0.4509}, {"feature": "temp_c", "label": "Ambient Temperature (\u00b0C)", "importance": 0.1957}, {"feature": "recent_incidents", "label": "Active TfNSW Service Alerts", "importance": 0.1646}, {"feature": "hour_of_day", "label": "Time of Day (Hour)", "importance": 0.108}, {"feature": "wind_kmh", "label": "Wind Speed (km/h)", "importance": 0.0276}, {"feature": "is_light_rail", "label": "Light Rail Street-Running", "importance": 0.0209}, {"feature": "line_rain_sensitivity", "label": "Line Rain Vulnerability", "importance": 0.0196}, {"feature": "is_bus", "label": "Sydney Bus Street Traffic", "importance": 0.0106}, {"feature": "is_pm_peak", "label": "PM Peak Window (16:00\u201318:59)", "importance": 0.002}, {"feature": "is_metro", "label": "Sydney Metro Automation", "importance": 0.0}, {"feature": "is_am_peak", "label": "AM Peak Window (07:00\u201309:59)", "importance": 0.0}, {"feature": "is_weekend_or_holiday", "label": "Weekend / NSW Public Holiday", "importance": 0.0}, {"feature": "rainfall_mm", "label": "BOM Rainfall Intensity (mm/hr)", "importance": 0.0}]'::jsonb,
    TRUE
)
ON CONFLICT (model_name) DO UPDATE SET
    model_version = EXCLUDED.model_version,
    algorithm = EXCLUDED.algorithm,
    metrics = EXCLUDED.metrics,
    feature_importances = EXCLUDED.feature_importances,
    training_rows = EXCLUDED.training_rows,
    trained_at = NOW();
