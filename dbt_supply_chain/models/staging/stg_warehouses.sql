-- staging/stg_warehouses.sql
-- Standardize warehouse dimension data

WITH source AS (
    SELECT * FROM {{ ref('warehouses') }}
)

SELECT
    warehouse_id,
    name              AS warehouse_name,
    location,
    max_capacity,
    cost_per_unit,
    -- Cost tier classification
    CASE
        WHEN cost_per_unit <= 2.30 THEN 'Low Cost'
        WHEN cost_per_unit <= 2.60 THEN 'Medium Cost'
        ELSE 'High Cost'
    END AS cost_tier
FROM source
