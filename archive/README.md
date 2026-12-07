# Archive: Out-of-Scope and Legacy Code

This directory contains code and research that is **not part of Milestone 1** (classical CVRP environment and solvers) and will not be part of the Q-Route quantum optimization framework.

## Structure

### `out_of_scope/`
Domains and research that are **out of scope** for Q-Route (gate-based QAOA for single-depot CVRP):

- **`codes/`**: Optimization simulation code for other supply-chain domains
  - `freight_optimization_simulation.py` — Freight/shipment assignment (not CVRP)
  - `warehouse_management_simulation.py` — Warehouse slotting (not CVRP)

- **`research/`**: Papers and reports for out-of-scope domains
  - `FREIGHT/` — Freight optimization research papers
  - `WAREHOUSE/` — Warehouse optimization research papers
  - `CybraneX Supply Chain Optimization_ Quantum Research Report.pdf` — D-Wave Quantum Annealing (not gate-based QAOA)

- **`charts/`**: Visualization outputs from freight/warehouse simulations
  - `freight_cost_comparison.png`
  - `warehouse_layout.png`
  - `warehouse_picking_distance_comparison.png`

### `legacy_cvrp/`
Pre-Milestone 1 CVRP prototype code and outputs (superseded by `q_route/` package):

- **Root level**:
  - `generate_all_charts.py` — Chart generation for prototype
  - `vehicle_route_optimization_simulation.py` — Original hardcoded CVRP simulation

- **`charts/`**: Visualization outputs from legacy prototype
  - `vehicle_routes.png` — Route map
  - `vehicle_route_distance_comparison.png` — Solver comparison chart

## Why These Are Archived

**Scope Pivot**: Q-Route focuses on **single-depot CVRP with gate-based QAOA** (Qiskit/Bloq/PennyLane).

- Freight assignment and warehouse optimization are separate optimization problems, not CVRP
- D-Wave Quantum Annealing is a different quantum paradigm (annealer, not gate-based)
- These will be revisited only if scope explicitly expands to multi-domain optimization

**Code Quality**: The legacy CVRP prototype was replaced by the production `q_route` package in Milestone 1:

- Hardcoded problem instances → `CVRPGenerator` with configurable scenarios
- Three solvers → Four solvers (Random, NearestNeighbor, BruteForce, ORTools) with clean ABC interface
- Ad-hoc distance matrix → Automatic Euclidean computation with caching
- Manual validation → `validate_solution()` with strict feasibility checks
- 12 tests → 41 comprehensive pytest tests

## Recovery

If any out-of-scope domain becomes in-scope (e.g., multi-depot MDVRP), code and research are preserved here for reference.

If the legacy prototype is needed for comparison or reference, it is fully functional and located in `legacy_cvrp/`.
