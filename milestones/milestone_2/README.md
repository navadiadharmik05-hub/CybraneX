# Milestone 2: QUBO Formulation & Exact Verification — Complete

**Date**: 2026-12-07  
**Status**: ✅ **COMPLETE & VERIFIED**  
**Tests**: 101/101 passing (41 M1 core + 43 CLI + 17 QUBO = 100% success rate)  
**Repository**: https://github.com/navadiadharmik05-hub/CybraneX

---

## 🎯 What Was Delivered

Milestone 2 rebuilt the QUBO module around four actual modules in `q_route/qubo/`:

| Module | File | Purpose |
|--------|------|---------|
| `RouteQUBOBuilder` | `q_route/qubo/route_qubo.py` | Exact position-based single-vehicle TSP QUBO (`N_c^2` qubits) |
| `CapacityClusterQUBOBuilder` | `q_route/qubo/cluster_qubo.py` | Capacity-constrained customer clustering QUBO (`y_{i,k}` + binary slack bits) |
| `ExactQUBOSolver` | `q_route/qubo/exact_solver.py` | Vectorized NumPy exact ground-state enumeration (pure NumPy, no SciPy) |
| QUBO<->Ising conversion | `q_route/qubo/ising.py` | `qubo_to_ising`, `evaluate_ising`, `ising_to_pauli_terms`, `x_to_z`, `z_to_x` |

### 1. RouteQUBOBuilder — Single-Vehicle TSP QUBO

Binary variables `x_{i,p} ∈ {0, 1}` = 1 if customer `i` is placed at position `p` in the route.

**Route**: `0 (depot) → route[0] → ... → route[N_c-1] → 0 (depot)`. Depot fixed at both ends, not a decision variable.

**Energy**: `E(x) = E_distance(x) + A * E_onehot(x)` where `E_onehot` enforces row one-hot (each customer visited once) and column one-hot (each position filled once). `A` is auto-calibrated to `max_tour_length + 1` so no infeasible bitstring can ever beat a feasible tour.

**Qubit count**: `N_c^2` — 4 (N_c=2), 9 (N_c=3), 16 (N_c=4). N_c=5 gives 25, exceeding the 20-qubit exact-solver ceiling.

### 2. CapacityClusterQUBOBuilder — Capacity-Constrained Clustering

Assignment variables `y_{i,k} ∈ {0, 1}` = 1 if customer `i` assigned to vehicle `k` (N·M qubits), plus binary-encoded slack bits per vehicle to turn `load_k <= Q` into an exact equality `sum_i q_i*y_{i,k} + slack_k == Q`.

**Energy**: `E(y,s) = B * E_assignment + C * E_capacity + w * E_proximity`.

Demands/capacity scaled by GCD to minimize slack qubits: `scaled_Q = Q/g`, `scaled_q_i = q_i/g`.

### 3. ExactQUBOSolver — NumPy Exact Enumeration

Evaluates all `2^n` bitstrings in chunks (`chunk_size` bounds memory). Practical limit `n <= 20`. Zero SciPy dependency — pure NumPy.

### 4. QUBO ↔ Ising Conversion

Pure Python/NumPy, imports neither Qiskit nor SciPy. `qubo_to_ising`/`evaluate_ising`/`ising_to_pauli_terms` are Qiskit-2.x-ready (`SparsePauliOp.from_list` consumable `(pauli_string, coeff)` tuples). Energy-exact: `evaluate_ising` equals `qubo_energy` across all `2^n` bitstrings (verified to `< 1e-9`).

---

## 📊 Test Results

```
$ pytest -v
101 passed
```

Breakdown:

| Suite | Tests | Status |
|-------|-------|--------|
| Milestone 1 Core (env + classical solvers) | 41 | passed |
| Milestone 1 CLI | 43 | passed |
| Milestone 2 QUBO | 17 | passed |
| **Total** | **101** | **passed** |

Qubit counts tested in `RouteQUBOBuilder`:
* N_c = 2 → **4 qubits**
* N_c = 3 → **9 qubits**
* N_c = 4 → **16 qubits** (upper ceiling for exact verification)

Verified optimality gap against `BruteForceSolver`: **0.0%** (within 1e-6) on all 9 single-vehicle instances (3 sizes × 3 seeds). Every infeasible bitstring has energy strictly above the feasible optimum.

---

## 🔄 What This Replaces

The previous `q_route/qubo/builder.py` (`CVRPQUBOBuilder`, edge-based `x_{ij}^k` variables, MTZ flow formulation, `QUBOConfig`) and `tests/test_qubo.py` (21 builder tests) were **replaced** by the four modules above plus a rebuilt `tests/test_qubo.py` (17 tests). No references to deleted `builder.py`, `scipy`, `OperatorV2`, or Qiskit `qaoa_ansatz` remain in the codebase; Qiskit 2.x `SparsePauliOp` + `qaoa_ansatz` integration is deferred to Milestone 3.

---

## 📁 Files

```
q_route/qubo/
├── __init__.py      # Exports: RouteQUBOBuilder, CapacityClusterQUBOBuilder,
│                    #          ExactQUBOSolver, qubo_to_ising, evaluate_ising,
│                    #          ising_to_pauli_terms, x_to_z, z_to_x
├── route_qubo.py    # RouteQUBOBuilder (position-based single-vehicle TSP)
├── cluster_qubo.py  # CapacityClusterQUBOBuilder (capacity-constrained clustering)
├── ising.py         # QUBO <-> Ising conversion (Qiskit-2.x-ready)
└── exact_solver.py  # ExactQUBOSolver (NumPy enumeration)

tests/
└── test_qubo.py     # 17 QUBO tests (optimality, capacity, Ising equivalence)

docs/
└── QUBO_FORMULATION.md  # Mathematical spec (v2.0, matches rebuilt code)

milestones/milestone_2/
├── README.md                 # This file
├── MILESTONE_2_QUBO_BUILDER_COMPLETE.md  # Full delivery report
└── QUBO_FORMULATION.md       # Exact copy of docs/QUBO_FORMULATION.md
```

---

## ✅ Verification Checklist

- ✅ **4 actual modules documented** (`route_qubo.py`, `cluster_qubo.py`, `ising.py`, `exact_solver.py`)
- ✅ **No references to deleted `builder.py`, `scipy`, or `OperatorV2`**
- ✅ **101/101 tests passing** (41 M1 core + 43 CLI + 17 QUBO)
- ✅ **0.0% optimality gap vs `BruteForceSolver`** on `N_c ∈ {2, 3, 4}` (up to 16 qubits)
- ✅ **Qubit counts verified**: 4 / 9 / 16 for N_c = 2 / 3 / 4
- ✅ **Qiskit 2.x `SparsePauliOp` + `qaoa_ansatz` path documented** for M3, no runtime dependency

---

**Status**: Milestone 2 ✅ **Complete & Verified**  
**Next Phase**: Milestone 3 (QAOA Implementation, Qiskit 2.x)
