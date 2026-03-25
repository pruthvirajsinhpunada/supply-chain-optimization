#!/usr/bin/env python3
"""
Database Utility Module
=======================
Provides connection management and query execution for both PostgreSQL and SQLite.
"""

import os
import sqlite3
import logging
from pathlib import Path

logger = logging.getLogger('database')

DB_PATH = Path(__file__).parent.parent / 'data' / 'supply_chain.db'
DATABASE_URL = os.environ.get('DATABASE_URL', '')


def get_connection():
    """
    Get a database connection.
    Tries PostgreSQL (via DATABASE_URL env var) first, falls back to SQLite.
    """
    if DATABASE_URL:
        try:
            import psycopg2
            conn = psycopg2.connect(DATABASE_URL)
            logger.info("Connected to PostgreSQL")
            return conn, 'postgresql'
        except Exception as e:
            logger.warning(f"PostgreSQL connection failed: {e}")

    if DB_PATH.exists():
        conn = sqlite3.connect(str(DB_PATH))
        logger.info(f"Connected to SQLite: {DB_PATH}")
        return conn, 'sqlite'

    logger.error("No database available. Run sql/04_sqlite_setup.py first.")
    return None, None


def execute_query(query, params=None):
    """Execute a query and return results."""
    conn, db_type = get_connection()
    if conn is None:
        return []

    try:
        cursor = conn.cursor()
        cursor.execute(query, params or ())
        if cursor.description:
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            return [dict(zip(columns, row)) for row in rows]
        conn.commit()
        return []
    finally:
        conn.close()


def get_shipping_cost_moving_avg():
    """Get 30-day moving average of shipping costs."""
    return execute_query("""
        SELECT
            rate_date,
            carrier,
            rate_per_kg,
            AVG(rate_per_kg) OVER (
                PARTITION BY destination
                ORDER BY rate_date
                ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
            ) AS moving_avg_30d,
            destination
        FROM freight_rates
        ORDER BY rate_date
    """)


def get_warehouse_utilization():
    """Get warehouse utilization with ranking."""
    return execute_query("""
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


def get_cumulative_spend():
    """Get cumulative shipping spend, pre vs post optimization."""
    return execute_query("""
        SELECT
            shipment_date,
            is_optimized,
            total_cost,
            SUM(total_cost) OVER (
                PARTITION BY is_optimized
                ORDER BY shipment_date
            ) AS cumulative_spend
        FROM shipments
        ORDER BY shipment_date
    """)
