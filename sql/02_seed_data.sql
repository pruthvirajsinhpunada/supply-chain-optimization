-- ============================================================
-- Supply Chain Optimization — Seed Data (90 days)
-- ============================================================

-- 5 Warehouses
INSERT INTO warehouses (name, location, max_capacity, cost_per_unit) VALUES
    ('West Coast Hub',    'Los Angeles, CA',   5000, 2.50),
    ('East Coast Hub',    'Newark, NJ',        4500, 2.80),
    ('Central Depot',     'Dallas, TX',        6000, 2.20),
    ('Southeast Facility','Atlanta, GA',       3500, 2.60),
    ('Pacific Northwest', 'Seattle, WA',       4000, 2.40);

-- 2 Product Lines
INSERT INTO products (name, product_line, unit_profit, unit_weight_kg) VALUES
    ('Premium Electronics', 'Product Line A', 5.00, 1.20),
    ('Standard Accessories','Product Line B', 4.00, 0.75);

-- Generate 90 days of freight rates (using generate_series for Postgres)
-- Origin: Shanghai, Destination: Los Angeles
INSERT INTO freight_rates (rate_date, origin, destination, carrier, rate_per_kg, fuel_surcharge, source)
SELECT
    d::date,
    'Shanghai, CN',
    'Los Angeles, CA',
    CASE (EXTRACT(DOW FROM d)::int % 3)
        WHEN 0 THEN 'Maersk'
        WHEN 1 THEN 'COSCO'
        WHEN 2 THEN 'Evergreen'
    END,
    ROUND((2.50 + (RANDOM() * 1.50) + (SIN(EXTRACT(DOY FROM d) * 0.06) * 0.40))::numeric, 4),
    ROUND((0.15 + RANDOM() * 0.10)::numeric, 4),
    'seed'
FROM generate_series(
    CURRENT_DATE - INTERVAL '90 days',
    CURRENT_DATE,
    INTERVAL '1 day'
) AS d;

-- Origin: Shanghai, Destination: Newark
INSERT INTO freight_rates (rate_date, origin, destination, carrier, rate_per_kg, fuel_surcharge, source)
SELECT
    d::date,
    'Shanghai, CN',
    'Newark, NJ',
    CASE (EXTRACT(DOW FROM d)::int % 3)
        WHEN 0 THEN 'MSC'
        WHEN 1 THEN 'Hapag-Lloyd'
        WHEN 2 THEN 'ONE'
    END,
    ROUND((3.00 + (RANDOM() * 1.80) + (SIN(EXTRACT(DOY FROM d) * 0.05) * 0.50))::numeric, 4),
    ROUND((0.18 + RANDOM() * 0.12)::numeric, 4),
    'seed'
FROM generate_series(
    CURRENT_DATE - INTERVAL '90 days',
    CURRENT_DATE,
    INTERVAL '1 day'
) AS d;

-- Pre-optimization shipments (higher cost, suboptimal allocation)
INSERT INTO shipments (shipment_date, product_id, warehouse_id, quantity, total_cost, shipping_mode, is_optimized)
SELECT
    d::date,
    CASE WHEN RANDOM() > 0.5 THEN 1 ELSE 2 END,
    (FLOOR(RANDOM() * 5) + 1)::int,
    (50 + FLOOR(RANDOM() * 150))::int,
    ROUND((500 + RANDOM() * 2000)::numeric, 2),
    'standard',
    FALSE
FROM generate_series(
    CURRENT_DATE - INTERVAL '90 days',
    CURRENT_DATE,
    INTERVAL '1 day'
) AS d;

-- Post-optimization shipments (lower cost, optimized allocation)
INSERT INTO shipments (shipment_date, product_id, warehouse_id, quantity, total_cost, shipping_mode, is_optimized)
SELECT
    d::date,
    CASE WHEN RANDOM() > 0.4 THEN 1 ELSE 2 END,
    CASE
        WHEN RANDOM() > 0.6 THEN 3  -- Favor Central Depot (cheapest)
        WHEN RANDOM() > 0.3 THEN 5  -- Then Pacific NW
        ELSE 1                       -- Then West Coast
    END,
    (80 + FLOOR(RANDOM() * 120))::int,
    ROUND((350 + RANDOM() * 1200)::numeric, 2),
    CASE WHEN RANDOM() > 0.8 THEN 'rerouted' ELSE 'standard' END,
    TRUE
FROM generate_series(
    CURRENT_DATE - INTERVAL '90 days',
    CURRENT_DATE,
    INTERVAL '1 day'
) AS d;
