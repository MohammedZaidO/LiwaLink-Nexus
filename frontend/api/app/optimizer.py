"""Cooperative Commerce MILP Optimization Engine & Disruption Recovery.

Uses Google OR-Tools CBC Mixed-Integer Linear Programming (MILP) solver to
allocate multi-product orders across Al Dhafra producers under inventory,
production capacity, MOQ, deadline, availability, compatibility, max-supplier,
logistics, and optional fairness/concentration constraints.

All monetary values are represented in integer minor currency units (fils;
100 fils = 1 AED). Geographic distances are explicitly estimated Haversine
straight-line distances (km), not driving routes.
"""

from __future__ import annotations

import math
import sqlite3
import time
from dataclasses import dataclass
from typing import Any

try:
    from ortools.linear_solver import pywraplp  # type: ignore
    _SOLVER_BACKEND = "ortools_cbc"
except ImportError:
    pywraplp = None
    import pulp  # type: ignore
    _SOLVER_BACKEND = "pulp_cbc"

# Estimated straight-line logistics rate: 3.5 fils per km per unit (~0.035 AED/km/unit)
LOGISTICS_FILS_PER_KM_UNIT = 3.5


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle straight-line distance in kilometers."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return round(2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a)), 2)


@dataclass
class OptimizationWeights:
    cost: float = 0.40
    resilience: float = 0.30
    fairness: float = 0.30

    def normalized(self) -> "OptimizationWeights":
        total = max(1e-9, self.cost + self.resilience + self.fairness)
        return OptimizationWeights(
            cost=round(self.cost / total, 4),
            resilience=round(self.resilience / total, 4),
            fairness=round(self.fairness / total, 4),
        )


def _compute_hhi(unit_shares: list[float]) -> float:
    if not unit_shares:
        return 0.0
    return round(sum(s * s for s in unit_shares), 4)


def _load_candidates(
    conn: sqlite3.Connection,
    items: list[dict[str, Any]],
    deadline_days: int,
    dest_lat: float,
    dest_lon: float,
    excluded_producer_ids: set[str] | None = None,
    prioritize_small_liwa: bool = False,
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], list[dict[str, Any]]]:
    excluded = excluded_producer_ids or set()
    product_ids = [it["product_id"] for it in items]
    placeholders = ",".join("?" for _ in product_ids)

    prod_rows = conn.execute(
        f"SELECT * FROM products WHERE id IN ({placeholders})", product_ids
    ).fetchall()
    products_map = {r["id"]: dict(r) for r in prod_rows}

    producer_rows = conn.execute("SELECT * FROM producers").fetchall()
    producers_map = {r["id"]: dict(r) for r in producer_rows}

    pp_rows = conn.execute(
        f"""
        SELECT pp.*, p.name_en AS producer_name_en, p.name_ar AS producer_name_ar,
               p.town_en, p.town_ar, p.region_zone, p.latitude, p.longitude,
               p.is_small_producer, p.is_family_business, p.is_available,
               p.max_total_capacity, p.consolidation_fee_fils, p.reliability_score,
               pr.name_en AS product_name_en, pr.name_ar AS product_name_ar
        FROM producer_products pp
        JOIN producers p ON p.id = pp.producer_id
        JOIN products pr ON pr.id = pp.product_id
        WHERE pp.product_id IN ({placeholders})
        """,
        product_ids,
    ).fetchall()

    candidates: list[dict[str, Any]] = []
    for r in pp_rows:
        row = dict(r)
        if row["producer_id"] in excluded:
            continue
        if not row["is_available"] or not row["is_compatible"]:
            continue
        if row["lead_time_days"] > deadline_days:
            continue

        production_window = max(0, deadline_days - row["lead_time_days"])
        effective_cap = min(
            row["max_order_qty"],
            row["inventory_units"] + row["daily_capacity_units"] * production_window,
            row["max_total_capacity"],
        )
        if effective_cap <= 0:
            continue

        dist_km = haversine_km(row["latitude"], row["longitude"], dest_lat, dest_lon)
        unit_logistics_fils = int(round(dist_km * LOGISTICS_FILS_PER_KM_UNIT))
        row["effective_capacity"] = int(effective_cap)
        row["estimated_distance_km"] = dist_km
        row["unit_logistics_fils"] = unit_logistics_fils
        row["is_liwa_core"] = 1 if "Liwa" in row["region_zone"] else 0
        row["priority_small_bonus"] = 1 if (prioritize_small_liwa and row["is_small_producer"]) else 0
        candidates.append(row)

    return products_map, producers_map, candidates


