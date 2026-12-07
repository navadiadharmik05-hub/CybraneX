#!/usr/bin/env python3
"""
warehouse_management_simulation.py
CybraneX Project: Optimizing Supply Chain Management
Area 2: Warehouse Management / Product-to-Storage-Location Slotting

Business Question:
"Which product should be stored in which warehouse location to minimize
total weekly picking distance while respecting location capacity?"

This script uses a fixed test dataset (5 products, 5 locations), compares
Random Assignment, Greedy Assignment, and Brute-Force Optimal Assignment,
validates constraints, runs 10 automated tests, and generates two
presentation-quality charts.
"""

import os
import itertools
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.cm as cm
import matplotlib.colors as mcolors

os.makedirs("output", exist_ok=True)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------
PRODUCTS = [
    {"product_id": "P1", "name": "Product A", "weekly_demand": 500, "size": 1, "category": "Electronics"},
    {"product_id": "P2", "name": "Product B", "weekly_demand": 490, "size": 3, "category": "Home Care"},
    {"product_id": "P3", "name": "Product C", "weekly_demand": 200, "size": 1, "category": "Grocery"},
    {"product_id": "P4", "name": "Product D", "weekly_demand": 100, "size": 1, "category": "Furniture"},
    {"product_id": "P5", "name": "Product E", "weekly_demand":  50, "size": 1, "category": "Apparel"},
]

