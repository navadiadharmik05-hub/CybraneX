# Q-Route: Hybrid Quantum-Classical Optimization for CVRP

A configurable **Capacitated Vehicle Routing Problem (CVRP)** environment with classical optimization baselines and a framework for quantum QAOA integration.

**Status**: Milestone 1 ✅ Complete (41/41 tests passing) · Milestone 2 ✅ Complete & Verified (101/101 tests total)
**Next**: Milestone 3 — QAOA Implementation (Qiskit 2.x)

---

## Quick Start

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run Tests
```bash
pytest tests/ -v                    # Run all tests (101 total)
pytest tests/test_milestone1.py -v  # Run Milestone 1 tests only (41 tests)
pytest tests/test_cli.py -v         # Run CLI tests only (43 tests)
pytest tests/test_qubo.py -v        # Run QUBO tests only (17 tests)
```

### CLI Usage

#### Interactive Mode (Default)
```bash
python -m q_route
# Prompts you to configure instance: vehicles, capacity, customers, solver(s)
```

#### Quick Random Instance
```bash
python -m q_route --random 10
# Generates 10-customer instance with 2 vehicles (default), solves with all solvers

python -m q_route --random 10 --vehicles 3 --capacity 400 --layout clustered --seed 123
# Generate and solve with specific parameters
```

#### Load from File
```bash
python -m q_route --file instance.json
# Load saved instance and solve with all solvers

python -m q_route --file instance.json --vehicles 5 --capacity 450
# Load and override vehicles/capacity on-the-fly
```

#### Solver Selection
```bash
python -m q_route --random 5 --solver nn
# Use only NearestNeighbor solver

python -m q_route --random 5 --solver bruteforce
# Use BruteForce (optimal for N ≤ 8)

python -m q_route --random 5 --solver ortools --ortools-timeout 10
# Use OR-Tools with 10-second timeout
```

#### Save Instance
```bash
python -m q_route --random 10 --save my_instance.json
# Generate random instance and save to JSON
```

#### Verbose Output
```bash
python -m q_route --random 5 --verbose
# Show detailed routes and loads per vehicle
```

### Use the Package (Python API)
```python
from q_route import CVRPGenerator, NearestNeighborSolver, BruteForceSolver, ORToolsCVRPSolver

# Generate a random 10-customer instance
instance = CVRPGenerator.generate_random(
    n_customers=10,
    num_vehicles=3,
    vehicle_capacity=350,
    seed=42
)

# Solve with different solvers
nn_solver = NearestNeighborSolver(seed=42)
solution = nn_solver.solve(instance)

print(f"Distance: {solution.total_distance:.2f}")
print(f"Feasible: {solution.is_feasible}")
print(f"Routes: {solution.routes}")
```

### Run Benchmarks
```bash
python -m q_route.benchmark
# Output: results/classical_benchmarks.csv
```

---

## Directory Structure

```
q_route/                          # Main package
├── env.py                        # CVRPInstance, CVRPSolution, CVRPGenerator, validate_solution
├── cli.py                        # Interactive CLI module (new)
├── __main__.py                   # Entry point for python -m q_route (new)
├── benchmark.py                  # Benchmark suite
├── solvers/
│   ├── base.py                   # BaseCVRPSolver (ABC)
│   └── classical.py              # Random, NearestNeighbor, BruteForce, ORTools solvers
├── __init__.py                   # Package exports
└── solvers/__init__.py

tests/                            # Pytest suite (101 tests total)
├── test_milestone1.py            # Milestone 1 tests (41 tests)
├── test_cli.py                   # CLI tests (43 tests) (new)
├── test_qubo.py                  # QUBO tests (17 tests) (new)
└── __init__.py

results/                          # Benchmark outputs
└── classical_benchmarks.csv      # 76 solver runs (N=3..20, 3 seeds, 4 solvers)

docs/                             # Documentation
├── FINALIZED_PS.pdf              # Project specification
├── QUBO_FORMULATION.md           # QUBO formulation (Milestone 2, v2.0)
├── Q_ROUTE_PROGRESS_TRACKER.md   # Milestone tracking
├── Q_ROUTE_PROGRESS_TRACKER.pdf
├── reports/
│   ├── MILESTONE_1_REPORT.md     # Milestone 1 completion report
│   ├── MILESTONE_1_REPORT.pdf
│   ├── BUGFIX_BRUTEFORCE_REPORT.md
│   └── BUGFIX_SUMMARY.md
└── research_vrp/                 # VRP research papers
    ├── 2.pdf
    ├── 3.pdf
    ├── 4.pdf
    └── vehicle_route_optimization_50_constraints.pdf

archive/                          # Out-of-scope and legacy code
├── README.md                     # Archive documentation
├── milestone1_logs/              # Archived Milestone 1 status logs
├── out_of_scope/
│   ├── codes/                    # Freight/warehouse optimization (not CVRP)
│   ├── research/                 # Freight/warehouse papers, D-Wave report
│   └── charts/                   # Freight/warehouse visualizations
└── legacy_cvrp/
    ├── generate_all_charts.py
    ├── vehicle_route_optimization_simulation.py
    └── charts/                   # Legacy CVRP prototype outputs

requirements.txt                  # Python dependencies
README.md                         # This file
.gitignore                        # Git ignore rules
```

