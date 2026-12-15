"""Autonomous Disruption Recovery Engine with Audit Trail & Human Approval Gate.

When a producer becomes unavailable on a confirmed cooperative order:
1. Detects affected allocations and calculates affected units.
2. Preserves unaffected confirmed producer allocations as lower bounds.
3. Re-optimizes the order via OR-Tools CBC MILP excluding the unavailable producer.
4. Computes transparent deltas (cost, fulfilment, producer changes) and flags
   any genuine infeasibility/partial fulfilment honestly.
5. Persists a disruption_event in `pending_approval` state + audit_trail entry.
6. Never silently modifies confirmed customer orders; requires explicit approval.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import datetime, timezone
from typing import Any

from .optimizer import OptimizationWeights, solve_cooperative_allocation


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def simulate_disruption_for_order(
    conn: sqlite3.Connection,
    order_id: str,
    unavailable_producer_id: str,
    reason: str = "Unexpected harvest/logistics disruption reported by producer",
    mark_producer_unavailable_in_db: bool = False,
) -> dict[str, Any]:
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        raise ValueError(f"Order '{order_id}' not found")
    order_dict = dict(order)

    # Latest active plan version
    ver_row = conn.execute(
        "SELECT MAX(plan_version) AS v FROM order_allocations WHERE order_id = ?",
        (order_id,),
    ).fetchone()
    current_version = int(ver_row["v"] or 1)

    current_allocs = [
        dict(r)
        for r in conn.execute(
            """
            SELECT oa.*, p.name_en AS producer_name_en, p.name_ar AS producer_name_ar,
                   p.town_en, p.town_ar, p.is_small_producer,
                   pr.name_en AS product_name_en, pr.name_ar AS product_name_ar
            FROM order_allocations oa
            JOIN producers p ON p.id = oa.producer_id
            JOIN products pr ON pr.id = oa.product_id
            WHERE oa.order_id = ? AND oa.plan_version = ?
            """,
            (order_id, current_version),
        ).fetchall()
    ]

    affected = [a for a in current_allocs if a["producer_id"] == unavailable_producer_id]
    affected_units = sum(int(a["allocated_units"]) for a in affected)
    if affected_units == 0:
        raise ValueError(
            f"Producer '{unavailable_producer_id}' has no active allocation on order '{order_id}'"
        )

    preserved: dict[tuple[str, str], int] = {}
    for a in current_allocs:
        if a["producer_id"] != unavailable_producer_id:
            preserved[(a["producer_id"], a["product_id"])] = int(a["allocated_units"])

    items = [
        {"product_id": r["product_id"], "quantity": int(r["quantity"])}
        for r in conn.execute(
            "SELECT product_id, quantity FROM order_items WHERE order_id = ?",
            (order_id,),
        ).fetchall()
    ]

    weights_raw = json.loads(order_dict.get("weights_json") or "{}")
    weights = OptimizationWeights(
        cost=float(weights_raw.get("cost", 0.4)),
        resilience=float(weights_raw.get("resilience", 0.3)),
        fairness=float(weights_raw.get("fairness", 0.3)),
    )

    # Optionally reflect producer unavailability in DB for simulation realism
    if mark_producer_unavailable_in_db:
        conn.execute(
            "UPDATE producers SET is_available = 0 WHERE id = ?",
            (unavailable_producer_id,),
        )

    revised = solve_cooperative_allocation(
        conn=conn,
        items=items,
        deadline_days=int(order_dict["deadline_days"]),
        dest_lat=float(order_dict["destination_lat"]),
        dest_lon=float(order_dict["destination_lon"]),
        budget_fils=order_dict["budget_fils"],
        max_suppliers=6,
        weights=weights,
        enforce_fairness_cap=True,
        prioritize_small_liwa=True,
        excluded_producer_ids={unavailable_producer_id},
        preserved_allocations=preserved,
    )

    # Build explicit per-producer diff
    orig_by_key = {(a["producer_id"], a["product_id"]): a for a in current_allocs}
    rev_by_key = {(a["producer_id"], a["product_id"]): a for a in revised["allocations"]}
    all_keys = sorted(set(orig_by_key.keys()) | set(rev_by_key.keys()))

    allocation_changes: list[dict[str, Any]] = []
    for key in all_keys:
        o = orig_by_key.get(key)
        r = rev_by_key.get(key)
        o_qty = int(o["allocated_units"]) if o else 0
        r_qty = int(r["allocated_units"]) if r else 0
        delta = r_qty - o_qty
        meta = r or o
        if key[0] == unavailable_producer_id:
            change_type = "removed_unavailable"
        elif o_qty == 0 and r_qty > 0:
            change_type = "added_replacement"
        elif delta > 0:
            change_type = "expanded_capacity"
        elif delta == 0:
            change_type = "preserved_confirmed"
        else:
            change_type = "reduced"
        allocation_changes.append(
            {
                "producer_id": key[0],
                "producer_name_en": meta["producer_name_en"],
                "producer_name_ar": meta["producer_name_ar"],
                "product_id": key[1],
                "original_units": o_qty,
                "revised_units": r_qty,
                "delta_units": delta,
                "change_type": change_type,
            }
        )

    orig_cost_fils = int(order_dict["total_cost_fils"])
    rev_cost_fils = int(revised["summary"]["total_cost_fils"])
    cost_delta_fils = rev_cost_fils - orig_cost_fils

    orig_fulfilled = int(order_dict["fulfilled_units"])
    rev_fulfilled = int(revised["summary"]["fulfilled_units"])
    fulfilment_delta = rev_fulfilled - orig_fulfilled

    disruption_id = f"disr-{uuid.uuid4().hex[:10]}"
    now = _now_iso()

    original_snapshot = {
        "plan_version": current_version,
        "total_cost_fils": orig_cost_fils,
        "fulfilled_units": orig_fulfilled,
        "unmet_units": int(order_dict["unmet_units"]),
        "allocations": current_allocs,
    }

    conn.execute(
        """
        INSERT INTO disruption_events (
            id, order_id, unavailable_producer_id, reason, affected_units,
            original_plan_json, revised_plan_json, cost_delta_fils,
            fulfilment_delta_units, approval_status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_approval', ?)
        """,
        (
            disruption_id,
            order_id,
            unavailable_producer_id,
            reason,
            affected_units,
            json.dumps(original_snapshot),
            json.dumps(revised),
            cost_delta_fils,
            fulfilment_delta,
            now,
        ),
    )

    # Mark order as revised_pending_approval (confirmed allocations remain untouched until approved!)
    conn.execute(
        "UPDATE orders SET status = 'revised_pending_approval', updated_at = ? WHERE id = ?",
        (now, order_id),
    )

    conn.execute(
        """
        INSERT INTO audit_trail (entity_type, entity_id, action, actor_role, payload_json, created_at)
        VALUES ('disruption_event', ?, 'disruption_recovery_proposed', 'optimizer_engine', ?, ?)
        """,
        (
            disruption_id,
            json.dumps({
                "order_id": order_id,
                "unavailable_producer_id": unavailable_producer_id,
                "affected_units": affected_units,
                "cost_delta_fils": cost_delta_fils,
                "fulfilment_delta_units": fulfilment_delta,
                "requires_human_approval": True,
            }),
            now,
        ),
    )

    producer_row = conn.execute(
        "SELECT name_en, name_ar FROM producers WHERE id = ?",
        (unavailable_producer_id,),
    ).fetchone()
    p_en = producer_row["name_en"] if producer_row else unavailable_producer_id
    p_ar = producer_row["name_ar"] if producer_row else unavailable_producer_id

    feasible_full = revised["summary"]["unmet_units"] == 0
    unmet_cnt = revised["summary"]["unmet_units"]
    recovery_clause = (
        "Full recovery achieved"
        if feasible_full
        else f"Partial recovery: {unmet_cnt} unit(s) remain unmet due to capacity limits"
    )
    summary_en = (
        f"Disruption detected: {p_en} became unavailable ({affected_units} units affected). "
        f"Preserved {len(preserved)} confirmed producer allocation(s) and re-optimized via OR-Tools CBC MILP. "
        f"{recovery_clause}: "
        f"{rev_fulfilled}/{order_dict['requested_units']} units fulfilled, cost delta "
        f"{'+' if cost_delta_fils >= 0 else ''}AED {cost_delta_fils / 100.0:,.2f}. "
        f"Awaiting explicit human approval before updating confirmed order."
    )
    summary_ar = (
        f"تم رصد تعثر: أصبح المورد {p_ar} غير متاح ({affected_units} وحدة متأثرة). "
        f"تم الحفاظ على {len(preserved)} تخصيصات مؤكدة وإعادة التحسين عبر نموذج OR-Tools CBC. "
        f"التلبية الجديدة: {rev_fulfilled}/{order_dict['requested_units']} وحدة، وفارق التكلفة "
        f"{'+' if cost_delta_fils >= 0 else ''}{cost_delta_fils / 100.0:,.2f} درهم. بانتظار الموافقة البشرية الصريحة."
    )

    orig_producer_ids = {a["producer_id"] for a in current_allocs}
    orig_small_producers = 0
    if orig_producer_ids:
        placeholders = ",".join("?" for _ in orig_producer_ids)
        orig_small_producers = conn.execute(
            f"SELECT COUNT(*) AS c FROM producers WHERE id IN ({placeholders}) AND is_small_producer = 1",
            tuple(orig_producer_ids),
        ).fetchone()["c"]
    rev_producers_count = revised["summary"]["participating_producers"]
    rev_small_producers = revised["summary"]["small_producers_count"]

    return {
        "disruption_id": disruption_id,
        "order_id": order_id,
        "unavailable_producer_id": unavailable_producer_id,
        "unavailable_producer_name_en": p_en,
        "unavailable_producer_name_ar": p_ar,
        "reason": reason,
        "affected_units": affected_units,
        "approval_status": "pending_approval",
        "requires_user_approval": True,
        "full_recovery_feasible": feasible_full,
        "original_summary": {
            "total_cost_fils": orig_cost_fils,
            "total_cost_aed": round(orig_cost_fils / 100.0, 2),
            "fulfilled_units": orig_fulfilled,
            "unmet_units": int(order_dict["unmet_units"]),
            "participating_producers": len(orig_producer_ids),
            "small_producers_count": orig_small_producers,
        },
        "revised_summary": revised["summary"],
        "deltas": {
            "cost_delta_fils": cost_delta_fils,
            "cost_delta_aed": round(cost_delta_fils / 100.0, 2),
            "fulfilment_delta_units": fulfilment_delta,
            "producers_delta": rev_producers_count - len(orig_producer_ids),
            "small_producers_delta": rev_small_producers - orig_small_producers,
        },
        "allocation_changes": allocation_changes,
        "revised_plan": revised,
        "summary_en": summary_en,
        "summary_ar": summary_ar,
    }


def approve_disruption_recovery(
    conn: sqlite3.Connection,
    disruption_id: str,
    approved: bool = True,
    actor_role: str = "operations_manager",
) -> dict[str, Any]:
    row = conn.execute(
        "SELECT * FROM disruption_events WHERE id = ?", (disruption_id,)
    ).fetchone()
    if not row:
        raise ValueError(f"Disruption event '{disruption_id}' not found")
    ev = dict(row)
    if ev["approval_status"] != "pending_approval":
        return {
            "disruption_id": disruption_id,
            "order_id": ev["order_id"],
            "approval_status": ev["approval_status"],
            "message": "Disruption event already resolved.",
        }

    now = _now_iso()
    order_id = ev["order_id"]

    if not approved:
        conn.execute(
            "UPDATE disruption_events SET approval_status = 'rejected', resolved_at = ? WHERE id = ?",
            (now, disruption_id),
        )
        conn.execute(
            "UPDATE orders SET status = 'disrupted', updated_at = ? WHERE id = ?",
            (now, order_id),
        )
        conn.execute(
            """
            INSERT INTO audit_trail (entity_type, entity_id, action, actor_role, payload_json, created_at)
            VALUES ('disruption_event', ?, 'revised_plan_rejected', ?, ?, ?)
            """,
            (disruption_id, actor_role, json.dumps({"order_id": order_id}), now),
        )
        return {
            "disruption_id": disruption_id,
            "order_id": order_id,
            "approval_status": "rejected",
            "order_status": "disrupted",
        }

    revised = json.loads(ev["revised_plan_json"])
    ver_row = conn.execute(
        "SELECT MAX(plan_version) AS v FROM order_allocations WHERE order_id = ?",
        (order_id,),
    ).fetchone()
    next_version = int(ver_row["v"] or 1) + 1

    # Mark old allocations superseded
    conn.execute(
        "UPDATE order_allocations SET status = 'superseded' WHERE order_id = ? AND plan_version = ?",
        (order_id, next_version - 1),
    )

    for a in revised["allocations"]:
        conn.execute(
            """
            INSERT INTO order_allocations (
                order_id, plan_version, producer_id, product_id, allocated_units,
                unit_price_fils, procurement_cost_fils, estimated_distance_km,
                logistics_cost_fils, is_preserved, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'confirmed')
            """,
            (
                order_id,
                next_version,
                a["producer_id"],
                a["product_id"],
                int(a["allocated_units"]),
                int(a["unit_price_fils"]),
                int(a["procurement_cost_fils"]),
                float(a["estimated_distance_km"]),
                int(a["logistics_cost_fils"]),
                1 if a.get("is_preserved") else 0,
            ),
        )

    s = revised["summary"]
    conn.execute(
        """
        UPDATE orders
        SET status = 'revised_confirmed',
            total_procurement_fils = ?,
            total_logistics_fils = ?,
            total_cost_fils = ?,
            fulfilled_units = ?,
            unmet_units = ?,
            solver_metadata_json = ?,
            updated_at = ?
        WHERE id = ?
        """,
        (
            int(s["total_procurement_fils"]),
            int(s["total_logistics_fils"]),
            int(s["total_cost_fils"]),
            int(s["fulfilled_units"]),
            int(s["unmet_units"]),
            json.dumps(revised["solver"]),
            now,
            order_id,
        ),
    )

    conn.execute(
        "UPDATE disruption_events SET approval_status = 'approved', resolved_at = ? WHERE id = ?",
        (now, disruption_id),
    )

    conn.execute(
        """
        INSERT INTO audit_trail (entity_type, entity_id, action, actor_role, payload_json, created_at)
        VALUES ('disruption_event', ?, 'revised_plan_approved', ?, ?, ?)
        """,
        (
            disruption_id,
            actor_role,
            json.dumps({
                "order_id": order_id,
                "new_plan_version": next_version,
                "new_total_cost_fils": int(s["total_cost_fils"]),
                "new_fulfilled_units": int(s["fulfilled_units"]),
            }),
            now,
        ),
    )

    return {
        "disruption_id": disruption_id,
        "order_id": order_id,
        "approval_status": "approved",
        "order_status": "revised_confirmed",
        "new_plan_version": next_version,
        "summary": s,
    }
