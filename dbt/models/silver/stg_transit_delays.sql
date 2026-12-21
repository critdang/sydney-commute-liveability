{{ config(materialized='view', schema='silver') }}

WITH raw_updates AS (
    SELECT
        trip_id,
        line_code,
        stop_name,
        scheduled_departure,
        GREATEST(0, delay_seconds) / 60.0 AS delay_mins,
        is_cancelled,
        EXTRACT(HOUR FROM scheduled_departure AT TIME ZONE 'Australia/Sydney')::SMALLINT AS hour_of_day,
        EXTRACT(ISODOW FROM scheduled_departure AT TIME ZONE 'Australia/Sydney')::SMALLINT - 1 AS day_of_week,
        ingested_at
    FROM {{ source('bronze', 'tfnsw_gtfs_rt_updates') }}
    WHERE line_code IS NOT NULL
),
latest_weather AS (
    SELECT
        observed_at,
        rainfall_mm,
        wind_kmh,
        temp_c,
        weather_condition
    FROM {{ source('bronze', 'bom_weather_observations') }}
)
SELECT
    u.trip_id,
    u.line_code,
    u.stop_name,
    u.scheduled_departure,
    ROUND(u.delay_mins::NUMERIC, 2) AS delay_mins,
    (u.delay_mins >= 5.0 OR u.is_cancelled) AS is_delayed_5m,
    u.hour_of_day,
    u.day_of_week,
    CASE WHEN u.day_of_week < 5 THEN 'weekday' ELSE 'weekend' END AS day_type,
    COALESCE(w.rainfall_mm, 0.0) AS rainfall_mm,
    COALESCE(w.wind_kmh, 15.0) AS wind_kmh,
    COALESCE(w.temp_c, 22.0) AS temp_c,
    COALESCE(w.weather_condition, 'clear') AS weather_condition
FROM raw_updates u
LEFT JOIN LATERAL (
    SELECT observed_at, rainfall_mm, wind_kmh, temp_c, weather_condition
    FROM latest_weather lw
    WHERE lw.observed_at <= u.scheduled_departure
    ORDER BY lw.observed_at DESC
    LIMIT 1
) w ON TRUE
