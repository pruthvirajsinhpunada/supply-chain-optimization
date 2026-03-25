-- marts/shipping_cost_moving_avg.sql
-- 30-day moving average of shipping costs by destination
-- Demonstrates: AVG() OVER (ROWS BETWEEN ... AND ...)

WITH freight AS (
    SELECT * FROM {{ ref('stg_freight_rates') }}
)

SELECT
    rate_date,
    destination,
    coast_region,
    carrier,
    rate_per_kg,
    total_rate,

    -- 30-Day Moving Average (partitioned by destination)
    ROUND(AVG(rate_per_kg) OVER (
        PARTITION BY destination
        ORDER BY rate_date
        ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
    ), 4) AS moving_avg_30d,

    -- 7-Day Moving Average for short-term trends
    ROUND(AVG(rate_per_kg) OVER (
        PARTITION BY destination
        ORDER BY rate_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ), 4) AS moving_avg_7d,

    -- Standard deviation (volatility indicator)
    ROUND(STDDEV(rate_per_kg) OVER (
        PARTITION BY destination
        ORDER BY rate_date
        ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
    ), 4) AS volatility_30d,

    -- Min/Max in window
    MIN(rate_per_kg) OVER (
        PARTITION BY destination
        ORDER BY rate_date
        ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
    ) AS min_rate_30d,

    MAX(rate_per_kg) OVER (
        PARTITION BY destination
        ORDER BY rate_date
        ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
    ) AS max_rate_30d

FROM freight
ORDER BY destination, rate_date
