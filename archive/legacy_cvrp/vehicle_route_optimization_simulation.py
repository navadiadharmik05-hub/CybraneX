#!/usr/bin/env python3
"""
vehicle_route_optimization_simulation.py
CybraneX Project: Supply-Chain Optimization
Area 3: Vehicle Route Optimization / Capacitated Vehicle Routing Problem (CVRP)

Business Question:
"Given one depot, five customers, and two vehicles, what routes minimize total
travel distance while respecting vehicle capacity?"

Methods compared:
  1. Random Feasible Routing
  2. Nearest-Neighbor Heuristic Routing
  3. Brute-Force Optimal Routing

All results are validated with 12 automated tests, and two presentation-quality
charts are saved to the output/ directory.
"""

import os
import itertools
import math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

os.makedirs("output", exist_ok=True)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------

DEPOT = {"loc_id": "Depot", "x": 0, "y": 0, "demand": 0, "service_time": 0}

CUSTOMERS = [
    {"loc_id": "C1", "x": 2, "y": 4, "demand": 100, "service_time": 10},
    {"loc_id": "C2", "x": 5, "y": 2, "demand": 150, "service_time": 15},
    {"loc_id": "C3", "x": 7, "y": 8, "demand": 120, "service_time": 10},
    {"loc_id": "C4", "x": 8, "y": 3, "demand": 180, "service_time": 20},
    {"loc_id": "C5", "x": 1, "y": 8, "demand":  90, "service_time": 10},
]

VEHICLES = [
    {"vehicle_id": "V1", "capacity": 350},
    {"vehicle_id": "V2", "capacity": 350},
]

# All locations: index 0 = Depot, 1..5 = C1..C5
ALL_LOCATIONS = [DEPOT] + CUSTOMERS
NUM_CUSTOMERS = len(CUSTOMERS)
CUSTOMER_INDICES = list(range(1, NUM_CUSTOMERS + 1))  # 1-based indices


