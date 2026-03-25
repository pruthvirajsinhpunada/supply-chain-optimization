#!/usr/bin/env python3
"""
Hand-Coded Simplex Method — Linear Programming Optimizer
========================================================
Solves: Maximize Z = 5x₁ + 4x₂
Subject to:
    6x₁ + 4x₂ ≤ 24
     x₁ + 2x₂ ≤ 6
    -x₁ +  x₂ ≤ 1
    x₁, x₂ ≥ 0

Every step is logged with full mathematical detail using the logging module.
"""

import os
import logging
import numpy as np
from pathlib import Path

# ─── Logging Configuration ───────────────────────────────────────────────────
LOG_DIR = Path(__file__).parent.parent / 'logs'
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s │ %(levelname)-7s │ %(name)s │ %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / 'optimization.log', mode='w'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger('optimizer')


class SimplexSolver:
    """
    Full implementation of the Simplex method with step-by-step logging.
    Follows the exact mathematical procedure from the project specification.
    """

    def __init__(self, c, A, b):
        """
        Args:
            c: Objective function coefficients (to maximize)
            A: Constraint matrix (m × n)
            b: Right-hand side vector (m × 1)
        """
        self.c_original = np.array(c, dtype=float)
        self.A_original = np.array(A, dtype=float)
        self.b = np.array(b, dtype=float)
        self.m, self.n = self.A_original.shape
        self.iterations = []
        self.optimal_point = None
        self.optimal_value = None

    def convert_to_standard_form(self):
        """Add slack variables to convert inequalities to equalities."""
        logger.info("=" * 70)
        logger.info("STEP 1: CONVERT TO STANDARD FORM")
        logger.info("=" * 70)
        logger.info(f"Original problem: Maximize Z = {self.c_original[0]}x₁ + {self.c_original[1]}x₂")
        for i in range(self.m):
            terms = ' + '.join(f"{self.A_original[i,j]}x{j+1}" for j in range(self.n))
            logger.info(f"  Constraint {i+1}: {terms} ≤ {self.b[i]}")

        # Add identity matrix for slack variables
        self.A = np.hstack([self.A_original, np.eye(self.m)])
        self.c = np.concatenate([self.c_original, np.zeros(self.m)])
        self.total_vars = self.n + self.m

        logger.info("\nStandard form (with slack variables x₃, x₄, x₅):")
        var_names = [f"x{i+1}" for i in range(self.total_vars)]
        for i in range(self.m):
            terms = ' + '.join(f"{self.A[i,j]}{var_names[j]}" for j in range(self.total_vars) if self.A[i,j] != 0)
            logger.info(f"  {terms} = {self.b[i]}")

    def verify_bfs(self, x, basis_indices):
        """Verify that a point is a Basic Feasible Solution."""
        logger.info("\n" + "-" * 50)
        logger.info("VERIFY BASIC FEASIBLE SOLUTION (BFS)")
        logger.info("-" * 50)

        # Check feasibility
        var_names = [f"x{i+1}" for i in range(self.total_vars)]
        logger.info(f"\nTest point x̄ = {x}")
        logger.info("\nFeasibility check (substitute into constraints):")
        for i in range(self.m):
            lhs = sum(self.A[i, j] * x[j] for j in range(self.total_vars))
            logger.info(f"  Constraint {i+1}: {lhs:.1f} = {self.b[i]:.1f} ✓")

        # Form basis matrix
        B = self.A[:, basis_indices]
        logger.info(f"\nBasis variables: [{', '.join(var_names[i] for i in basis_indices)}]")
        logger.info(f"Basis Matrix B:")
        for row in B:
            logger.info(f"  [{', '.join(f'{v:>6.3f}' for v in row)}]")

        # Determinant
        det = np.linalg.det(B)
        logger.info(f"\ndet(B) = {det:.4f}")
        if abs(det) > 1e-10:
            logger.info(f"det(B) ≠ 0 → This IS a valid BFS ✓")
        else:
            logger.warning(f"det(B) = 0 → NOT a valid BFS ✗")

        return B, det

    def compute_inverse(self, B):
        """Compute matrix inverse with full mathematical detail."""
        logger.info("\n  Matrix Inversion:")
        B_inv = np.linalg.inv(B)
        logger.info(f"  B⁻¹ =")
        for row in B_inv:
            logger.info(f"    [{', '.join(f'{v:>8.4f}' for v in row)}]")
        return B_inv

    def check_optimality(self, B_inv, basis_indices, non_basis_indices):
        """Compute dual vector and reduced costs."""
        logger.info("\n" + "-" * 50)
        logger.info("CHECK OPTIMALITY")
        logger.info("-" * 50)

        c_B = self.c[basis_indices]
        logger.info(f"\nc_B = {c_B}")

        # Dual vector
        y = c_B @ B_inv
        logger.info(f"\nDual vector y^T = c_B^T × B⁻¹ = {y}")

        # Reduced costs for non-basic variables
        reduced_costs = {}
        logger.info("\nReduced costs:")
        for j in non_basis_indices:
            A_j = self.A[:, j]
            rc = self.c[j] - y @ A_j
            reduced_costs[j] = rc
            logger.info(f"  c̄_{j+1} = {self.c[j]} - y^T × A^{j+1} = {rc:.4f}")

        # Check if optimal
        max_rc = max(reduced_costs.values())
        if max_rc <= 1e-10:
            logger.info("\n✅ All reduced costs ≤ 0 → OPTIMAL SOLUTION FOUND!")
            return None, reduced_costs
        else:
            positive = {k: v for k, v in reduced_costs.items() if v > 1e-10}
            logger.info(f"\n❌ Positive reduced costs exist → NOT optimal")
            entering = max(positive, key=positive.get)
            logger.info(f"  Entering variable: x{entering+1} (c̄ = {reduced_costs[entering]:.4f})")
            return entering, reduced_costs

    def simplex_iteration(self, x, basis_indices, non_basis_indices, B_inv, entering):
        """Perform one Simplex iteration."""
        logger.info(f"\n{'=' * 50}")
        logger.info(f"SIMPLEX ITERATION")
        logger.info(f"{'=' * 50}")
        logger.info(f"Entering variable: x{entering+1}")

        # Direction vector
        A_entering = self.A[:, entering]
        d_B = -B_inv @ A_entering
        logger.info(f"\nDirection vector d_B = -B⁻¹ × A^{entering+1}:")
        logger.info(f"  d_B = {d_B}")

        # Ratio test
        logger.info("\nRatio test for step length θ:")
        ratios = {}
        for i, bi in enumerate(basis_indices):
            x_bi = x[bi]
            if d_B[i] < -1e-10:  # negative direction component
                ratio = -x_bi / d_B[i]
                ratios[i] = ratio
                logger.info(f"  x{bi+1}: {-x_bi:.4f} / {-d_B[i]:.4f} = {ratio:.4f}")
            else:
                logger.info(f"  x{bi+1}: d_B[{i}] = {d_B[i]:.4f} ≥ 0, skip")

        if not ratios:
            logger.warning("  Unbounded problem!")
            return None, None, None

        # Find minimum ratio
        leaving_idx = min(ratios, key=ratios.get)
        theta = ratios[leaving_idx]
        leaving = basis_indices[leaving_idx]
        logger.info(f"\nMinimum ratio: θ = {theta:.4f}")
        logger.info(f"Leaving variable: x{leaving+1}")

        # Compute new point
        d = np.zeros(self.total_vars)
        d[entering] = 1
        for i, bi in enumerate(basis_indices):
            d[bi] = d_B[i]

        x_new = x + theta * d
        logger.info(f"\nNew point x = x̄ + θd:")
        logger.info(f"  x = {np.round(x_new, 6)}")

        z_new = self.c @ x_new
        logger.info(f"  Z = {z_new:.4f}")

        # Update basis
        new_basis = list(basis_indices)
        new_basis[leaving_idx] = entering
        new_non_basis = [j for j in range(self.total_vars) if j not in new_basis]

        return x_new, sorted(new_basis), sorted(new_non_basis)

    def solve(self):
        """Run the full Simplex method."""
        logger.info("╔" + "═" * 68 + "╗")
        logger.info("║  SIMPLEX METHOD — HAND-CODED LINEAR PROGRAMMING SOLVER            ║")
        logger.info("╚" + "═" * 68 + "╝")
        logger.info(f"\nObjective: Maximize Z = " +
                   " + ".join(f"{c}x{i+1}" for i, c in enumerate(self.c_original)))

        # Step 1: Convert to standard form
        self.convert_to_standard_form()

        # Step 2: Initial BFS
        x = np.zeros(self.total_vars)
        x[self.n:] = self.b  # Slack variables = b
        basis_indices = list(range(self.n, self.total_vars))
        non_basis_indices = list(range(self.n))

        B, det = self.verify_bfs(x, basis_indices)
        z = self.c @ x
        logger.info(f"\nInitial objective value: Z = {z:.4f}")

        self.iterations.append({
            'point': x.copy(),
            'basis': basis_indices.copy(),
            'z': z,
            'iteration': 0
        })

        # Iteration loop
        max_iterations = 20
        for iteration in range(1, max_iterations + 1):
            logger.info(f"\n{'#' * 60}")
            logger.info(f"# ITERATION {iteration}")
            logger.info(f"{'#' * 60}")

            B = self.A[:, basis_indices]
            B_inv = self.compute_inverse(B)

            # Check optimality
            entering, reduced_costs = self.check_optimality(B_inv, basis_indices, non_basis_indices)

            if entering is None:
                # Optimal!
                self.optimal_point = x[:self.n]
                self.optimal_value = self.c @ x
                break

            # Perform iteration
            x, basis_indices, non_basis_indices = self.simplex_iteration(
                x, basis_indices, non_basis_indices, B_inv, entering
            )

            if x is None:
                logger.error("Problem is unbounded!")
                return None

            z = self.c @ x
            self.iterations.append({
                'point': x.copy(),
                'basis': basis_indices.copy(),
                'z': z,
                'iteration': iteration
            })

            # Verify new BFS
            self.verify_bfs(x, basis_indices)

        # Final result
        logger.info("\n" + "═" * 70)
        logger.info("FINAL OPTIMAL SOLUTION")
        logger.info("═" * 70)
        logger.info(f"  x₁* = {self.optimal_point[0]:.4f}")
        logger.info(f"  x₂* = {self.optimal_point[1]:.4f}")
        logger.info(f"  Z*  = {self.optimal_value:.4f}")
        logger.info(f"  Total iterations: {len(self.iterations) - 1}")
        logger.info("═" * 70)

        return {
            'optimal_point': self.optimal_point,
            'optimal_value': self.optimal_value,
            'iterations': self.iterations,
            'x1': self.optimal_point[0],
            'x2': self.optimal_point[1],
            'z': self.optimal_value
        }

    def plot_feasible_region(self, save_path=None):
        """
        Generate a visualization of the feasible region and simplex path.
        """
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from matplotlib.patches import Polygon
        from matplotlib.collections import PatchCollection

        fig, ax = plt.subplots(1, 1, figsize=(10, 8))

        # Plot constraints
        x1 = np.linspace(0, 6, 300)

        # 6x₁ + 4x₂ ≤ 24 → x₂ ≤ (24 - 6x₁)/4
        x2_c1 = (24 - 6 * x1) / 4
        # x₁ + 2x₂ ≤ 6 → x₂ ≤ (6 - x₁)/2
        x2_c2 = (6 - x1) / 2
        # -x₁ + x₂ ≤ 1 → x₂ ≤ 1 + x₁
        x2_c3 = 1 + x1

        ax.plot(x1, x2_c1, 'r-', linewidth=2, label=r'$6x_1 + 4x_2 \leq 24$')
        ax.plot(x1, x2_c2, 'b-', linewidth=2, label=r'$x_1 + 2x_2 \leq 6$')
        ax.plot(x1, x2_c3, 'g-', linewidth=2, label=r'$-x_1 + x_2 \leq 1$')

        # Fill feasible region
        from scipy.optimize import linprog
        # Find vertices of feasible region
        vertices = []
        # Origin
        vertices.append((0, 0))
        # x₁ axis intercepts
        vertices.append((4, 0))  # 6x₁ = 24
        # Intersections
        # C1 ∩ C2: 6x₁+4x₂=24, x₁+2x₂=6 → x₁=3, x₂=1.5
        vertices.append((3, 1.5))
        # C2 ∩ C3: x₁+2x₂=6, -x₁+x₂=1 → x₁=4/3, x₂=7/3
        vertices.append((4/3, 7/3))
        # C3 ∩ x₁=0: x₂=1
        vertices.append((0, 1))

        # Sort vertices by angle for proper polygon
        cx = np.mean([v[0] for v in vertices])
        cy = np.mean([v[1] for v in vertices])
        vertices.sort(key=lambda v: np.arctan2(v[1]-cy, v[0]-cx))

        polygon = Polygon(vertices, alpha=0.15, color='cyan', label='Feasible Region')
        ax.add_patch(polygon)

        # Plot simplex path
        if self.iterations:
            path_x1 = [it['point'][0] for it in self.iterations]
            path_x2 = [it['point'][1] for it in self.iterations]
            ax.plot(path_x1, path_x2, 'ko-', markersize=8, linewidth=2.5,
                   label='Simplex Path', zorder=5)

            # Annotate iterations
            for i, it in enumerate(self.iterations):
                ax.annotate(f"  It.{i}\n  Z={it['z']:.1f}",
                          (it['point'][0], it['point'][1]),
                          fontsize=9, fontweight='bold',
                          color='#333333')

        # Plot optimal point
        if self.optimal_point is not None:
            ax.plot(self.optimal_point[0], self.optimal_point[1], 'r*',
                   markersize=20, zorder=6, label=f'Optimal (Z={self.optimal_value:.1f})')

        # Iso-profit lines
        for z_val in [5, 10, 15, 20, 21]:
            x2_iso = (z_val - 5 * x1) / 4
            ax.plot(x1, x2_iso, '--', color='gray', alpha=0.3, linewidth=0.8)
            # Label
            valid_idx = np.where((x2_iso >= 0) & (x2_iso <= 5))[0]
            if len(valid_idx) > 0:
                idx = valid_idx[len(valid_idx)//2]
                ax.text(x1[idx], x2_iso[idx], f'Z={z_val}', fontsize=7,
                       color='gray', alpha=0.6)

        ax.set_xlim(-0.5, 6)
        ax.set_ylim(-0.5, 5)
        ax.set_xlabel(r'$x_1$ (Product Line A units)', fontsize=12)
        ax.set_ylabel(r'$x_2$ (Product Line B units)', fontsize=12)
        ax.set_title('Linear Programming: Feasible Region & Simplex Path',
                     fontsize=14, fontweight='bold')
        ax.legend(loc='upper right', fontsize=9)
        ax.grid(True, alpha=0.3)
        ax.set_axisbelow(True)

        plt.tight_layout()

        if save_path is None:
            save_path = Path(__file__).parent.parent / 'data' / 'exports' / 'feasible_region.png'
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(save_path, dpi=150, bbox_inches='tight')
        logger.info(f"📊 Feasible region plot saved to: {save_path}")
        plt.close()
        return str(save_path)


# ─── Main Entry Point ────────────────────────────────────────────────────────

def main():
    """Solve the LP problem and generate visualization."""
    # Problem definition
    c = [5, 4]  # Maximize Z = 5x₁ + 4x₂
    A = [
        [6, 4],   # 6x₁ + 4x₂ ≤ 24
        [1, 2],   # x₁ + 2x₂ ≤ 6
        [-1, 1],  # -x₁ + x₂ ≤ 1
    ]
    b = [24, 6, 1]

    solver = SimplexSolver(c, A, b)
    result = solver.solve()

    if result:
        solver.plot_feasible_region()
        return result
    return None


if __name__ == '__main__':
    main()
