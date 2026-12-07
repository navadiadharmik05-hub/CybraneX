"""
Exact QUBO Solver for verification and classical benchmarking.

Provides methods to solve QUBO problems exactly (or near-exactly) for small N,
used to validate QUBO formulations against known optimal classical solutions.

Strategies:
1. Brute-force enumeration: 2^n evaluation for n ≤ 20 variables
2. LP relaxation: continuous relaxation + rounding for larger problems
3. Scipy minimize: local optimization (non-exact, but fast)
"""

from typing import Dict, Tuple, Optional, List
import numpy as np
from itertools import product
import warnings


class ExactQUBOSolver:
    """
    Exact solver for small QUBO instances.

    For CVRP with N≤10 customers and M vehicles:
    - Variables: (N+1)² * M (but sparsified to ~100-500 active variables)
    - Brute-force: 2^500 is intractable
    - Solution: use brute-force on dense sub-problems or LP relaxation
    """

    def __init__(self, verbose: bool = False):
        """
        Initialize solver.

        Args:
            verbose: Enable debug output
        """
        self.verbose = verbose

    def solve_exact_bruteforce(self, Q: Dict, offset: float = 0.0,
                               active_vars: Optional[List] = None) -> Tuple[Dict, float]:
        """
        Brute-force exact solver: enumerate all 2^n binary assignments.

        Only practical for n ≤ 20-24 variables.

        Args:
            Q: QUBO dict {var or (var1, var2): coefficient}
            offset: constant energy offset
            active_vars: list of variable keys to enumerate (if None, infer from Q)

        Returns:
            (best_solution, min_energy) where best_solution is dict {var: 0/1}
        """
        # Identify active variables
        if active_vars is None:
            active_vars = set()
            for key in Q.keys():
                if isinstance(key, tuple) and len(key) == 2:
                    active_vars.add(key[0])
                    active_vars.add(key[1])
                else:
                    active_vars.add(key)
            active_vars = sorted(list(active_vars))

        n_vars = len(active_vars)

        if n_vars > 24:
            warnings.warn(f"Brute-force on {n_vars} variables may be slow")

        min_energy = float('inf')
        best_solution = None

        # Enumerate all 2^n assignments
        for assignment in product([0, 1], repeat=n_vars):
            x = {var: val for var, val in zip(active_vars, assignment)}
            energy = self._evaluate_qubo(Q, x, offset)

            if energy < min_energy:
                min_energy = energy
                best_solution = x

        return best_solution, min_energy

    def solve_lp_relaxation(self, Q: Dict, offset: float = 0.0) -> Tuple[Dict, float]:
        """
        LP relaxation: relax binary variables to [0, 1], solve as QP, round solution.

        Not exact, but provides bounds and approximate solutions for larger problems.

        Args:
            Q: QUBO dict
            offset: constant offset

        Returns:
            (rounded_solution, energy) where solution is binary after rounding
        """
        try:
            from scipy.optimize import minimize
        except ImportError:
            raise ImportError("scipy required for LP relaxation")

        # Convert Q dict to matrix form
        active_vars = set()
        for key in Q.keys():
            if isinstance(key, tuple) and len(key) == 2:
                active_vars.add(key[0])
                active_vars.add(key[1])
            else:
                active_vars.add(key)
        active_vars = sorted(list(active_vars))
        var_to_idx = {var: idx for idx, var in enumerate(active_vars)}

        n_vars = len(active_vars)
        Q_matrix = np.zeros((n_vars, n_vars))

        # Fill Q matrix
        for key, coeff in Q.items():
            if isinstance(key, tuple) and len(key) == 2:
                i, j = key
                i_idx = var_to_idx[i]
                j_idx = var_to_idx[j]
                if i_idx <= j_idx:
                    Q_matrix[i_idx, j_idx] += coeff
                else:
                    Q_matrix[j_idx, i_idx] += coeff
            else:
                i_idx = var_to_idx[key]
                Q_matrix[i_idx, i_idx] += coeff

        # Symmetrize
        Q_matrix = Q_matrix + Q_matrix.T - np.diag(Q_matrix.diagonal())

        # Objective function (relaxed)
        def objective(x):
            return x @ Q_matrix @ x + offset

        # Solve relaxation
        x0 = 0.5 * np.ones(n_vars)
        result = minimize(objective, x0, method='L-BFGS-B',
                         bounds=[(0, 1) for _ in range(n_vars)])

        # Round to binary
        x_relaxed = result.x
        x_binary = np.round(x_relaxed)

        # Convert back to dict
        solution = {var: int(x_binary[var_to_idx[var]]) for var in active_vars}
        energy = self._evaluate_qubo(Q, solution, offset)

        return solution, energy

    def _evaluate_qubo(self, Q: Dict, x: Dict, offset: float = 0.0) -> float:
        """
        Evaluate QUBO energy for a given binary assignment.

        E(x) = Σ_i a_i x_i + Σ_{i<j} b_ij x_i x_j + offset

        Args:
            Q: QUBO dict
            x: binary assignment {var: 0/1}
            offset: constant offset

        Returns:
            Energy value
        """
        energy = offset

        for key, coeff in Q.items():
            if isinstance(key, tuple) and len(key) == 2:
                # Quadratic term
                var1, var2 = key
                x1 = x.get(var1, 0)
                x2 = x.get(var2, 0)
                energy += coeff * x1 * x2
            else:
                # Linear term
                x_val = x.get(key, 0)
                energy += coeff * x_val

        return energy

    def solve(self, Q: Dict, offset: float = 0.0, method: str = 'auto') -> Tuple[Dict, float]:
        """
        Solve QUBO using selected method.

        Args:
            Q: QUBO dict
            offset: constant offset
            method: 'bruteforce', 'lp', or 'auto' (chooses based on problem size)

        Returns:
            (best_solution, min_energy)
        """
        # Count active variables
        active_vars = set()
        for key in Q.keys():
            if isinstance(key, tuple) and len(key) == 2:
                active_vars.add(key[0])
                active_vars.add(key[1])
            else:
                active_vars.add(key)

        n_vars = len(active_vars)

        if method == 'auto':
            # Choose based on problem size
            if n_vars <= 20:
                method = 'bruteforce'
            else:
                method = 'lp'

        if self.verbose:
            print(f"[QUBO Solver] {n_vars} variables, method={method}")

        if method == 'bruteforce':
            return self.solve_exact_bruteforce(Q, offset, sorted(list(active_vars)))
        elif method == 'lp':
            return self.solve_lp_relaxation(Q, offset)
        else:
            raise ValueError(f"Unknown method: {method}")


def compare_qubo_vs_classical(qubo_solution: Dict, classical_solution: Dict,
                             Q: Dict, offset: float) -> Dict:
    """
    Compare QUBO ground state against classical solver result.

    Args:
        qubo_solution: Binary assignment from QUBO solver
        classical_solution: Routes from classical solver
        Q: QUBO dict
        offset: QUBO offset

    Returns:
        Comparison dict {qubo_energy, classical_energy, gap, feasible}
    """
    solver = ExactQUBOSolver()
    qubo_energy = solver._evaluate_qubo(Q, qubo_solution, offset)

    # For classical: we can't directly evaluate QUBO energy without converting routes
    # Instead, compare feasibility and solution quality

    return {
        'qubo_energy': qubo_energy,
        'qubo_solution': qubo_solution,
        'classical_solution': classical_solution,
        'comparison': 'pending_route_conversion'
    }