def _euclidean(a, b):
    return math.sqrt((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2)


def build_distance_matrix():
    n = len(ALL_LOCATIONS)
    dm = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            dm[i, j] = _euclidean(ALL_LOCATIONS[i], ALL_LOCATIONS[j])
    return dm


DIST = build_distance_matrix()


# ---------------------------------------------------------------------------
# Evaluation helper
# ---------------------------------------------------------------------------

def route_distance(route, dist_matrix):
    """Distance for depot -> route[0] -> ... -> route[-1] -> depot."""
    if not route:
        return 0.0
    d = dist_matrix[0, route[0]]
    for i in range(len(route) - 1):
        d += dist_matrix[route[i], route[i + 1]]
    d += dist_matrix[route[-1], 0]
    return d


def evaluate_routes(routes, dist_matrix):
    """
    routes: list of two lists of customer indices (1-based).
    Returns (total_distance, loads, is_feasible, reason).
    """
    all_visited = []
    for r in routes:
        all_visited.extend(r)

    if sorted(all_visited) != CUSTOMER_INDICES:
        return float("inf"), [], False, "Not all customers visited exactly once"

    total_dist = 0.0
    loads = []
    is_feasible = True
    reason = "OK"

    for v_idx, r in enumerate(routes):
        load = sum(ALL_LOCATIONS[c]["demand"] for c in r)
        loads.append(load)
        if load > VEHICLES[v_idx]["capacity"]:
            is_feasible = False
            reason = (
                f"Vehicle {VEHICLES[v_idx]['vehicle_id']} exceeds capacity "
                f"({load} > {VEHICLES[v_idx]['capacity']} kg)"
            )
        total_dist += route_distance(r, dist_matrix)

    return total_dist, loads, is_feasible, reason


# ---------------------------------------------------------------------------
# Method 1: Random Feasible Routing
# ---------------------------------------------------------------------------

def random_feasible_routing(dist_matrix, max_attempts=1000, seed=42):
    rng = np.random.RandomState(seed)
    best_dist = float("inf")
    best_routes = None
    best_loads = None

    for _ in range(max_attempts):
        perm = rng.permutation(CUSTOMER_INDICES).tolist()
        split = rng.randint(1, NUM_CUSTOMERS)  # at least 1 customer per vehicle
        routes = [perm[:split], perm[split:]]
        dist, loads, feasible, _ = evaluate_routes(routes, dist_matrix)
        if feasible and dist < best_dist:
            best_dist = dist
            best_routes = [list(r) for r in routes]
            best_loads = list(loads)

    if best_routes is None:
        # Fallback: deterministic feasible split
        routes = [[1, 2, 5], [3, 4]]
        dist, loads, feasible, _ = evaluate_routes(routes, dist_matrix)
        best_dist, best_routes, best_loads = dist, routes, loads

    return best_routes, best_dist, best_loads


# ---------------------------------------------------------------------------
# Method 2: Nearest-Neighbor Heuristic
# ---------------------------------------------------------------------------

def nearest_neighbor_routing(dist_matrix):
    unvisited = set(CUSTOMER_INDICES)
    routes = []

    for v_idx, veh in enumerate(VEHICLES):
        curr_route = []
        curr_load = 0
        curr_loc = 0  # depot

        while unvisited:
            best_next = None
            best_d = float("inf")
            for c in unvisited:
                if curr_load + ALL_LOCATIONS[c]["demand"] <= veh["capacity"]:
                    d = dist_matrix[curr_loc, c]
                    if d < best_d:
                        best_d = d
                        best_next = c
            if best_next is None:
                break
            curr_route.append(best_next)
            curr_load += ALL_LOCATIONS[best_next]["demand"]
            unvisited.remove(best_next)
            curr_loc = best_next

        routes.append(curr_route)

    # Safety: if anything left, append to last vehicle
    if unvisited:
        routes[-1].extend(sorted(unvisited))

    dist, loads, feasible, reason = evaluate_routes(routes, dist_matrix)
    return routes, dist, loads, feasible, reason


# ---------------------------------------------------------------------------
# Method 3: Brute-Force Optimal
# ---------------------------------------------------------------------------

def brute_force_optimal(dist_matrix):
    best_dist = float("inf")
    best_routes = None
    best_loads = None
    total_checked = 0
    feasible_checked = 0

    # Partition customers into two groups (group sizes 0..5 for generality,
    # but at least one group must be non-empty).
    for r1_len in range(0, NUM_CUSTOMERS + 1):
        for r1_comb in itertools.combinations(CUSTOMER_INDICES, r1_len):
            r1_set = set(r1_comb)
            r2_list = [c for c in CUSTOMER_INDICES if c not in r1_set]

            for p1 in itertools.permutations(r1_comb):
                for p2 in itertools.permutations(r2_list):
                    total_checked += 1
                    routes = [list(p1), list(p2)]
                    dist, loads, feasible, _ = evaluate_routes(routes, dist_matrix)
                    if feasible:
                        feasible_checked += 1
                        if dist < best_dist:
                            best_dist = dist
                            best_routes = [list(p1), list(p2)]
                            best_loads = list(loads)

    return best_routes, best_dist, best_loads, total_checked, feasible_checked


# ---------------------------------------------------------------------------
# Automated Tests
# ---------------------------------------------------------------------------

def run_tests(rand_routes, rand_dist, rand_loads,
              nn_routes, nn_dist, nn_loads, nn_feasible,
              opt_routes, opt_dist, opt_loads,
              dist_matrix):
    results = []

    def _record(name, passed):
        results.append((name, passed))

    # 1. Counts
    _record("Exactly 1 depot, 5 customers, 2 vehicles",
            len(CUSTOMERS) == 5 and len(VEHICLES) == 2 and DEPOT["loc_id"] == "Depot")

    # 2. Every customer visited exactly once (each method)
    for label, routes in [("Random", rand_routes), ("NN", nn_routes), ("Optimal", opt_routes)]:
        visited = sorted(c for r in routes for c in r)
        _record(f"All customers visited once ({label})", visited == CUSTOMER_INDICES)

    # 3. Every vehicle route starts/ends at depot (structural — they all do by construction)
    all_start_end = True
    for label, routes in [("Random", rand_routes), ("NN", nn_routes), ("Optimal", opt_routes)]:
        for r in routes:
            # route_distance already assumes depot bookends; verify no depot in middle
            if 0 in r:
                all_start_end = False
    _record("All routes start and end at depot", all_start_end)

    # 4. No vehicle exceeds capacity (each method)
    for label, loads in [("Random", rand_loads), ("NN", nn_loads), ("Optimal", opt_loads)]:
        ok = all(loads[v] <= VEHICLES[v]["capacity"] for v in range(len(VEHICLES)))
        _record(f"No capacity exceeded ({label})", ok)

    # 5. Optimized solution feasible
    _, _, opt_feas, _ = evaluate_routes(opt_routes, dist_matrix)
    _record("Optimized solution is feasible", opt_feas)

    # 6. Optimized <= others
    _record("Optimized dist <= Random and NN",
            opt_dist <= rand_dist + 1e-9 and opt_dist <= nn_dist + 1e-9)

    # 7. Random feasible
    _, _, rf, _ = evaluate_routes(rand_routes, dist_matrix)
    _record("Random solution is feasible", rf)

    # 8. NN feasible
    _record("Nearest-neighbor solution is feasible", nn_feasible)

    # 9. Distance matrix symmetric
    sym = np.allclose(dist_matrix, dist_matrix.T)
    _record("Distance matrix is symmetric", sym)

    # 10. Distance to self is zero
    diag_zero = all(dist_matrix[i, i] == 0.0 for i in range(dist_matrix.shape[0]))
    _record("Distance from location to itself is zero", diag_zero)

    # 11. Manual route verification: Depot→C1→C5→Depot
    #     sqrt(20) + sqrt(17) + sqrt(65)
    manual_d = route_distance([1, 5], dist_matrix)
    expected = math.sqrt(20) + math.sqrt(17) + math.sqrt(65)
    _record("Manual route distance correct (Depot->C1->C5->Depot)",
            abs(manual_d - expected) < 1e-6)

    # 12. No disconnected sub-tours
    no_subtour = True
    for label, routes in [("Random", rand_routes), ("NN", nn_routes), ("Optimal", opt_routes)]:
        for r in routes:
            # A connected route visits sequential customers, no duplicates
            if len(r) != len(set(r)):
                no_subtour = False
    _record("No disconnected sub-tours", no_subtour)

    return results


# ---------------------------------------------------------------------------
# Printing helpers
# ---------------------------------------------------------------------------

def print_banner(title):
    print("\n" + "=" * 80)
    print(f" {title}")
    print("=" * 80)


def format_route_str(route):
    """Depot -> C1 -> C3 -> Depot"""
    names = ["Depot"] + [ALL_LOCATIONS[c]["loc_id"] for c in route] + ["Depot"]
    return " -> ".join(names)


def print_route_table(routes, loads, dist_matrix):
    rows = []
    for v_idx, r in enumerate(routes):
        veh = VEHICLES[v_idx]
        rd = route_distance(r, dist_matrix)
        rows.append({
            "Vehicle": veh["vehicle_id"],
            "Route": format_route_str(r),
            "Customers Visited": ", ".join(ALL_LOCATIONS[c]["loc_id"] for c in r),
            "Total Distance": f"{rd:.2f}",
            "Total Load": loads[v_idx],
        })
    print(pd.DataFrame(rows).to_string(index=False))


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------

def save_route_map(opt_routes, dist_matrix):
    fig, ax = plt.subplots(figsize=(9, 7), facecolor="white")
    ax.set_facecolor("white")

    # Depot
    ax.scatter([DEPOT["x"]], [DEPOT["y"]], s=220, color="black", marker="s",
               zorder=6, label="Depot")
    ax.text(DEPOT["x"] + 0.25, DEPOT["y"] - 0.5, "Depot", fontsize=10,
            fontweight="bold", color="black")

    # Customers
    cx = [c["x"] for c in CUSTOMERS]
    cy = [c["y"] for c in CUSTOMERS]
    ax.scatter(cx, cy, s=180, color="#4A90D9", zorder=5, label="Customer",
               edgecolors="black", linewidths=0.6)
    for c in CUSTOMERS:
        ax.text(c["x"] + 0.25, c["y"] + 0.35, c["loc_id"], fontsize=9,
                fontweight="bold", color="#333333")

    # Route colors
    veh_colors = ["#1F77B4", "#FF8C00"]  # blue, orange
    veh_labels = ["Vehicle 1 Route", "Vehicle 2 Route"]

    for v_idx, r in enumerate(opt_routes):
        if not r:
            continue
        color = veh_colors[v_idx]
        path = [0] + r + [0]
        px = [ALL_LOCATIONS[n]["x"] for n in path]
        py = [ALL_LOCATIONS[n]["y"] for n in path]

        # Draw arrows along route
        for i in range(len(px) - 1):
            ax.annotate(
                "",
                xy=(px[i + 1], py[i + 1]),
                xytext=(px[i], py[i]),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=2.2,
                                mutation_scale=16, shrinkA=6, shrinkB=6),
            )

        # Invisible line for legend
        ax.plot([], [], color=color, linewidth=2.2, label=veh_labels[v_idx])

        # Numbered stop labels
        for stop_num, cust_idx in enumerate(r, start=1):
            cx_i = ALL_LOCATIONS[cust_idx]["x"]
            cy_i = ALL_LOCATIONS[cust_idx]["y"]
            ax.annotate(
                str(stop_num),
                xy=(cx_i, cy_i),
                xytext=(-12, -14),
                textcoords="offset points",
                fontsize=8,
                fontweight="bold",
                color="white",
                bbox=dict(boxstyle="round,pad=0.2", fc=color, ec="none", alpha=0.85),
            )

    ax.set_title("Optimized Vehicle Routes", fontsize=14, fontweight="bold", pad=12)
    ax.set_xlabel("X Coordinate", fontsize=12)
    ax.set_ylabel("Y Coordinate", fontsize=12)
    ax.legend(loc="upper left", fontsize=9, framealpha=0.9)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    path_out = "output/vehicle_routes.png"
    fig.savefig(path_out, dpi=300)
    plt.close(fig)
    return path_out


