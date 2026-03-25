-- staging/stg_freight_rates.sql
-- Clean and standardize raw freight rate data

WITH source AS (
    SELECT * FROM {{ ref('freight_rates') }}
)

SELECT
    rate_date,
    origin,
    destination,
    carrier,
    ROUND(rate_per_kg, 4)           AS rate_per_kg,
    ROUND(fuel_surcharge, 4)        AS fuel_surcharge,
    ROUND(rate_per_kg + fuel_surcharge, 4) AS total_rate,
    currency,
    source AS data_source,
    -- Derived fields
    CASE
        WHEN destination LIKE '%Los Angeles%' OR destination LIKE '%Long Beach%'
            THEN 'West Coast'
        WHEN destination LIKE '%Newark%' OR destination LIKE '%Norfolk%'
            THEN 'East Coast'
        ELSE 'Other'
    END AS coast_region
FROM source
WHERE rate_per_kg > 0
