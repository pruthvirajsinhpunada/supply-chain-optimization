"""
pytest Test Suite — Database Layer
===================================
Validates schema creation, data seeding, and window function queries.
"""
import sys
import os
import sqlite3
import pytest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

DB_PATH = Path(__file__).parent.parent / 'data' / 'supply_chain.db'


@pytest.fixture(scope='module')
def db_connection():
    """Setup: run SQLite setup and provide connection."""
    # Run the setup script
    sys.path.insert(0, str(Path(__file__).parent.parent / 'sql'))
    from sql import __init__  # noqa -- just to make path work
    import importlib
    setup_module = importlib.import_module('sql.04_sqlite_setup'.replace('/', '.').replace('.py', ''))

    # Actually just run the main function directly
    import subprocess
    result = subprocess.run(
        [sys.executable, str(Path(__file__).parent.parent / 'sql' / '04_sqlite_setup.py')],
        capture_output=True, text=True, cwd=str(Path(__file__).parent.parent)
    )

    assert DB_PATH.exists(), f"Database should exist at {DB_PATH}"
    conn = sqlite3.connect(str(DB_PATH))
    yield conn
    conn.close()


@pytest.fixture
def cursor(db_connection):
    return db_connection.cursor()


class TestSchemaCreation:
    """Test that all tables are created correctly."""

    def test_warehouses_table_exists(self, cursor):
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='warehouses'")
        assert cursor.fetchone() is not None

    def test_products_table_exists(self, cursor):
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='products'")
        assert cursor.fetchone() is not None

    def test_freight_rates_table_exists(self, cursor):
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='freight_rates'")
        assert cursor.fetchone() is not None

    def test_shipments_table_exists(self, cursor):
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='shipments'")
        assert cursor.fetchone() is not None


class TestDataSeeding:
    """Test that seed data is loaded correctly."""

    def test_warehouse_count(self, cursor):
        cursor.execute("SELECT COUNT(*) FROM warehouses")
        assert cursor.fetchone()[0] == 5, "Should have 5 warehouses"

    def test_product_count(self, cursor):
        cursor.execute("SELECT COUNT(*) FROM products")
        assert cursor.fetchone()[0] == 2, "Should have 2 product lines"

    def test_freight_rates_count(self, cursor):
        cursor.execute("SELECT COUNT(*) FROM freight_rates")
        count = cursor.fetchone()[0]
        assert count >= 180, f"Should have ≥180 freight rate records, got {count}"

    def test_shipments_count(self, cursor):
        cursor.execute("SELECT COUNT(*) FROM shipments")
        count = cursor.fetchone()[0]
        assert count >= 180, f"Should have ≥180 shipment records, got {count}"

    def test_both_optimization_scenarios(self, cursor):
        cursor.execute("SELECT DISTINCT is_optimized FROM shipments ORDER BY is_optimized")
        scenarios = [r[0] for r in cursor.fetchall()]
        assert 0 in scenarios, "Should have pre-optimization shipments"
        assert 1 in scenarios, "Should have post-optimization shipments"


class TestWindowFunctionQueries:
    """Test the analytics queries using window functions."""

    def test_moving_average_query(self, cursor):
        """30-day moving average must return valid results."""
        cursor.execute("""
            SELECT rate_date, rate_per_kg,
                   AVG(rate_per_kg) OVER (
                       PARTITION BY destination
                       ORDER BY rate_date
                       ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
                   ) AS moving_avg_30d
            FROM freight_rates
            WHERE destination = 'Los Angeles, CA'
            ORDER BY rate_date
            LIMIT 5
        """)
        rows = cursor.fetchall()
        assert len(rows) > 0, "Moving average query should return results"
        for row in rows:
            assert row[2] is not None, "Moving average should not be NULL"
            assert row[2] > 0, "Moving average should be positive"

    def test_warehouse_utilization_rank(self, cursor):
        """RANK() window function must produce valid rankings."""
        cursor.execute("""
            SELECT w.name,
                   RANK() OVER (ORDER BY SUM(s.quantity) DESC) AS rank
            FROM warehouses w
            JOIN shipments s ON w.warehouse_id = s.warehouse_id
            WHERE s.is_optimized = 1
            GROUP BY w.warehouse_id, w.name
        """)
        rows = cursor.fetchall()
        assert len(rows) > 0, "Ranking query should return results"
        ranks = [r[1] for r in rows]
        assert ranks[0] == 1, "Top warehouse should have rank 1"

    def test_cumulative_spend(self, cursor):
        """Cumulative SUM() OVER must be monotonically non-decreasing."""
        cursor.execute("""
            SELECT shipment_date,
                   SUM(total_cost) OVER (
                       PARTITION BY is_optimized
                       ORDER BY shipment_date
                   ) AS cumulative
            FROM shipments
            WHERE is_optimized = 1
            ORDER BY shipment_date
            LIMIT 20
        """)
        rows = cursor.fetchall()
        assert len(rows) > 0
        cumulative_values = [r[1] for r in rows]
        for i in range(1, len(cumulative_values)):
            assert cumulative_values[i] >= cumulative_values[i-1], \
                "Cumulative spend must be non-decreasing"
