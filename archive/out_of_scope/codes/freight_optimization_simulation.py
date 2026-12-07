#!/usr/bin/env python3
"""
freight_optimization_simulation.py
CybraneX Project: Supply Chain Optimization
Area 1: Freight Optimization / Shipment-to-Vehicle Assignment

Business Question:
"Which shipment should be assigned to which truck to minimize total transportation
cost while respecting truck weight and volume capacity?"

Methods: Random Feasible, Greedy, Brute-Force Optimal
"""

import os
import itertools
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

os.makedirs("output", exist_ok=True)


def print_banner(title):
    print("\n" + "=" * 80)
    print(f" {title}")
    print("=" * 80)


# ---------------------------------------------------------------------------
# Fixed test dataset
# ---------------------------------------------------------------------------
SHIPMENTS = [
    {"shipment_id": "S1", "weight_kg": 210, "volume_m3": 2.0, "destination": "Delhi"},
    {"shipment_id": "S2", "weight_kg": 150, "volume_m3": 1.5, "destination": "Mumbai"},
    {"shipment_id": "S3", "weight_kg": 300, "volume_m3": 3.0, "destination": "Pune"},
    {"shipment_id": "S4", "weight_kg": 100, "volume_m3": 1.0, "destination": "Jaipur"},
    {"shipment_id": "S5", "weight_kg": 250, "volume_m3": 2.5, "destination": "Ahmedabad"},
]

TRUCKS = [
    {"truck_id": "T1", "max_weight_kg": 600, "max_volume_m3": 6.0, "base_cost": 500},
    {"truck_id": "T2", "max_weight_kg": 500, "max_volume_m3": 5.0, "base_cost": 450},
]


# ---------------------------------------------------------------------------
# Cost matrix (pre-computed for display)
# ---------------------------------------------------------------------------
def build_cost_matrix():
    """Return (n_shipments × n_trucks) cost matrix.
    cost(i,j) = base_cost_truck_j × (weight_shipment_i / 100)
    """
    n_s = len(SHIPMENTS)
    n_t = len(TRUCKS)
    mat = np.zeros((n_s, n_t))
    for i, s in enumerate(SHIPMENTS):
        for j, t in enumerate(TRUCKS):
            mat[i, j] = t["base_cost"] * (s["weight_kg"] / 100.0)
    return mat


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
def evaluate_assignment(assignment, cost_matrix):
    """
    assignment: list of truck indices for each shipment.
    Returns (total_cost, is_feasible, truck_weights, truck_volumes, failure_reason)
    """
    n_trucks = len(TRUCKS)
    if assignment is None or len(assignment) != len(SHIPMENTS):
        return float("inf"), False, [0.0]*n_trucks, [0.0]*n_trucks, "Invalid assignment length"

    truck_weights = [0.0] * n_trucks
    truck_volumes = [0.0] * n_trucks
    total_cost = 0.0

    for i, t_idx in enumerate(assignment):
        if not (0 <= t_idx < n_trucks):
            return float("inf"), False, truck_weights, truck_volumes, f"Invalid truck index {t_idx}"
        truck_weights[t_idx] += SHIPMENTS[i]["weight_kg"]
        truck_volumes[t_idx] += SHIPMENTS[i]["volume_m3"]
        total_cost += cost_matrix[i, t_idx]

    is_feasible = True
    failure_reason = "OK"
    for t_idx in range(n_trucks):
        if truck_weights[t_idx] > TRUCKS[t_idx]["max_weight_kg"]:
            is_feasible = False
            failure_reason = (
                f"Truck {TRUCKS[t_idx]['truck_id']} exceeds weight capacity "
                f"({truck_weights[t_idx]} > {TRUCKS[t_idx]['max_weight_kg']} kg)"
            )
            break
        if truck_volumes[t_idx] > TRUCKS[t_idx]["max_volume_m3"]:
            is_feasible = False
            failure_reason = (
                f"Truck {TRUCKS[t_idx]['truck_id']} exceeds volume capacity "
                f"({truck_volumes[t_idx]} > {TRUCKS[t_idx]['max_volume_m3']} m3)"
            )
            break

    return total_cost, is_feasible, truck_weights, truck_volumes, failure_reason


