"""
pytest Test Suite — Agent-Based Simulation
===========================================
Tests the Mesa supply chain simulation behavior.
"""
import sys
import os
import json
import pytest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src.simulation import run_fallback_simulation

# Try Mesa imports
try:
    from src.simulation import SupplyChainModel, MESA_AVAILABLE
except ImportError:
    MESA_AVAILABLE = False


class TestFallbackSimulation:
    """Test the fallback simulation (always available)."""

    def test_simulation_runs(self):
        results = run_fallback_simulation(is_optimized=True, num_days=60)
        assert len(results) == 60, "Should have 60 days of data"

    def test_port_strike_period(self):
        results = run_fallback_simulation(is_optimized=False, num_days=60)
        strike_days = [d for d in results if d['disruption'] == 'port_strike']
        assert len(strike_days) > 0, "Should have port strike days"
        assert len(strike_days) == 14, "Strike should last 14 days (day 15-28)"

    def test_optimized_lower_cost(self):
        """Optimized scenario should have lower total cost during strike."""
        pre = run_fallback_simulation(is_optimized=False, num_days=60, seed=42)
        post = run_fallback_simulation(is_optimized=True, num_days=60, seed=42)

        pre_strike_cost = sum(d['total_daily_cost'] for d in pre if d['disruption'] == 'port_strike')
        post_strike_cost = sum(d['total_daily_cost'] for d in post if d['disruption'] == 'port_strike')

        assert post_strike_cost < pre_strike_cost, \
            f"Optimized strike cost ({post_strike_cost}) should be < pre-opt ({pre_strike_cost})"

    def test_output_structure(self):
        results = run_fallback_simulation(is_optimized=True, num_days=10)
        required_keys = ['day', 'disruption', 'avg_supplier_price', 'avg_freight_cost',
                        'total_delays', 'total_deliveries', 'avg_warehouse_stock', 'total_daily_cost']
        for key in required_keys:
            assert key in results[0], f"Missing key: {key}"

    def test_recovery_phase(self):
        results = run_fallback_simulation(is_optimized=True, num_days=60)
        recovery_days = [d for d in results if d['disruption'] == 'recovery']
        assert len(recovery_days) > 0, "Should have recovery phase after strike"

    def test_no_negative_costs(self):
        results = run_fallback_simulation(is_optimized=True, num_days=60)
        for d in results:
            assert d['total_daily_cost'] > 0, f"Cost should be positive on day {d['day']}"

    def test_delays_during_strike(self):
        results = run_fallback_simulation(is_optimized=False, num_days=60, seed=42)
        strike_delays = sum(d['total_delays'] for d in results if d['disruption'] == 'port_strike')
        assert strike_delays > 0, "Should have delays during port strike"


@pytest.mark.skipif(not MESA_AVAILABLE, reason="Mesa not installed")
class TestMesaSimulation:
    """Test Mesa-based simulation (requires mesa package)."""

    def test_mesa_model_creation(self):
        model = SupplyChainModel(is_optimized=True, num_days=10)
        assert model is not None

    def test_mesa_model_runs(self):
        model = SupplyChainModel(is_optimized=True, num_days=10)
        df = model.run()
        assert len(df) == 10, "Should have 10 steps of data"

    def test_mesa_port_strike_response(self):
        model = SupplyChainModel(is_optimized=True, num_days=30, seed=42)
        df = model.run()
        # Check that disruption column exists and has port_strike
        assert 'disruption' in df.columns
        assert 'port_strike' in df['disruption'].values

    def test_mesa_agent_rerouting(self):
        """Optimized model should have fewer delays than pre-optimization."""
        model_opt = SupplyChainModel(is_optimized=True, num_days=40, seed=42)
        df_opt = model_opt.run()

        model_pre = SupplyChainModel(is_optimized=False, num_days=40, seed=42)
        df_pre = model_pre.run()

        assert df_opt['total_delays'].sum() <= df_pre['total_delays'].sum(), \
            "Optimized model should have fewer or equal delays"


class TestSimulationOutput:
    """Test the main() simulation output."""

    def test_main_produces_json(self):
        from src.simulation import main
        results = main()
        output_file = Path(__file__).parent.parent / 'dashboard' / 'data' / 'simulation_results.json'
        assert output_file.exists(), "Should produce simulation_results.json"

        with open(output_file) as f:
            data = json.load(f)
        assert 'pre_optimization' in data
        assert 'post_optimization' in data
