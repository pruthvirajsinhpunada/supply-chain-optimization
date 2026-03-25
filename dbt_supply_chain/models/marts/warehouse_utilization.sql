-- marts/warehouse_utilization.sql
-- Warehouse performance ranking
-- Demonstrates: RANK(), DENSE_RANK(), PERCENT_RANK()

WITH shipments AS (
    SELECT * FROM {{ ref('stg_shipments') }}
),
warehouses AS (
    SELECT * FROM {{ ref('stg_warehouses') }}
),
utilization AS (
    SELECT
        w.warehouse_name,
        w.location,
        w.max_capacity,
        w.cost_per_unit,
        w.cost_tier,
        s.is_optimized,
        SUM(s.quantity)      AS total_units_shipped,
        SUM(s.total_cost)    AS total_shipping_cost,
        COUNT(*)             AS shipment_count,
        AVG(s.cost_per_unit) AS avg_cost_per_unit,

        -- Utilization percentage
        ROUND(
            CAST(SUM(s.quantity) AS FLOAT) / w.max_capacity * 100, 1
        ) AS utilization_pct

    FROM warehouses w
    JOIN shipments s ON w.warehouse_id = s.warehouse_id
    GROUP BY
        w.warehouse_name, w.location, w.max_capacity,
        w.cost_per_unit, w.cost_tier, s.is_optimized
)

SELECT
    *,
    -- Rankings (within optimization scenario)
    RANK() OVER (
        PARTITION BY is_optimized
        ORDER BY total_units_shipped DESC
    ) AS volume_rank,

    RANK() OVER (
        PARTITION BY is_optimized
        ORDER BY avg_cost_per_unit ASC
    ) AS efficiency_rank,

    -- Percentile ranking
    ROUND(PERCENT_RANK() OVER (
        PARTITION BY is_optimized
        ORDER BY total_shipping_cost
    ) * 100, 1) AS cost_percentile

FROM utilization
ORDER BY is_optimized, volume_rank
