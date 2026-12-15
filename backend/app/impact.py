"""Community Impact Intelligence & Regional Economic Digital Twin.

Transparently separates:
- recorded_orders (prototype transactions recorded in SQLite; flagged simulated=1)
- simulated_scenarios (benchmark cooperative vs single-supplier comparisons)
- projected_outcomes (explicitly labeled projections, never claimed as realized)

Documents every KPI formula and avoids inventing jobs created, real-world
income improvements, or real partnerships.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from .optimizer import OptimizationWeights, solve_cooperative_allocation
from .seed import SETTLEMENT_HUBS


def _compute_gini(values: list[float]) -> float:
    vals = sorted(v for v in values if v >= 0)
    n = len(vals)
    if n == 0 or sum(vals) == 0:
        return 0.0
    cum = sum((i + 1) * v for i, v in enumerate(vals))
    return round((2.0 * cum) / (n * sum(vals)) - (n + 1) / n, 4)


def _compute_hhi(values: list[float]) -> float:
    total = sum(values)
    if total <= 0:
        return 0.0
    return round(sum((v / total) ** 2 for v in values), 4)


def get_community_impact(conn: sqlite3.Connection) -> dict[str, Any]:
    orders = [dict(r) for r in conn.execute("SELECT * FROM orders").fetchall()]
    active_orders = [o for o in orders if o["status"] in ("confirmed", "revised_confirmed", "pending_approval", "revised_pending_approval")]

    # Latest allocations per active order
    alloc_rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT oa.*, p.name_en AS producer_name_en, p.name_ar AS producer_name_ar,
                   p.town_en, p.is_small_producer, o.season_context, o.is_repeat_order, o.is_simulated
            FROM order_allocations oa
            JOIN producers p ON p.id = oa.producer_id
            JOIN orders o ON o.id = oa.order_id
            WHERE oa.status != 'superseded'
            """
        ).fetchall()
    ]

    revenue_by_producer: dict[str, int] = {}
    small_producer_rev_fils = 0
    total_procurement_fils = 0
    for a in alloc_rows:
        sid = a["producer_id"]
        rev = int(a["procurement_cost_fils"])
        revenue_by_producer[sid] = revenue_by_producer.get(sid, 0) + rev
        total_procurement_fils += rev
        if a["is_small_producer"]:
            small_producer_rev_fils += rev

    total_requested = sum(int(o["requested_units"]) for o in active_orders)
    total_fulfilled = sum(int(o["fulfilled_units"]) for o in active_orders)
    total_unmet = sum(int(o["unmet_units"]) for o in active_orders)
    fulfilment_rate = round(total_fulfilled / total_requested, 4) if total_requested > 0 else 0.0

    repeat_orders = sum(1 for o in active_orders if o["is_repeat_order"])
    post_fest_orders = sum(1 for o in active_orders if o["season_context"] == "post_festival")
    repeat_rate = round(repeat_orders / len(active_orders), 4) if active_orders else 0.0
    post_fest_share = round(post_fest_orders / len(active_orders), 4) if active_orders else 0.0

    rev_values = [float(v) for v in revenue_by_producer.values()]
    hhi = _compute_hhi(rev_values)
    gini = _compute_gini(rev_values)

    # Local economic value retained = procurement paid to Al Dhafra producers / total order value
    total_order_value_fils = sum(int(o["total_cost_fils"]) for o in active_orders)
    local_retention_pct = (
        round((total_procurement_fils / total_order_value_fils) * 100.0, 2)
        if total_order_value_fils > 0
        else 0.0
    )
    small_producer_share_pct = (
        round((small_producer_rev_fils / total_procurement_fils) * 100.0, 2)
        if total_procurement_fils > 0
        else 0.0
    )

    # Live benchmark comparison: 200 date gift boxes cooperative MILP vs single-supplier
    benchmark = solve_cooperative_allocation(
        conn=conn,
        items=[{"product_id": "prod-sku-date-box", "quantity": 200}],
        deadline_days=5,
        weights=OptimizationWeights(cost=0.35, resilience=0.30, fairness=0.35),
        prioritize_small_liwa=True,
    )
    coop_sum = benchmark["summary"]
    single_sum = next(b["summary"] for b in benchmark["baselines"] if b["strategy"] == "single_supplier")
    lp_sum = next(b["summary"] for b in benchmark["baselines"] if b["strategy"] == "lowest_price_first")

    # Revenue distribution list
    producers_map = {
        r["id"]: dict(r) for r in conn.execute("SELECT id, name_en, name_ar, town_en, is_small_producer FROM producers").fetchall()
    }
    revenue_distribution = sorted(
        [
            {
                "producer_id": sid,
                "producer_name_en": producers_map[sid]["name_en"],
                "producer_name_ar": producers_map[sid]["name_ar"],
                "town_en": producers_map[sid]["town_en"],
                "is_small_producer": bool(producers_map[sid]["is_small_producer"]),
                "revenue_fils": rev_fils,
                "revenue_aed": round(rev_fils / 100.0, 2),
                "share_pct": round((rev_fils / total_procurement_fils) * 100.0, 2) if total_procurement_fils else 0.0,
            }
            for sid, rev_fils in revenue_by_producer.items()
        ],
        key=lambda x: -x["revenue_fils"],
    )

    # Festival vs post-festival synthetic history summary
    season_rows = [
        dict(r)
        for r in conn.execute(
            """
            SELECT is_festival_period,
                   COUNT(DISTINCT sale_date) AS days,
                   SUM(units_sold) AS total_units,
                   SUM(revenue_fils) AS total_revenue_fils,
                   SUM(repeat_customer_units) AS total_repeat_units
            FROM daily_sales_history
            GROUP BY is_festival_period
            """
        ).fetchall()
    ]

    return {
        "provenance_separation": {
            "recorded_transactions_note": "All recorded orders in this prototype database are flagged is_simulated=1 (no real payments or real partnerships claimed).",
            "benchmark_scenario_note": "Live OR-Tools CBC MILP solve on 200-unit date gift box commercial order compared against conventional single-supplier and greedy baselines.",
            "no_fabricated_claims": "No jobs created, household income multipliers, or external partnerships are fabricated.",
        },
        "recorded_simulated_kpis": {
            "total_orders": len(active_orders),
            "local_producer_revenue_fils": total_procurement_fils,
            "local_producer_revenue_aed": round(total_procurement_fils / 100.0, 2),
            "small_producer_revenue_aed": round(small_producer_rev_fils / 100.0, 2),
            "small_producer_revenue_share_pct": small_producer_share_pct,
            "participating_producers": len(revenue_by_producer),
            "total_registered_producers": len(producers_map),
            "repeat_purchase_rate": repeat_rate,
            "post_festival_order_share": post_fest_share,
            "fulfilment_rate": fulfilment_rate,
            "unmet_demand_units": total_unmet,
            "supplier_concentration_hhi": hhi,
            "revenue_gini_coefficient": gini,
            "estimated_local_value_retained_pct": local_retention_pct,
        },
        "revenue_distribution": revenue_distribution,
        "cooperative_vs_conventional_benchmark": {
            "scenario": "200 Premium Emirati Date Gift Boxes (5-day deadline)",
            "cooperative_milp": coop_sum,
            "single_supplier_baseline": single_sum,
            "lowest_price_baseline": lp_sum,
            "incremental_small_producers_included": coop_sum["small_producers_count"] - single_sum["small_producers_count"],
            "hhi_reduction": round(single_sum["hhi_concentration"] - coop_sum["hhi_concentration"], 4),
        },
        "synthetic_seasonality_comparison": [
            {
                "period": "festival" if r["is_festival_period"] else "post_festival",
                "days": int(r["days"]),
                "avg_daily_units": round(r["total_units"] / max(1, r["days"]), 1),
                "total_revenue_aed": round(r["total_revenue_fils"] / 100.0, 2),
                "repeat_unit_share_pct": round((r["total_repeat_units"] / max(1, r["total_units"])) * 100.0, 1),
            }
            for r in season_rows
        ],
        "kpi_formulas": [
            {"kpi": "Local Producer Revenue (AED)", "formula": "sum(allocated_units * unit_price_fils) / 100 across non-superseded allocations"},
            {"kpi": "Fulfilment Rate", "formula": "sum(fulfilled_units) / sum(requested_units)"},
            {"kpi": "Repeat-Purchase Rate", "formula": "count(orders where is_repeat_order = 1) / count(active_orders)"},
            {"kpi": "Post-Festival Order Share", "formula": "count(orders where season_context = 'post_festival') / count(active_orders)"},
            {"kpi": "Supplier Concentration (HHI)", "formula": "sum_i (share_i)^2; ranges 1/N (uniform) to 1.0 (monopoly)"},
            {"kpi": "Revenue Inequality (Gini)", "formula": "(2 * sum_i i * r_(i)) / (N * sum_i r_i) - (N + 1) / N on sorted producer revenues"},
            {"kpi": "Local Value Retained (%)", "formula": "(total_procurement_to_Al_Dhafra_producers / total_order_value_incl_logistics) * 100"},
        ],
    }


