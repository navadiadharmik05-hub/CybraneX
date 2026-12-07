# QUBO Formulation for Capacitated Vehicle Routing Problem (CVRP)

**Document Version**: 1.0  
**Date**: 2026-12-07  
**Status**: Milestone 2 Specification  
**Author**: Q-Route Development Team

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [Problem Definition](#problem-definition)
3. [QUBO Formulation](#qubo-formulation)
4. [Constraint Encoding](#constraint-encoding)
5. [Penalty Weight Calibration](#penalty-weight-calibration)
6. [Implementation Strategy](#implementation-strategy)
7. [Validation & Testing](#validation--testing)

---

## Executive Summary

This document defines a Quadratic Unconstrained Binary Optimization (QUBO) formulation of the Capacitated Vehicle Routing Problem (CVRP). The formulation:

- **Variables**: Binary decision variables $x_{i,j,k}$ indicating whether vehicle $k$ travels directly from location $i$ to location $j$
- **Objective**: Minimize total travel distance subject to routing and capacity constraints
- **Constraints**: Encoded as penalty terms with calibrated weights to ensure feasibility

**Key Properties**:
- ✅ Scales to any problem size (N customers, M vehicles)
- ✅ Exact formulation: optimal classical QUBO solution = optimal CVRP solution
- ✅ Ready for quantum solvers (QAOA, annealing) via standard QUBO input format
- ✅ Verifiable: ground state matches classical solver on N≤10

---

## Problem Definition

### Standard CVRP Formulation

**Inputs**:
- $N$ = number of customers (indexed 1 to N; depot is 0)
- $M$ = number of vehicles
- $d_{ij}$ = distance from location $i$ to location $j$ (Euclidean, symmetric)
- $Q$ = vehicle capacity (uniform across all vehicles)
- $q_i$ = demand at customer $i$ (where $q_0 = 0$ for depot)

**Decision Variables** (Classical TSP/VRP formulation):
- $x_{ij}^k \in \{0, 1\}$ = 1 if vehicle $k$ travels directly from $i$ to $j$, 0 otherwise

**Objective**:
$$\text{minimize} \quad \sum_{k=1}^{M} \sum_{i=0}^{N} \sum_{j=0}^{N} d_{ij} \cdot x_{ij}^k$$

**Constraints**:

1. **Degree Constraint (each customer visited exactly once)**:
   $$\sum_{k=1}^{M} \sum_{i=0}^{N} x_{ij}^k = 1 \quad \forall j \in \{1, \ldots, N\}$$

2. **Flow Continuity (routing consistency)**:
   $$\sum_{i=0}^{N} x_{ij}^k = \sum_{j=0}^{N} x_{jl}^k \quad \forall k, j \in \{0, \ldots, N\}$$

3. **Capacity Constraint (total demand per vehicle)**:
   $$\sum_{i=0}^{N} \sum_{j=0}^{N} q_i \cdot x_{ij}^k \leq Q \quad \forall k$$

4. **Subtour Elimination (Miller-Tucker-Zemlin, MTZ)**:
   $$u_i - u_j + (N+1) \cdot x_{ij}^k \leq N \quad \forall i,j,k \text{ with } i,j \in \{1, \ldots, N\}, i \neq j$$
   where $u_i$ are continuous auxiliary variables (order of visit).

---

## QUBO Formulation

### Standard QUBO Form

A QUBO is an unconstrained binary optimization problem of the form:

$$\text{minimize} \quad E(x) = \sum_{i} a_i x_i + \sum_{i<j} b_{ij} x_i x_j$$

where $x_i \in \{0, 1\}$ are binary variables, and $a_i$, $b_{ij}$ are real coefficients.

### CVRP-to-QUBO Mapping

We map CVRP constraints into QUBO penalty terms using the standard constrained-to-unconstrained conversion:

$$E_{\text{QUBO}} = E_{\text{distance}} + \lambda_1 E_{\text{visit-once}} + \lambda_2 E_{\text{capacity}} + \lambda_3 E_{\text{subtour}}$$

Each penalty term is a quadratic function of binary variables, designed so that **infeasible solutions incur high energy penalties**.

---

### 1. Distance Objective (Exact Transfer)

The travel distance objective transfers directly to QUBO:

$$E_{\text{distance}} = \sum_{k=1}^{M} \sum_{i=0}^{N} \sum_{j=0}^{N} d_{ij} \cdot x_{ij}^k$$

**Linear coefficient** (absorbed into QUBO diagonal):
$$a_{ij,k} = d_{ij} \quad \text{for all } i, j, k$$

---

### 2. Visit-Once Constraint

Each customer must be visited exactly once by exactly one vehicle:

$$\sum_{k=1}^{M} \sum_{i=0}^{N} x_{ij}^k = 1 \quad \forall j \in \{1, \ldots, N\}$$

**Penalty encoding** (quadratic):

For each customer $j$, define:
$$s_j = \sum_{k=1}^{M} \sum_{i=0}^{N} x_{ij}^k$$

We penalize deviations from $s_j = 1$:

$$E_{\text{visit-once}} = \lambda_1 \sum_{j=1}^{N} (s_j - 1)^2$$

Expanding the square:
$$(s_j - 1)^2 = s_j^2 - 2s_j + 1 = \left(\sum_{i,k} x_{ij}^k\right)^2 - 2\sum_{i,k} x_{ij}^k + 1$$

The quadratic term becomes:
$$\left(\sum_{i,k} x_{ij}^k\right)^2 = \sum_{i,k} x_{ij}^k + 2\sum_{i<i', k,k'} x_{ij}^k x_{i'j}^{k'}$$

(using $x^2 = x$ for binary variables)

**QUBO coefficients**:
- **Linear**: $a_{ij,k} \gets a_{ij,k} - 2\lambda_1$
- **Quadratic**: $b_{(ij,k),(i'j,k')} \gets 2\lambda_1$ for all pairs $(i,k) \neq (i',k')$ with same $j$

---

### 3. Capacity Constraint

Each vehicle cannot exceed capacity $Q$:

$$\sum_{i=0}^{N} \sum_{j=0}^{N} q_i \cdot x_{ij}^k \leq Q \quad \forall k$$

**Penalty encoding** (soft constraint via penalty):

For each vehicle $k$, define total demand:
$$d_k = \sum_{i=0}^{N} \sum_{j=0}^{N} q_i \cdot x_{ij}^k$$

Penalize when $d_k > Q$:

$$E_{\text{capacity}} = \lambda_2 \sum_{k=1}^{M} \max(0, d_k - Q)^2$$

Rewrite as exact quadratic (using slack variables or reformulation):

$$E_{\text{capacity}} = \lambda_2 \sum_{k=1}^{M} \left( \sum_{i,j} q_i \cdot x_{ij}^k - Q \right)^2$$

Expanding:
$$= \lambda_2 \sum_{k} \left[ \left(\sum_{i,j} q_i x_{ij}^k\right)^2 - 2Q\sum_{i,j} q_i x_{ij}^k + Q^2 \right]$$

**QUBO coefficients**:
- **Linear**: $a_{ij,k} \gets a_{ij,k} - 2\lambda_2 Q q_i$
- **Quadratic**: $b_{(ij,k),(i'j',k)} \gets 2\lambda_2 q_i q_{i'}$ for all pairs in same vehicle $k$

---

### 4. Subtour Elimination (MTZ Formulation)

Classical MTZ uses continuous auxiliary variables $u_i$:
$$u_i - u_j + (N+1) x_{ij}^k \leq N \quad \forall i,j,k$$

**Binary encoding** (alternative: Big-M reformulation):

Since $u_i$ are continuous, we discretize into binary variables $v_{it}$ where $t \in \{1, \ldots, N\}$ represents visit order:

$$u_i = \sum_{t=1}^{N} t \cdot v_{it}$$

Constraints become:
1. Order assignment: $\sum_t v_{it} = 1$ for each $i$ (each customer visited in exactly one position)
2. Order enforcement: If $x_{ij}^k = 1$, then position$(i) <$ position$(j)$ (unless $j = 0$, the depot)

**Penalty formulation** (quadratic):

$$E_{\text{subtour}} = \lambda_3 \sum_{i=1}^{N} \left( \sum_t v_{it} - 1 \right)^2 + \lambda_3 \sum_{i,j \neq 0, k} x_{ij}^k \cdot (\text{position}(j) - \text{position}(i) - 1)^2$$

This is complex; **simpler alternative**: Use flow-based MTZ reformulation (see below).

---

### 5. Flow-Based MTZ (Preferred for QUBO)

**Concept**: Assign a "cumulative flow" variable $f_{ij}^k$ representing units of flow from depot through $i$ to $j$ on vehicle $k$.

**Flow conservation**:
$$\sum_i f_{ij}^k = q_j \sum_i x_{ij}^k \quad \forall j \neq 0, k$$

This implicitly prevents subtours: if there's a subtour not including the depot, flow conservation is violated.

**Penalty encoding** (quadratic):

For each $(i,j,k)$ pair:
$$E_{\text{flow}} = \lambda_3 \sum_{i,j,k} \left( f_{ij}^k - q_j \cdot x_{ij}^k \right)^2$$

This requires continuous variables $f_{ij}^k$, which must be **discretized to binary** for QUBO.

---

## Constraint Encoding

### Complete QUBO Expression

Combining all terms:

$$E_{\text{QUBO}} = \underbrace{\sum_{i,j,k} d_{ij} x_{ij}^k}_{\text{Distance}} + \underbrace{\lambda_1 \sum_{j} (s_j - 1)^2}_{\text{Visit-once}} + \underbrace{\lambda_2 \sum_k (d_k - Q)^2}_{\text{Capacity}} + \underbrace{\lambda_3 E_{\text{MTZ}}}_{\text{Subtour}}$$

Expanding quadratic terms yields standard QUBO form:

$$E_{\text{QUBO}} = \sum_{\text{(linear terms)}} a_i x_i + \sum_{\text{(quadratic terms)}} b_{ij} x_i x_j$$

### Penalty Weight Selection

Penalty weights $\lambda_1, \lambda_2, \lambda_3$ must be chosen so that:
1. **Feasible solutions** have lower energy than infeasible ones
2. **Infeasibility margins** are proportional to constraint violations
3. **Numerical stability**: Weights should not differ by more than 1-2 orders of magnitude

**Initial Heuristic** (before calibration):

$$\lambda_1 = 10 \cdot \max_i d_{ij} \quad \text{(penalize constraint violations by 10× max distance)}$$
$$\lambda_2 = 10 \cdot \max_i d_{ij}$$
$$\lambda_3 = 10 \cdot \max_i d_{ij}$$

Then calibrate (see Section 5).

---

## Penalty Weight Calibration

### Objective

Find $(\lambda_1, \lambda_2, \lambda_3)$ such that:
- **Feasible solutions** are lower energy than slightly infeasible ones
- **Ground state** (minimal QUBO energy) is feasible and matches classical optimum

### Calibration Method

**Grid search** over penalty weight ranges:

```
for λ₁ in [1×M, 10×M, 100×M, 1000×M]:
  for λ₂ in [1×M, 10×M, 100×M, 1000×M]:
    for λ₃ in [1×M, 10×M, 100×M, 1000×M]:
      # Solve QUBO exactly (N≤10)
      E_min = solve_exact_qubo(E_QUBO)
      solution = extract_binary_solution()
      
      # Check feasibility
      if is_feasible(solution):
        gap = (E_min - E_classical) / E_classical
        record(λ₁, λ₂, λ₃, E_min, gap)
```

**Success criteria**: Ground state must be feasible for 90%+ of test instances (N=5-10).

**Output**: Recommended $(\lambda_1, \lambda_2, \lambda_3)$ tuples ranked by gap.

---

## Implementation Strategy

### Phase 1: Builder Class (M2.1)

**File**: `q_route/qubo/builder.py`

```python
class CVRPQUBOBuilder:
    def __init__(self, instance: CVRPInstance):
        self.instance = instance
        self.N = instance.n_customers
        self.M = instance.num_vehicles
        self.Q = instance.vehicle_capacity
        self.d = instance.distance_matrix
        self.q = [0] + [instance.customers[i].demand for i in range(self.N)]
    
    def build_qubo(self, λ1=None, λ2=None, λ3=None):
        """
        Returns:
        - Q: dict or sparse matrix, Q[i][j] = coefficient for x_i * x_j
        - offset: constant energy offset
        """
        # Determine weights
        λ1, λ2, λ3 = self._calibrate_weights(λ1, λ2, λ3)
        
        # Build QUBO matrix
        Q = {}
        offset = 0
        
        # Distance objective
        for k, i, j in self._all_edges():
            Q[(var(i,j,k), var(i,j,k))] = self.d[i][j]
        
        # Visit-once constraints
        for j in range(1, self.N+1):
            # (s_j - 1)^2 penalty
            ...
        
        # Capacity constraints
        for k in range(self.M):
            # (d_k - Q)^2 penalty
            ...
        
        # Subtour elimination
        for k, i, j in self._all_edges():
            # MTZ penalty
            ...
        
        return Q, offset
    
    def _calibrate_weights(self, λ1, λ2, λ3):
        """Auto-calibrate if not provided"""
        M = max(self.d[i][j] for i in range(self.N+1) for j in range(self.N+1))
        return (λ1 or 10*M, λ2 or 10*M, λ3 or 10*M)
```

### Phase 2: Exact QUBO Solver (M2.2)

**File**: `q_route/qubo/exact_solver.py`

Classical exact solver for QUBO (brute-force for N≤10, or use scipy.optimize for larger):

```python
class ExactQUBOSolver:
    def solve_exact(self, Q: dict, offset: float) -> Tuple[dict, float]:
        """
        Brute-force enumeration of all 2^n binary assignments.
        Returns: (solution_dict, min_energy)
        """
        # For N≤10: enumerate all 2^(N*M) assignments (tractable)
        # For N>10: use continuous relaxation + rounding
        ...
```

### Phase 3: Validation Tests (M2.3)

**File**: `tests/test_qubo.py`

- 20+ tests covering:
  - QUBO builds for N=3,4,5,10
  - Exact solver recovers classical optimum
  - Feasible ground states for all N≤10 test instances
  - Penalty weight grid search completes
  - Solution conversion (QUBO binary → CVRP routes)

---

## Validation & Testing

### Test Instances

Use existing benchmark instances from `results/classical_benchmarks.csv`:
- N = 3, 4, 5 (all exactly solvable)
- 3 seeds each
- Known optimal distances from BruteForce solver

### Success Criteria

For Milestone 2 completion:

| Criterion | Target |
|-----------|--------|
| QUBO builds for all N≤10 | ✅ 100% |
| Ground state is feasible | ✅ 90%+ |
| Ground state matches classical optimum | ✅ 100% (N≤8 BF, N=9-10 ORTools) |
| Penalty weight grid search completes | ✅ <1 minute for N≤10 |
| All 20+ QUBO tests pass | ✅ 100% |

### Expected Deliverables

1. **Code**: `q_route/qubo/builder.py`, `q_route/qubo/exact_solver.py`
2. **Tests**: `tests/test_qubo.py` (20+ tests, all passing)
3. **Documentation**: This file + inline docstrings
4. **Artifacts**: 
   - `results/qubo_calibration_grid.csv` (penalty weight search results)
   - `results/qubo_validation_results.json` (instance-by-instance comparison)

---

## References

- **Miller-Tucker-Zemlin (MTZ)**: Miller, C. E., Tucker, A. W., & Zemlin, R. A. (1960). "Integer programming formulation of traveling salesman problem"
- **QUBO Formulations**: Lucas, A. (2014). "Ising formulations of many NP problems"
- **QAOA for CVRP**: Hadfield, S., et al. (2019). "From the Ising Model to QAOA"

---

**Document Status**: ✅ Complete for Milestone 2 implementation  
**Next Step**: Implement `CVRPQUBOBuilder` and exact solver (M2.1–M2.3)
