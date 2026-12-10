# Milestone 2 QUBO Builder — Complete Delivery Report

**Date**: 2026-12-07  
**Status**: ✅ **COMPLETE & VERIFIED**  
**Tests**: 101/101 passing (41 M1 core + 43 CLI + 17 QUBO = 100% success rate)  
**Repository**: https://github.com/navadiadharmik05-hub/CybraneX

---

## 🎯 What Was Delivered

Milestone 2 rebuilt the QUBO module around **four actual modules** in `q_route/qubo/`:

| Module | File | Role |
|--------|------|------|
| `RouteQUBOBuilder` | `q_route/qubo/route_qubo.py` | Exact position-based single-vehicle TSP QUBO (`N_c^2` qubits) |
| `CapacityClusterQUBOBuilder` | `q_route/qubo/cluster_qubo.py` | Capacity-constrained customer clustering QUBO |
| `ExactQUBOSolver` | `q_route/qubo/exact_solver.py` | Vectorized NumPy exact ground-state enumeration |
| QUBO↔Ising conversion | `q_route/qubo/ising.py` | Qiskit-2.x-ready `SparsePauliOp`-compatible Pauli terms |

The previous edge-based `q_route/qubo/builder.py` (`CVRPQUBOBuilder`, `QUBOConfig`, MTZ flow formulation, `OperatorV2` path) and its 21-test suite were **replaced**. No SciPy dependency, no `builder.py`, no `OperatorV2`, and no Qiskit runtime import remain.

---

## 1. RouteQUBOBuilder — Single-Vehicle TSP QUBO

**File**: `q_route/qubo/route_qubo.py` — class `RouteQUBOBuilder`

### Encoding

Binary variables `x_{i,p} ∈ {0, 1}` = 1 if customer `i` (subset index `0..N_c-1`) is placed at position `p` (`0..N_c-1`) in the route.

Route: `0 (depot) → route[0] → ... → route[N_c-1] → 0 (depot)`. The depot is fixed at start and end; it is **not** a decision variable.

**Qubit count**: `N_c^2` — 4 (N_c=2), 9 (N_c=3), 16 (N_c=4). N_c=5 gives 25, exceeding the 20-qubit exact-solver ceiling.

### Energy

```
E(x) = E_distance(x) + A * E_onehot(x)
```

**Distance objective** (exact transfer):
- Depot → first customer (position 0): `d[0, cust_i] * x_{i,0}`
- Consecutive hops (position p → p+1): `d[cust_i, cust_j] * x_{i,p} * x_{j,p+1}` for `i != j`
- Last customer (position N_c-1) → depot: `d[cust_i, 0] * x_{i,N_c-1}`

**One-hot constraints**:
- Row — each customer visited exactly once: `sum_p x_{i,p} = 1` → linear **-A**, quadratic **+2A**, offset **+A** per customer
- Column — each position filled exactly once: `sum_i x_{i,p} = 1` → same structure

### Penalty calibration

`A` is auto-calibrated to `max_tour_length + 1`, where `max_tour_length` is a rigorous upper bound on any feasible tour (`N_c * max_edge + 2 * max_depot_edge`). Since `A` exceeds any feasible tour length, **no infeasible bitstring can ever beat a feasible tour**, so the QUBO ground state is guaranteed to be a valid permutation.

### Strict decoder

`decode(bits)` checks the entire bitstring:
1. Every variable present and binary (no stray / missing bits).
2. Every row sums to exactly 1.
3. Every column sums to exactly 1.

If valid, builds `depot → customers in position order → depot` and validates via `q_route.env.validate_solution()` (coverage + capacity). Returns a `CVRPSolution` or `None`.

---

## 2. CapacityClusterQUBOBuilder — Capacity-Constrained Clustering

**File**: `q_route/qubo/cluster_qubo.py` — class `CapacityClusterQUBOBuilder`

### Encoding

Assignment variables `y_{i,k} ∈ {0, 1}` = 1 if customer `i` assigned to vehicle `k` (`0..M-1`). **N·M qubits.**

To encode `load_k <= Q` as an exact equality, add binary-encoded slack bits per vehicle:

```
sum_i q_i * y_{i,k} + slack_k == Q
slack_k = sum_b 2^b * s_{k,b}
```

**Qubit count**: `N*M + M * slack_bits`, where `slack_bits` is the number of bits needed to represent `0..scaled_Q`.

### Demand/capacity GCD scaling

Demands and capacity scaled by their GCD `g`:

```
scaled_Q = Q / g
scaled_q_i = q_i / g
```

This reduces `slack_bits = ceil(log2(scaled_Q + 1))`.

### Energy

```
E(y, s) = B * E_assignment + C * E_capacity + w * E_proximity
```

**Assignment** (`B * sum_i (sum_k y_{i,k} - 1)^2`):
* Linear: **-B**, quadratic: **+2B**, offset: **+B** per customer.

**Capacity** (`C * sum_k (sum_i scaled_q_i * y_{i,k} + slack_k - scaled_Q)^2`):
Expands to linear terms in `y` and `s`, quadratic `y-y`, `y-s`, `s-s` terms, plus offset `C * scaled_Q^2` per vehicle.

**Proximity objective** (`w * E_proximity`):
* `w * d[0,i] * y_{i,k}` (linear)
* `w * d[i,j] * y_{i,k} * y_{j,k}` for `i < j` (quadratic)