def get_digital_twin_geojson(conn: sqlite3.Connection) -> dict[str, Any]:
    """Return GeoJSON nodes and fulfilment links for the Regional Economic Digital Twin."""
    producers = [
        dict(r)
        for r in conn.execute(
            """
            SELECT p.*,
                   COALESCE(SUM(pp.inventory_units), 0) AS total_inventory,
                   COALESCE(SUM(pp.daily_capacity_units), 0) AS total_daily_capacity,
                   COUNT(pp.id) AS sku_count
            FROM producers p
            LEFT JOIN producer_products pp ON pp.producer_id = p.id
            GROUP BY p.id
            """
        ).fetchall()
    ]

    orders = [dict(r) for r in conn.execute("SELECT * FROM orders ORDER BY created_at DESC LIMIT 20").fetchall()]
    allocs = [
        dict(r)
        for r in conn.execute(
            """
            SELECT oa.*, p.latitude AS p_lat, p.longitude AS p_lon, p.name_en AS producer_name_en,
                   o.destination_town, o.destination_lat, o.destination_lon, o.buyer_name, o.status AS order_status
            FROM order_allocations oa
            JOIN producers p ON p.id = oa.producer_id
            JOIN orders o ON o.id = oa.order_id
            WHERE oa.status != 'superseded'
            """
        ).fetchall()
    ]

    disruptions = [
        dict(r)
        for r in conn.execute(
            "SELECT id, order_id, unavailable_producer_id, affected_units, approval_status, created_at FROM disruption_events ORDER BY created_at DESC LIMIT 10"
        ).fetchall()
    ]

    producer_features = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [p["longitude"], p["latitude"]]},
            "properties": {
                "node_type": "producer",
                "id": p["id"],
                "name_en": p["name_en"],
                "name_ar": p["name_ar"],
                "town_en": p["town_en"],
                "town_ar": p["town_ar"],
                "category": p["category"],
                "is_small_producer": bool(p["is_small_producer"]),
                "is_available": bool(p["is_available"]),
                "total_inventory": int(p["total_inventory"]),
                "total_daily_capacity": int(p["total_daily_capacity"]),
                "max_total_capacity": int(p["max_total_capacity"]),
                "sku_count": int(p["sku_count"]),
                "geo_provenance": p["geo_provenance"],
                "data_provenance": p["data_provenance"],
            },
        }
        for p in producers
    ]

    link_features = [
        {
            "type": "Feature",
            "geometry": {
                "type": "LineString",
                "coordinates": [
                    [a["p_lon"], a["p_lat"]],
                    [a["destination_lon"], a["destination_lat"]],
                ],
            },
            "properties": {
                "order_id": a["order_id"],
                "producer_id": a["producer_id"],
                "producer_name_en": a["producer_name_en"],
                "buyer_name": a["buyer_name"],
                "destination_town": a["destination_town"],
                "allocated_units": int(a["allocated_units"]),
                "estimated_distance_km": float(a["estimated_distance_km"]),
                "distance_type": "estimated_straight_line_haversine",
                "order_status": a["order_status"],
            },
        }
        for a in allocs
    ]

    return {
        "provenance": {
            "settlements": "Verified public Al Dhafra settlement coordinates",
            "producers": "Fictional prototype producer profiles positioned at public settlement hubs",
            "distances": "Estimated straight-line (Haversine) distances, not road driving routes",
        },
        "settlement_hubs": SETTLEMENT_HUBS,
        "producers_geojson": {"type": "FeatureCollection", "features": producer_features},
        "fulfilment_links_geojson": {"type": "FeatureCollection", "features": link_features},
        "recent_orders_count": len(orders),
        "disruption_events": disruptions,
    }