---

## Milestone 1: Classical CVRP Environment ✅

### Completed Deliverables

1. **Configurable CVRP Environment** (`q_route/env.py`)
   - `CVRPInstance`: Problem definition (N customers, M vehicles, capacity, distance matrix)
   - `CVRPSolution`: Solution representation (routes, feasibility, metrics)
   - `CVRPGenerator`: Scenario generation (baseline, random uniform/clustered, JSON I/O)
   - `validate_solution()`: Strict feasibility checking (visit-once, capacity, valid IDs)

2. **Classical Optimization Engine** (`q_route/solvers/`)
   - `BaseCVRPSolver`: Abstract base class (ABC) for all solvers
   - `RandomFeasibleSolver`: Fast random partitioning heuristic
   - `NearestNeighborSolver`: Greedy nearest-customer construction
   - `BruteForceSolver`: Exhaustive enumeration (N≤8, proven optimal)
   - `ORToolsCVRPSolver`: Google's constraint programming engine

3. **Interactive CLI Module** (`q_route/cli.py`) ✨ **NEW**
   - Interactive mode: prompts for instance configuration
   - File mode: load from JSON with on-the-fly overrides
   - Quick random mode: generate and solve in one command
   - Solver selection with auto-pruning (BruteForce disabled for N > 8)
   - Instance summary and solution comparison tables
   - Detailed route output with per-vehicle loads
   - Instance saving to JSON

4. **Benchmark Suite** (`q_route/benchmark.py`)
   - Runs all 4 solvers on 20 instances (baseline + N=3,4,5,10,15,20 with 3 seeds each)
   - Outputs `results/classical_benchmarks.csv` with feasibility, distance, runtime, loads, optimality gap

5. **Test Suite** (`tests/`)
   - **84 pytest tests** (all passing):
     - **Milestone 1 tests** (41 tests):
       - 5 CVRPInstance tests
       - 6 validate_solution tests
       - 5 CVRPGenerator tests
       - 2 solver interface tests
       - 3 RandomFeasible tests
       - 3 NearestNeighbor tests
       - 4 BruteForce tests
       - 4 BruteForce regression tests (bug fix verification)
       - 3 ORTools tests
       - 2 solver comparison tests
       - 2 integration tests
     - **CLI tests** (43 tests) ✨ **NEW**:
       - 10 parser tests (defaults, flags, overrides)
       - 11 prompt helper tests (int, float, yes/no, choice)
       - 6 instance loading tests (file, random, overrides)
       - 7 solver selection tests (auto-pruning, timeout)
       - 5 formatting tests (summary, table, routes)
       - 2 saving tests
       - 2 integration workflow tests

### Benchmark Results

| Solver | Feasible | Avg Distance | Avg Runtime |
|--------|----------|--------------|-------------|
| BruteForce (N≤8) | 10/10 | 35.88 | 0.86 ms |
| NearestNeighbor | 17/19 | 55.67 | 0.04 ms |
| ORTools | 19/19 | 52.66 | 5002 ms |
| RandomFeasible | 19/19 | 72.49 | 0.05 ms |

**Key Finding**: BruteForce is proven optimal on all N≤8 instances through exhaustive enumeration and regression test verification.

---

