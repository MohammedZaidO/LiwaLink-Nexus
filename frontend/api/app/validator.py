"""Independent Constraint Validator for LiwaLink Nexus Cooperative Procurement.

Verifies any proposed allocation plan directly against raw SQLite catalog,
inventory, capacity, commitment, eligibility, deadline, MOQ, and integer-fils
budget tables — without relying on MILP solver status or solver constraint
construction logic.
"""

from __future__ import annotations

import math
import sqlite3
from typing import Any

LOGISTICS_FILS_PER_KM_UNIT = 3.5


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return round(2.0 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a))), 2)


def validate_allocation_independently(
    conn: sqlite3.Connection,
    items: list[dict[str, Any]],
    allocations: list[dict[str, Any]],
    deadline_days: int,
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
    """Independently verify every business constraint in exact integer arithmetic."""
    violations: list[dict[str, Any]] = []
    checks_passed: dict[str, bool] = {
        "nonnegative_integer_quantities": True,
        "component_requirements": True,
        "demand_bounds": True,
        "quality_eligibility": True,
        "delivery_deadlines": True,
        "minimum_order_quantity": True,
        "inventory_and_capacity": True,
        "existing_commitments_and_shared_capacity": True,
        "budget_hard_cap": True,
    }

    excluded = excluded_producer_ids or set()
    req_by_sku: dict[str, int] = {}
    for it in items:
        sku = it["product_id"]
        q = it["quantity"]
        if not isinstance(q, int) or isinstance(q, bool) or q <= 0:
            checks_passed["demand_bounds"] = False
            violations.append({"check": "demand_bounds", "detail": f"Invalid requested quantity for {sku}: {q}"})
        else:
            req_by_sku[sku] = req_by_sku.get(sku, 0) + q

    total_requested = sum(req_by_sku.values())

    # Independently query existing commitments directly from SQLite
    sku_commitments: dict[tuple[str, str], int] = {}
    prod_commitments: dict[str, int] = {}
    if respect_existing_commitments:
        c_rows = conn.execute(
            """
            SELECT oa.producer_id, oa.product_id, SUM(oa.allocated_units) AS committed
            FROM order_allocations oa
            JOIN orders o ON o.id = oa.order_id
            WHERE o.status IN ('confirmed', 'revised_confirmed', 'revised_pending_approval', 'in_fulfilment')
              AND oa.status IN ('confirmed', 'allocated', 'preserved', 'reassigned')
            GROUP BY oa.producer_id, oa.product_id
            """
        ).fetchall()
        for r in c_rows:
            pid = r["producer_id"]
            sku = r["product_id"]
            qty = int(r["committed"] or 0)
            sku_commitments[(pid, sku)] = qty
            prod_commitments[pid] = prod_commitments.get(pid, 0) + qty

    seen_pairs: set[tuple[str, str]] = set()
    alloc_by_sku: dict[str, int] = {sku: 0 for sku in req_by_sku}
    alloc_by_prod: dict[str, int] = {}
    prod_max_cap: dict[str, int] = {}
    active_prods_fees: dict[str, int] = {}
    recomputed_cost_fils = 0

    for idx, a in enumerate(allocations):
        pid = a.get("producer_id")
        sku = a.get("product_id")
        raw_qty = a.get("allocated_units")

        # 1. Nonnegative integer quantities + no duplicate (producer, sku)
        if not isinstance(raw_qty, int) or isinstance(raw_qty, bool) or raw_qty <= 0:
            checks_passed["nonnegative_integer_quantities"] = False
            violations.append({
                "check": "nonnegative_integer_quantities",
                "detail": f"Allocation #{idx} ({pid}, {sku}) has non-positive or non-integer quantity: {raw_qty}",
            })
            continue
        if (pid, sku) in seen_pairs:
            checks_passed["nonnegative_integer_quantities"] = False
            violations.append({
                "check": "nonnegative_integer_quantities",
                "detail": f"Duplicate allocation row for ({pid}, {sku}).",
            })
            continue
        seen_pairs.add((pid, sku))

        # 2. Component requirements
        if sku not in req_by_sku:
            checks_passed["component_requirements"] = False
            violations.append({
                "check": "component_requirements",
                "detail": f"Allocated SKU {sku} was not requested in the buyer order.",
            })
            continue

        row = conn.execute(
            """
            SELECT pp.*, p.is_available, p.is_small_producer, p.max_total_capacity,
                   p.consolidation_fee_fils, p.latitude, p.longitude, pr.category
            FROM producer_products pp
            JOIN producers p ON p.id = pp.producer_id
            JOIN products pr ON pr.id = pp.product_id
            WHERE pp.producer_id = ? AND pp.product_id = ?
            """,
            (pid, sku),
        ).fetchone()

        if row is None:
            checks_passed["component_requirements"] = False
            violations.append({
                "check": "component_requirements",
                "detail": f"Producer {pid} does not supply catalog component {sku}.",
            })
            continue

        # 3. Quality & availability eligibility
        if pid in excluded or int(row["is_available"]) != 1:
            checks_passed["quality_eligibility"] = False
            violations.append({
                "check": "quality_eligibility",
                "detail": f"Producer {pid} is unavailable or excluded.",
            })
        if require_small_producer and int(row["is_small_producer"]) != 1:
            checks_passed["quality_eligibility"] = False
            violations.append({
                "check": "quality_eligibility",
                "detail": f"Producer {pid} does not meet small-producer eligibility requirement.",
            })
        if (
            min_quality_tier == "premium"
            and "heritage" not in (row["category"] or "")
            and int(row["unit_price_fils"]) < 3500
        ):
            checks_passed["quality_eligibility"] = False
            violations.append({
                "check": "quality_eligibility",
                "detail": f"Listing ({pid}, {sku}) does not meet premium quality tier.",
            })

        # 4. Delivery deadlines
        eff_lead = int(row["lead_time_days"]) + int(lead_time_penalty_days)
        if eff_lead > deadline_days:
            checks_passed["delivery_deadlines"] = False
            violations.append({
                "check": "delivery_deadlines",
                "detail": f"Listing ({pid}, {sku}) lead time {eff_lead}d exceeds deadline {deadline_days}d.",
            })

        # 5. Minimum order quantity
        moq = int(row["min_order_qty"])
        if raw_qty < moq:
            checks_passed["minimum_order_quantity"] = False
            violations.append({
                "check": "minimum_order_quantity",
                "detail": f"Allocation ({pid}, {sku}) qty {raw_qty} < MOQ {moq}.",
            })

        # 6. Inventory, production window, max_order_qty, and SKU commitment cap
        prod_window = max(0, deadline_days - eff_lead)
        inv = int(round(int(row["inventory_units"]) * inventory_multiplier))
        daily_cap = int(round(int(row["daily_capacity_units"]) * capacity_multiplier))
        max_order_qty = int(row["max_order_qty"])
        max_total_cap = int(row["max_total_capacity"])
        raw_cap = min(inv + daily_cap * prod_window, max_total_cap)
        committed_sku = sku_commitments.get((pid, sku), 0)
        allowed_sku_cap = min(max_order_qty, max(0, raw_cap - committed_sku))
        if raw_qty > allowed_sku_cap:
            checks_passed["inventory_and_capacity"] = False
            violations.append({
                "check": "inventory_and_capacity",
                "detail": f"Allocation ({pid}, {sku}) qty {raw_qty} exceeds allowed net capacity {allowed_sku_cap}.",
            })

        alloc_by_sku[sku] = alloc_by_sku.get(sku, 0) + raw_qty
        alloc_by_prod[pid] = alloc_by_prod.get(pid, 0) + raw_qty
        prod_max_cap[pid] = max_total_cap
        active_prods_fees[pid] = int(row["consolidation_fee_fils"])

        # Recompute exact integer fils cost independently
        dist_km = _haversine_km(float(row["latitude"]), float(row["longitude"]), dest_lat, dest_lon)
        unit_fils = int(round(int(row["unit_price_fils"]) * cost_multiplier))
        log_fils = int(round(dist_km * LOGISTICS_FILS_PER_KM_UNIT))
        recomputed_cost_fils += (unit_fils + log_fils) * raw_qty

    recomputed_cost_fils += sum(active_prods_fees.values())

    # 7. Demand bounds per SKU
    for sku, req_qty in req_by_sku.items():
        if alloc_by_sku.get(sku, 0) > req_qty:
            checks_passed["demand_bounds"] = False
            violations.append({
                "check": "demand_bounds",
                "detail": f"Allocated {alloc_by_sku[sku]} units for {sku} exceeds requested {req_qty}.",
            })

    # 8. Shared producer-level capacity + existing commitments across all SKUs
    for pid, tot_alloc in alloc_by_prod.items():
        allowed_prod = max(0, prod_max_cap[pid] - prod_commitments.get(pid, 0))
        if tot_alloc > allowed_prod:
            checks_passed["existing_commitments_and_shared_capacity"] = False
            violations.append({
                "check": "existing_commitments_and_shared_capacity",
                "detail": f"Producer {pid} total allocation {tot_alloc} exceeds shared remaining capacity {allowed_prod}.",
            })

    # 9. Hard budget check in exact integer fils (zero float tolerance)
    budget_fils = int(round(budget_aed * 100)) if budget_aed is not None else None
    if enforce_hard_budget and budget_fils is not None and recomputed_cost_fils > budget_fils:
        checks_passed["budget_hard_cap"] = False
        violations.append({
            "check": "budget_hard_cap",
            "detail": (
                f"Independently recomputed cost AED {recomputed_cost_fils / 100.0:,.2f} "
                f"exceeds hard budget AED {budget_fils / 100.0:,.2f}."
            ),
        })

    fulfilled_units = sum(alloc_by_sku.values())
    if fulfilled_units == 0:
        fulfilment_classification = "infeasible_zero_allocation"
    elif fulfilled_units < total_requested:
        fulfilment_classification = "partial_feasible_allocation"
    else:
        fulfilment_classification = "full_fulfilment"

    return {
        "valid": len(violations) == 0,
        "violations_count": len(violations),
        "violations": violations,
        "checks_passed": checks_passed,
        "recomputed_cost_fils": recomputed_cost_fils,
        "recomputed_cost_aed": round(recomputed_cost_fils / 100.0, 2),
        "fulfilled_units": fulfilled_units,
        "requested_units": total_requested,
        "unfulfilled_units": max(0, total_requested - fulfilled_units),
        "fulfilment_classification": fulfilment_classification,
        "validator_provenance": "Independent raw-SQLite exact integer-fils constraint validator (zero reliance on solver status).",
    }