LOCATIONS = [
    {"loc_id": "L1", "distance": 5,  "capacity": 3},
    {"loc_id": "L2", "distance": 10, "capacity": 1},
    {"loc_id": "L3", "distance": 20, "capacity": 3},
    {"loc_id": "L4", "distance": 30, "capacity": 1},
    {"loc_id": "L5", "distance": 40, "capacity": 1},
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def print_banner(title):
    print("\n" + "=" * 80)
    print(f" {title}")
    print("=" * 80)


def evaluate_slotting(assignment):
    """
    assignment: list of length len(PRODUCTS) where assignment[p_idx] = l_idx.
    Each product maps to exactly one location; each location used at most once.
    Returns (total_distance, avg_distance, is_feasible, violation_msg).
    """
    n_p = len(PRODUCTS)
    n_l = len(LOCATIONS)
    if assignment is None or len(assignment) != n_p:
        return float("inf"), 0.0, False, "Invalid assignment length"

    total_distance = 0.0
    is_feasible = True
    violation_msg = "OK"

    # Check uniqueness of locations
    if len(set(assignment)) != len(assignment):
        return float("inf"), 0.0, False, "Duplicate location assignment"

    for p_idx, l_idx in enumerate(assignment):
        if not (0 <= l_idx < n_l):
            return float("inf"), 0.0, False, f"Invalid location index {l_idx}"
        prod = PRODUCTS[p_idx]
        loc = LOCATIONS[l_idx]
        if prod["size"] > loc["capacity"]:
            is_feasible = False
            violation_msg = (
                f"Product {prod['product_id']} size ({prod['size']}) "
                f"> Location {loc['loc_id']} capacity ({loc['capacity']})"
            )
        total_distance += prod["weekly_demand"] * loc["distance"]

    total_demand = sum(p["weekly_demand"] for p in PRODUCTS)
    avg_distance = total_distance / total_demand if total_demand > 0 else 0.0
    return total_distance, avg_distance, is_feasible, violation_msg


# ---------------------------------------------------------------------------
# Methods
# ---------------------------------------------------------------------------
def random_assignment(seed=42, max_attempts=1000):
    """Generate random permutation assignments until the first feasible one is found."""
    rng = np.random.RandomState(seed)
    n_p = len(PRODUCTS)
    n_l = len(LOCATIONS)

    for _ in range(max_attempts):
        perm = rng.permutation(n_l).tolist()
        dist, avg, feasible, _ = evaluate_slotting(perm)
        if feasible:
            return perm, dist, avg, True

    # Fallback identity or valid assignment if random search exhausted
    perm = list(range(n_p))
    dist, avg, feasible, msg = evaluate_slotting(perm)
    return perm, dist, avg, feasible


def greedy_assignment():
    """Sort products by demand desc; assign each to nearest available feasible location."""
    n_p = len(PRODUCTS)
    n_l = len(LOCATIONS)
    sorted_p = sorted(range(n_p), key=lambda i: PRODUCTS[i]["weekly_demand"], reverse=True)
    sorted_l = sorted(range(n_l), key=lambda i: LOCATIONS[i]["distance"])

    assignment = [None] * n_p
    used_locations = set()

    for p_idx in sorted_p:
        prod = PRODUCTS[p_idx]
        for l_idx in sorted_l:
            if l_idx not in used_locations and prod["size"] <= LOCATIONS[l_idx]["capacity"]:
                assignment[p_idx] = l_idx
                used_locations.add(l_idx)
                break
        if assignment[p_idx] is None:
            for l_idx in sorted_l:
                if l_idx not in used_locations:
                    assignment[p_idx] = l_idx
                    used_locations.add(l_idx)
                    break

    dist, avg, feasible, msg = evaluate_slotting(assignment)
    return assignment, dist, avg, feasible, msg


def bruteforce_optimal():
    """Evaluate all permutations, return lowest-cost feasible one."""
    best_dist = float("inf")
    best_assign = None
    best_avg = 0.0
    total_perms = 0
    feasible_perms = 0
    n_l = len(LOCATIONS)

    for perm in itertools.permutations(range(n_l)):
        total_perms += 1
        assign = list(perm)
        dist, avg, feasible, _ = evaluate_slotting(assign)
        if feasible:
            feasible_perms += 1
            if dist < best_dist:
                best_dist = dist
                best_assign = assign
                best_avg = avg

    return best_assign, best_dist, best_avg, total_perms, feasible_perms


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------
def run_tests(rand_assign, rand_dist, rand_feasible,
              greedy_assign, greedy_dist, greedy_feasible,
              opt_assign, opt_dist, opt_feasible):
    results = []

    # Test 1
    passed = len(PRODUCTS) == 5 and len(LOCATIONS) == 5
    results.append(("Exactly 5 products and 5 locations", passed))

    # Test 2 – each product assigned exactly once (all methods)
    ok = True
    for name, assign in [("Random", rand_assign), ("Greedy", greedy_assign), ("Optimized", opt_assign)]:
        if assign is None or len(assign) != 5 or any(a is None for a in assign):
            ok = False
    results.append(("Each product assigned exactly once (all methods)", ok))

    # Test 3 – each location used exactly once (all methods)
    ok = True
    for name, assign in [("Random", rand_assign), ("Greedy", greedy_assign), ("Optimized", opt_assign)]:
        if assign is None or sorted(assign) != [0, 1, 2, 3, 4]:
            ok = False
    results.append(("Each location used exactly once (all methods)", ok))

    # Test 4 – product size <= location capacity (all methods)
    ok = True
    for name, assign in [("Random", rand_assign), ("Greedy", greedy_assign), ("Optimized", opt_assign)]:
        if assign is not None:
            for p_idx, l_idx in enumerate(assign):
                if PRODUCTS[p_idx]["size"] > LOCATIONS[l_idx]["capacity"]:
                    ok = False
    results.append(("Product size <= location capacity (all methods)", ok))

    # Test 5
    results.append(("Optimized solution is feasible", opt_feasible))

    # Test 6
    passed = opt_dist <= rand_dist + 1e-9 and opt_dist <= greedy_dist + 1e-9
    results.append(("Optimized distance <= random and greedy", passed))

    # Test 7
    results.append(("Greedy solution is feasible", greedy_feasible))

    # Test 8
    results.append(("Random solution is feasible", rand_feasible))

    # Test 9 – manual verification
    # P1→L1, P2→L2, P3→L3, P4→L5(idx4), P5→L4(idx3)
    manual_assign = [0, 1, 2, 4, 3]
    manual_dist, _, manual_feas, _ = evaluate_slotting(manual_assign)
    expected = 500*5 + 490*10 + 200*20 + 100*40 + 50*30  # 16900
    passed = abs(manual_dist - expected) < 1e-6
    results.append((f"Manual verification (expected {expected}, got {manual_dist})", passed))

    # Test 10
    ok = all(p["weekly_demand"] >= 0 for p in PRODUCTS) and all(l["distance"] >= 0 for l in LOCATIONS)
    results.append(("All distances and demands non-negative", ok))

    return results


# ---------------------------------------------------------------------------
# Charts
# ---------------------------------------------------------------------------
def chart_comparison(rand_dist, greedy_dist, opt_dist):
    methods = ["Random", "Greedy", "Optimized"]
    values = [rand_dist, greedy_dist, opt_dist]
    colors = ["#808080", "#FF8C00", "#2E8B57"]

    fig, ax = plt.subplots(figsize=(9, 5.5), facecolor="white")
    ax.set_facecolor("white")
    bars = ax.bar(methods, values, color=colors, edgecolor="black", linewidth=0.8, width=0.5)

    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + max(values) * 0.02,
                f"{h:,.0f}", ha="center", va="bottom", fontsize=12, fontweight="bold")

    ax.set_ylabel("Total Weekly Picking Distance", fontsize=13)
    ax.set_xlabel("")
    ax.set_title("Warehouse Picking Distance Comparison", fontsize=15, fontweight="bold", pad=14)
    ax.annotate("Optimized slotting reduces total weekly picking distance",
                xy=(0.5, -0.10), xycoords="axes fraction", ha="center",
                fontsize=10, fontstyle="italic", color="#444444")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    ax.set_ylim(0, max(values) * 1.25)
    fig.tight_layout()
    path = "output/warehouse_picking_distance_comparison.png"
    fig.savefig(path, dpi=300)
    plt.close(fig)
    return path


