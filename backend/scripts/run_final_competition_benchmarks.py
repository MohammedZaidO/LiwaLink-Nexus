"""Reproducible Final Competition Scientific Benchmark Suite (Experimental).

Evaluates 5 procurement strategies under identical constraints on synthetic Al Dhafra data:
  A. Best eligible single supplier
  B. Cheapest-first greedy allocation
  C. Capacity-proportional allocation
  D. Existing LiwaLink MILP (app.optimizer.optimize_order)
  E. Enhanced Opportunity Compiler MILP (app.opportunity_compiler.compile_opportunity)

Covers multiple order sizes, multi-component BOM orders, strict budgets, infeasible
deadlines/capacities, and 7 disruption modes (cancellation, capacity reduction, inventory
shortage, component unavailability, delivery delay, cost increase, multi-supplier failure).

Preserves backend/scripts/run_benchmarks.py and existing reports untouched.
"""

from __future__ import annotations

import json
import math
import sqlite3
import tempfile
import time
from pathlib import Path
from typing import Any

from app.opportunity_compiler import _gather_supply_pool, _solve_milp_plan, compile_opportunity
from app.optimizer import solve_cooperative_allocation
from app.seed import seed_database


def _run_cheapest_first(items: list[dict[str, Any]], eligible: list[dict[str, Any]], budget_fils: int | None) -> dict[str, Any]:
    t0 = time.perf_counter()
    req_by_sku = {it["product_id"]: int(it["quantity"]) for it in items}
    total_req = sum(req_by_sku.values())
    allocs = []
    active_prods = set()
    spent = 0
    for sku, need in req_by_sku.items():
        rem = need
        cands = sorted([c for c in eligible if c["product_id"] == sku], key=lambda c: c["total_unit_fils"])
        for c in cands:
            if rem <= 0:
                break
            take = min(rem, c["net_capacity"])
            if take < c["min_order_qty"]:
                continue
            extra_consol = 0 if c["producer_id"] in active_prods else c["consolidation_fee_fils"]
            line_cost = take * c["total_unit_fils"]
            if budget_fils is not None and spent + line_cost + extra_consol > budget_fils:
                # Cap units to fit remaining hard budget
                avail_fils = budget_fils - spent - extra_consol
                if avail_fils <= 0:
                    continue
                take = min(take, avail_fils // max(1, c["total_unit_fils"]))
                if take < c["min_order_qty"]:
                    continue
                line_cost = take * c["total_unit_fils"]
            active_prods.add(c["producer_id"])
            spent += line_cost + extra_consol
            allocs.append({**c, "allocated_units": take, "line_cost_fils": line_cost})
            rem -= take

    fulfilled = sum(a["allocated_units"] for a in allocs)
    rev_by_p: dict[str, int] = {}
    for a in allocs:
        rev_by_p[a["producer_id"]] = rev_by_p.get(a["producer_id"], 0) + a["line_cost_fils"]
    tot_rev = max(1, sum(rev_by_p.values()))
    hhi = round(sum((v / tot_rev) ** 2 for v in rev_by_p.values()), 4) if rev_by_p else 0.0
    violations = 0
    if budget_fils is not None and spent > budget_fils:
        violations += 1
    return {
        "strategy": "B_cheapest_first",
        "fulfilled_units": fulfilled,
        "fulfilment_pct": round(100.0 * fulfilled / max(1, total_req), 2),
        "total_cost_aed": round(spent / 100.0, 2),
        "budget_compliant": (budget_fils is None) or (spent <= budget_fils),
        "producers": len(rev_by_p),
        "revenue_hhi": hhi,
        "violations": violations,
        "runtime_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def _run_capacity_proportional(items: list[dict[str, Any]], eligible: list[dict[str, Any]], budget_fils: int | None) -> dict[str, Any]:
    t0 = time.perf_counter()
    req_by_sku = {it["product_id"]: int(it["quantity"]) for it in items}
    total_req = sum(req_by_sku.values())
    allocs = []
    active_prods = set()
    spent = 0
    violations = 0
    for sku, need in req_by_sku.items():
        cands = [c for c in eligible if c["product_id"] == sku]
        tot_cap = sum(c["net_capacity"] for c in cands)
        if tot_cap <= 0:
            continue
        rem = need
        for idx, c in enumerate(cands):
            if rem <= 0:
                break
            share = need * (c["net_capacity"] / tot_cap)
            take = min(rem, c["net_capacity"], int(math.floor(share)) if idx < len(cands) - 1 else rem)
            if take <= 0:
                continue
            if take < c["min_order_qty"]:
                violations += 1
            extra_consol = 0 if c["producer_id"] in active_prods else c["consolidation_fee_fils"]
            line_cost = take * c["total_unit_fils"]
            active_prods.add(c["producer_id"])
            spent += line_cost + extra_consol
            allocs.append({**c, "allocated_units": take, "line_cost_fils": line_cost})
            rem -= take

    if budget_fils is not None and spent > budget_fils:
        violations += 1
    fulfilled = sum(a["allocated_units"] for a in allocs)
    rev_by_p: dict[str, int] = {}
    for a in allocs:
        rev_by_p[a["producer_id"]] = rev_by_p.get(a["producer_id"], 0) + a["line_cost_fils"]
    tot_rev = max(1, sum(rev_by_p.values()))
    hhi = round(sum((v / tot_rev) ** 2 for v in rev_by_p.values()), 4) if rev_by_p else 0.0
    return {
        "strategy": "C_capacity_proportional",
        "fulfilled_units": fulfilled,
        "fulfilment_pct": round(100.0 * fulfilled / max(1, total_req), 2),
        "total_cost_aed": round(spent / 100.0, 2),
        "budget_compliant": (budget_fils is None) or (spent <= budget_fils),
        "producers": len(rev_by_p),
        "revenue_hhi": hhi,
        "violations": violations,
        "runtime_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def run_all_benchmarks() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "bench_final.db"
        seed_database(db_path, force=True)
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row

        scenarios = [
            {
                "id": "S1_standard_200_open_budget",
                "name": "200 Date Gift Boxes (5d, AED 10,000 budget)",
                "items": [{"product_id": "prod-sku-date-box", "quantity": 200}],
                "deadline_days": 5,
                "budget_aed": 10000.0,
            },
            {
                "id": "S2_strict_budget_200",
                "name": "200 Date Gift Boxes (5d, strict AED 8,500 budget)",
                "items": [{"product_id": "prod-sku-date-box", "quantity": 200}],
                "deadline_days": 5,
                "budget_aed": 8500.0,
            },
            {
                "id": "S3_large_corporate_350",
                "name": "350 Date Gift Boxes (5d, AED 18,000 budget)",
                "items": [{"product_id": "prod-sku-date-box", "quantity": 350}],
                "deadline_days": 5,
                "budget_aed": 18000.0,
            },
            {
                "id": "S4_multi_bom_hamper",
                "name": "Multi-Component Gift Hamper (100 dates + 40 honey + 40 gahwa, 5d, AED 14,000)",
                "items": [
                    {"product_id": "prod-sku-date-box", "quantity": 100},
                    {"product_id": "prod-sku-sidr-honey", "quantity": 40},
                    {"product_id": "prod-sku-gahwa", "quantity": 40},
                ],
                "deadline_days": 5,
                "budget_aed": 14000.0,
            },
            {
                "id": "S5_infeasible_capacity_900",
                "name": "Infeasible Capacity (900 Date Gift Boxes, 5d, AED 60,000)",
                "items": [{"product_id": "prod-sku-date-box", "quantity": 900}],
                "deadline_days": 5,
                "budget_aed": 60000.0,
            },
            {
                "id": "S6_infeasible_deadline_1d",
                "name": "Infeasible Deadline (200 Date Gift Boxes, 1d, AED 12,000)",
                "items": [{"product_id": "prod-sku-date-box", "quantity": 200}],
                "deadline_days": 1,
                "budget_aed": 12000.0,
            },
        ]

        scenario_results = []
        for sc in scenarios:
            budget_fils = int(round(sc["budget_aed"] * 100))
            eligible, _ = _gather_supply_pool(
                conn=conn,
                items=sc["items"],
                deadline_days=sc["deadline_days"],
                dest_lat=24.4539,
                dest_lon=54.3773,
                respect_existing_commitments=False,
            )

            # E: Enhanced Opportunity Compiler (also gives A: best single supplier + uplift)
            comp = compile_opportunity(
                conn=conn,
                items=sc["items"],
                deadline_days=sc["deadline_days"],
                budget_aed=sc["budget_aed"],
                enforce_hard_budget=True,
                respect_existing_commitments=False,
            )
            uplift = comp["cooperative_opportunity_uplift"]
            e_plan = comp["primary_plan"]

            # A: Best single supplier under identical hard constraints
            best_single = {
                "strategy": "A_best_single_supplier",
                "fulfilled_units": uplift["max_feasible_single_producer_units"],
                "fulfilment_pct": round(
                    100.0 * uplift["max_feasible_single_producer_units"] / sum(i["quantity"] for i in sc["items"]), 2
                ),
                "producers": 1 if uplift["max_feasible_single_producer_units"] > 0 else 0,
                "revenue_hhi": 1.0 if uplift["max_feasible_single_producer_units"] > 0 else 0.0,
                "violations": 0,
            }

            # B & C
            b_res = _run_cheapest_first(sc["items"], eligible, budget_fils)
            c_res = _run_capacity_proportional(sc["items"], eligible, budget_fils)

            # D: Existing LiwaLink MILP (soft budget, warns over-budget)
            t0 = time.perf_counter()
            d_raw = solve_cooperative_allocation(
                conn=conn,
                items=sc["items"],
                deadline_days=sc["deadline_days"],
                budget_fils=budget_fils,
                prioritize_small_liwa=True,
            )
            d_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            d_budget_ok = d_raw["summary"]["total_cost_aed"] <= sc["budget_aed"]
            req_tot = sum(i["quantity"] for i in sc["items"])
            d_res = {
                "strategy": "D_existing_liwalink_milp",
                "fulfilled_units": d_raw["summary"]["fulfilled_units"],
                "fulfilment_pct": round(100.0 * d_raw["summary"]["fulfilled_units"] / max(1, req_tot), 2),
                "total_cost_aed": d_raw["summary"]["total_cost_aed"],
                "budget_compliant": d_budget_ok,
                "producers": len({a["producer_id"] for a in d_raw.get("allocations", [])}),
                "revenue_hhi": d_raw["summary"]["hhi_concentration"],
                "violations": d_raw["solver"]["constraint_violations_count"],
                "runtime_ms": d_ms,
            }

            e_res = {
                "strategy": "E_enhanced_opportunity_compiler",
                "fulfilled_units": e_plan["fulfilled_units"],
                "fulfilment_pct": e_plan["fulfilment_rate_pct"],
                "total_cost_aed": e_plan["total_cost_aed"],
                "budget_compliant": e_plan["budget_compliant"],
                "producers": e_plan["participating_producers"],
                "revenue_hhi": e_plan["revenue_hhi"],
                "violations": e_plan["constraint_violations"],
                "runtime_ms": e_plan["solver_ms"],
            }

            scenario_results.append({
                "scenario_id": sc["id"],
                "name": sc["name"],
                "requested_units": sum(i["quantity"] for i in sc["items"]),
                "cooperative_opportunity_uplift": uplift,
                "feasibility_assessment": comp["feasibility_assessment"],
                "economic_features": comp["economic_features"],
                "methods": {
                    "A_best_single_supplier": best_single,
                    "B_cheapest_first": b_res,
                    "C_capacity_proportional": c_res,
                    "D_existing_liwalink_milp": d_res,
                    "E_enhanced_opportunity_compiler": e_res,
                },
            })

        # 7 Disruption Stress Modes on 200-box baseline (AED 10,000 budget, 5 days)
        base_items = [{"product_id": "prod-sku-date-box", "quantity": 200}]
        base_comp = compile_opportunity(
            conn=conn, items=base_items, deadline_days=5, budget_aed=10000.0, enforce_hard_budget=True, respect_existing_commitments=False
        )
        base_allocs = base_comp["primary_plan"]["allocations"]
        base_cost = base_comp["primary_plan"]["total_cost_aed"]
        top_p = max(base_allocs, key=lambda a: a["allocated_units"])["producer_id"]
        second_p = sorted(base_allocs, key=lambda a: -a["allocated_units"])[1]["producer_id"]

        disruption_modes = [
            ("1_supplier_cancellation", {"excluded_producer_ids": {top_p}}),
            ("2_capacity_reduction_50pct", {"capacity_multiplier": 0.5}),
            ("3_inventory_shortage_50pct", {"inventory_multiplier": 0.5}),
            ("4_component_unavailability", {"items": [{"product_id": "prod-sku-date-box", "quantity": 100}, {"product_id": "prod-sku-missing-comp", "quantity": 50}]}),
            ("5_delivery_delay_plus_2d", {"lead_time_penalty_days": 2}),
            ("6_cost_increase_plus_25pct", {"cost_multiplier": 1.25}),
            ("7_multi_supplier_failure", {"excluded_producer_ids": {top_p, second_p}}),
        ]

        disruption_results = []
        for mode_name, kwargs in disruption_modes:
            d_items = kwargs.pop("items", base_items)
            d_comp = compile_opportunity(
                conn=conn,
                items=d_items,
                deadline_days=5,
                budget_aed=10000.0,
                enforce_hard_budget=True,
                respect_existing_commitments=False,
                **kwargs,
            )
            dp = d_comp["primary_plan"]
            disruption_results.append({
                "mode": mode_name,
                "fully_feasible": d_comp["feasibility_assessment"]["fully_feasible"],
                "fulfilled_units": dp["fulfilled_units"],
                "requested_units": sum(i["quantity"] for i in d_items),
                "total_cost_aed": dp["total_cost_aed"],
                "recovery_cost_delta_aed": round(dp["total_cost_aed"] - base_cost, 2) if dp["fulfilled_units"] > 0 else None,
                "participating_producers": dp["participating_producers"],
                "violations": dp["constraint_violations"],
                "infeasibility_codes": [r["code"] for r in d_comp["feasibility_assessment"]["infeasibility_reasons"]],
            })

        conn.close()
        return {
            "seed": 42,
            "provenance": "Synthetic Al Dhafra producer dataset (seed=42); reproducible benchmark comparing A-E under equivalent constraints.",
            "scenarios": scenario_results,
            "disruption_stress_tests": disruption_results,
        }


if __name__ == "__main__":
    out = run_all_benchmarks()
    print(json.dumps(out, indent=2))
