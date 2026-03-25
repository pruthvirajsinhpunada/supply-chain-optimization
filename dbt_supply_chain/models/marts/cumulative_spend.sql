-- marts/cumulative_spend.sql
-- Cumulative shipping spend: Pre-Optimization vs Post-Optimization
-- Demonstrates: SUM() OVER, LAG(), running totals

WITH shipments AS (
    SELECT * FROM {{ ref('stg_shipments') }}
),
daily_costs AS (
    SELECT
        shipment_date,
        is_optimized,
        SUM(total_cost)  AS daily_cost,
        SUM(quantity)    AS daily_units,
        COUNT(*)         AS daily_shipments
    FROM shipments
    GROUP BY shipment_date, is_optimized
)

SELECT
    shipment_date,
    is_optimized,
    daily_cost,
    daily_units,
    daily_shipments,

    -- Cumulative spend (running total)
    SUM(daily_cost) OVER (
        PARTITION BY is_optimized
        ORDER BY shipment_date
    ) AS cumulative_spend,

    -- Cumulative units
    SUM(daily_units) OVER (
        PARTITION BY is_optimized
        ORDER BY shipment_date
    ) AS cumulative_units,

    -- Day-over-day cost change
    daily_cost - LAG(daily_cost, 1) OVER (
        PARTITION BY is_optimized
        ORDER BY shipment_date
    ) AS dod_change,

    -- 7-day rolling average cost
    ROUND(AVG(daily_cost) OVER (
        PARTITION BY is_optimized
        ORDER BY shipment_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 2) AS rolling_avg_7d

FROM daily_costs
ORDER BY shipment_date, is_optimized