# ---------------------------------------------------------------------------
# Method 1: Random feasible assignment (first feasible baseline)
# ---------------------------------------------------------------------------
def random_assignment(cost_matrix, max_attempts=1000, seed=42):
    rng = np.random.RandomState(seed)
    n_trucks = len(TRUCKS)
    n_ships = len(SHIPMENTS)

    for _ in range(max_attempts):
        assign = rng.randint(0, n_trucks, size=n_ships).tolist()
        cost, feasible, tw, tv, _ = evaluate_assignment(assign, cost_matrix)
        if feasible:
            return assign, cost, (tw, tv)

    # Fallback: predetermined feasible split if random search exhausted
    assign = [0, 0, 1, 1, 0]
    cost, feasible, tw, tv, _ = evaluate_assignment(assign, cost_matrix)
    return assign, cost, (tw, tv)


# ---------------------------------------------------------------------------
# Method 2: Greedy assignment (sort by weight desc, assign to cheapest feasible)
# ---------------------------------------------------------------------------
def greedy_assignment(cost_matrix):
    sorted_indices = sorted(
        range(len(SHIPMENTS)), key=lambda i: SHIPMENTS[i]["weight_kg"], reverse=True
    )
    assign = [None] * len(SHIPMENTS)
    truck_weights = [0.0] * len(TRUCKS)
    truck_volumes = [0.0] * len(TRUCKS)

    for i in sorted_indices:
        s = SHIPMENTS[i]
        truck_order = sorted(range(len(TRUCKS)), key=lambda t: cost_matrix[i, t])
        assigned = False
        for t in truck_order:
            if (truck_weights[t] + s["weight_kg"] <= TRUCKS[t]["max_weight_kg"]
                    and truck_volumes[t] + s["volume_m3"] <= TRUCKS[t]["max_volume_m3"]):
                assign[i] = t
                truck_weights[t] += s["weight_kg"]
                truck_volumes[t] += s["volume_m3"]
                assigned = True
                break
        if not assigned:
            t = truck_order[0]
            assign[i] = t
            truck_weights[t] += s["weight_kg"]
            truck_volumes[t] += s["volume_m3"]

    total_cost, feasible, tw, tv, reason = evaluate_assignment(assign, cost_matrix)
    return assign, total_cost, feasible, (tw, tv), reason


# ---------------------------------------------------------------------------
# Method 3: Brute-force optimal
# ---------------------------------------------------------------------------
def bruteforce_optimal(cost_matrix):
    best_cost = float("inf")
    best_assign = None
    best_details = None
    feasible_count = 0
    total_count = 0
    n_trucks = len(TRUCKS)

    for combo in itertools.product(range(n_trucks), repeat=len(SHIPMENTS)):
        total_count += 1
        assign = list(combo)
        cost, feasible, tw, tv, _ = evaluate_assignment(assign, cost_matrix)
        if feasible:
            feasible_count += 1
            if cost < best_cost:
                best_cost = cost
                best_assign = assign
                best_details = (tw, tv)

    return best_assign, best_cost, best_details, total_count, feasible_count


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
def run_tests(cost_matrix, rand_assign, rand_cost, rand_feasible,
              greedy_assign, greedy_cost, greedy_feasible,
              opt_assign, opt_cost, opt_feasible):
    results = []

    # Test 1: Exactly 5 shipments and 2 trucks
    ok = len(SHIPMENTS) == 5 and len(TRUCKS) == 2
    results.append(("Exactly 5 shipments and 2 trucks", ok))

    # Test 2: Every shipment assigned exactly once (each method)
    def all_assigned(assign):
        return assign is not None and len(assign) == len(SHIPMENTS) and all(0 <= a < len(TRUCKS) for a in assign)
    ok = all_assigned(rand_assign) and all_assigned(greedy_assign) and all_assigned(opt_assign)
    results.append(("Every shipment assigned exactly once in each method", ok))

    # Test 3: No truck exceeds weight capacity (each method)
    def weight_ok(assign):
        _, _, tw, _, _ = evaluate_assignment(assign, cost_matrix)
        for t in range(len(TRUCKS)):
            if tw[t] > TRUCKS[t]["max_weight_kg"]:
                return False
        return True
    ok = weight_ok(rand_assign) and weight_ok(greedy_assign) and weight_ok(opt_assign)
    results.append(("No truck exceeds weight capacity in any method", ok))

    # Test 4: No truck exceeds volume capacity (each method)
    def volume_ok(assign):
        _, _, _, tv, _ = evaluate_assignment(assign, cost_matrix)
        for t in range(len(TRUCKS)):
            if tv[t] > TRUCKS[t]["max_volume_m3"]:
                return False
        return True
    ok = volume_ok(rand_assign) and volume_ok(greedy_assign) and volume_ok(opt_assign)
    results.append(("No truck exceeds volume capacity in any method", ok))

    # Test 5: Optimized solution is feasible
    results.append(("Optimized solution is feasible", opt_feasible))

    # Test 6: Optimized cost ≤ random and greedy
    ok = opt_cost <= rand_cost + 1e-9 and opt_cost <= greedy_cost + 1e-9
    results.append(("Optimized cost <= random and greedy costs", ok))

    # Test 7: Random method is feasible
    results.append(("Random method is feasible", rand_feasible))

    # Test 8: Greedy method is feasible
    results.append(("Greedy method is feasible", greedy_feasible))

    # Test 9: Objective calculation correct for known assignment
    # S1→T1, S2→T1, S3→T2, S4→T1, S5→T2
    # cost = 500×2.1 + 500×1.5 + 450×3.0 + 500×1.0 + 450×2.5
    #      = 1050 + 750 + 1350 + 500 + 1125 = 4775
    test_assign = [0, 0, 1, 0, 1]
    test_cost, _, _, _, _ = evaluate_assignment(test_assign, cost_matrix)
    ok = abs(test_cost - 4775.0) < 1e-6
    results.append(("Objective calculation correct (manual: 4775.0)", ok))

    # Test 10: All assignment costs non-negative
    ok = np.all(cost_matrix >= 0)
    results.append(("All assignment costs are non-negative", ok))

    return results