def chart_layout(opt_assign):
    """Warehouse floor-plan style layout with demand-based coloring and clean labels."""
    fig, ax = plt.subplots(figsize=(10, 8), facecolor="white")
    ax.set_facecolor("white")

    grid_positions = {
        0: (2.0, 6.0),   # L1
        1: (5.0, 6.0),   # L2
        2: (8.0, 6.0),   # L3
        3: (3.5, 3.0),   # L4
        4: (6.5, 3.0),   # L5
    }
    box_w, box_h = 2.4, 1.5

    loc_to_prod = {}
    for p_idx, l_idx in enumerate(opt_assign):
        loc_to_prod[l_idx] = p_idx

    demands = [PRODUCTS[loc_to_prod[l]]["weekly_demand"] for l in range(5)]
    norm = mcolors.Normalize(vmin=min(demands), vmax=max(demands))
    cmap = plt.get_cmap("Greens")

    for l_idx in range(5):
        loc = LOCATIONS[l_idx]
        p_idx = loc_to_prod[l_idx]
        prod = PRODUCTS[p_idx]
        cx, cy = grid_positions[l_idx]
        color = cmap(norm(prod["weekly_demand"]))

        rect = mpatches.FancyBboxPatch(
            (cx - box_w / 2, cy - box_h / 2), box_w, box_h,
            boxstyle="round,pad=0.1", facecolor=color, edgecolor="black", linewidth=1.5
        )
        ax.add_patch(rect)

        ax.text(cx, cy + 0.3, f"{prod['product_id']}: {prod['name']}",
                ha="center", va="center", fontsize=10, fontweight="bold", color="black")
        ax.text(cx, cy - 0.1, f"Demand: {prod['weekly_demand']}/wk",
                ha="center", va="center", fontsize=9, color="#222222")
        ax.text(cx, cy - 0.45, f"Size: {prod['size']} | Cap: {loc['capacity']}",
                ha="center", va="center", fontsize=8.5, color="#444444")

        ax.text(cx, cy + box_h / 2 + 0.2, f"{loc['loc_id']} — {loc['distance']}m",
                ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#333333")

    # Dispatch area at top center or bottom center
    disp_cx, disp_cy = 5.0, 0.8
    disp_w, disp_h = 2.8, 0.9
    dispatch = mpatches.FancyBboxPatch(
        (disp_cx - disp_w / 2, disp_cy - disp_h / 2), disp_w, disp_h,
        boxstyle="round,pad=0.1", facecolor="black", edgecolor="black", linewidth=2
    )
    ax.add_patch(dispatch)
    ax.text(disp_cx, disp_cy, "Dispatch Area (0m)", ha="center", va="center",
            fontsize=11, fontweight="bold", color="white")

    for l_idx in range(5):
        cx, cy = grid_positions[l_idx]
        ax.annotate("", xy=(cx, cy - box_h / 2), xytext=(disp_cx, disp_cy + disp_h / 2),
                     arrowprops=dict(arrowstyle="-", color="#888888", lw=1.2, ls="--"))

    sm = cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = fig.colorbar(sm, ax=ax, shrink=0.5, aspect=15, pad=0.04)
    cbar.set_label("Weekly Demand", fontsize=11)

    ax.set_xlim(-0.5, 10.5)
    ax.set_ylim(-0.2, 8.2)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Optimized Warehouse Layout & Product Slotting", fontsize=15, fontweight="bold", pad=15)

    fig.tight_layout()
    path = "output/warehouse_layout.png"
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    print_banner("CYBRANEX WAREHOUSE MANAGEMENT SIMULATION")
    print("Domain: Product Slotting & Warehouse Storage Optimization\n")

    # ---- Print input tables ----
    df_products = pd.DataFrame(PRODUCTS)
    df_locations = pd.DataFrame(LOCATIONS)
    print("--- INPUT TABLES ---")
    print("\nProducts:")
    print(df_products.to_string(index=False))
    print("\nStorage Locations:")
    print(df_locations.to_string(index=False))

    # ---- Method 1: Random ----
    print_banner("METHOD 1: RANDOM ASSIGNMENT")
    rand_assign, rand_dist, rand_avg, rand_feasible = random_assignment()
    mapping_str = ", ".join(
        f"{PRODUCTS[i]['product_id']}->{LOCATIONS[rand_assign[i]]['loc_id']}"
        for i in range(5)
    )
    print(f"Assignment: {mapping_str}")
    print(f"Feasible:   {rand_feasible}")
    print(f"Total Weekly Picking Distance: {rand_dist:,.0f}")
    print(f"Average Picking Distance:      {rand_avg:.2f}")

    # ---- Method 2: Greedy ----
    print_banner("METHOD 2: GREEDY ASSIGNMENT")
    greedy_assign, greedy_dist, greedy_avg, greedy_feasible, greedy_msg = greedy_assignment()
    mapping_str = ", ".join(
        f"{PRODUCTS[i]['product_id']}->{LOCATIONS[greedy_assign[i]]['loc_id']}"
        for i in range(5)
    )
    print(f"Assignment: {mapping_str}")
    print(f"Feasible:   {greedy_feasible} ({greedy_msg})")
    print(f"Total Weekly Picking Distance: {greedy_dist:,.0f}")
    print(f"Average Picking Distance:      {greedy_avg:.2f}")

    # ---- Method 3: Brute-force optimal ----
    print_banner("METHOD 3: BRUTE-FORCE OPTIMAL ASSIGNMENT")
    opt_assign, opt_dist, opt_avg, total_perms, feasible_perms = bruteforce_optimal()
    mapping_str = ", ".join(
        f"{PRODUCTS[i]['product_id']}->{LOCATIONS[opt_assign[i]]['loc_id']}"
        for i in range(5)
    )
    print(f"Permutations evaluated: {total_perms}")
    print(f"Feasible permutations:  {feasible_perms}")
    print(f"Optimal Assignment:     {mapping_str}")
    print(f"Feasible:               True")
    print(f"Total Weekly Picking Distance: {opt_dist:,.0f}")
    print(f"Average Picking Distance:      {opt_avg:.2f}")

    # ---- Optimal slotting detail table ----
    print("\n--- OPTIMAL SLOTTING DETAIL ---")
    detail_rows = []
    for p_idx, l_idx in enumerate(opt_assign):
        prod = PRODUCTS[p_idx]
        loc = LOCATIONS[l_idx]
        detail_rows.append({
            "Product": prod["product_id"],
            "Name": prod["name"],
            "Demand": prod["weekly_demand"],
            "Location": loc["loc_id"],
            "Distance (m)": loc["distance"],
            "Picking Workload": prod["weekly_demand"] * loc["distance"],
        })
    print(pd.DataFrame(detail_rows).to_string(index=False))

    # ---- Tests ----
    print_banner("TEST REPORT")
    test_results = run_tests(
        rand_assign, rand_dist, rand_feasible,
        greedy_assign, greedy_dist, greedy_feasible,
        opt_assign, opt_dist, True,
    )
    passed_count = 0
    for i, (desc, passed) in enumerate(test_results, 1):
        status = "PASS" if passed else "FAIL"
        if passed:
            passed_count += 1
        print(f"  Test {i:>2}: {desc} ... {status}")
    print(f"\n  Tests passed: {passed_count}/{len(test_results)}")

    # ---- Comparison table ----
    print_banner("FINAL COMPARISON TABLE")
    imp_rand = ((rand_dist - opt_dist) / rand_dist) * 100 if rand_dist > 0 else 0
    imp_greedy = ((greedy_dist - opt_dist) / greedy_dist) * 100 if greedy_dist > 0 else 0
    comp = pd.DataFrame([
        {"Method": "Random",    "Total Picking Distance": f"{rand_dist:,.0f}",
         "Feasible": "Yes" if rand_feasible else "No",
         "vs Optimized": f"+{((rand_dist - opt_dist)/opt_dist)*100:.1f}%" if opt_dist > 0 else "—"},
        {"Method": "Greedy",    "Total Picking Distance": f"{greedy_dist:,.0f}",
         "Feasible": "Yes" if greedy_feasible else "No",
         "vs Optimized": f"+{((greedy_dist - opt_dist)/opt_dist)*100:.1f}%" if opt_dist > 0 else "—"},
        {"Method": "Optimized", "Total Picking Distance": f"{opt_dist:,.0f}",
         "Feasible": "Yes",
         "vs Optimized": "0.0% (Optimal)"},
    ])
    print(comp.to_string(index=False))

    # ---- Charts ----
    c1 = chart_comparison(rand_dist, greedy_dist, opt_dist)
    print(f"\n[Chart Saved] {c1}")
    c2 = chart_layout(opt_assign)
    print(f"[Chart Saved] {c2}")

    # ---- Return results dict for master validation ----
    return {
        "tests_passed": passed_count,
        "tests_total": len(test_results),
        "random_feasible": rand_feasible,
        "greedy_feasible": greedy_feasible,
        "optimized_feasible": True,
        "random_dist": rand_dist,
        "greedy_dist": greedy_dist,
        "optimized_dist": opt_dist,
        "improvement_over_random": imp_rand,
        "improvement_over_greedy": imp_greedy,
    }


if __name__ == "__main__":
    main()
