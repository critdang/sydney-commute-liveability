{{ config(materialized='table', schema='gold') }}

SELECT
    d.line_code,
    l.line_name,
    l.mode,
    l.color_hex,
    d.hour_of_day,
    d.day_type,
    ROUND(AVG(d.delay_mins)::NUMERIC, 2) AS avg_delay_mins,
    ROUND(PERCENTILE_CONT(0.90) WITHIN GROUP (ORDER BY d.delay_mins)::NUMERIC, 1) AS p90_delay_mins,
    ROUND((100.0 * AVG(CASE WHEN d.is_delayed_5m THEN 1.0 ELSE 0.0 END))::NUMERIC, 2) AS delay_prob_pct,
    ROUND((100.0 - 100.0 * AVG(CASE WHEN d.is_delayed_5m THEN 1.0 ELSE 0.0 END))::NUMERIC, 2) AS on_time_rate_pct,
    ROUND(AVG(CASE WHEN d.rainfall_mm > 0.5 THEN d.delay_mins END)::NUMERIC, 2) AS rain_avg_delay_mins,
    COUNT(*)::INTEGER AS sample_trips
FROM silver.transit_delay_facts d
JOIN silver.transit_lines l ON l.line_code = d.line_code
GROUP BY d.line_code, l.line_name, l.mode, l.color_hex, d.hour_of_day, d.day_type
