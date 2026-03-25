-- staging/stg_shipments.sql
-- Clean shipment fact data

WITH source AS (
    SELECT * FROM {{ ref('shipments') }}
)

SELECT
    shipment_id,
    shipment_date,
    product_id,
    warehouse_id,
    quantity,
    total_cost,
    shipping_mode,
    CASE WHEN is_optimized = 1 THEN TRUE ELSE FALSE END AS is_optimized,
    ROUND(total_cost / NULLIF(quantity, 0), 2)           AS cost_per_unit
FROM source
WHERE quantity > 0
