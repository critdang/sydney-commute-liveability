{{ config(materialized='table', schema='gold') }}

SELECT
    s.suburb_slug,
    s.suburb_name,
    s.postcode,
    s.region,
    c.primary_line,
    s.median_rent_2br_unit,
    c.scheduled_mins AS cbd_scheduled_mins,
    c.effective_commute_mins AS cbd_effective_mins,
    c.avg_peak_delay_mins AS cbd_avg_delay_mins,
    c.on_time_rate_pct,
    ROUND((s.median_rent_2br_unit / NULLIF(c.on_time_rate_pct / 10.0, 0))::NUMERIC, 2) AS rent_to_punctuality_ratio,
    ROUND((100.0 * (
        0.34 * GREATEST(0.0, LEAST(1.0, (1150.0 - s.median_rent_2br_unit) / 620.0))
        + 0.28 * GREATEST(0.0, LEAST(1.0, (68.0 - c.effective_commute_mins) / 56.0))
        + 0.22 * GREATEST(0.0, LEAST(1.0, (c.on_time_rate_pct - 82.0) / 17.0))
        + 0.16 * GREATEST(0.0, LEAST(1.0, (s.liveability_index - 72.0) / 22.0))
    ))::NUMERIC, 2) AS value_efficiency_score,
    s.liveability_index,
    CASE
        WHEN s.median_rent_2br_unit <= 675 THEN 'Budget Friendly'
        WHEN s.median_rent_2br_unit <= 825 THEN 'Mid-Market Value'
        WHEN s.median_rent_2br_unit <= 960 THEN 'Premium Inner'
        ELSE 'Prestige Core'
    END AS affordability_tier,
    NOW() AS refreshed_at
FROM silver.suburbs s
JOIN silver.suburb_workplace_commutes c
  ON c.suburb_slug = s.suburb_slug
 AND c.workplace_id = 'sydney-cbd'