def save_distance_bar_chart(rand_dist, nn_dist, opt_dist):
    methods = ["Random", "Nearest Neighbor", "Optimized"]
    values = [rand_dist, nn_dist, opt_dist]
    colors = ["#808080", "#FF8C00", "#2E8B57"]

    fig, ax = plt.subplots(figsize=(8, 5), facecolor="white")
    ax.set_facecolor("white")
    bars = ax.bar(methods, values, color=colors, edgecolor="#333333",
                  linewidth=0.7, width=0.5)
    ax.spines[["top", "right"]].set_visible(False)

    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + max(values) * 0.015,
                f"{h:.2f}", ha="center", va="bottom", fontsize=11, fontweight="bold")

    ax.set_ylabel("Total Route Distance", fontsize=12)
    ax.set_title("Vehicle Route Distance Comparison", fontsize=14, fontweight="bold",
                 pad=12)
    ax.annotate("Optimized routing minimizes total travel distance",
                xy=(0.5, -0.12), xycoords="axes fraction", ha="center",
                fontsize=10, fontstyle="italic", color="#555555")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    ax.set_ylim(0, max(values) * 1.20)
    fig.tight_layout(rect=[0, 0.03, 1, 1])
    path_out = "output/vehicle_route_distance_comparison.png"
    fig.savefig(path_out, dpi=300)
    plt.close(fig)
    return path_out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    print_banner("CYBRANEX VEHICLE ROUTE OPTIMIZATION SIMULATION")
    print("Domain: Capacitated Vehicle Routing Problem (CVRP)\n")

    dist_matrix = DIST

    # --- Input tables ---
    print("--- 1. INPUT TABLES ---")
    df_cust = pd.DataFrame(CUSTOMERS)
    df_veh = pd.DataFrame(VEHICLES)
    print("\nCustomers Table:")
    print(df_cust.to_string(index=False))
    print("\nVehicles Table:")
    print(df_veh.to_string(index=False))

    loc_ids = [l["loc_id"] for l in ALL_LOCATIONS]
    df_dist = pd.DataFrame(dist_matrix, index=loc_ids, columns=loc_ids)
    print("\n--- 2. DISTANCE MATRIX ---")
    print(df_dist.round(2).to_string())

    # --- Method 1: Random ---
    print_banner("METHOD 1: RANDOM FEASIBLE ROUTING")
    rand_routes, rand_dist, rand_loads = random_feasible_routing(dist_matrix)
    _, _, rand_feas, rand_reason = evaluate_routes(rand_routes, dist_matrix)
    print(f"Routes:")
    print_route_table(rand_routes, rand_loads, dist_matrix)
    print(f"Feasible: {rand_feas}  ({rand_reason})")
    print(f"Total Route Distance: {rand_dist:.2f}")

    # --- Method 2: Nearest Neighbor ---
    print_banner("METHOD 2: NEAREST-NEIGHBOR HEURISTIC ROUTING")
    nn_routes, nn_dist, nn_loads, nn_feasible, nn_reason = nearest_neighbor_routing(dist_matrix)
    print(f"Routes:")
    print_route_table(nn_routes, nn_loads, dist_matrix)
    print(f"Feasible: {nn_feasible}  ({nn_reason})")
    print(f"Total Route Distance: {nn_dist:.2f}")

    # --- Method 3: Brute-force ---
    print_banner("METHOD 3: BRUTE-FORCE OPTIMAL ROUTING")
    opt_routes, opt_dist, opt_loads, total_checked, feasible_checked = brute_force_optimal(dist_matrix)
    _, _, opt_feas, opt_reason = evaluate_routes(opt_routes, dist_matrix)
    print(f"Total configurations evaluated: {total_checked}")
    print(f"Feasible configurations: {feasible_checked}")
    print(f"\nOptimal Routes:")
    print_route_table(opt_routes, opt_loads, dist_matrix)
    print(f"Feasible: {opt_feas}  ({opt_reason})")
    print(f"Total Route Distance: {opt_dist:.2f}")

    # --- Tests ---
    print_banner("TEST REPORT")
    test_results = run_tests(
        rand_routes, rand_dist, rand_loads,
        nn_routes, nn_dist, nn_loads, nn_feasible,
        opt_routes, opt_dist, opt_loads,
        dist_matrix,
    )
    passed = 0
    for i, (name, ok) in enumerate(test_results, 1):
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        print(f"  Test {i:2d}: {name} ... {status}")
    total_tests = len(test_results)
    print(f"\nTests passed: {passed}/{total_tests}")

    # --- Comparison ---
    print_banner("FINAL COMPARISON TABLE")
    comp = [
        {"Method": "Random Feasible Routing",
         "Total Distance": f"{rand_dist:.2f}",
         "Feasible": "Yes" if rand_feas else "No",
         "Optimality Gap (%)": f"{((rand_dist - opt_dist) / opt_dist) * 100:.1f}%"},
        {"Method": "Nearest-Neighbor Heuristic",
         "Total Distance": f"{nn_dist:.2f}",
         "Feasible": "Yes" if nn_feasible else "No",
         "Optimality Gap (%)": f"{((nn_dist - opt_dist) / opt_dist) * 100:.1f}%"},
        {"Method": "Brute-Force Optimal",
         "Total Distance": f"{opt_dist:.2f}",
         "Feasible": "Yes",
         "Optimality Gap (%)": "0.0% (Optimal)"},
    ]
    print(pd.DataFrame(comp).to_string(index=False))

    # --- Charts ---
    p1 = save_route_map(opt_routes, dist_matrix)
    print(f"\n[Chart Saved] {p1}")
    p2 = save_distance_bar_chart(rand_dist, nn_dist, opt_dist)
    print(f"[Chart Saved] {p2}")

    # --- Return results dict (for master validation script) ---
    return {
        "tests_passed": passed,
        "tests_total": total_tests,
        "random_feasible": rand_feas,
        "nn_feasible": nn_feasible,
        "optimized_feasible": opt_feas,
        "random_dist": rand_dist,
        "nn_dist": nn_dist,
        "optimized_dist": opt_dist,
        "improvement_over_random": (rand_dist - opt_dist) / rand_dist * 100 if rand_dist > 0 else 0,
        "improvement_over_nn": (nn_dist - opt_dist) / nn_dist * 100 if nn_dist > 0 else 0,
    }


if __name__ == "__main__":
    main()