### Strict decoder

`decode(bits)` checks every variable present/binary/no strays, verifies each customer assigned to exactly one vehicle, and checks `d_k <= Q` for every vehicle (unused/empty vehicles allowed with zero load and zero capacity penalty). Overloaded assignments are rejected. Validates via `validate_solution()`.

---

## 3. ExactQUBOSolver — NumPy Exact Enumeration

**File**: `q_route/qubo/exact_solver.py` — class `ExactQUBOSolver`

Vectorized NumPy exact solver enumerating all `2^n` bitstrings in chunks (`chunk_size` bounds memory). Practical limit `n <= 20` (~1M bitstrings). Returns the ground-state bitstring, minimum energy, and top-k lowest-energy states. **Zero SciPy dependency** — pure NumPy.

---

## 4. QUBO ↔ Ising Conversion

**File**: `q_route/qubo/ising.py` — `qubo_to_ising`, `evaluate_ising`, `ising_to_pauli_terms`, `x_to_z`, `z_to_x`

### Mapping

Using the spin-binary substitution `x_i = (1 - Z_i) / 2`, a QUBO `E(x) = sum_i a_i x_i + sum_{i<j} b_ij x_i x_j + offset` maps to the Ising Hamiltonian `E(Z) = sum_i h_i Z_i + sum_{i<j} J_ij Z_i Z_j + ising_offset` with:

```
h_i         = -a_i / 2 - sum_{j in N(i)} b_ij / 4
J_ij        = b_ij / 4
ising_offset = offset + sum_i a_i / 2 + sum_{i<j} b_ij / 4
```

Diagonal quadratics `b_ii x_i^2 = b_ii x_i` are folded into the linear term.

### Output

* `h`: {qubit_index: linear Z coefficient}
* `J`: {(i, j): ZZ coefficient}, i < j
* `ising_offset`: constant shift

`ising_to_pauli_terms(n_qubits, h, J, ising_offset)` returns Qiskit-2.x-ready `(pauli_string, coeff)` tuples consumable by `SparsePauliOp.from_list` once Qiskit is added (the module itself imports neither Qiskit nor SciPy).

The conversion is **energy-exact**: `evaluate_ising(h, J, offset, z)` equals `qubo_energy(Q, offset, x)` (with `z = 1 - 2x`) across all `2^n` bitstrings, verified to `< 1e-9` max error in tests.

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

Verified optimality gap against `BruteForceSolver`: **0.0%** (within 1e-6) on all 9 single-vehicle instances (3 sizes × 3 seeds). Every infeasible bitstring strictly above the feasible optimum.

---

## ✅ Verification Checklist

- ✅ **QUBO formulation documented**: `docs/QUBO_FORMULATION.md` (v2.0, matches rebuilt code)
- ✅ **Builder implementation complete**: `route_qubo.py` + `cluster_qubo.py`
- ✅ **Solver integration working**: `exact_solver.py` (pure NumPy enumeration)
- ✅ **Ising conversion**: `ising.py` (Qiskit-2.x-ready, energy-exact)
- ✅ **Test coverage comprehensive**: 17 QUBO tests, all passing
- ✅ **No new dependencies**: Uses only NumPy (already required)
- ✅ **Backward compatible**: All 84 M1+CLI tests still passing
- ✅ **No references to deleted `builder.py`, `scipy`, or `OperatorV2`**
- ✅ **Deterministic**: QUBO construction reproducible
- ✅ **Modular design**: 4 modules, easy to integrate with QAOA (M3)

---

## 📁 Files

```
q_route/qubo/
├── __init__.py          # Exports: RouteQUBOBuilder, CapacityClusterQUBOBuilder,
│                        #          ExactQUBOSolver, qubo_to_ising, evaluate_ising,
│                        #          ising_to_pauli_terms, x_to_z, z_to_x
├── route_qubo.py        # RouteQUBOBuilder (position-based single-vehicle TSP)
├── cluster_qubo.py      # CapacityClusterQUBOBuilder (capacity-constrained clustering)
├── ising.py             # QUBO <-> Ising conversion (Qiskit-2.x-ready)
└── exact_solver.py      # ExactQUBOSolver (NumPy enumeration)

tests/
└── test_qubo.py         # 17 QUBO tests (optimality, capacity, Ising equivalence)

docs/
└── QUBO_FORMULATION.md  # Mathematical spec (v2.0)

milestones/milestone_2/
├── README.md                        # Quick reference (this file's sibling)
├── MILESTONE_2_QUBO_BUILDER_COMPLETE.md  # This delivery report
└── QUBO_FORMULATION.md              # Exact copy of docs/QUBO_FORMULATION.md
```

---

## 🚀 Next Steps

Milestone 2 is complete. Ready for Milestone 3 (QAOA Implementation, Qiskit 2.x), where the `ising_to_pauli_terms` output feeds `SparsePauliOp` and the `qaoa_ansatz` path.

---

**Status**: Milestone 2 ✅ **Complete & Verified**  
**Tests**: 101/101 (100%)  
**Optimality gap vs BruteForceSolver**: 0.0% on `N_c ∈ {2, 3, 4}` (up to 16 qubits)  
**Generated**: 2026-12-07
