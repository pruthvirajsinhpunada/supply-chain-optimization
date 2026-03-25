-- ============================================================
-- Supply Chain Optimization — PostgreSQL Schema
-- ============================================================

-- Warehouses: capacity and cost structure
CREATE TABLE IF NOT EXISTS warehouses (
    warehouse_id    SERIAL PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    location        VARCHAR(200) NOT NULL,
    max_capacity    INTEGER NOT NULL CHECK (max_capacity > 0),
    cost_per_unit   NUMERIC(10,2) NOT NULL,
    is_active       BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Products: the two primary product lines
CREATE TABLE IF NOT EXISTS products (
    product_id      SERIAL PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    product_line    VARCHAR(50) NOT NULL,        -- 'Product Line A' or 'Product Line B'
    unit_profit     NUMERIC(10,2) NOT NULL,       -- $/unit profit (maps to LP coefficients)
    unit_weight_kg  NUMERIC(8,2) NOT NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Freight rates: daily shipping cost data (scraped / FRED)
CREATE TABLE IF NOT EXISTS freight_rates (
    rate_id         SERIAL PRIMARY KEY,
    rate_date       DATE NOT NULL,
    origin          VARCHAR(100) NOT NULL,
    destination     VARCHAR(100) NOT NULL,
    carrier         VARCHAR(100) NOT NULL,
    rate_per_kg     NUMERIC(10,4) NOT NULL,
    fuel_surcharge  NUMERIC(10,4) DEFAULT 0,
    currency        VARCHAR(3) DEFAULT 'USD',
    source          VARCHAR(50) DEFAULT 'scraped',  -- 'scraped', 'fred_api', 'static_csv'
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Shipments: actual shipping records
CREATE TABLE IF NOT EXISTS shipments (
    shipment_id     SERIAL PRIMARY KEY,
    shipment_date   DATE NOT NULL,
    product_id      INTEGER REFERENCES products(product_id),
    warehouse_id    INTEGER REFERENCES warehouses(warehouse_id),
    quantity        INTEGER NOT NULL CHECK (quantity > 0),
    total_cost      NUMERIC(12,2) NOT NULL,
    shipping_mode   VARCHAR(50) DEFAULT 'standard',  -- 'standard', 'express', 'rerouted'
    is_optimized    BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Optimization runs: log each optimization execution
CREATE TABLE IF NOT EXISTS optimization_runs (
    run_id          SERIAL PRIMARY KEY,
    run_timestamp   TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    optimal_z       NUMERIC(12,4),
    x1_value        NUMERIC(10,4),
    x2_value        NUMERIC(10,4),
    iterations      INTEGER,
    status          VARCHAR(20) DEFAULT 'completed',
    notes           TEXT
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_freight_date ON freight_rates(rate_date);
CREATE INDEX IF NOT EXISTS idx_freight_origin_dest ON freight_rates(origin, destination);
CREATE INDEX IF NOT EXISTS idx_shipments_date ON shipments(shipment_date);
CREATE INDEX IF NOT EXISTS idx_shipments_warehouse ON shipments(warehouse_id);