# ---------------------------------------------------------------------------
# Chart
# ---------------------------------------------------------------------------
def create_chart(rand_cost, greedy_cost, opt_cost):
    methods = ["Random", "Greedy", "Optimized"]
    costs = [rand_cost, greedy_cost, opt_cost]
    colors = ["#808080", "#FF8C00", "#2E8B57"]

    fig, ax = plt.subplots(figsize=(9, 6), facecolor="white")
    ax.set_facecolor("white")
    bars = ax.bar(methods, costs, color=colors, edgecolor="#333333", linewidth=0.8, width=0.5)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.set_ylabel("Total Transportation Cost", fontsize=13)
    ax.set_xlabel("")
    ax.set_title("Freight Assignment Cost Comparison", fontsize=15, fontweight="bold", pad=15)
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    for bar in bars:
        h = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            h + max(costs) * 0.015,
            f"{h:,.0f}",
            ha="center", va="bottom", fontsize=12, fontweight="bold",
        )

    ax.set_ylim(0, max(costs) * 1.20)

    ax.annotate(
        "Optimized method gives the lowest feasible transportation cost",
        xy=(0.5, -0.10), xycoords="axes fraction",
        ha="center", fontsize=10, fontstyle="italic", color="#444444",
    )

    plt.tight_layout(rect=[0, 0.03, 1, 1])
    path = "output/freight_cost_comparison.png"
    plt.savefig(path, dpi=300)
    plt.close()
    return path


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    print_banner("CYBRANEX FREIGHT OPTIMIZATION SIMULATION")
    print("Domain: Shipment-to-Vehicle Assignment\n")

    # --- Dataset ---
    df_shipments = pd.DataFrame(SHIPMENTS)
    df_trucks = pd.DataFrame(TRUCKS)
    cost_matrix = build_cost_matrix()

    ship_ids = [s["shipment_id"] for s in SHIPMENTS]
    truck_ids = [t["truck_id"] for t in TRUCKS]
    df_cost = pd.DataFrame(cost_matrix, index=ship_ids, columns=truck_ids)

    print("--- 1. INPUT TABLES ---")
    print("\nShipments Table:")
    print(df_shipments.to_string(index=False))
    print("\nTrucks Table:")
    print(df_trucks.to_string(index=False))
    print("\n--- 2. COST MATRIX (assignment_cost = base_cost × weight/100) ---")
    print(df_cost.to_string())

    # --- Method 1: Random ---
    print("\n--- 3. RANDOM ASSIGNMENT ---")
    rand_assign, rand_cost, rand_details = random_assignment(cost_matrix)
    rand_tw, rand_tv = rand_details
    _, rand_feasible, _, _, rand_reason = evaluate_assignment(rand_assign, cost_matrix)
    assign_labels = [TRUCKS[t]["truck_id"] for t in rand_assign]
    for i, s in enumerate(SHIPMENTS):
        print(f"  {s['shipment_id']} -> {assign_labels[i]}")
    print(f"Feasible: {rand_feasible} ({rand_reason})")
    print(f"Total Transportation Cost: {rand_cost:,.0f}")

    # --- Method 2: Greedy ---
    print("\n--- 4. GREEDY ASSIGNMENT ---")
    greedy_assign, greedy_cost, greedy_feasible, greedy_details, greedy_reason = greedy_assignment(cost_matrix)
    greedy_tw, greedy_tv = greedy_details
    assign_labels = [TRUCKS[t]["truck_id"] for t in greedy_assign]
    for i, s in enumerate(SHIPMENTS):
        print(f"  {s['shipment_id']} -> {assign_labels[i]}")
    print(f"Feasible: {greedy_feasible} ({greedy_reason})")
    print(f"Total Transportation Cost: {greedy_cost:,.0f}")

    # --- Method 3: Brute-force ---
    print("\n--- 5. BRUTE-FORCE OPTIMAL ASSIGNMENT ---")
    opt_assign, opt_cost, opt_details, total_combos, feasible_combos = bruteforce_optimal(cost_matrix)
    opt_tw, opt_tv = opt_details
    _, opt_feasible, _, _, opt_reason = evaluate_assignment(opt_assign, cost_matrix)
    assign_labels = [TRUCKS[t]["truck_id"] for t in opt_assign]
    print(f"Total combinations evaluated: {total_combos}")
    print(f"Feasible combinations found: {feasible_combos}")
    for i, s in enumerate(SHIPMENTS):
        print(f"  {s['shipment_id']} -> {assign_labels[i]}")
    print(f"Feasible: {opt_feasible} ({opt_reason})")
    print(f"Optimized Total Transportation Cost: {opt_cost:,.0f}")

    # --- Truck utilization (optimal) ---
    print("\n--- TRUCK UTILIZATION (Optimized Assignment) ---")
    util_rows = []
    for t_idx, t in enumerate(TRUCKS):
        util_rows.append({
            "Truck": t["truck_id"],
            "Assigned Weight (kg)": opt_tw[t_idx],
            "Max Weight (kg)": t["max_weight_kg"],
            "Remaining Weight (kg)": t["max_weight_kg"] - opt_tw[t_idx],
            "Assigned Volume (m3)": opt_tv[t_idx],
            "Max Volume (m3)": t["max_volume_m3"],
            "Remaining Volume (m3)": t["max_volume_m3"] - opt_tv[t_idx],
        })
    print(pd.DataFrame(util_rows).to_string(index=False))

    # --- Tests ---
    print("\n--- TEST REPORT ---")
    test_results = run_tests(
        cost_matrix,
        rand_assign, rand_cost, rand_feasible,
        greedy_assign, greedy_cost, greedy_feasible,
        opt_assign, opt_cost, opt_feasible,
    )
    passed = 0
    for idx, (desc, ok) in enumerate(test_results, start=1):
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        print(f"Test {idx:>2}: {desc} ... {status}")
    total_tests = len(test_results)
    print(f"\nTests passed: {passed}/{total_tests}")

    # --- Comparison table ---
    print("\n--- FINAL COMPARISON TABLE ---")
    comp = [
        {"Method": "Random", "Total Cost": f"{rand_cost:,.0f}", "Feasible": "Yes" if rand_feasible else "No",
         "Gap vs Optimized": f"{((rand_cost - opt_cost) / opt_cost) * 100:.1f}%"},
        {"Method": "Greedy", "Total Cost": f"{greedy_cost:,.0f}", "Feasible": "Yes" if greedy_feasible else "No",
         "Gap vs Optimized": f"{((greedy_cost - opt_cost) / opt_cost) * 100:.1f}%"},
        {"Method": "Optimized", "Total Cost": f"{opt_cost:,.0f}", "Feasible": "Yes" if opt_feasible else "No",
         "Gap vs Optimized": "0.0% (Optimal)"},
    ]
    print(pd.DataFrame(comp).to_string(index=False))

    # --- Chart ---
    chart_path = create_chart(rand_cost, greedy_cost, opt_cost)
    print(f"\n[Chart Saved] {chart_path}")

    # --- Return summary dict ---
    return {
        "tests_passed": passed,
        "tests_total": total_tests,
        "random_feasible": rand_feasible,
        "greedy_feasible": greedy_feasible,
        "optimized_feasible": opt_feasible,
        "random_cost": rand_cost,
        "greedy_cost": greedy_cost,
        "optimized_cost": opt_cost,
        "best_method": "Optimized",
        "improvement_over_random_pct": round(((rand_cost - opt_cost) / opt_cost) * 100, 1) if opt_cost > 0 else 0,
        "improvement_over_greedy_pct": round(((greedy_cost - opt_cost) / opt_cost) * 100, 1) if opt_cost > 0 else 0,
    }


if __name__ == "__main__":
    main()
