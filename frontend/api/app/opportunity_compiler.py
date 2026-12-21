"""Regional Economic Opportunity Compiler (Experimental Extension).

Deterministically converts commercial buyer procurement requests into:
- Structured requirements (including multi-item / bill-of-materials components)
- Eligible producer capabilities & net available capacity (accounting for active commitments)
- Cooperative Opportunity Uplift (max feasible cooperative qty - max feasible single-producer qty)
- 12 defensible economic intelligence features (strictly derived from DB/model data)
- Multi-objective alternative feasible plans under strict hard constraints
- Explainable infeasibility diagnostics with minimum adjustment recommendations

Zero LLM-invented prices, capacities, certifications, or supplier reliability scores.
All financial amounts are computed in integer fils (100 fils = 1 AED) and labeled as
simulated prototype figures where applicable.
"""

from __future__ import annotations

import math
import sqlite3
import time
from typing import Any

from app.optimizer import LOGISTICS_FILS_PER_KM_UNIT, haversine_km

try:
    from ortools.linear_solver import pywraplp  # type: ignore
    _COMPILER_BACKEND = "ortools_cbc"
except ImportError:
    pywraplp = None
    import pulp  # type: ignore
    _COMPILER_BACKEND = "pulp_cbc"


FEATURE_DEFINITIONS: list[dict[str, str]] = [
    {
        "feature": "effective_available_capacity",
        "formula": "sum_i max(0, min(inventory_i + daily_cap_i * deadline_days, max_total_cap_i) - committed_i)",
        "units": "units",
        "assumptions": "Linear daily production ramp over deadline_days; existing active allocations deducted.",
        "interpretation": "Total net supply capacity actually reachable before the buyer deadline.",
        "limitations": "Synthetic producer capacities; ignores shift changeovers and perishability spoilage.",
    },
    {
        "feature": "capability_complementarity",
        "formula": "(distinct_skus_covered_cooperatively - max_skus_covered_by_single_producer) / required_skus",
        "units": "ratio (0-1)",
        "assumptions": "Multi-component or multi-SKU orders require distinct producer capabilities.",
        "interpretation": "Share of order components that strictly require combining multiple producers.",
        "limitations": "Equals 0 for single-SKU orders where one producer has the capability (even if capacity-constrained).",
    },
    {
        "feature": "marginal_fulfilment_contribution",
        "formula": "Q_coop(all) - Q_coop(all \\ {i})",
        "units": "units",
        "assumptions": "Evaluated via identical max-fulfilment MILP with producer i removed.",
        "interpretation": "Exact fulfilment volume lost if producer i becomes unavailable.",
        "limitations": "First-order single-producer removal; multi-producer simultaneous failures are non-additive.",
    },
    {
        "feature": "delivery_slack",
        "formula": "deadline_days - max_{i in allocated} lead_time_days_i",
        "units": "days",
        "assumptions": "Deterministic producer lead times from catalog.",
        "interpretation": "Schedule buffer in days before violating the buyer delivery deadline.",
        "limitations": "Does not model stochastic road transit delays or customs clearance.",
    },
    {
        "feature": "supplier_dependency_criticality",
        "formula": "max_i (marginal_fulfilment_contribution_i / requested_units)",
        "units": "ratio (0-1)",
        "assumptions": "Measures worst single-point-of-failure exposure in the cooperative network.",
        "interpretation": "0 means full redundancy; closer to 1 means heavy reliance on one irreplaceable supplier.",
        "limitations": "Sensitive to total requested quantity relative to reserve capacity.",
    },
    {
        "feature": "existing_commitment_exposure",
        "formula": "sum_i committed_units_i / max(1, sum_i gross_capacity_i)",
        "units": "ratio (0-1)",
        "assumptions": "Active confirmed order_allocations represent binding commitments.",
        "interpretation": "Fraction of network capacity already encumbered by prior orders.",
        "limitations": "Assumes all active confirmed orders overlap the current fulfilment window.",
    },
    {
        "feature": "revenue_concentration",
        "formula": "HHI = sum_i (revenue_i / total_revenue)^2",
        "units": "index (0-1)",
        "assumptions": "Computed on allocated simulated supplier gross revenue shares.",
        "interpretation": "1.0 = single-supplier monopoly; lower values indicate broader distribution.",
        "limitations": "HHI alone does not prove equitable net profit margins or fair producer wages.",
    },
    {
        "feature": "opportunity_accessibility",
        "formula": "participating_small_producers / max(1, eligible_small_producers)",
        "units": "ratio (0-1)",
        "assumptions": "Small/family business classification from synthetic producer registry.",
        "interpretation": "Share of eligible small local producers accessing the commercial contract.",
        "limitations": "Participation count does not guarantee minimum profitable order size without MOQ enforcement.",
    },
    {
        "feature": "resilience_reserve",
        "formula": "max(0, effective_available_capacity - allocated_units)",
        "units": "units",
        "assumptions": "Unused eligible capacity across all qualified producers within deadline.",
        "interpretation": "Spare network capacity available to absorb supplier disruptions.",
        "limitations": "Reserve may sit at higher unit cost than the buyer's hard budget allows.",
    },
    {
        "feature": "recovery_cost",
        "formula": "cost(post_disruption_plan) - cost(original_plan)",
        "units": "AED",
        "assumptions": "Simulates removal of the largest allocated producer while locking unaffected allocations.",
        "interpretation": "Incremental procurement cost (or savings) required to recover from primary outage.",
        "limitations": "Null if recovery is infeasible under remaining capacity or hard budget.",
    },
    {
        "feature": "allocation_stability",
        "formula": "preserved_units / max(1, original_allocated_units)",
        "units": "ratio (0-1)",
        "assumptions": "Unaffected producers retain their committed units during recovery.",
        "interpretation": "Fraction of the original cooperative plan kept intact after disruption.",
        "limitations": "Evaluated against single-producer primary outage unless multi-failure is specified.",
    },
    {
        "feature": "seasonal_capacity_exposure",
        "formula": "mean_festival_daily_demand / max(0.01, mean_offpeak_daily_demand)",
        "units": "ratio (multiplier)",
        "assumptions": "Derived from synthetic sales_history festival vs off-peak rows for requested SKUs.",
        "interpretation": "Quantifies seasonal demand volatility between festival peak and off-peak months.",
        "limitations": "Computed from synthetic historical series; requires real Al Dhafra merchant data in pilot.",
    },
]


def _load_existing_commitments(conn: sqlite3.Connection) -> dict[tuple[str, str], int]:
    """Load currently committed units per (producer_id, product_id) from active confirmed orders."""
    rows = conn.execute(
        """
        SELECT oa.producer_id, oa.product_id, SUM(oa.allocated_units) AS committed
        FROM order_allocations oa
        JOIN orders o ON o.id = oa.order_id
        WHERE o.status IN ('confirmed', 'revised_confirmed', 'revised_pending_approval', 'in_fulfilment')
          AND oa.status IN ('confirmed', 'allocated', 'preserved', 'reassigned')
        GROUP BY oa.producer_id, oa.product_id
        """
    ).fetchall()
    return {(r["producer_id"], r["product_id"]): int(r["committed"] or 0) for r in rows}


