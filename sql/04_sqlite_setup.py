#!/usr/bin/env python3
"""
SQLite Fallback Setup — Portable database for demo/CI environments.
Creates an identical schema to PostgreSQL and seeds with realistic data.
"""

import sqlite3
import os
import math
import random
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'supply_chain.db')


def create_schema(cursor):
    """Create all tables matching the PostgreSQL schema."""
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS warehouses (
            warehouse_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL,
            location        TEXT NOT NULL,
            max_capacity    INTEGER NOT NULL,
            cost_per_unit   REAL NOT NULL,
            is_active       INTEGER DEFAULT 1,
            created_at      TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS products (
            product_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL,
            product_line    TEXT NOT NULL,
            unit_profit     REAL NOT NULL,
            unit_weight_kg  REAL NOT NULL,
            created_at      TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS freight_rates (
            rate_id         INTEGER PRIMARY KEY AUTOINCREMENT,
            rate_date       TEXT NOT NULL,
            origin          TEXT NOT NULL,
            destination     TEXT NOT NULL,
            carrier         TEXT NOT NULL,
            rate_per_kg     REAL NOT NULL,
            fuel_surcharge  REAL DEFAULT 0,
            currency        TEXT DEFAULT 'USD',
            source          TEXT DEFAULT 'seed',
            created_at      TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS shipments (
            shipment_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            shipment_date   TEXT NOT NULL,
            product_id      INTEGER REFERENCES products(product_id),
            warehouse_id    INTEGER REFERENCES warehouses(warehouse_id),
            quantity        INTEGER NOT NULL,
            total_cost      REAL NOT NULL,
            shipping_mode   TEXT DEFAULT 'standard',
            is_optimized    INTEGER DEFAULT 0,
            created_at      TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS optimization_runs (
            run_id          INTEGER PRIMARY KEY AUTOINCREMENT,
            run_timestamp   TEXT DEFAULT CURRENT_TIMESTAMP,
            optimal_z       REAL,
            x1_value        REAL,
            x2_value        REAL,
            iterations      INTEGER,
            status          TEXT DEFAULT 'completed',
            notes           TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_freight_date ON freight_rates(rate_date);
        CREATE INDEX IF NOT EXISTS idx_shipments_date ON shipments(shipment_date);
    """)


def seed_data(cursor):
    """Insert realistic seed data."""
    # Warehouses
    warehouses = [
        ('West Coast Hub',    'Los Angeles, CA', 5000, 2.50),
        ('East Coast Hub',    'Newark, NJ',      4500, 2.80),
        ('Central Depot',     'Dallas, TX',       6000, 2.20),
        ('Southeast Facility','Atlanta, GA',      3500, 2.60),
        ('Pacific Northwest', 'Seattle, WA',      4000, 2.40),
    ]
    cursor.executemany(
        "INSERT INTO warehouses (name, location, max_capacity, cost_per_unit) VALUES (?,?,?,?)",
        warehouses
    )

    # Products
    products = [
        ('Premium Electronics', 'Product Line A', 5.00, 1.20),
        ('Standard Accessories','Product Line B', 4.00, 0.75),
    ]
    cursor.executemany(
        "INSERT INTO products (name, product_line, unit_profit, unit_weight_kg) VALUES (?,?,?,?)",
        products
    )

    # Freight rates — 90 days, 2 routes
    random.seed(42)
    base_date = datetime.now() - timedelta(days=90)
    carriers_west = ['Maersk', 'COSCO', 'Evergreen']
    carriers_east = ['MSC', 'Hapag-Lloyd', 'ONE']

    for day in range(91):
        d = base_date + timedelta(days=day)
        date_str = d.strftime('%Y-%m-%d')
        doy = d.timetuple().tm_yday

        # Shanghai → LA
        rate_la = round(2.50 + random.uniform(0, 1.50) + math.sin(doy * 0.06) * 0.40, 4)
        fuel_la = round(0.15 + random.uniform(0, 0.10), 4)
        cursor.execute(
            "INSERT INTO freight_rates (rate_date, origin, destination, carrier, rate_per_kg, fuel_surcharge, source) VALUES (?,?,?,?,?,?,?)",
            (date_str, 'Shanghai, CN', 'Los Angeles, CA', carriers_west[day % 3], rate_la, fuel_la, 'seed')
        )

        # Shanghai → Newark
        rate_nj = round(3.00 + random.uniform(0, 1.80) + math.sin(doy * 0.05) * 0.50, 4)
        fuel_nj = round(0.18 + random.uniform(0, 0.12), 4)
        cursor.execute(
            "INSERT INTO freight_rates (rate_date, origin, destination, carrier, rate_per_kg, fuel_surcharge, source) VALUES (?,?,?,?,?,?,?)",
            (date_str, 'Shanghai, CN', 'Newark, NJ', carriers_east[day % 3], rate_nj, fuel_nj, 'seed')
        )

        # Pre-optimization shipment
        cursor.execute(
            "INSERT INTO shipments (shipment_date, product_id, warehouse_id, quantity, total_cost, shipping_mode, is_optimized) VALUES (?,?,?,?,?,?,?)",
            (date_str, random.choice([1, 2]), random.randint(1, 5),
             random.randint(50, 200), round(500 + random.uniform(0, 2000), 2), 'standard', 0)
        )

        # Post-optimization shipment
        wh_choices = [3, 3, 3, 5, 5, 1]  # Favor cheapest warehouses
        cursor.execute(
            "INSERT INTO shipments (shipment_date, product_id, warehouse_id, quantity, total_cost, shipping_mode, is_optimized) VALUES (?,?,?,?,?,?,?)",
            (date_str, random.choice([1, 1, 2]), random.choice(wh_choices),
             random.randint(80, 180), round(350 + random.uniform(0, 1200), 2),
             'rerouted' if random.random() > 0.8 else 'standard', 1)
        )


def run_analytics_queries(cursor):
    """Run the window function analytics queries and display results."""
    print("\n" + "=" * 70)
    print("📊 ANALYTICS QUERIES (Window Functions)")
    print("=" * 70)

    # 1. 30-day Moving Average of Shipping Costs
    print("\n── 30-Day Moving Average of Shipping Costs ──")
    cursor.execute("""
        SELECT
            rate_date,
            carrier,
            rate_per_kg,
            ROUND(AVG(rate_per_kg) OVER (
                PARTITION BY destination
                ORDER BY rate_date
                ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
            ), 4) AS moving_avg_30d,
            destination
        FROM freight_rates
        WHERE destination = 'Los Angeles, CA'
        ORDER BY rate_date DESC
        LIMIT 10
    """)
    rows = cursor.fetchall()
    print(f"  {'Date':<14} {'Carrier':<12} {'Rate':>8} {'30d Avg':>10} {'Dest'}")
    print(f"  {'─'*14} {'─'*12} {'─'*8} {'─'*10} {'─'*20}")
    for row in rows:
        print(f"  {row[0]:<14} {row[1]:<12} ${row[2]:>6.4f} ${row[3]:>8.4f} {row[4]}")

    # 2. Warehouse Utilization Rank
    print("\n── Warehouse Utilization Ranking ──")
    cursor.execute("""
        SELECT
            w.name,
            w.max_capacity,
            SUM(s.quantity) AS total_shipped,
            ROUND(CAST(SUM(s.quantity) AS REAL) / w.max_capacity * 100, 1) AS utilization_pct,
            RANK() OVER (ORDER BY SUM(s.quantity) DESC) AS utilization_rank
        FROM warehouses w
        JOIN shipments s ON w.warehouse_id = s.warehouse_id
        WHERE s.is_optimized = 1
        GROUP BY w.warehouse_id, w.name, w.max_capacity
        ORDER BY utilization_rank
    """)
    rows = cursor.fetchall()
    print(f"  {'Warehouse':<22} {'Capacity':>10} {'Shipped':>10} {'Util%':>8} {'Rank':>6}")
    print(f"  {'─'*22} {'─'*10} {'─'*10} {'─'*8} {'─'*6}")
    for row in rows:
        print(f"  {row[0]:<22} {row[1]:>10} {row[2]:>10} {row[3]:>7.1f}% {row[4]:>6}")

    # 3. Cumulative Shipping Spend
    print("\n── Cumulative Shipping Spend (Pre vs Post Optimization) ──")
    cursor.execute("""
        SELECT
            shipment_date,
            CASE WHEN is_optimized = 1 THEN 'Optimized' ELSE 'Original' END AS scenario,
            total_cost,
            ROUND(SUM(total_cost) OVER (
                PARTITION BY is_optimized
                ORDER BY shipment_date
            ), 2) AS cumulative_spend
        FROM shipments
        ORDER BY shipment_date DESC, is_optimized
        LIMIT 10
    """)
    rows = cursor.fetchall()
    print(f"  {'Date':<14} {'Scenario':<12} {'Cost':>10} {'Cumulative':>14}")
    print(f"  {'─'*14} {'─'*12} {'─'*10} {'─'*14}")
    for row in rows:
        print(f"  {row[0]:<14} {row[1]:<12} ${row[2]:>8.2f} ${row[3]:>12.2f}")

    # 4. Top Carriers by Cost Efficiency
    print("\n── Top Carriers by Cost Efficiency ──")
    cursor.execute("""
        SELECT
            carrier,
            COUNT(*) AS total_shipments,
            ROUND(AVG(rate_per_kg), 4) AS avg_rate,
            ROUND(MIN(rate_per_kg), 4) AS min_rate,
            ROUND(MAX(rate_per_kg), 4) AS max_rate,
            ROW_NUMBER() OVER (ORDER BY AVG(rate_per_kg) ASC) AS efficiency_rank
        FROM freight_rates
        GROUP BY carrier
        ORDER BY efficiency_rank
    """)
    rows = cursor.fetchall()
    print(f"  {'Carrier':<15} {'Count':>7} {'Avg Rate':>10} {'Min':>8} {'Max':>8} {'Rank':>6}")
    print(f"  {'─'*15} {'─'*7} {'─'*10} {'─'*8} {'─'*8} {'─'*6}")
    for row in rows:
        print(f"  {row[0]:<15} {row[1]:>7} ${row[2]:>8.4f} ${row[3]:>6.4f} ${row[4]:>6.4f} {row[5]:>6}")

    print("\n✅ All analytics queries executed successfully.\n")


def main():
    """Run full SQLite setup: schema → seed → analytics."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    # Remove existing DB to start fresh
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print("🗄️  Creating schema...")
    create_schema(cursor)
    conn.commit()

    print("🌱 Seeding data (90 days)...")
    seed_data(cursor)
    conn.commit()

    # Verify counts
    for table in ['warehouses', 'products', 'freight_rates', 'shipments']:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"   ✓ {table}: {count} rows")

    run_analytics_queries(cursor)
    conn.close()
    print(f"💾 Database saved to: {os.path.abspath(DB_PATH)}")


if __name__ == '__main__':
    main()
