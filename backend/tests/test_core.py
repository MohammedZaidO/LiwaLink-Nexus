"""Automated test suite for LiwaLink Nexus backend core."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_nexus.db"
    os.environ["LIWALINK_DB_PATH"] = str(db_file)
    from app.main import app
    from app.seed import seed_database

    seed_database(db_file, force=True)
    with TestClient(app) as c:
        yield c
    os.environ.pop("LIWALINK_DB_PATH", None)


def test_health_and_seeded_producers(client: TestClient):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["producers"] == 10

    prods = client.get("/api/producers").json()
    assert len(prods) == 10
    assert any(p["qr_code_token"] == "LIWA-QR-MEZAIRAA-01" for p in prods)


def test_scenario_a_visitor_qr_passport_and_post_festival_repeat_order(client: TestClient):
    # 1. Create visitor digital passport with opt-in consent
    p_res = client.post(
        "/api/passports",
        json={
            "visitor_alias": "Noura (Dubai Visitor)",
            "preferred_lang": "en",
            "consent_followup": True,
            "consent_channel": "whatsapp_opt_in",
        },
    )
    assert p_res.status_code == 200
    passport_id = p_res.json()["id"]

    # 2. Scan producer QR code and save producer to passport
    s_res = client.post(
        f"/api/passports/{passport_id}/stamps",
        json={"qr_code_token": "LIWA-QR-MEZAIRAA-01"},
    )
    assert s_res.status_code == 200
    assert len(s_res.json()["stamps"]) == 1

    # 3. Transition to simulated post-festival journey stage
    c_res = client.patch(
        f"/api/passports/{passport_id}/consent",
        json={"consent_followup": True, "consent_channel": "whatsapp_opt_in", "journey_stage": "post_festival"},
    )
    assert c_res.status_code == 200
    assert c_res.json()["journey_stage"] == "post_festival"

    # 4. Create post-festival repeat order with idempotency key
    idem_key = "repeat-order-noura-001"
    o1 = client.post(
        "/api/orders",
        json={
            "idempotency_key": idem_key,
            "order_type": "visitor_repeat",
            "buyer_name": "Noura (Dubai Visitor)",
            "buyer_segment": "visitor",
            "passport_id": passport_id,
            "season_context": "post_festival",
            "is_repeat_order": True,
            "preferred_producer_id": "prod-mezairaa-dates",
            "items": [{"product_id": "prod-sku-date-box", "quantity": 4}],
            "auto_confirm": True,
        },
    )
    assert o1.status_code == 200
    order_id = o1.json()["id"]
    assert o1.json()["fulfilled_units"] == 4
    assert o1.json()["status"] == "confirmed"

    # 5. Duplicate submission with same idempotency key returns same order
    o2 = client.post(
        "/api/orders",
        json={
            "idempotency_key": idem_key,
            "order_type": "visitor_repeat",
            "buyer_name": "Noura (Dubai Visitor)",
            "buyer_segment": "visitor",
            "passport_id": passport_id,
            "season_context": "post_festival",
            "is_repeat_order": True,
            "preferred_producer_id": "prod-mezairaa-dates",
            "items": [{"product_id": "prod-sku-date-box", "quantity": 4}],
            "auto_confirm": True,
        },
    )
    assert o2.status_code == 200
    assert o2.json()["id"] == order_id


def test_scenario_b_milp_cooperative_order_and_disruption_recovery(client: TestClient):
    # 1. Run OR-Tools CBC MILP for 200 date gift boxes
    opt = client.post(
        "/api/optimize",
        json={
            "items": [{"product_id": "prod-sku-date-box", "quantity": 200}],
            "deadline_days": 5,
            "budget_aed": 8500,
            "cost_weight": 0.35,
            "resilience_weight": 0.30,
            "fairness_weight": 0.35,
            "prioritize_small_liwa": True,
        },
    )
    assert opt.status_code == 200
    data = opt.json()
    assert data["solver"]["status"] in ("OPTIMAL", "FEASIBLE")
    assert data["solver"]["constraint_violations_count"] == 0
    assert data["summary"]["fulfilled_units"] == 200
    assert data["summary"]["unmet_units"] == 0
    assert data["summary"]["small_producers_count"] >= 3
    assert data["summary"]["hhi_concentration"] < 0.50

    # Baselines present & single-supplier has HHI == 1.0
    baselines = {b["strategy"]: b["summary"] for b in data["baselines"]}
    assert set(baselines.keys()) == {"lowest_price_first", "equal_allocation", "single_supplier"}
    assert baselines["single_supplier"]["hhi_concentration"] == 1.0

    # 2. Submit & confirm cooperative order
    ord_res = client.post(
        "/api/orders",
        json={
            "order_type": "cooperative_commercial",
            "buyer_name": "Liwa Resort Hotel (Simulated)",
            "buyer_segment": "hotel",
            "items": [{"product_id": "prod-sku-date-box", "quantity": 200}],
            "deadline_days": 5,
            "budget_aed": 8500,
            "cost_weight": 0.35,
            "resilience_weight": 0.30,
            "fairness_weight": 0.35,
            "prioritize_small_liwa": True,
            "auto_confirm": True,
        },
    )
    assert ord_res.status_code == 200
    order = ord_res.json()
    order_id = order["id"]
    first_producer_id = order["allocations"][0]["producer_id"]
    unaffected_allocs = {
        a["producer_id"]: a["allocated_units"]
        for a in order["allocations"]
        if a["producer_id"] != first_producer_id
    }

    # 3. Trigger disruption: first allocated producer becomes unavailable
    disr = client.post(
        f"/api/orders/{order_id}/disrupt",
        json={
            "unavailable_producer_id": first_producer_id,
            "reason": "Cold-chain transport delay in Liwa",
        },
    )
    assert disr.status_code == 200
    d_body = disr.json()
    assert d_body["requires_user_approval"] is True
    assert d_body["approval_status"] == "pending_approval"
    assert d_body["revised_summary"]["fulfilled_units"] == 200

    # Verify unaffected confirmed allocations were preserved (>= original)
    rev_map = {a["producer_id"]: a["allocated_units"] for a in d_body["revised_plan"]["allocations"]}
    assert first_producer_id not in rev_map
    for pid, orig_qty in unaffected_allocs.items():
        assert rev_map.get(pid, 0) >= orig_qty

    # 4. Approve revised plan and verify audit trail
    app_res = client.post(
        f"/api/disruptions/{d_body['disruption_id']}/approve",
        json={"approved": True, "actor_role": "operations_manager"},
    )
    assert app_res.status_code == 200
    assert app_res.json()["order_status"] == "revised_confirmed"

    updated_order = client.get(f"/api/orders/{order_id}").json()
    assert updated_order["status"] == "revised_confirmed"
    assert len(updated_order["audit_trail"]) >= 2


def test_honest_partial_fulfilment_when_demand_exceeds_capacity(client: TestClient):
    res = client.post(
        "/api/optimize",
        json={
            "items": [{"product_id": "prod-sku-date-box", "quantity": 900}],
            "deadline_days": 4,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["solver"]["constraint_violations_count"] == 0
    assert body["summary"]["unmet_units"] > 0
    assert body["summary"]["fulfilled_units"] < 900


def test_scenario_c_business_copilot_forecasting_and_onboarding(client: TestClient):
    dash = client.get("/api/business/prod-mezairaa-dates/dashboard")
    assert dash.status_code == 200
    body = dash.json()
    assert body["kpis"]["gross_margin_pct"] > 0
    assert len(body["next_actions"]) >= 2
    fc_eval = body["forecast"]["evaluation"]
    assert "gradient_boosting" in fc_eval
    assert "seasonal_naive_t7" in fc_eval
    assert fc_eval["gradient_boosting"]["wape_pct"] >= 0

    # Update inventory
    upd = client.patch(
        "/api/producers/prod-mezairaa-dates/products/prod-sku-date-box",
        json={
            "inventory_units": 60,
            "daily_capacity_units": 10,
            "lead_time_days": 2,
            "unit_price_aed": 37.5,
            "unit_cost_aed": 22.0,
        },
    )
    assert upd.status_code == 200

    # Onboard new producer
    onb = client.post(
        "/api/producers",
        json={
            "name_en": "Al Wagan Oasis Dates",
            "name_ar": "تمور واحة الوقن",
            "town_en": "Liwa",
            "town_ar": "ليوا",
        },
    )
    assert onb.status_code == 200
    assert onb.json()["qr_code_token"].startswith("LIWA-QR-")


def test_bilingual_agent_recommendations_impact_and_research(client: TestClient):
    # English corporate prompt from spec
    ag_en = client.post(
        "/api/agent/chat",
        json={
            "message": "I need 200 premium Emirati date gift boxes for a corporate event, with a budget of AED 8,000. Prioritize small producers from Liwa and show me the best allocation."
        },
    )
    assert ag_en.status_code == 200
    b_en = ag_en.json()
    assert b_en["language"] == "en"
    assert len(b_en["tool_executions"]) == 4
    assert b_en["confirmation_card"] is not None

    # Arabic prompt
    ag_ar = client.post(
        "/api/agent/chat",
        json={"message": "أحتاج 200 صندوق تمور فاخرة لشركة بميزانية 8000 درهم مع أولوية لصغار المنتجين في ليوا"},
    )
    assert ag_ar.status_code == 200
    assert ag_ar.json()["language"] == "ar"

    # Recommendations, Impact, Digital Twin, Research Validation
    assert client.get("/api/recommendations?query=date+gift+box&budget_aed=50").status_code == 200
    assert client.get("/api/impact").status_code == 200
    assert client.get("/api/digital-twin").status_code == 200
    rv = client.get("/api/research/validation")
    assert rv.status_code == 200
    assert len(rv.json()["fairness_cost_tradeoffs"]) == 3


def test_e2e_regressions_repeat_order_and_disruption_participation(client: TestClient):
    # Stamp Al Mirfa producer (does not sell date gift boxes) and verify primary_product_id is returned
    stamp_res = client.post(
        "/api/passports/passport-demo-01/stamps",
        json={"qr_code_token": "LIWA-QR-MIRFA-07"},
    )
    assert stamp_res.status_code == 200
    stamps = stamp_res.json()["stamps"]
    mirfa = next(s for s in stamps if s["qr_code_token"] == "LIWA-QR-MIRFA-07")
    assert mirfa["primary_product_id"] is not None
    assert mirfa["primary_product_price_aed"] > 0

    # Reordering Al Mirfa's actual primary product succeeds with non-zero units & cost
    ok_order = client.post(
        "/api/orders",
        json={
            "idempotency_key": "test-mirfa-repeat-ok",
            "order_type": "visitor_repeat",
            "passport_id": "passport-demo-01",
            "season_context": "post_festival",
            "is_repeat_order": True,
            "preferred_producer_id": mirfa["producer_id"],
            "items": [{"product_id": mirfa["primary_product_id"], "quantity": 3}],
            "auto_confirm": True,
        },
    )
    assert ok_order.status_code == 200
    assert ok_order.json()["fulfilled_units"] == 3
    assert ok_order.json()["total_cost_fils"] > 0

    # Attempting to order a product the preferred producer does not carry returns 400 (never falsely confirms 0 units)
    bad_order = client.post(
        "/api/orders",
        json={
            "idempotency_key": "test-mirfa-repeat-mismatch",
            "order_type": "visitor_repeat",
            "passport_id": "passport-demo-01",
            "season_context": "post_festival",
            "is_repeat_order": True,
            "preferred_producer_id": mirfa["producer_id"],
            "items": [{"product_id": "prod-sku-date-box", "quantity": 3}],
            "auto_confirm": True,
        },
    )
    assert bad_order.status_code == 400

    # Disruption recovery includes aggregate small-producer participation delta
    coop = client.post(
        "/api/orders",
        json={
            "idempotency_key": "test-coop-participation-delta",
            "order_type": "cooperative_commercial",
            "items": [{"product_id": "prod-sku-date-box", "quantity": 200}],
            "deadline_days": 5,
            "budget_aed": 8500,
            "auto_confirm": True,
        },
    )
    assert coop.status_code == 200
    oid = coop.json()["id"]
    first_pid = coop.json()["allocations"][0]["producer_id"]
    disr = client.post(
        f"/api/orders/{oid}/disrupt",
        json={"unavailable_producer_id": first_pid, "reason": "Test disruption"},
    )
    assert disr.status_code == 200
    dbody = disr.json()
    assert "small_producers_count" in dbody["original_summary"]
    assert "small_producers_delta" in dbody["deltas"]


def test_public_demo_guard_headers_and_session_reset(client: TestClient):
    h = client.get("/api/health", headers={"X-Demo-Session": "judge-alpha-01"})
    assert h.status_code == 200
    assert h.headers.get("x-content-type-options") == "nosniff"
    assert h.headers.get("x-frame-options") == "DENY"

    # Reset demo echoes session id cleanly
    r = client.post("/api/admin/reset-demo", headers={"X-Demo-Session": "judge-alpha-01"})
    assert r.status_code == 200
    assert r.json()["session_id"] == "judge-alpha-01"

    # Oversized payload rejected with 413
    oversized = client.post(
        "/api/agent/chat",
        headers={"Content-Length": "200000"},
        content="{}",
    )
    assert oversized.status_code == 413