def _load_seasonal_ratio(conn: sqlite3.Connection, product_ids: list[str]) -> float:
    placeholders = ",".join("?" for _ in product_ids)
    rows = conn.execute(
        f"""
        SELECT is_festival_period, AVG(units_sold) AS avg_u
        FROM daily_sales_history
        WHERE product_id IN ({placeholders})
        GROUP BY is_festival_period
        """,
        product_ids,
    ).fetchall()
    fest = 0.0
    off = 0.0
    for r in rows:
        if int(r["is_festival_period"]) == 1:
            fest = float(r["avg_u"] or 0.0)
        else:
            off = float(r["avg_u"] or 0.0)
    if off <= 0.0:
        return 1.0
    return round(fest / off, 3)


def _gather_supply_pool(
    conn: sqlite3.Connection,
    items: list[dict[str, Any]],
    deadline_days: int,
    dest_lat: float,
    dest_lon: float,
    excluded_producer_ids: set[str] | None = None,
    require_small_producer: bool = False,
    min_quality_tier: str | None = None,
    capacity_multiplier: float = 1.0,
    inventory_multiplier: float = 1.0,
    cost_multiplier: float = 1.0,
    lead_time_penalty_days: int = 0,
    respect_existing_commitments: bool = True,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Deterministically gather eligible and ineligible candidate supply rows from SQLite."""
    excluded = excluded_producer_ids or set()
    commitments = _load_existing_commitments(conn) if respect_existing_commitments else {}
    product_ids = [it["product_id"] for it in items]
    placeholders = ",".join("?" for _ in product_ids)

    rows = conn.execute(
        f"""
        SELECT pp.*, p.name_en AS producer_name_en, p.name_ar AS producer_name_ar,
               p.town_en, p.region_zone, p.latitude, p.longitude,
               p.is_small_producer, p.is_family_business, p.is_available,
               p.max_total_capacity, p.consolidation_fee_fils,
               pr.name_en AS product_name_en, pr.category
        FROM producer_products pp
        JOIN producers p ON p.id = pp.producer_id
        JOIN products pr ON pr.id = pp.product_id
        WHERE pp.product_id IN ({placeholders})
        """,
        product_ids,
    ).fetchall()

    eligible: list[dict[str, Any]] = []
    excluded_reasons: list[dict[str, Any]] = []

    for r in rows:
        pid = r["producer_id"]
        sku = r["product_id"]
        lead = int(r["lead_time_days"]) + int(lead_time_penalty_days)
        production_window = max(0, deadline_days - lead)
        inv = int(round(int(r["inventory_units"]) * inventory_multiplier))
        daily_cap = int(round(int(r["daily_capacity_units"]) * capacity_multiplier))
        max_order_qty = int(r["max_order_qty"])
        raw_cap = min(inv + daily_cap * production_window, int(r["max_total_capacity"]))
        gross_cap = min(max_order_qty, raw_cap)
        committed = commitments.get((pid, sku), 0)
        producer_committed = sum(v for (p_k, _), v in commitments.items() if p_k == pid)
        net_cap = min(max_order_qty, max(0, raw_cap - committed))
        moq = int(r["min_order_qty"])

        reason = None
        if pid in excluded:
            reason = "excluded_or_disrupted"
        elif int(r["is_available"]) != 1:
            reason = "producer_unavailable"
        elif require_small_producer and int(r["is_small_producer"]) != 1:
            reason = "eligibility_small_producer_required"
        elif min_quality_tier == "premium" and "heritage" not in (r["category"] or "") and int(r["unit_price_fils"]) < 3500:
            reason = "eligibility_quality_tier"
        elif lead > deadline_days:
            reason = f"lead_time_exceeds_deadline ({lead}d > {deadline_days}d)"
        elif net_cap < moq or net_cap <= 0:
            reason = f"insufficient_net_capacity ({net_cap} < moq {moq})"

        dist_km = haversine_km(float(r["latitude"]), float(r["longitude"]), dest_lat, dest_lon)
        base_unit_fils = int(round(int(r["unit_price_fils"]) * cost_multiplier))
        logistics_unit_fils = int(round(dist_km * LOGISTICS_FILS_PER_KM_UNIT))
        total_unit_fils = base_unit_fils + logistics_unit_fils

        entry = {
            "producer_id": pid,
            "producer_name_en": r["producer_name_en"],
            "product_id": sku,
            "product_name_en": r["product_name_en"],
            "town_en": r["town_en"],
            "is_small_producer": bool(r["is_small_producer"]),
            "is_family_business": bool(r["is_family_business"]),
            "lead_time_days": lead,
            "inventory_units": inv,
            "daily_capacity": daily_cap,
            "gross_capacity": gross_cap,
            "max_order_qty": int(r["max_order_qty"]),
            "producer_max_total_capacity": int(r["max_total_capacity"]),
            "producer_committed_units": producer_committed,
            "committed_units": committed,
            "net_capacity": net_cap,
            "min_order_qty": moq,
            "unit_price_fils": base_unit_fils,
            "logistics_unit_fils": logistics_unit_fils,
            "total_unit_fils": total_unit_fils,
            "consolidation_fee_fils": int(r["consolidation_fee_fils"]),
            "distance_km": dist_km,
        }

        if reason:
            excluded_reasons.append({**entry, "exclusion_reason": reason})
        else:
            eligible.append(entry)

    return eligible, excluded_reasons


def _solve_milp_plan(
    items: list[dict[str, Any]],
    eligible: list[dict[str, Any]],
    budget_fils: int | None,
    enforce_hard_budget: bool,
    mode: str = "balanced",
    max_single_share: float = 0.60,
    locked_allocations: dict[tuple[str, str], int] | None = None,
    maximize_quantity_only: bool = False,
    single_producer_id: str | None = None,
) -> dict[str, Any]:
    """Solve exact MILP for cooperative or single-producer allocation using COIN-OR CBC."""
    t0 = time.perf_counter()
    pool = [c for c in eligible if single_producer_id is None or c["producer_id"] == single_producer_id]
    req_by_sku: dict[str, int] = {}
    for it in items:
        sku = it["product_id"]
        req_by_sku[sku] = req_by_sku.get(sku, 0) + int(it["quantity"])
    total_requested = sum(req_by_sku.values())
    locked = locked_allocations or {}

    def _empty_infeasible(ms_val: float) -> dict[str, Any]:
        return {
            "status": "INFEASIBLE",
            "plan_mode": mode,
            "fulfilled_units": 0,
            "unmet_units": total_requested,
            "fulfilment_rate_pct": 0.0,
            "total_cost_fils": 0,
            "total_cost_aed": 0.0,
            "budget_compliant": True,
            "participating_producers": 0,
            "small_producers_count": 0,
            "revenue_hhi": 0.0,
            "constraint_violations": 0,
            "allocations": [],
            "solver_ms": ms_val,
        }

    if not pool or total_requested <= 0:
        return _empty_infeasible(round((time.perf_counter() - t0) * 1000.0, 2))

    # Build solver via OR-Tools CBC or PuLP CBC
    if _COMPILER_BACKEND == "ortools_cbc":
        solver = pywraplp.Solver.CreateSolver("CBC")
        x = {}
        y = {}
        u = {}
        z = {}
        producers_in_pool = sorted({c["producer_id"] for c in pool})

        for c in pool:
            k = (c["producer_id"], c["product_id"])
            ub = min(c["net_capacity"], req_by_sku[c["product_id"]])
            lb = min(ub, locked.get(k, 0))
            x[k] = solver.IntVar(lb, ub, f"x_{c['producer_id']}_{c['product_id']}")
            y[k] = solver.BoolVar(f"y_{c['producer_id']}_{c['product_id']}")
            solver.Add(x[k] <= ub * y[k])
            if lb == 0:
                solver.Add(x[k] >= c["min_order_qty"] * y[k])
            else:
                solver.Add(y[k] == 1)

        for p in producers_in_pool:
            z[p] = solver.BoolVar(f"z_{p}")
            p_cands = [c for c in pool if c["producer_id"] == p]
            for c in p_cands:
                solver.Add(y[(p, c["product_id"])] <= z[p])
            solver.Add(solver.Sum([y[(p, c["product_id"])] for c in p_cands]) >= z[p])
            # Shared producer-level capacity across all items in multi-item orders
            p_total_cap = max(
                0,
                int(p_cands[0]["producer_max_total_capacity"]) - int(p_cands[0]["producer_committed_units"]),
            )
            solver.Add(solver.Sum([x[(p, c["product_id"])] for c in p_cands]) <= p_total_cap)

        for sku, qty in req_by_sku.items():
            u[sku] = solver.IntVar(0, qty, f"u_{sku}")
            sku_cands = [c for c in pool if c["product_id"] == sku]
            solver.Add(solver.Sum([x[(c["producer_id"], sku)] for c in sku_cands]) + u[sku] == qty)

        # Fairness concentration cap (only for multi-producer balanced / max_participation plans)
        if not maximize_quantity_only and single_producer_id is None and mode in ("balanced", "max_participation"):
            cap_units = max(1, int(math.ceil(max_single_share * total_requested)))
            if len(producers_in_pool) >= 2:
                for p in producers_in_pool:
                    p_cands = [c for c in pool if c["producer_id"] == p]
                    # Only enforce cap if network can still cover without exceeding cap
                    solver.Add(solver.Sum([x[(p, c["product_id"])] for c in p_cands]) <= cap_units)

        total_cost_expr = solver.Sum(
            [c["total_unit_fils"] * x[(c["producer_id"], c["product_id"])] for c in pool]
        ) + solver.Sum(
            [
                next(c["consolidation_fee_fils"] for c in pool if c["producer_id"] == p) * z[p]
                for p in producers_in_pool
            ]
        )

        if enforce_hard_budget and budget_fils is not None:
            solver.Add(total_cost_expr <= budget_fils)

        max_unit_cost = max(1, max(c["total_unit_fils"] for c in pool))
        if maximize_quantity_only:
            # Pure maximum feasible quantity under hard constraints (tie-break by lower cost)
            obj = (
                solver.Sum([u[sku] for sku in req_by_sku]) * (max_unit_cost * 100)
                + total_cost_expr * 0.001
            )
            solver.Minimize(obj)
        elif mode == "cost_minimized":
            obj = solver.Sum([u[sku] for sku in req_by_sku]) * (max_unit_cost * 50) + total_cost_expr
            solver.Minimize(obj)
        elif mode == "max_participation":
            small_bonus = solver.Sum(
                [
                    z[p] * (max_unit_cost * (3.0 if any(c["is_small_producer"] for c in pool if c["producer_id"] == p) else 1.5))
                    for p in producers_in_pool
                ]
            )
            obj = (
                solver.Sum([u[sku] for sku in req_by_sku]) * (max_unit_cost * 50)
                + total_cost_expr * 0.35
                - small_bonus
            )
            solver.Minimize(obj)
        else:  # balanced
            small_bonus = solver.Sum(
                [
                    z[p] * (max_unit_cost * (1.8 if any(c["is_small_producer"] for c in pool if c["producer_id"] == p) else 0.6))
                    for p in producers_in_pool
                ]
            )
            obj = (
                solver.Sum([u[sku] for sku in req_by_sku]) * (max_unit_cost * 50)
                + total_cost_expr * 0.65
                - small_bonus
            )
            solver.Minimize(obj)

        res = solver.Solve()
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if res not in (pywraplp.Solver.OPTIMAL, pywraplp.Solver.FEASIBLE):
            return _empty_infeasible(ms)

        allocs = []
        active_prods = set()
        for c in pool:
            k = (c["producer_id"], c["product_id"])
            qty_val = int(round(x[k].solution_value()))
            if qty_val > 0:
                active_prods.add(c["producer_id"])
                line_cost = qty_val * c["total_unit_fils"]
                allocs.append({**c, "allocated_units": qty_val, "line_cost_fils": line_cost})

        consol_fils = sum(
            next(c["consolidation_fee_fils"] for c in pool if c["producer_id"] == p)
            for p in active_prods
        )
        total_cost_fils = sum(a["line_cost_fils"] for a in allocs) + consol_fils
        fulfilled = sum(a["allocated_units"] for a in allocs)
        status_str = "OPTIMAL" if res == pywraplp.Solver.OPTIMAL else "FEASIBLE"
    else:
        # PuLP CBC fallback (identical mathematical formulation for Vercel serverless)
        prob = pulp.LpProblem("opportunity_compiler", pulp.LpMinimize)
        producers_in_pool = sorted({c["producer_id"] for c in pool})
        x = {}
        y = {}
        u = {}
        z = {}

        for c in pool:
            k = (c["producer_id"], c["product_id"])
            ub = min(c["net_capacity"], req_by_sku[c["product_id"]])
            lb = min(ub, locked.get(k, 0))
            x[k] = pulp.LpVariable(f"x_{c['producer_id']}_{c['product_id']}", lowBound=lb, upBound=ub, cat="Integer")
            y[k] = pulp.LpVariable(f"y_{c['producer_id']}_{c['product_id']}", cat="Binary")
            prob += x[k] <= ub * y[k]
            if lb == 0:
                prob += x[k] >= c["min_order_qty"] * y[k]
            else:
                prob += y[k] == 1

        for p in producers_in_pool:
            z[p] = pulp.LpVariable(f"z_{p}", cat="Binary")
            p_cands = [c for c in pool if c["producer_id"] == p]
            for c in p_cands:
                prob += y[(p, c["product_id"])] <= z[p]
            prob += pulp.lpSum([y[(p, c["product_id"])] for c in p_cands]) >= z[p]
            p_total_cap = max(
                0,
                int(p_cands[0]["producer_max_total_capacity"]) - int(p_cands[0]["producer_committed_units"]),
            )
            prob += pulp.lpSum([x[(p, c["product_id"])] for c in p_cands]) <= p_total_cap

        for sku, qty in req_by_sku.items():
            u[sku] = pulp.LpVariable(f"u_{sku}", lowBound=0, upBound=qty, cat="Integer")
            sku_cands = [c for c in pool if c["product_id"] == sku]
            prob += pulp.lpSum([x[(c["producer_id"], sku)] for c in sku_cands]) + u[sku] == qty

        if not maximize_quantity_only and single_producer_id is None and mode in ("balanced", "max_participation"):
            cap_units = max(1, int(math.ceil(max_single_share * total_requested)))
            if len(producers_in_pool) >= 2:
                for p in producers_in_pool:
                    p_cands = [c for c in pool if c["producer_id"] == p]
                    prob += pulp.lpSum([x[(p, c["product_id"])] for c in p_cands]) <= cap_units

        total_cost_expr = pulp.lpSum(
            [c["total_unit_fils"] * x[(c["producer_id"], c["product_id"])] for c in pool]
        ) + pulp.lpSum(
            [
                next(c["consolidation_fee_fils"] for c in pool if c["producer_id"] == p) * z[p]
                for p in producers_in_pool
            ]
        )

        if enforce_hard_budget and budget_fils is not None:
            prob += total_cost_expr <= budget_fils

        max_unit_cost = max(1, max(c["total_unit_fils"] for c in pool))
        if maximize_quantity_only:
            prob += pulp.lpSum([u[sku] for sku in req_by_sku]) * (max_unit_cost * 100) + total_cost_expr * 0.001
        elif mode == "cost_minimized":
            prob += pulp.lpSum([u[sku] for sku in req_by_sku]) * (max_unit_cost * 50) + total_cost_expr
        elif mode == "max_participation":
            small_bonus = pulp.lpSum(
                [
                    z[p] * (max_unit_cost * (3.0 if any(c["is_small_producer"] for c in pool if c["producer_id"] == p) else 1.5))
                    for p in producers_in_pool
                ]
            )
            prob += pulp.lpSum([u[sku] for sku in req_by_sku]) * (max_unit_cost * 50) + total_cost_expr * 0.35 - small_bonus
        else:
            small_bonus = pulp.lpSum(
                [
                    z[p] * (max_unit_cost * (1.8 if any(c["is_small_producer"] for c in pool if c["producer_id"] == p) else 0.6))
                    for p in producers_in_pool
                ]
            )
            prob += pulp.lpSum([u[sku] for sku in req_by_sku]) * (max_unit_cost * 50) + total_cost_expr * 0.65 - small_bonus

        prob.solve(pulp.PULP_CBC_CMD(msg=False))
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if pulp.LpStatus[prob.status] != "Optimal":
            return _empty_infeasible(ms)

        allocs = []
        active_prods = set()
        for c in pool:
            k = (c["producer_id"], c["product_id"])
            qty_val = int(round(pulp.value(x[k]) or 0))
            if qty_val > 0:
                active_prods.add(c["producer_id"])
                allocs.append({**c, "allocated_units": qty_val, "line_cost_fils": qty_val * c["total_unit_fils"]})
        consol_fils = sum(
            next(c["consolidation_fee_fils"] for c in pool if c["producer_id"] == p)
            for p in active_prods
        )
        total_cost_fils = sum(a["line_cost_fils"] for a in allocs) + consol_fils
        fulfilled = sum(a["allocated_units"] for a in allocs)
        status_str = "OPTIMAL"

    # Compute revenue concentration HHI and utilization
    rev_by_prod: dict[str, int] = {}
    for a in allocs:
        rev_by_prod[a["producer_id"]] = rev_by_prod.get(a["producer_id"], 0) + a["line_cost_fils"]
    tot_rev = max(1, sum(rev_by_prod.values()))
    rev_hhi = round(sum((v / tot_rev) ** 2 for v in rev_by_prod.values()), 4) if rev_by_prod else 0.0
    small_count = len({a["producer_id"] for a in allocs if a["is_small_producer"]})

    # Verify zero hard constraint violations explicitly
    violations = 0
    if enforce_hard_budget and budget_fils is not None and total_cost_fils > budget_fils:
        violations += 1
    for a in allocs:
        if a["allocated_units"] > a["net_capacity"]:
            violations += 1
        if a["allocated_units"] < a["min_order_qty"] and (a["producer_id"], a["product_id"]) not in locked:
            violations += 1

    return {
        "status": status_str if fulfilled > 0 else "INFEASIBLE",
        "plan_mode": mode,
        "fulfilled_units": fulfilled,
        "unmet_units": total_requested - fulfilled,
        "fulfilment_rate_pct": round(100.0 * fulfilled / total_requested, 2),
        "total_cost_fils": total_cost_fils,
        "total_cost_aed": round(total_cost_fils / 100.0, 2),
        "budget_compliant": (budget_fils is None) or (total_cost_fils <= budget_fils),
        "participating_producers": len(rev_by_prod),
        "small_producers_count": small_count,
        "revenue_hhi": rev_hhi,
        "constraint_violations": violations,
        "allocations": allocs,
        "solver_ms": ms,
    }


def compile_opportunity(
    conn: sqlite3.Connection,
    items: list[dict[str, Any]],
    deadline_days: int = 5,
    budget_aed: float | None = None,
    enforce_hard_budget: bool = True,
    dest_lat: float = 24.4539,
    dest_lon: float = 54.3773,
    require_small_producer: bool = False,
    min_quality_tier: str | None = None,
    excluded_producer_ids: set[str] | None = None,
    respect_existing_commitments: bool = True,
    capacity_multiplier: float = 1.0,
    inventory_multiplier: float = 1.0,
    cost_multiplier: float = 1.0,
    lead_time_penalty_days: int = 0,
) -> dict[str, Any]:
    """Compile a commercial buyer request into cooperative opportunity intelligence."""
    # Aggregate duplicate product lines deterministically before planning
    merged_qty: dict[str, int] = {}
    for it in items:
        sku = it["product_id"]
        merged_qty[sku] = merged_qty.get(sku, 0) + int(it["quantity"])
    items = [{"product_id": sku, "quantity": qty} for sku, qty in merged_qty.items()]

    budget_fils = int(round(budget_aed * 100)) if budget_aed is not None else None
    total_requested = sum(int(it["quantity"]) for it in items)
    product_ids = [it["product_id"] for it in items]

    eligible, excluded_list = _gather_supply_pool(
        conn=conn,
        items=items,
        deadline_days=deadline_days,
        dest_lat=dest_lat,
        dest_lon=dest_lon,
        excluded_producer_ids=excluded_producer_ids,
        require_small_producer=require_small_producer,
        min_quality_tier=min_quality_tier,
        capacity_multiplier=capacity_multiplier,
        inventory_multiplier=inventory_multiplier,
        cost_multiplier=cost_multiplier,
        lead_time_penalty_days=lead_time_penalty_days,
        respect_existing_commitments=respect_existing_commitments,
    )

    # 1. Cooperative Opportunity Uplift under identical constraints
    max_coop_plan = _solve_milp_plan(
        items=items,
        eligible=eligible,
        budget_fils=budget_fils,
        enforce_hard_budget=enforce_hard_budget,
        maximize_quantity_only=True,
    )
    max_coop_qty = max_coop_plan["fulfilled_units"]

    eligible_producers = sorted({c["producer_id"] for c in eligible})
    best_single_plan = {
        "fulfilled_units": 0,
        "total_cost_fils": 0,
        "total_cost_aed": 0.0,
        "producer_id": None,
    }
    for pid in eligible_producers:
        sp = _solve_milp_plan(
            items=items,
            eligible=eligible,
            budget_fils=budget_fils,
            enforce_hard_budget=enforce_hard_budget,
            maximize_quantity_only=True,
            single_producer_id=pid,
        )
        if sp["fulfilled_units"] > best_single_plan["fulfilled_units"] or (
            sp["fulfilled_units"] == best_single_plan["fulfilled_units"]
            and sp["fulfilled_units"] > 0
            and sp["total_cost_fils"] < best_single_plan["total_cost_fils"]
        ):
            best_single_plan = {**sp, "producer_id": pid}

    max_single_qty = best_single_plan["fulfilled_units"]
    uplift_units = max_coop_qty - max_single_qty
    rel_uplift_pct = (
        round(100.0 * uplift_units / max_single_qty, 2) if max_single_qty > 0 else None
    )
    incremental_value_fils = max(0, max_coop_plan["total_cost_fils"] - best_single_plan["total_cost_fils"])

    # 2. Alternative feasible cooperative plans under hard constraints
    plans = {}
    for mode in ("cost_minimized", "balanced", "max_participation"):
        plans[mode] = _solve_milp_plan(
            items=items,
            eligible=eligible,
            budget_fils=budget_fils,
            enforce_hard_budget=enforce_hard_budget,
            mode=mode,
        )

    primary_plan = plans["balanced"]
    if primary_plan["fulfilled_units"] < max_coop_qty:
        # Fairness cap constrained max fulfilment; fall back to cost_minimized as primary feasible plan
        primary_plan = plans["cost_minimized"]

    fully_feasible = primary_plan["fulfilled_units"] == total_requested and primary_plan["constraint_violations"] == 0

    # 3. Explainable Infeasibility Diagnostics (never fabricate a feasible plan)
    infeasibility_reasons: list[dict[str, Any]] = []
    min_adjustments: list[dict[str, Any]] = []
    if not fully_feasible:
        covered_skus = {c["product_id"] for c in eligible}
        for it in items:
            sku = it["product_id"]
            qty = int(it["quantity"])
            sku_cap = sum(c["net_capacity"] for c in eligible if c["product_id"] == sku)
            if sku not in covered_skus:
                # Check why missing: deadline, eligibility, or nonexistent component
                dl_cands = [e for e in excluded_list if e["product_id"] == sku and "lead_time_exceeds_deadline" in e["exclusion_reason"]]
                if dl_cands:
                    min_lead = min(e["lead_time_days"] for e in dl_cands)
                    min_dl = min_lead
                    for cand_d in range(min_lead, 31):
                        cap_at_d = 0
                        for e in dl_cands:
                            if e["lead_time_days"] <= cand_d:
                                raw_c = min(
                                    e["inventory_units"] + e["daily_capacity"] * max(0, cand_d - e["lead_time_days"]),
                                    e["producer_max_total_capacity"],
                                )
                                net_c = min(e["max_order_qty"], max(0, raw_c - e["committed_units"]))
                                if net_c >= e["min_order_qty"]:
                                    cap_at_d += net_c
                        if cap_at_d >= qty:
                            min_dl = cand_d
                            break
                    infeasibility_reasons.append({
                        "code": "impossible_deadline",
                        "product_id": sku,
                        "detail": f"No eligible producer can deliver {sku} within {deadline_days} days (fastest lead time is {min_lead} days; minimum deadline to fulfil {qty} units is {min_dl} days).",
                    })
                    min_adjustments.append({
                        "parameter": "deadline_days",
                        "current": deadline_days,
                        "minimum_required": min_dl,
                        "delta": min_dl - deadline_days,
                    })
                elif any(e["product_id"] == sku and "eligibility" in e["exclusion_reason"] for e in excluded_list):
                    infeasibility_reasons.append({
                        "code": "eligibility_restriction",
                        "product_id": sku,
                        "detail": f"Eligibility filters excluded all suppliers of {sku}.",
                    })
                else:
                    infeasibility_reasons.append({
                        "code": "missing_component",
                        "product_id": sku,
                        "detail": f"No active supplier has available inventory/capacity for component {sku}.",
                    })
            elif sku_cap < qty:
                infeasibility_reasons.append({
                    "code": "insufficient_capacity",
                    "product_id": sku,
                    "detail": f"Total eligible net capacity for {sku} is {sku_cap} units vs {qty} requested (shortfall: {qty - sku_cap} units).",
                })
                min_adjustments.append({
                    "parameter": f"quantity[{sku}]",
                    "current": qty,
                    "maximum_feasible": sku_cap,
                    "delta": sku_cap - qty,
                })

        # Check if hard budget blocked full fulfilment when capacity was otherwise sufficient
        if enforce_hard_budget and budget_fils is not None:
            unconstrained_budget_plan = _solve_milp_plan(
                items=items,
                eligible=eligible,
                budget_fils=None,
                enforce_hard_budget=False,
                mode="cost_minimized",
            )
            if unconstrained_budget_plan["fulfilled_units"] > max_coop_qty:
                min_needed_fils = unconstrained_budget_plan["total_cost_fils"]
                infeasibility_reasons.append({
                    "code": "inadequate_budget",
                    "detail": (
                        f"Hard budget AED {budget_fils / 100.0:,.2f} caps feasible fulfilment at {max_coop_qty}/{total_requested} units. "
                        f"Minimum cost to fulfil {unconstrained_budget_plan['fulfilled_units']} units is AED {min_needed_fils / 100.0:,.2f}."
                    ),
                })
                min_adjustments.append({
                    "parameter": "budget_aed",
                    "current": round(budget_fils / 100.0, 2),
                    "minimum_required": round(min_needed_fils / 100.0, 2),
                    "delta_aed": round((min_needed_fils - budget_fils) / 100.0, 2),
                })

        # Explain shared producer-level capacity or MOQ bottlenecks when per-SKU checks passed
        if not infeasibility_reasons and max_coop_qty < total_requested:
            if max_coop_qty == 0 and eligible:
                per_sku_min_moq: dict[str, int] = {}
                min_moq_cost_fils = 0
                for it in items:
                    sku = it["product_id"]
                    sku_cands = [c for c in eligible if c["product_id"] == sku]
                    if sku_cands:
                        sku_moq = min(c["min_order_qty"] for c in sku_cands)
                        per_sku_min_moq[sku] = sku_moq
                        cheapest_moq_unit = min(
                            c["total_unit_fils"] for c in sku_cands if c["min_order_qty"] <= max(int(it["quantity"]), sku_moq)
                        )
                        min_moq_cost_fils += max(int(it["quantity"]), sku_moq) * cheapest_moq_unit
                required_total = sum(
                    max(int(it["quantity"]), per_sku_min_moq.get(it["product_id"], int(it["quantity"])))
                    for it in items
                )
                infeasibility_reasons.append({
                    "code": "minimum_order_quantity_restriction",
                    "detail": (
                        f"Requested per-item quantities (total {total_requested} units) fall below eligible supplier "
                        f"minimum order quantities; combined minimum order across requested items is {required_total} units."
                    ),
                })
                min_adjustments.append({
                    "parameter": "total_quantity",
                    "current": total_requested,
                    "minimum_required": required_total,
                    "delta": required_total - total_requested,
                })
                if enforce_hard_budget and budget_fils is not None and min_moq_cost_fils > budget_fils:
                    min_adjustments.append({
                        "parameter": "budget_aed",
                        "current": round(budget_fils / 100.0, 2),
                        "minimum_required": round(min_moq_cost_fils / 100.0, 2),
                        "delta_aed": round((min_moq_cost_fils - budget_fils) / 100.0, 2),
                    })
            else:
                infeasibility_reasons.append({
                    "code": "insufficient_capacity",
                    "detail": (
                        f"Shared producer capacity or minimum-order-quantity constraints cap combined multi-item fulfilment "
                        f"at {max_coop_qty}/{total_requested} units (shortfall: {total_requested - max_coop_qty} units)."
                    ),
                })
                min_adjustments.append({
                    "parameter": "total_quantity",
                    "current": total_requested,
                    "maximum_feasible": max_coop_qty,
                    "delta": max_coop_qty - total_requested,
                })

    # 4. 12 Advanced Economic Features (computed deterministically from DB/model)
    by_prod_eff: dict[str, list[dict[str, Any]]] = {}
    for c in eligible:
        by_prod_eff.setdefault(c["producer_id"], []).append(c)
    eff_capacity = sum(
        min(
            sum(c["net_capacity"] for c in p_cands),
            max(0, int(p_cands[0]["producer_max_total_capacity"]) - int(p_cands[0]["producer_committed_units"])),
        )
        for p_cands in by_prod_eff.values()
    )
    gross_cap_total = sum(c["gross_capacity"] for c in eligible)
    committed_total = sum(c["committed_units"] for c in eligible)
    allocs = primary_plan["allocations"]

    # Capability complementarity
    coop_skus = {c["product_id"] for c in eligible}
    max_single_skus = max(
        (len({c["product_id"] for c in eligible if c["producer_id"] == p}) for p in eligible_producers),
        default=0,
    )
    capability_complementarity = round(
        max(0, len(coop_skus) - max_single_skus) / max(1, len(product_ids)), 4
    )

    # Marginal fulfilment contribution & dependency criticality (for allocated producers)
    marginal_contrib: dict[str, int] = {}
    for p in sorted({a["producer_id"] for a in allocs}):
        without_p = [c for c in eligible if c["producer_id"] != p]
        alt = _solve_milp_plan(
            items=items,
            eligible=without_p,
            budget_fils=budget_fils,
            enforce_hard_budget=enforce_hard_budget,
            maximize_quantity_only=True,
        )
        marginal_contrib[p] = max(0, max_coop_qty - alt["fulfilled_units"])

    dependency_criticality = round(
        max(marginal_contrib.values(), default=0) / max(1, total_requested), 4
    )

    # Delivery slack
    max_alloc_lead = max((a["lead_time_days"] for a in allocs), default=0)
    delivery_slack = (deadline_days - max_alloc_lead) if allocs else None

    # Recovery cost & allocation stability (removing producer with highest total allocated units, locking unaffected)
    recovery_cost_aed = None
    allocation_stability = None
    if allocs:
        units_by_prod: dict[str, int] = {}
        for a in allocs:
            pid = a["producer_id"]
            units_by_prod[pid] = units_by_prod.get(pid, 0) + int(a["allocated_units"])
        largest_prod = max(units_by_prod.items(), key=lambda kv: (kv[1], kv[0]))[0]
        preserved = {
            (a["producer_id"], a["product_id"]): a["allocated_units"]
            for a in allocs
            if a["producer_id"] != largest_prod
        }
        rec_pool = [c for c in eligible if c["producer_id"] != largest_prod]
        rec_plan = _solve_milp_plan(
            items=items,
            eligible=rec_pool,
            budget_fils=budget_fils,
            enforce_hard_budget=enforce_hard_budget,
            mode="cost_minimized",
            locked_allocations=preserved,
        )
        if rec_plan["fulfilled_units"] >= primary_plan["fulfilled_units"] and primary_plan["fulfilled_units"] > 0:
            recovery_cost_aed = round((rec_plan["total_cost_fils"] - primary_plan["total_cost_fils"]) / 100.0, 2)
            preserved_units = sum(preserved.values())
            allocation_stability = round(preserved_units / max(1, primary_plan["fulfilled_units"]), 4)

    eligible_small_count = len({c["producer_id"] for c in eligible if c["is_small_producer"]})
    seasonal_ratio = _load_seasonal_ratio(conn, product_ids)

    economic_features = {
        "effective_available_capacity_units": eff_capacity,
        "capability_complementarity": capability_complementarity,
        "marginal_fulfilment_contribution_by_producer": marginal_contrib,
        "delivery_slack_days": delivery_slack,
        "supplier_dependency_criticality": dependency_criticality,
        "existing_commitment_exposure": round(committed_total / max(1, gross_cap_total), 4),
        "revenue_concentration_hhi": primary_plan["revenue_hhi"],
        "opportunity_accessibility_small_producers": round(
            primary_plan["small_producers_count"] / max(1, eligible_small_count), 4
        ),
        "resilience_reserve_units": max(0, eff_capacity - primary_plan["fulfilled_units"]),
        "recovery_cost_aed_primary_outage": recovery_cost_aed,
        "allocation_stability_primary_outage": allocation_stability,
        "seasonal_capacity_exposure_ratio": seasonal_ratio,
    }

    # 5. Independent Constraint Validation (raw SQLite exact integer-fils verification)
    from app.validator import validate_allocation_independently

    independent_validation = validate_allocation_independently(
        conn=conn,
        items=items,
        allocations=primary_plan["allocations"],
        deadline_days=deadline_days,
        budget_aed=budget_aed,
        enforce_hard_budget=enforce_hard_budget,
        dest_lat=dest_lat,
        dest_lon=dest_lon,
        require_small_producer=require_small_producer,
        min_quality_tier=min_quality_tier,
        excluded_producer_ids=excluded_producer_ids,
        respect_existing_commitments=respect_existing_commitments,
        capacity_multiplier=capacity_multiplier,
        inventory_multiplier=inventory_multiplier,
        cost_multiplier=cost_multiplier,
        lead_time_penalty_days=lead_time_penalty_days,
    )

    # 6. Signature Extension: Cooperative Resilience Certificate (full N-1 active-supplier testing + N-2 check)
    active_producer_ids = sorted({a["producer_id"] for a in allocs})
    prod_names = {c["producer_id"]: c["producer_name_en"] for c in eligible}
    n_minus_1_results: list[dict[str, Any]] = []
    critical_suppliers: list[dict[str, Any]] = []
    feasible_n1_costs: list[float] = []

    for pid in active_producer_ids:
        preserved_p = {
            (a["producer_id"], a["product_id"]): a["allocated_units"]
            for a in allocs
            if a["producer_id"] != pid
        }
        pool_without_p = [c for c in eligible if c["producer_id"] != pid]
        rec_p = _solve_milp_plan(
            items=items,
            eligible=pool_without_p,
            budget_fils=budget_fils,
            enforce_hard_budget=enforce_hard_budget,
            mode="cost_minimized",
            locked_allocations=preserved_p,
        )
        full_rec = (
            total_requested > 0
            and rec_p["fulfilled_units"] >= total_requested
            and rec_p["constraint_violations"] == 0
        )
        shortfall_p = max(0, total_requested - rec_p["fulfilled_units"])
        rec_delta_aed = (
            round((rec_p["total_cost_fils"] - primary_plan["total_cost_fils"]) / 100.0, 2)
            if full_rec
            else None
        )
        if full_rec and rec_delta_aed is not None:
            feasible_n1_costs.append(rec_delta_aed)
        preserved_units_p = sum(preserved_p.values())
        stability_p = (
            round(preserved_units_p / max(1, primary_plan["fulfilled_units"]), 4)
            if primary_plan["fulfilled_units"] > 0
            else 0.0
        )
        n_minus_1_results.append({
            "removed_producer_id": pid,
            "removed_producer_name": prod_names.get(pid, pid),
            "recoverable_full_order": full_rec,
            "fulfilled_units": rec_p["fulfilled_units"],
            "shortfall_units": shortfall_p,
            "recovery_cost_delta_aed": rec_delta_aed,
            "allocation_stability": stability_p,
        })
        incremental_loss_p = max(0, primary_plan["fulfilled_units"] - rec_p["fulfilled_units"])
        if not full_rec and incremental_loss_p > 0:
            critical_suppliers.append({
                "producer_id": pid,
                "producer_name": prod_names.get(pid, pid),
                "shortfall_if_lost_units": incremental_loss_p,
            })

    fully_rec_count = sum(1 for r in n_minus_1_results if r["recoverable_full_order"])
    n1_pass_rate_pct = (
        round(100.0 * fully_rec_count / len(n_minus_1_results), 2)
        if n_minus_1_results
        else 0.0
    )

    # 6b. Buyer Promise Decision ("How many units could I still promise if any one supplier dropped out?")
    # Solves each single-supplier outage freely (allowing a different recovery allocation per outage),
    # keeps budget, deadline, commitments, shared capacity, and component requirements fixed, and
    # validates every outage allocation independently in exact integer fils.
    sku_names_map: dict[str, str] = {}
    for row in conn.execute("SELECT id, name_en FROM products").fetchall():
        sku_names_map[row["id"]] = row["name_en"]

    base_excluded_set = set(excluded_producer_ids) if excluded_producer_ids else set()
    promise_outage_cases: list[dict[str, Any]] = []
    for pid in active_producer_ids:
        pool_free_p = [c for c in eligible if c["producer_id"] != pid]
        free_p = _solve_milp_plan(
            items=items,
            eligible=pool_free_p,
            budget_fils=budget_fils,
            enforce_hard_budget=enforce_hard_budget,
            maximize_quantity_only=True,
        )
        val_p = validate_allocation_independently(
            conn=conn,
            items=items,
            allocations=free_p["allocations"],
            deadline_days=deadline_days,
            budget_aed=budget_aed,
            enforce_hard_budget=enforce_hard_budget,
            dest_lat=dest_lat,
            dest_lon=dest_lon,
            require_small_producer=require_small_producer,
            min_quality_tier=min_quality_tier,
            excluded_producer_ids=base_excluded_set | {pid},
            respect_existing_commitments=respect_existing_commitments,
            capacity_multiplier=capacity_multiplier,
            inventory_multiplier=inventory_multiplier,
            cost_multiplier=cost_multiplier,
            lead_time_penalty_days=lead_time_penalty_days,
        )
        alloc_by_sku: dict[str, int] = {}
        for a in free_p["allocations"]:
            alloc_by_sku[a["product_id"]] = alloc_by_sku.get(a["product_id"], 0) + int(a["allocated_units"])
        affected_components: list[dict[str, Any]] = []
        for it in items:
            sku = it["product_id"]
            req_q = int(it["quantity"])
            got_q = alloc_by_sku.get(sku, 0)
            if got_q < req_q:
                affected_components.append({
                    "product_id": sku,
                    "product_name_en": sku_names_map.get(sku, sku),
                    "requested_units": req_q,
                    "deliverable_units": got_q,
                    "shortfall_units": req_q - got_q,
                })
        solve_status_p = str(free_p.get("status", "UNKNOWN"))
        is_lb_p = solve_status_p.upper() not in ("OPTIMAL", "INFEASIBLE")
        validated_units_p = int(val_p.get("fulfilled_units", free_p["fulfilled_units"])) if val_p["valid"] else 0
        promise_outage_cases.append({
            "removed_producer_id": pid,
            "removed_producer_name": prod_names.get(pid, pid),
            "deliverable_units": validated_units_p,
            "shortfall_units": max(0, total_requested - validated_units_p),
            "recovery_cost_aed": val_p["recomputed_cost_aed"],
            "recovery_cost_fils": val_p["recomputed_cost_fils"],
            "affected_components": affected_components,
            "solver_status": solve_status_p,
            "is_lower_bound": is_lb_p,
            "independent_validation_valid": bool(val_p["valid"]),
            "independent_validation_violations": int(val_p["violations_count"]),
        })

    if promise_outage_cases:
        weakest_case = min(
            promise_outage_cases,
            key=lambda c: (c["deliverable_units"], -c["shortfall_units"], c["removed_producer_id"]),
        )
        guaranteed_units = weakest_case["deliverable_units"]
    else:
        missing_comps = [
            {
                "product_id": it["product_id"],
                "product_name_en": sku_names_map.get(it["product_id"], it["product_id"]),
                "requested_units": int(it["quantity"]),
                "deliverable_units": 0,
                "shortfall_units": int(it["quantity"]),
            }
            for it in items
        ]
        weakest_case = {
            "removed_producer_id": None,
            "removed_producer_name": None,
            "deliverable_units": 0,
            "shortfall_units": total_requested,
            "recovery_cost_aed": 0.0,
            "recovery_cost_fils": 0,
            "affected_components": missing_comps,
            "solver_status": str(primary_plan.get("status", "INFEASIBLE")),
            "is_lower_bound": False,
            "independent_validation_valid": bool(independent_validation["valid"]),
            "independent_validation_violations": int(independent_validation["violations_count"]),
        }
        guaranteed_units = 0

    buyer_promise_decision = {
        "question": "How many units could I still promise if any one supplier dropped out?",
        "requested_units": total_requested,
        "guaranteed_units_any_single_outage": guaranteed_units,
        "quantity_at_risk_units": max(0, total_requested - guaranteed_units),
        "weakest_case": weakest_case,
        "per_outage_validated_cases": promise_outage_cases,
        "all_outage_validations_passed": all(c["independent_validation_valid"] for c in promise_outage_cases),
        "any_lower_bound": any(c["is_lower_bound"] for c in promise_outage_cases),
    }

    # Selected multi-supplier (N-2) stress check removing top 2 allocated suppliers
    n_minus_2_summary: dict[str, Any] | None = None
    if len(active_producer_ids) >= 2:
        units_per_p: dict[str, int] = {}
        for a in allocs:
            units_per_p[a["producer_id"]] = units_per_p.get(a["producer_id"], 0) + int(a["allocated_units"])
        top2 = [kv[0] for kv in sorted(units_per_p.items(), key=lambda kv: (-kv[1], kv[0]))[:2]]
        preserved_2 = {
            (a["producer_id"], a["product_id"]): a["allocated_units"]
            for a in allocs
            if a["producer_id"] not in top2
        }
        pool_without_2 = [c for c in eligible if c["producer_id"] not in top2]
        rec_2 = _solve_milp_plan(
            items=items,
            eligible=pool_without_2,
            budget_fils=budget_fils,
            enforce_hard_budget=enforce_hard_budget,
            mode="cost_minimized",
            locked_allocations=preserved_2,
        )
        full_rec_2 = (
            total_requested > 0
            and rec_2["fulfilled_units"] >= total_requested
            and rec_2["constraint_violations"] == 0
        )
        n_minus_2_summary = {
            "removed_producer_ids": top2,
            "recoverable_full_order": full_rec_2,
            "fulfilled_units": rec_2["fulfilled_units"],
            "shortfall_units": max(0, total_requested - rec_2["fulfilled_units"]),
            "recovery_cost_delta_aed": (
                round((rec_2["total_cost_fils"] - primary_plan["total_cost_fils"]) / 100.0, 2)
                if full_rec_2
                else None
            ),
        }

    # Critical components (SKUs with <=1 eligible supplier or <20% spare capacity)
    critical_components: list[dict[str, Any]] = []
    for it in items:
        sku = it["product_id"]
        req_q = int(it["quantity"])
        sku_cands = [c for c in eligible if c["product_id"] == sku]
        sku_sup_count = len({c["producer_id"] for c in sku_cands})
        sku_cap_tot = sum(c["net_capacity"] for c in sku_cands)
        spare_ratio = (sku_cap_tot - req_q) / max(1, req_q)
        if sku_sup_count <= 1 or spare_ratio < 0.20:
            critical_components.append({
                "product_id": sku,
                "eligible_suppliers": sku_sup_count,
                "requested_units": req_q,
                "net_capacity_units": sku_cap_tot,
                "spare_capacity_ratio": round(spare_ratio, 3),
            })

    if not fully_feasible or n1_pass_rate_pct < 50.0:
        vulnerability = "high"
    elif n1_pass_rate_pct < 100.0:
        vulnerability = "moderate"
    else:
        vulnerability = "low"

    budget_headroom_aed = (
        round(budget_aed - primary_plan["total_cost_aed"], 2)
        if budget_aed is not None
        else None
    )
    approval_triggers: list[str] = []
    if not fully_feasible:
        approval_triggers.append("partial_or_infeasible_fulfilment_requires_buyer_acceptance")
    if excluded_producer_ids:
        approval_triggers.append("disruption_recovery_plan_requires_human_approval")
    if budget_headroom_aed is not None and budget_headroom_aed < 0:
        approval_triggers.append("budget_override_requires_human_approval")

    cooperative_resilience_certificate = {
        "analytical_disclaimer": (
            "Internal analytical decision-support report computed on documented scenario assumptions — "
            "NOT an official certification, regulatory guarantee, or binding SLA."
        ),
        "resilience_definition": (
            "Ability to preserve committed unaffected allocations and recover feasible fulfilment "
            "under explicitly documented N-1 and N-2 supplier disruption assumptions."
        ),
        "full_order_feasibility": fully_feasible,
        "fulfilment_classification": independent_validation["fulfilment_classification"],
        "fulfilled_quantity": primary_plan["fulfilled_units"],
        "requested_quantity": total_requested,
        "remaining_demand": max(0, total_requested - primary_plan["fulfilled_units"]),
        "budget_headroom_aed": budget_headroom_aed,
        "critical_suppliers": critical_suppliers,
        "critical_components": critical_components,
        "available_spare_capacity_units": max(0, eff_capacity - primary_plan["fulfilled_units"]),
        "supplier_concentration_hhi": primary_plan["revenue_hhi"],
        "disruption_vulnerability": vulnerability,
        "recovery_feasibility": bool(n_minus_1_results and fully_rec_count == len(n_minus_1_results)),
        "estimated_recovery_cost_aed": max(feasible_n1_costs) if feasible_n1_costs else None,
        "n_minus_1_resilience": {
            "tested_active_suppliers": len(n_minus_1_results),
            "fully_recoverable_count": fully_rec_count,
            "n_minus_1_pass_rate_pct": n1_pass_rate_pct,
            "worst_case_shortfall_units": max((r["shortfall_units"] for r in n_minus_1_results), default=0),
            "max_recovery_cost_delta_aed": max(feasible_n1_costs) if feasible_n1_costs else None,
            "per_supplier_results": n_minus_1_results,
        },
        "n_minus_2_top_suppliers": n_minus_2_summary,
        "buyer_promise_decision": buyer_promise_decision,
        "required_human_approval": True,
        "approval_triggers": approval_triggers or ["standard_buyer_confirmation_before_order_commitment"],
    }

    return {
        "provenance": "Experimental Regional Economic Opportunity Compiler — deterministic SQLite + COIN-OR CBC MILP on synthetic Al Dhafra producer scenario data (no actual transactions or revenue).",
        "solver_backend": _COMPILER_BACKEND,
        "structured_requirements": {
            "items": items,
            "total_requested_units": total_requested,
            "deadline_days": deadline_days,
            "budget_aed": budget_aed,
            "enforce_hard_budget": enforce_hard_budget,
            "require_small_producer": require_small_producer,
            "min_quality_tier": min_quality_tier,
            "excluded_producer_ids": sorted(excluded_producer_ids) if excluded_producer_ids else [],
        },
        "feasibility_assessment": {
            "fully_feasible": fully_feasible,
            "fulfilment_classification": independent_validation["fulfilment_classification"],
            "requested_units": total_requested,
            "max_feasible_cooperative_units": max_coop_qty,
            "unfulfilled_units": max(0, total_requested - primary_plan["fulfilled_units"]),
            "requires_human_acceptance": (
                not fully_feasible
                or bool(excluded_producer_ids)
                or (budget_headroom_aed is not None and budget_headroom_aed < 0)
            ),
            "infeasibility_reasons": infeasibility_reasons,
            "minimum_adjustments_for_feasibility": min_adjustments,
        },
        "independent_validation": independent_validation,
        "cooperative_resilience_certificate": cooperative_resilience_certificate,
        "cooperative_opportunity_uplift": {
            "max_feasible_cooperative_units": max_coop_qty,
            "max_feasible_single_producer_units": max_single_qty,
            "best_single_producer_id": best_single_plan.get("producer_id"),
            "uplift_units": uplift_units,
            "relative_uplift_pct": rel_uplift_pct,
            "simulated_incremental_procurement_value_aed": round(incremental_value_fils / 100.0, 2),
            "note": "Simulated incremental procurement value using documented catalog prices; not actual realized revenue.",
        },
        "primary_plan": primary_plan,
        "alternative_plans": plans,
        "economic_features": economic_features,
        "feature_definitions": FEATURE_DEFINITIONS,
        "eligible_candidates_count": len(eligible),
        "excluded_candidates_count": len(excluded_list),
    }