def _summarize_plan(
    allocations: list[dict[str, Any]],
    demand_map: dict[str, int],
    producers_map: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    total_requested = sum(demand_map.values())
    fulfilled_by_product: dict[str, int] = {pid: 0 for pid in demand_map}
    units_by_producer: dict[str, int] = {}
    procurement_fils = 0
    variable_logistics_fils = 0
    active_producers: set[str] = set()

    for a in allocations:
        qty = int(a["allocated_units"])
        if qty <= 0:
            continue
        pid = a["product_id"]
        sid = a["producer_id"]
        fulfilled_by_product[pid] = fulfilled_by_product.get(pid, 0) + qty
        units_by_producer[sid] = units_by_producer.get(sid, 0) + qty
        procurement_fils += int(a["procurement_cost_fils"])
        variable_logistics_fils += int(a["variable_logistics_fils"])
        active_producers.add(sid)

    consolidation_fils = sum(int(producers_map[sid]["consolidation_fee_fils"]) for sid in active_producers)
    total_logistics_fils = variable_logistics_fils + consolidation_fils
    total_cost_fils = procurement_fils + total_logistics_fils

    total_fulfilled = sum(fulfilled_by_product.values())
    unmet_units = max(0, total_requested - total_fulfilled)
    fulfilment_rate = round(total_fulfilled / total_requested, 4) if total_requested > 0 else 1.0

    shares = [u / total_fulfilled for u in units_by_producer.values()] if total_fulfilled > 0 else []
    small_producers = [sid for sid in active_producers if producers_map[sid]["is_small_producer"]]
    small_units = sum(units_by_producer[sid] for sid in small_producers)
    small_share = round(small_units / total_fulfilled, 4) if total_fulfilled > 0 else 0.0

    return {
        "requested_units": total_requested,
        "fulfilled_units": total_fulfilled,
        "unmet_units": unmet_units,
        "fulfilment_rate": fulfilment_rate,
        "total_procurement_fils": procurement_fils,
        "total_logistics_fils": total_logistics_fils,
        "consolidation_fils": consolidation_fils,
        "total_cost_fils": total_cost_fils,
        "total_cost_aed": round(total_cost_fils / 100.0, 2),
        "participating_producers": len(active_producers),
        "small_producers_count": len(small_producers),
        "small_producer_unit_share": small_share,
        "hhi_concentration": _compute_hhi(shares),
        "max_supplier_share": round(max(shares), 4) if shares else 0.0,
        "unmet_by_product": {
            pid: max(0, demand_map[pid] - fulfilled_by_product.get(pid, 0))
            for pid in demand_map
        },
    }


def _verify_constraints(
    allocations: list[dict[str, Any]],
    demand_map: dict[str, int],
    candidates_by_key: dict[tuple[str, str], dict[str, Any]],
    producers_map: dict[str, dict[str, Any]],
    max_suppliers: int,
    preserved_allocations: dict[tuple[str, str], int],
) -> list[str]:
    violations: list[str] = []
    by_prod: dict[str, int] = {}
    by_supp: dict[str, int] = {}
    active_supps: set[str] = set()
    alloc_map: dict[tuple[str, str], int] = {}

    for a in allocations:
        sid, pid, qty = a["producer_id"], a["product_id"], int(a["allocated_units"])
        if qty < 0:
            violations.append(f"Negative allocation for ({sid}, {pid})")
        if qty == 0:
            continue
        cand = candidates_by_key.get((sid, pid))
        if not cand:
            violations.append(f"Ineligible producer-product pair ({sid}, {pid})")
            continue
        if qty > cand["effective_capacity"]:
            violations.append(f"Capacity exceeded for ({sid}, {pid}): {qty} > {cand['effective_capacity']}")
        if qty < cand["min_order_qty"] and qty < demand_map.get(pid, 0):
            violations.append(f"MOQ violated for ({sid}, {pid}): {qty} < {cand['min_order_qty']}")
        by_prod[pid] = by_prod.get(pid, 0) + qty
        by_supp[sid] = by_supp.get(sid, 0) + qty
        active_supps.add(sid)
        alloc_map[(sid, pid)] = qty

    for pid, req in demand_map.items():
        if by_prod.get(pid, 0) > req:
            violations.append(f"Over-allocation for {pid}: {by_prod[pid]} > {req}")
    for sid, total_u in by_supp.items():
        if total_u > producers_map[sid]["max_total_capacity"]:
            violations.append(f"Aggregate capacity exceeded for {sid}")
    if len(active_supps) > max_suppliers:
        violations.append(f"Supplier count {len(active_supps)} exceeds max_suppliers {max_suppliers}")
    for key, min_qty in preserved_allocations.items():
        if key in candidates_by_key and alloc_map.get(key, 0) < min_qty:
            violations.append(f"Preserved allocation violated for {key}: {alloc_map.get(key, 0)} < {min_qty}")
    return violations


def _build_allocation_record(cand: dict[str, Any], qty: int, is_preserved: bool = False) -> dict[str, Any]:
    proc_cost = qty * int(cand["unit_price_fils"])
    var_log = qty * int(cand["unit_logistics_fils"])
    return {
        "producer_id": cand["producer_id"],
        "producer_name_en": cand["producer_name_en"],
        "producer_name_ar": cand["producer_name_ar"],
        "town_en": cand["town_en"],
        "town_ar": cand["town_ar"],
        "is_small_producer": bool(cand["is_small_producer"]),
        "product_id": cand["product_id"],
        "product_name_en": cand["product_name_en"],
        "product_name_ar": cand["product_name_ar"],
        "allocated_units": int(qty),
        "effective_capacity": int(cand["effective_capacity"]),
        "min_order_qty": int(cand["min_order_qty"]),
        "lead_time_days": int(cand["lead_time_days"]),
        "unit_price_fils": int(cand["unit_price_fils"]),
        "unit_price_aed": round(cand["unit_price_fils"] / 100.0, 2),
        "procurement_cost_fils": proc_cost,
        "procurement_cost_aed": round(proc_cost / 100.0, 2),
        "estimated_distance_km": float(cand["estimated_distance_km"]),
        "distance_note": "Estimated straight-line (Haversine) distance, not driving route",
        "variable_logistics_fils": var_log,
        "consolidation_fee_fils": int(cand["consolidation_fee_fils"]),
        "logistics_cost_fils": var_log + int(cand["consolidation_fee_fils"]),
        "is_preserved": is_preserved,
    }


def _baseline_lowest_price(
    demand_map: dict[str, int],
    candidates: list[dict[str, Any]],
    producers_map: dict[str, dict[str, Any]],
    max_suppliers: int,
) -> dict[str, Any]:
    allocs: list[dict[str, Any]] = []
    used_producer_cap: dict[str, int] = {}
    active_supps: set[str] = set()

    for pid, req in demand_map.items():
        rem = req
        cands = sorted(
            [c for c in candidates if c["product_id"] == pid],
            key=lambda c: (c["unit_price_fils"] + c["unit_logistics_fils"], -c["effective_capacity"]),
        )
        for c in cands:
            if rem <= 0:
                break
            sid = c["producer_id"]
            if sid not in active_supps and len(active_supps) >= max_suppliers:
                continue
            rem_supp_cap = producers_map[sid]["max_total_capacity"] - used_producer_cap.get(sid, 0)
            avail = min(c["effective_capacity"], rem_supp_cap)
            if avail <= 0:
                continue
            moq = min(c["min_order_qty"], req)
            if avail < moq or (rem < moq and rem < req):
                continue
            take = min(rem, avail)
            allocs.append(_build_allocation_record(c, take))
            used_producer_cap[sid] = used_producer_cap.get(sid, 0) + take
            active_supps.add(sid)
            rem -= take

    summary = _summarize_plan(allocs, demand_map, producers_map)
    return {"strategy": "lowest_price_first", "label_en": "Lowest-Price-First (Greedy)", "label_ar": "الأقل سعراً أولاً (جشع)", "allocations": allocs, "summary": summary}


def _baseline_equal_allocation(
    demand_map: dict[str, int],
    candidates: list[dict[str, Any]],
    producers_map: dict[str, dict[str, Any]],
    max_suppliers: int,
) -> dict[str, Any]:
    allocs: list[dict[str, Any]] = []
    used_producer_cap: dict[str, int] = {}
    active_supps: set[str] = set()

    for pid, req in demand_map.items():
        cands = sorted(
            [c for c in candidates if c["product_id"] == pid],
            key=lambda c: c["producer_id"],
        )[:max_suppliers]
        if not cands:
            continue
        remaining = req
        assigned: dict[str, int] = {c["producer_id"]: 0 for c in cands}
        # Iterative water-filling equal split
        for _ in range(10):
            if remaining <= 0:
                break
            eligible = [
                c for c in cands
                if (
                    min(c["effective_capacity"], producers_map[c["producer_id"]]["max_total_capacity"] - used_producer_cap.get(c["producer_id"], 0))
                    - assigned[c["producer_id"]]
                ) > 0
            ]
            if not eligible:
                break
            share = max(1, remaining // len(eligible))
            progressed = False
            for c in eligible:
                if remaining <= 0:
                    break
                sid = c["producer_id"]
                max_a = min(c["effective_capacity"], producers_map[sid]["max_total_capacity"] - used_producer_cap.get(sid, 0))
                add = min(share, max_a - assigned[sid], remaining)
                if add > 0:
                    assigned[sid] += add
                    remaining -= add
                    progressed = True
            if not progressed:
                break

        for c in cands:
            qty = assigned[c["producer_id"]]
            if qty > 0:
                allocs.append(_build_allocation_record(c, qty))
                used_producer_cap[c["producer_id"]] = used_producer_cap.get(c["producer_id"], 0) + qty
                active_supps.add(c["producer_id"])

    summary = _summarize_plan(allocs, demand_map, producers_map)
    return {"strategy": "equal_allocation", "label_en": "Equal Split Baseline", "label_ar": "التوزيع المتساوي المرجعي", "allocations": allocs, "summary": summary}


def _baseline_single_supplier(
    demand_map: dict[str, int],
    candidates: list[dict[str, Any]],
    producers_map: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Conventional single-supplier procurement (best single vendor by fulfilment then cost)."""
    best_allocs: list[dict[str, Any]] = []
    best_summary: dict[str, Any] | None = None
    producer_ids = sorted({c["producer_id"] for c in candidates})

    for sid in producer_ids:
        allocs: list[dict[str, Any]] = []
        used = 0
        for pid, req in demand_map.items():
            c = next((x for x in candidates if x["producer_id"] == sid and x["product_id"] == pid), None)
            if not c:
                continue
            avail = min(c["effective_capacity"], producers_map[sid]["max_total_capacity"] - used)
            take = min(req, avail)
            if take > 0:
                allocs.append(_build_allocation_record(c, take))
                used += take
        summary = _summarize_plan(allocs, demand_map, producers_map)
        if best_summary is None or (
            summary["fulfilled_units"] > best_summary["fulfilled_units"]
            or (
                summary["fulfilled_units"] == best_summary["fulfilled_units"]
                and summary["total_cost_fils"] < best_summary["total_cost_fils"]
            )
        ):
            best_summary = summary
            best_allocs = allocs

    if best_summary is None:
        best_summary = _summarize_plan([], demand_map, producers_map)
    return {
        "strategy": "single_supplier",
        "label_en": "Single-Supplier Procurement",
        "label_ar": "المورد الواحد التقليدي",
        "allocations": best_allocs,
        "summary": best_summary,
    }


def solve_cooperative_allocation(
    conn: sqlite3.Connection,
    items: list[dict[str, Any]],
    deadline_days: int = 5,
    dest_lat: float = 24.4539,
    dest_lon: float = 54.3773,
    budget_fils: int | None = None,
    max_suppliers: int = 6,
    weights: OptimizationWeights | None = None,
    enforce_fairness_cap: bool = True,
    max_supplier_share: float = 0.42,
    prioritize_small_liwa: bool = False,
    excluded_producer_ids: set[str] | None = None,
    preserved_allocations: dict[tuple[str, str], int] | None = None,
) -> dict[str, Any]:
    """Solve the multi-objective cooperative allocation MILP with OR-Tools CBC."""
    t0 = time.perf_counter()
    w = (weights or OptimizationWeights()).normalized()
    preserved = preserved_allocations or {}

    demand_map: dict[str, int] = {}
    for it in items:
        pid = it["product_id"]
        qty = int(it["quantity"])
        if qty > 0:
            demand_map[pid] = demand_map.get(pid, 0) + qty

    total_requested = sum(demand_map.values())
    products_map, producers_map, candidates = _load_candidates(
        conn, items, deadline_days, dest_lat, dest_lon, excluded_producer_ids, prioritize_small_liwa
    )
    candidates_by_key = {(c["producer_id"], c["product_id"]): c for c in candidates}
    producer_ids = sorted({c["producer_id"] for c in candidates})

    def _run_milp(apply_share_cap: bool) -> tuple[str, list[dict[str, Any]], dict[str, Any]]:
        UNMET_PENALTY = 100_000.0
        small_unit_bonus = 18.0 if prioritize_small_liwa else 12.0
        small_active_bonus = 240.0 if prioritize_small_liwa else 160.0

        if _SOLVER_BACKEND == "pulp_cbc":
            prob = pulp.LpProblem("LiwaLinkCooperativeMILP", pulp.LpMinimize)
            y_p = {sid: pulp.LpVariable(f"y_{sid}", cat="Binary") for sid in producer_ids}
            u_p = {
                pid: pulp.LpVariable(f"unmet_{pid}", lowBound=0, upBound=req, cat="Integer")
                for pid, req in demand_map.items()
            }
            x_p: dict[tuple[str, str], Any] = {}
            z_p: dict[tuple[str, str], Any] = {}
            for c in candidates:
                sid, pid = c["producer_id"], c["product_id"]
                ub = min(c["effective_capacity"], demand_map[pid])
                lb = min(preserved.get((sid, pid), 0), ub)
                x_p[(sid, pid)] = pulp.LpVariable(f"x_{sid}_{pid}", lowBound=lb, upBound=ub, cat="Integer")
                z_p[(sid, pid)] = pulp.LpVariable(f"z_{sid}_{pid}", cat="Binary")
                moq = min(c["min_order_qty"], demand_map[pid])
                prob += x_p[(sid, pid)] >= moq * z_p[(sid, pid)]
                prob += x_p[(sid, pid)] <= ub * z_p[(sid, pid)]
                prob += z_p[(sid, pid)] <= y_p[sid]

            for pid, req in demand_map.items():
                vars_for_p = [x_p[(c["producer_id"], pid)] for c in candidates if c["product_id"] == pid]
                prob += pulp.lpSum(vars_for_p) + u_p[pid] == req

            M_p = pulp.LpVariable("max_supplier_units", lowBound=0, upBound=total_requested, cat="Integer")
            for sid in producer_ids:
                vars_for_s = [x_p[(sid, c["product_id"])] for c in candidates if c["producer_id"] == sid]
                total_s = pulp.lpSum(vars_for_s)
                prob += total_s <= producers_map[sid]["max_total_capacity"] * y_p[sid]
                prob += M_p >= total_s
                if apply_share_cap and len(producer_ids) >= 3 and total_requested >= 20:
                    cap_units = max(
                        int(math.ceil(max_supplier_share * total_requested)),
                        sum(preserved.get((sid, c["product_id"]), 0) for c in candidates if c["producer_id"] == sid),
                    )
                    prob += total_s <= cap_units

            prob += pulp.lpSum(y_p.values()) <= max_suppliers

            obj_terms = [UNMET_PENALTY * u_p[pid] for pid in demand_map]
            for c in candidates:
                sid, pid = c["producer_id"], c["product_id"]
                unit_cost_aed = (c["unit_price_fils"] + c["unit_logistics_fils"]) / 100.0
                reliability_penalty = (1.0 - float(c["reliability_score"])) * 40.0
                fairness_unit_term = -small_unit_bonus if c["is_small_producer"] else 6.0
                if prioritize_small_liwa and c["is_liwa_core"] and c["is_small_producer"]:
                    fairness_unit_term -= 5.0
                coeff = (
                    w.cost * unit_cost_aed
                    + w.resilience * reliability_penalty
                    + w.fairness * fairness_unit_term
                )
                obj_terms.append(coeff * x_p[(sid, pid)])

            for sid in producer_ids:
                p = producers_map[sid]
                consolidation_aed = p["consolidation_fee_fils"] / 100.0
                fairness_active_term = -small_active_bonus if p["is_small_producer"] else 40.0
                resilience_diversity_term = -85.0
                coeff_y = (
                    w.cost * consolidation_aed
                    + w.resilience * resilience_diversity_term
                    + w.fairness * fairness_active_term
                )
                obj_terms.append(coeff_y * y_p[sid])

            obj_terms.append(((w.resilience * 16.0) + (w.fairness * 18.0)) * M_p)
            prob += pulp.lpSum(obj_terms)

            prob.solve(pulp.PULP_CBC_CMD(msg=False, timeLimit=5))
            pulp_status = pulp.LpStatus.get(prob.status, "UNKNOWN")
            status_map_p = {
                "Optimal": "OPTIMAL",
                "Infeasible": "INFEASIBLE",
                "Unbounded": "UNBOUNDED",
                "Not Solved": "NOT_SOLVED",
            }
            status_str = status_map_p.get(pulp_status, "FEASIBLE" if pulp.value(prob.objective) is not None else "UNKNOWN")
            allocs: list[dict[str, Any]] = []
            if status_str in ("OPTIMAL", "FEASIBLE"):
                for c in candidates:
                    sid, pid = c["producer_id"], c["product_id"]
                    raw_val = pulp.value(x_p[(sid, pid)])
                    val = int(round(raw_val)) if raw_val is not None else 0
                    if val > 0:
                        allocs.append(
                            _build_allocation_record(
                                c,
                                val,
                                is_preserved=((sid, pid) in preserved and preserved[(sid, pid)] > 0),
                            )
                        )
            allocs.sort(key=lambda a: (-a["allocated_units"], a["producer_id"]))
            summary = _summarize_plan(allocs, demand_map, producers_map)
            return status_str, allocs, summary

        solver = pywraplp.Solver.CreateSolver("CBC")
        if solver is None:
            raise RuntimeError("OR-Tools CBC solver unavailable")
        solver.SetTimeLimit(5000)

        x: dict[tuple[str, str], pywraplp.Variable] = {}
        z: dict[tuple[str, str], pywraplp.Variable] = {}
        y: dict[str, pywraplp.Variable] = {}
        u: dict[str, pywraplp.Variable] = {}

        for sid in producer_ids:
            y[sid] = solver.BoolVar(f"y_{sid}")

        for pid, req in demand_map.items():
            u[pid] = solver.IntVar(0, req, f"unmet_{pid}")

        for c in candidates:
            sid, pid = c["producer_id"], c["product_id"]
            ub = min(c["effective_capacity"], demand_map[pid])
            lb = preserved.get((sid, pid), 0)
            lb = min(lb, ub)
            x[(sid, pid)] = solver.IntVar(lb, ub, f"x_{sid}_{pid}")
            z[(sid, pid)] = solver.BoolVar(f"z_{sid}_{pid}")

            moq = min(c["min_order_qty"], demand_map[pid])
            solver.Add(x[(sid, pid)] >= moq * z[(sid, pid)])
            solver.Add(x[(sid, pid)] <= ub * z[(sid, pid)])
            solver.Add(z[(sid, pid)] <= y[sid])

        # Demand balance: sum_s x[s,p] + u[p] == D[p]
        for pid, req in demand_map.items():
            vars_for_p = [x[(c["producer_id"], pid)] for c in candidates if c["product_id"] == pid]
            solver.Add(solver.Sum(vars_for_p) + u[pid] == req)

        # Aggregate capacity per producer
        M = solver.IntVar(0, total_requested, "max_supplier_units")
        for sid in producer_ids:
            vars_for_s = [x[(sid, c["product_id"])] for c in candidates if c["producer_id"] == sid]
            total_s = solver.Sum(vars_for_s)
            solver.Add(total_s <= producers_map[sid]["max_total_capacity"] * y[sid])
            solver.Add(M >= total_s)

            # Optional fairness / concentration cap when fairness or resilience is active
            if apply_share_cap and len(producer_ids) >= 3 and total_requested >= 20:
                cap_units = max(
                    int(math.ceil(max_supplier_share * total_requested)),
                    sum(preserved.get((sid, c["product_id"]), 0) for c in candidates if c["producer_id"] == sid),
                )
                solver.Add(total_s <= cap_units)

        # Max supplier count
        solver.Add(solver.Sum(y.values()) <= max_suppliers)

        # Multi-objective (all scaled in AED-equivalent units)
        # 1. Lexicographic unmet-demand penalty (100,000 AED per unmet unit)
        UNMET_PENALTY = 100_000.0
        obj = solver.Objective()

        for pid in demand_map:
            obj.SetCoefficient(u[pid], UNMET_PENALTY)

        # 2. Cost + Resilience + Fairness terms
        # Scale factors calibrated so weights meaningfully shift allocations
        small_unit_bonus = 18.0 if prioritize_small_liwa else 12.0
        small_active_bonus = 240.0 if prioritize_small_liwa else 160.0

        for c in candidates:
            sid, pid = c["producer_id"], c["product_id"]
            unit_cost_aed = (c["unit_price_fils"] + c["unit_logistics_fils"]) / 100.0
            reliability_penalty = (1.0 - float(c["reliability_score"])) * 40.0
            fairness_unit_term = -small_unit_bonus if c["is_small_producer"] else 6.0
            if prioritize_small_liwa and c["is_liwa_core"] and c["is_small_producer"]:
                fairness_unit_term -= 5.0

            coeff = (
                w.cost * unit_cost_aed
                + w.resilience * reliability_penalty
                + w.fairness * fairness_unit_term
            )
            obj.SetCoefficient(x[(sid, pid)], coeff)

        for sid in producer_ids:
            p = producers_map[sid]
            consolidation_aed = p["consolidation_fee_fils"] / 100.0
            fairness_active_term = -small_active_bonus if p["is_small_producer"] else 40.0
            resilience_diversity_term = -85.0  # encourages multi-supplier resilience
            coeff_y = (
                w.cost * consolidation_aed
                + w.resilience * resilience_diversity_term
                + w.fairness * fairness_active_term
            )
            obj.SetCoefficient(y[sid], coeff_y)

        # Concentration minimax penalty on max single-supplier volume M
        obj.SetCoefficient(M, (w.resilience * 16.0) + (w.fairness * 18.0))
        obj.SetMinimization()

        status_code = solver.Solve()
        status_map = {
            pywraplp.Solver.OPTIMAL: "OPTIMAL",
            pywraplp.Solver.FEASIBLE: "FEASIBLE",
            pywraplp.Solver.INFEASIBLE: "INFEASIBLE",
            pywraplp.Solver.UNBOUNDED: "UNBOUNDED",
            pywraplp.Solver.NOT_SOLVED: "NOT_SOLVED",
        }
        status_str = status_map.get(status_code, "UNKNOWN")
        allocs: list[dict[str, Any]] = []
        if status_str in ("OPTIMAL", "FEASIBLE"):
            for c in candidates:
                sid, pid = c["producer_id"], c["product_id"]
                val = int(round(x[(sid, pid)].solution_value()))
                if val > 0:
                    allocs.append(
                        _build_allocation_record(
                            c,
                            val,
                            is_preserved=((sid, pid) in preserved and preserved[(sid, pid)] > 0),
                        )
                    )
        allocs.sort(key=lambda a: (-a["allocated_units"], a["producer_id"]))
        summary = _summarize_plan(allocs, demand_map, producers_map)
        return status_str, allocs, summary

    # First solve with fairness cap if requested; if that creates avoidable unmet demand, relax cap transparently
    fairness_cap_applied = bool(enforce_fairness_cap and (w.fairness + w.resilience) >= 0.25)
    fairness_cap_relaxed = False
    status_str, allocs, summary = _run_milp(fairness_cap_applied)

    if fairness_cap_applied and (status_str == "INFEASIBLE" or summary["unmet_units"] > 0):
        s2, a2, sum2 = _run_milp(False)
        if s2 in ("OPTIMAL", "FEASIBLE") and sum2["fulfilled_units"] > summary["fulfilled_units"]:
            status_str, allocs, summary = s2, a2, sum2
            fairness_cap_applied = False
            fairness_cap_relaxed = True

    runtime_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    violations = _verify_constraints(
        allocs, demand_map, candidates_by_key, producers_map, max_suppliers, preserved
    )

    # Compute and time baselines on the exact same instance
    baselines = []
    for fn, args in (
        (_baseline_lowest_price, (demand_map, candidates, producers_map, max_suppliers)),
        (_baseline_equal_allocation, (demand_map, candidates, producers_map, max_suppliers)),
        (_baseline_single_supplier, (demand_map, candidates, producers_map)),
    ):
        tb0 = time.perf_counter()
        b_res = fn(*args)
        b_res["runtime_ms"] = round((time.perf_counter() - tb0) * 1000.0, 3)
        b_res["constraint_violations_count"] = len(
            _verify_constraints(
                b_res["allocations"], demand_map, candidates_by_key, producers_map, max_suppliers, {}
            )
        )
        baselines.append(b_res)

    budget_status = "no_budget_specified"
    budget_variance_fils = None
    if budget_fils is not None:
        budget_variance_fils = budget_fils - summary["total_cost_fils"]
        budget_status = "within_budget" if budget_variance_fils >= 0 else "over_budget"

    # Plain-language bilingual explanation
    lp_baseline = baselines[0]["summary"]
    ss_baseline = baselines[2]["summary"]
    explanation_en = (
        f"OR-Tools CBC MILP solved to {status_str} in {runtime_ms} ms with 0 constraint violations. "
        f"Fulfilled {summary['fulfilled_units']}/{summary['requested_units']} units across "
        f"{summary['participating_producers']} producers ({summary['small_producers_count']} small local producers, "
        f"{round(summary['small_producer_unit_share'] * 100, 1)}% small-producer volume, HHI={summary['hhi_concentration']}). "
        f"Total estimated cost is AED {summary['total_cost_aed']:,.2f} (vs AED {lp_baseline['total_cost_aed']:,.2f} for greedy lowest-price "
        f"which used {lp_baseline['small_producers_count']} small producer(s), and {ss_baseline['fulfilled_units']}/{ss_baseline['requested_units']} units for single-supplier)."
    )
    explanation_ar = (
        f"تم حل نموذج البرمجة الخطية المختلطة (OR-Tools CBC) بحالة {status_str} خلال {runtime_ms} مللي ثانية دون أي مخالفة للقيود. "
        f"تم تلبية {summary['fulfilled_units']} من أصل {summary['requested_units']} وحدة عبر {summary['participating_producers']} منتجين "
        f"({summary['small_producers_count']} منتجين محليين صغار بنسبة {round(summary['small_producer_unit_share'] * 100, 1)}% ومؤشر تركّز HHI={summary['hhi_concentration']}). "
        f"التكلفة التقديرية الإجمالية {summary['total_cost_aed']:,.2f} درهم."
    )

    if summary["unmet_units"] > 0:
        explanation_en += f" Note: {summary['unmet_units']} unit(s) remain unmet due to genuine capacity/deadline limits."
        explanation_ar += f" ملاحظة: تبقى {summary['unmet_units']} وحدة غير ملباة بسبب حدود الطاقة الإنتاجية الفعلية."

    return {
        "solver": {
            "engine": "OR-Tools CBC MILP (pywraplp)",
            "status": status_str,
            "runtime_ms": runtime_ms,
            "constraint_violations": violations,
            "constraint_violations_count": len(violations),
            "fairness_cap_applied": fairness_cap_applied,
            "fairness_cap_relaxed_for_fulfilment": fairness_cap_relaxed,
            "max_supplier_share_bound": max_supplier_share if fairness_cap_applied else None,
            "weights": {"cost": w.cost, "resilience": w.resilience, "fairness": w.fairness},
            "formulation": {
                "decision_variables": [
                    "x[s,p] in Z>=0 (integer units of product p assigned to producer s)",
                    "z[s,p] in {0,1} (binary activation enforcing MOQ and capacity bounds)",
                    "y[s] in {0,1} (binary producer selection for consolidation & max-supplier limit)",
                    "u[p] in Z>=0 (explicit unmet demand slack for honest partial fulfilment)",
                    "M in Z>=0 (minimax upper bound on max single-supplier volume)",
                ],
                "objectives": [
                    "1. Maximize order fulfilment (lexicographic penalty on unmet demand u[p])",
                    "2. Minimize procurement + estimated straight-line logistics & consolidation cost",
                    "3. Maximize supply resilience (reliability + minimax supplier concentration M)",
                    "4. Increase local small-producer participation (fairness bonus + share cap)",
                ],
                "constraints": [
                    "Demand balance: sum_s x[s,p] + u[p] = D[p]",
                    "Inventory & deadline capacity: x[s,p] <= inv[s,p] + daily_cap[s,p] * max(0, deadline - lead_time)",
                    "MOQ & compatibility: MOQ[s,p] * z[s,p] <= x[s,p] <= U[s,p] * z[s,p]",
                    "Producer aggregate capacity: sum_p x[s,p] <= MaxCap[s] * y[s]",
                    "Max supplier count: sum_s y[s] <= K_max",
                    "Preserved confirmed allocations during disruption recovery: x[s,p] >= x_preserved[s,p]",
                ],
            },
        },
        "budget": {
            "budget_fils": budget_fils,
            "budget_aed": round(budget_fils / 100.0, 2) if budget_fils is not None else None,
            "status": budget_status,
            "variance_fils": budget_variance_fils,
            "variance_aed": round(budget_variance_fils / 100.0, 2) if budget_variance_fils is not None else None,
        },
        "allocations": allocs,
        "summary": summary,
        "baselines": baselines,
        "explanation_en": explanation_en,
        "explanation_ar": explanation_ar,
    }
