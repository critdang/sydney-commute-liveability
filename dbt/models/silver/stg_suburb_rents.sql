{{ config(materialized='view', schema='silver') }}

SELECT
    postcode,
    suburb,
    MAX(CASE WHEN dwelling_type = 'unit' AND bedrooms = 1 THEN median_weekly_rent END) AS median_rent_1br_unit,
    MAX(CASE WHEN dwelling_type = 'unit' AND bedrooms = 2 THEN median_weekly_rent END) AS median_rent_2br_unit,
    MAX(CASE WHEN dwelling_type = 'house' AND bedrooms = 3 THEN median_weekly_rent END) AS median_rent_3br_house,
    SUM(lodgements_count) AS total_bond_lodgements,
    MAX(quarter) AS latest_quarter
FROM {{ source('bronze', 'nsw_rental_bonds') }}
GROUP BY postcode, suburb