## Milestone 2: QUBO Formulation & Exact Verification ✅ Complete & Verified

**Tests**: 101/101 passing (41 M1 core + 43 CLI + 17 QUBO)  
**Optimality gap vs `BruteForceSolver`**: 0.0% on `N_c ∈ {2, 3, 4}` (up to 16 qubits)

### Completed Deliverables

1. **RouteQUBOBuilder** (`q_route/qubo/route_qubo.py`) — Exact position-based single-vehicle TSP QUBO (`N_c^2` qubits: 4/9/16 for N_c=2/3/4). Auto-calibrated penalty `A = max_tour_length + 1`. Strict decoder validates via `validate_solution()`.
2. **CapacityClusterQUBOBuilder** (`q_route/qubo/cluster_qubo.py`) — Capacity-constrained customer clustering (`y_{i,k}` assignment + binary slack bits, GCD-scaled demands).
3. **ExactQUBOSolver** (`q_route/qubo/exact_solver.py`) — Vectorized NumPy exact ground-state enumeration (pure NumPy, no SciPy), `n <= 20`.
4. **QUBO ↔ Ising conversion** (`q_route/qubo/ising.py`) — `qubo_to_ising`, `evaluate_ising`, `ising_to_pauli_terms` (Qiskit-2.x `SparsePauliOp`-ready), `x_to_z`, `z_to_x`. Energy-exact (< 1e-9).

### Test Suite (`tests/`)
- **Milestone 1 tests** (41 tests):
  - 5 CVRPInstance tests
  - 6 validate_solution tests
  - 5 CVRPGenerator tests
  - 2 solver interface tests
  - 3 RandomFeasible tests
  - 3 NearestNeighbor tests
  - 4 BruteForce tests
  - 4 BruteForce regression tests (bug fix verification)
  - 3 ORTools tests
  - 2 solver comparison tests
  - 2 integration tests
- **CLI tests** (43 tests):
  - 10 parser tests (defaults, flags, overrides)
  - 11 prompt helper tests (int, float, yes/no, choice)
  - 6 instance loading tests (file, random, overrides)
  - 7 solver selection tests (auto-pruning, timeout)
  - 5 formatting tests (summary, table, routes)
  - 2 saving tests
  - 2 integration workflow tests
- **QUBO tests** (17 tests):
  - RouteQUBOBuilder optimality vs BruteForce (9 instances)
  - All infeasible bitstrings strictly above feasible optimum
  - CapacityClusterQUBOBuilder capacity feasibility & overload penalties
  - QUBO↔Ising energy equivalence across all `2^n` bitstrings

---

## Dependencies

- **ortools** (≥9.15) — Constraint programming solver
- **numpy** (≥1.24) — Numerical computations (QUBO exact solver uses pure NumPy)
- **pytest** (≥7.4) — Testing framework

No external quantum libraries yet. Qiskit 2.x (`SparsePauliOp`, `qaoa_ansatz`) integration path is prepared in `q_route/qubo/ising.py` and will be added in Milestone 3.

---

## Key Guarantees

✅ **Environment**: Configurable for any N, M, capacity; Euclidean or custom distances  
✅ **Solvers**: All feasible solutions are valid; BruteForce is optimal for N≤8  
✅ **Tests**: Comprehensive coverage of normal cases, edge cases, and regressions  
✅ **Reproducibility**: Fixed seeds in all generators; all metrics captured in CSV  
✅ **Clean Code**: Type hints, docstrings, unit tests, clean ABC interface

---

## Contributing

Before starting a new feature:
1. Check `docs/Q_ROUTE_PROGRESS_TRACKER.md` for current status
2. Run `pytest tests/test_milestone1.py -v` to verify baseline
3. Write tests first (TDD)
4. Update documentation and progress tracker

---

## License

Internal CybraneX project. See `docs/FINALIZED_PS.pdf` for specifications.

---

## Contact & Reference

- **Specification**: `docs/FINALIZED_PS.pdf`
- **Progress**: `docs/Q_ROUTE_PROGRESS_TRACKER.md`
- **Milestone 1 Report**: `docs/reports/MILESTONE_1_REPORT.md`
- **Bug Fix**: `docs/reports/BUGFIX_SUMMARY.md`
- **VRP Research**: `docs/research_vrp/`
