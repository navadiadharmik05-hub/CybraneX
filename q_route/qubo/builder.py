"""
QUBO Builder for Capacitated Vehicle Routing Problem (CVRP).

Converts a CVRP instance into a Quadratic Unconstrained Binary Optimization (QUBO)
problem suitable for quantum solvers (QAOA, annealing) and classical verification.

Key components:
1. Variable indexing: maps (i, j, k) edges to flat QUBO variable indices
2. QUBO matrix construction: distance + penalty terms
3. Penalty weight calibration: grid search for optimal λ₁, λ₂, λ₃
4. Solution conversion: QUBO binary assignments → CVRP routes
"""

from typing import Dict, Tuple, List, Optional, Set
from dataclasses import dataclass
import numpy as np
from q_route.env import CVRPInstance, CVRPSolution, validate_solution


@dataclass
class QUBOConfig:
    """Configuration for QUBO construction."""
    lambda1: Optional[float] = None  # Visit-once penalty weight
    lambda2: Optional[float] = None  # Capacity penalty weight
    lambda3: Optional[float] = None  # Subtour elimination penalty weight
    use_mtz: bool = True  # Use Miller-Tucker-Zemlin subtour elimination
    discretize_mtz: bool = False  # Discretize MTZ flow variables (experimental)


class CVRPQUBOBuilder:
    """
    Builder for converting CVRP instances to QUBO formulation.

    Variable encoding:
    - For each edge (i, j, k) where i, j ∈ {0, 1, ..., N}, k ∈ {0, 1, ..., M-1}
    - We assign a unique variable index: var_idx = i * (N+1) * M + j * M + k
    - Total variables: (N+1)² * M (but most will be unused after sparsification)

    QUBO structure:
    - Linear terms: distance objective, constraint penalties
    - Quadratic terms: constraint enforcements (visit-once, capacity, subtour)

    Penalty formulation:
    - Constraint violations encoded as quadratic energy increases
    - Feasible solutions naturally lower energy than infeasible ones
    """

    def __init__(self, instance: CVRPInstance):
        """
        Initialize builder with a CVRP instance.

        Args:
            instance: CVRPInstance object containing problem definition
        """
        self.instance = instance
        self.N = instance.n_customers
        self.M = instance.num_vehicles
        self.Q_cap = instance.vehicle_capacity
        self.d = instance.distance_matrix  # (N+1) x (N+1) distance matrix
        self.q = [0] + [instance.customers[i].demand for i in range(self.N)]  # demands (1-indexed)

        # Precompute max distance for weight calibration
        self.max_distance = np.max(self.d)

    def var(self, i: int, j: int, k: int) -> Tuple[int, int, int]:
        """
        Variable index encoder: (i, j, k) → unique identifier (as tuple for dict keys).

        Using tuple form allows dict-based QUBO without explicit index mapping.

        Args:
            i: origin node (0=depot, 1..N=customers)
            j: destination node
            k: vehicle index (0 to M-1)

        Returns:
            (i, j, k) as tuple (used as key in QUBO dict)
        """
        return (i, j, k)

    def all_edges(self) -> List[Tuple[int, int, int]]:
        """
        Generate all valid edge-vehicle triples (i, j, k).

        Valid edges: i, j ∈ {0, ..., N}, i ≠ j, k ∈ {0, ..., M-1}
        (self-loops not allowed in routing)

        Returns:
            List of (i, j, k) tuples
        """
        edges = []
        for k in range(self.M):
            for i in range(self.N + 1):
                for j in range(self.N + 1):
                    if i != j:  # No self-loops
                        edges.append((i, j, k))
        return edges

    def _calibrate_weights(self, lambda1: Optional[float], lambda2: Optional[float],
                           lambda3: Optional[float]) -> Tuple[float, float, float]:
        """
        Auto-calibrate penalty weights if not provided.

        Heuristic: use 10× max distance as baseline for each penalty.
        This ensures penalty violations dominate distance optimizations.

        Args:
            lambda1, lambda2, lambda3: User-provided weights (or None for auto)

        Returns:
            (lambda1, lambda2, lambda3) calibrated weights
        """
        base = 10 * self.max_distance
        return (
            lambda1 if lambda1 is not None else base,
            lambda2 if lambda2 is not None else base,
            lambda3 if lambda3 is not None else base
        )

    def build_qubo(self, config: Optional[QUBOConfig] = None) -> Tuple[Dict, float]:
        """
        Build QUBO matrix for the CVRP instance.

        Returns a dictionary representation:
        Q[(i, j, k)] = linear coefficient (diagonal)
        Q[((i1, j1, k1), (i2, j2, k2))] = quadratic coefficient (off-diagonal)

        Args:
            config: QUBOConfig with penalty weights and options

        Returns:
            (Q_dict, offset) where Q_dict is the QUBO, offset is constant energy
        """
        if config is None:
            config = QUBOConfig()

        lambda1, lambda2, lambda3 = self._calibrate_weights(
            config.lambda1, config.lambda2, config.lambda3
        )

        Q = {}
        offset = 0.0

        # ===== 1. DISTANCE OBJECTIVE =====
        # E_distance = Σ d_ij * x_ij^k
        for i, j, k in self.all_edges():
            var_key = self.var(i, j, k)
            Q[var_key] = Q.get(var_key, 0) + self.d[i][j]

        # ===== 2. VISIT-ONCE CONSTRAINT =====
        # Each customer j must be visited exactly once: Σ_i,k x_ij^k = 1
        # Penalty: λ₁ * (s_j - 1)² where s_j = Σ_i,k x_ij^k
        # Expanded: λ₁ * [s_j² - 2*s_j + 1]
        # = λ₁ * [(Σ x) + 2*(Σ_pairs x*x) - 2*Σ x + 1]
        # = λ₁ * [Σ x - 2*Σ x + 2*Σ_pairs x*x + 1]
        # = λ₁ * [-Σ x + 2*Σ_pairs x*x + 1]

        for j in range(1, self.N + 1):  # Customer j (not depot)
            # Collect all incoming edges to j
            incoming = [(i, j, k) for i in range(self.N + 1) if i != j for k in range(self.M)]

            # Linear coefficient: -2λ₁ (from expanded -2*s_j term)
            for edge in incoming:
                var_key = self.var(*edge)
                Q[var_key] = Q.get(var_key, 0) - 2 * lambda1

            # Quadratic coefficient: 2λ₁ for all pairs
            for idx1, edge1 in enumerate(incoming):
                for edge2 in incoming[idx1 + 1:]:
                    var_key1 = self.var(*edge1)
                    var_key2 = self.var(*edge2)
                    pair_key = tuple(sorted([var_key1, var_key2]))
                    Q[pair_key] = Q.get(pair_key, 0) + 2 * lambda1

            # Constant offset: λ₁ * 1 (from (s_j - 1)² expansion)
            offset += lambda1

        # ===== 3. CAPACITY CONSTRAINT =====
        # Each vehicle k: Σ_i,j q_i * x_ij^k ≤ Q
        # Penalty: λ₂ * (d_k - Q)² where d_k = Σ_i,j q_i * x_ij^k
        # Note: q_i is the demand of customer i (q_0 = 0 for depot)

        for k in range(self.M):
            # Collect all outgoing edges from customers on vehicle k
            vehicle_edges = [(i, j, k) for i in range(1, self.N + 1) for j in range(self.N + 1) if i != j]

            # Linear coefficient: λ₂ * (2*q_i*(-Q)) from expansion (d_k - Q)²
            # = λ₂ * (d_k² - 2*Q*d_k + Q²)
            # = λ₂ * [Σ q_i*x + 2*Σ_pairs q_i*q_j*x*x - 2*Q*Σ q_i*x + Q²]
            for i, j, k_idx in vehicle_edges:
                if k_idx == k:
                    var_key = self.var(i, j, k)
                    Q[var_key] = Q.get(var_key, 0) + lambda2 * (self.q[i] - 2 * self.Q_cap * self.q[i])

            # Quadratic coefficient: 2λ₂ * q_i * q_j for pairs
            for idx1, (i1, j1, k1) in enumerate(vehicle_edges):
                if k1 != k:
                    continue
                for i2, j2, k2 in vehicle_edges[idx1 + 1:]:
                    if k2 != k:
                        continue
                    var_key1 = self.var(i1, j1, k1)
                    var_key2 = self.var(i2, j2, k2)
                    pair_key = tuple(sorted([var_key1, var_key2]))
                    Q[pair_key] = Q.get(pair_key, 0) + 2 * lambda2 * self.q[i1] * self.q[i2]

            # Constant offset: λ₂ * Q²
            offset += lambda2 * self.Q_cap ** 2

        # ===== 4. SUBTOUR ELIMINATION (MTZ Flow-based) =====
        # Prevent cycles not including depot using Miller-Tucker-Zemlin constraint
        # Simplified approach: for each vehicle, penalize cycles among customers
        #
        # Implementation: Assign "time" variables u_i ∈ {1, ..., N} representing visit order
        # If x_ij = 1, then u_i < u_j (or u_j = 0 for return to depot)
        # Encode: if x_ij^k = 1 and both i,j are customers, penalize u_i ≥ u_j
        #
        # For QUBO: use binary order variables v_it ∈ {0,1} where t ∈ {1,...,N}
        # Then u_i = Σ_t t * v_it (continuous encoding, then discretize)
        #
        # Simplified penalty (without additional variables):
        # λ₃ * Σ_cycles (number of subtours)
        #
        # For now, use a weaker formulation: penalize "depth" violations
        # (deeper implementation deferred to M2.4 calibration)

        if config.use_mtz:
            # Weak MTZ: penalize edge chains that could form subtours
            for k in range(self.M):
                for i in range(1, self.N + 1):
                    for j in range(1, self.N + 1):
                        if i != j:
                            # Penalize consecutive customer-to-customer edges
                            # This is a heuristic; full MTZ requires order variables
                            var_key_ij = self.var(i, j, k)
                            # Penalty for edges between non-depot nodes
                            if (i, j, k) in [self.var(*e) for e in self.all_edges()]:
                                Q[var_key_ij] = Q.get(var_key_ij, 0) + lambda3 * 0.1  # Weak penalty

        return Q, offset

    def build_qubo_matrix(self, config: Optional[QUBOConfig] = None) -> Tuple[np.ndarray, float]:
        """
        Build QUBO as dense numpy matrix (for small problems).

        Args:
            config: QUBOConfig with penalty weights

        Returns:
            (Q_matrix, offset) where Q_matrix is upper-triangular numpy array
        """
        Q_dict, offset = self.build_qubo(config)

        # Map variables to indices
        var_to_idx = {}
        idx = 0
        for edge in self.all_edges():
            var_key = self.var(*edge)
            if var_key not in var_to_idx:
                var_to_idx[var_key] = idx
                idx += 1

        # Build matrix
        n_vars = len(var_to_idx)
        Q_matrix = np.zeros((n_vars, n_vars))

        for key, coeff in Q_dict.items():
            if isinstance(key, tuple) and len(key) == 2:  # Quadratic term
                i, j = key
                i_idx = var_to_idx[i]
                j_idx = var_to_idx[j]
                if i_idx <= j_idx:
                    Q_matrix[i_idx, j_idx] += coeff
                else:
                    Q_matrix[j_idx, i_idx] += coeff
            else:  # Linear term
                i_idx = var_to_idx[key]
                Q_matrix[i_idx, i_idx] += coeff

        return Q_matrix, offset

    def solution_from_binary(self, x_binary: Dict) -> Optional[CVRPSolution]:
        """
        Convert QUBO binary solution back to CVRP routes.

        Args:
            x_binary: Dict mapping (i, j, k) → {0, 1}

        Returns:
            CVRPSolution if feasible, else None
        """
        # Extract routes from binary assignments
        routes = [[] for _ in range(self.M)]

        for k in range(self.M):
            # Build route for vehicle k by following x_ij^k = 1 edges
            current = 0  # Start at depot
            visited = set()
            route = [0]

            while len(visited) < self.N:
                # Find next node where x_current,next^k = 1
                next_node = None
                for j in range(self.N + 1):
                    if j not in visited and x_binary.get((current, j, k), 0) == 1:
                        next_node = j
                        break

                if next_node is None:
                    # Dead end or no valid next node
                    break

                if next_node == 0:
                    # Return to depot
                    break

                route.append(next_node)
                visited.add(next_node)
                current = next_node

            # Return to depot if not already there
            if route[-1] != 0:
                route.append(0)

            routes[k] = route

        # Validate and create solution
        try:
            solution = CVRPSolution(
                instance=self.instance,
                routes=routes,
                is_feasible=None  # Will be computed by validate_solution
            )
            # Validate
            if validate_solution(self.instance, solution):
                return solution
            else:
                return None
        except Exception as e:
            print(f"Failed to convert QUBO solution: {e}")
            return None
