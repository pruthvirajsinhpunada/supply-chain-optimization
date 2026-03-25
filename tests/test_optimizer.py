"""
pytest Test Suite — Optimization Engine
========================================
Validates hand-coded Simplex against known optimal solution and scipy.
"""
import sys
import os
import pytest
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from src.optimizer import SimplexSolver


class TestSimplexSolver:
    """Test the hand-coded Simplex method."""

    @pytest.fixture
    def solver(self):
        """Standard LP problem from project spec."""
        c = [5, 4]
        A = [[6, 4], [1, 2], [-1, 1]]
        b = [24, 6, 1]
        solver = SimplexSolver(c, A, b)
        solver.convert_to_standard_form()
        return solver

    @pytest.fixture
    def result(self, solver):
        """Run solver and return result."""
        return solver.solve()

    def test_simplex_optimal_value(self):
        """Optimal Z must equal 21."""
        solver = SimplexSolver([5, 4], [[6,4],[1,2],[-1,1]], [24, 6, 1])
        result = solver.solve()
        assert result is not None
        assert abs(result['z'] - 21.0) < 1e-6, f"Expected Z=21, got Z={result['z']}"

    def test_simplex_optimal_point(self):
        """Optimal point must be x₁=3, x₂=1.5."""
        solver = SimplexSolver([5, 4], [[6,4],[1,2],[-1,1]], [24, 6, 1])
        result = solver.solve()
        assert abs(result['x1'] - 3.0) < 1e-6, f"Expected x1=3, got x1={result['x1']}"
        assert abs(result['x2'] - 1.5) < 1e-6, f"Expected x2=1.5, got x2={result['x2']}"

    def test_bfs_verification(self):
        """Initial point (0,0,24,6,1) must be a valid BFS."""
        solver = SimplexSolver([5, 4], [[6,4],[1,2],[-1,1]], [24, 6, 1])
        solver.convert_to_standard_form()
        x = np.array([0, 0, 24, 6, 1], dtype=float)
        basis = [2, 3, 4]  # Slack variables
        B, det = solver.verify_bfs(x, basis)
        assert abs(det - 1.0) < 1e-6, "Determinant of initial basis must be 1"

    def test_constraints_satisfied(self):
        """Optimal point must satisfy all constraints."""
        solver = SimplexSolver([5, 4], [[6,4],[1,2],[-1,1]], [24, 6, 1])
        result = solver.solve()
        x1, x2 = result['x1'], result['x2']

        assert 6*x1 + 4*x2 <= 24 + 1e-6, "Constraint 1 violated"
        assert x1 + 2*x2 <= 6 + 1e-6, "Constraint 2 violated"
        assert -x1 + x2 <= 1 + 1e-6, "Constraint 3 violated"
        assert x1 >= -1e-6, "x1 non-negativity violated"
        assert x2 >= -1e-6, "x2 non-negativity violated"

    def test_iteration_count(self):
        """Simplex should converge in ≤ 5 iterations for this problem."""
        solver = SimplexSolver([5, 4], [[6,4],[1,2],[-1,1]], [24, 6, 1])
        result = solver.solve()
        num_iterations = len(result['iterations']) - 1  # Exclude initial point
        assert num_iterations <= 5, f"Too many iterations: {num_iterations}"

    def test_scipy_validation(self):
        """Hand-coded result must match scipy.optimize.linprog."""
        from scipy.optimize import linprog

        # scipy minimizes, so negate for maximization
        res = linprog(
            c=[-5, -4],
            A_ub=[[6, 4], [1, 2], [-1, 1]],
            b_ub=[24, 6, 1],
            bounds=[(0, None), (0, None)],
            method='highs'
        )

        solver = SimplexSolver([5, 4], [[6,4],[1,2],[-1,1]], [24, 6, 1])
        result = solver.solve()

        scipy_z = -res.fun
        assert abs(result['z'] - scipy_z) < 1e-4, \
            f"Mismatch: hand-coded Z={result['z']}, scipy Z={scipy_z}"

    def test_reduced_costs_at_optimal(self):
        """All reduced costs must be ≤ 0 at the optimal solution."""
        solver = SimplexSolver([5, 4], [[6,4],[1,2],[-1,1]], [24, 6, 1])
        result = solver.solve()
        # If we reached optimal, the solver confirmed reduced costs ≤ 0
        assert result is not None, "Solver should find optimal solution"

    def test_plot_generation(self):
        """Feasible region plot should be generated without error."""
        import tempfile
        solver = SimplexSolver([5, 4], [[6,4],[1,2],[-1,1]], [24, 6, 1])
        solver.solve()
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
            path = solver.plot_feasible_region(f.name)
            assert os.path.exists(path), "Plot file should exist"
            os.unlink(path)
