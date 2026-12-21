"""Comprehensive unit, integration, boundary, and invariant tests for the
Regional Economic Opportunity Compiler, Cooperative Resilience Certificate,
and Independent Constraint Validator.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.seed import seed_database
from app.validator import validate_allocation_independently


@pytest.fixture()
def client(tmp_path: Path):
    db_path = tmp_path / "test_compiler.db"
    os.environ["LIWALINK_DB_PATH"] = str(db_path)
    seed_database(db_path=db_path, force=True)
    with TestClient(app) as c:
        yield c
    os.environ.pop("LIWALINK_DB_PATH", None)


def test_opportunity_compiler_uplift_and_features(client: TestClient):
    res = client.post(
        "/api/opportunities/compile",
        json={
            "items": [{"product_id": "prod-sku-date-box", "quantity": 350}],
            "deadline_days": 5,
            "budget_aed": 18000,
            "enforce_hard_budget": True,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["feasibility_assessment"]["fully_feasible"] is True
    assert data["feasibility_assessment"]["fulfilment_classification"] == "full_fulfilment"
    assert data["primary_plan"]["fulfilled_units"] == 350
    assert data["primary_plan"]["budget_compliant"] is True
    assert data["primary_plan"]["constraint_violations"] == 0
    assert data["independent_validation"]["valid"] is True
    assert data["independent_validation"]["violations_count"] == 0

    uplift = data["cooperative_opportunity_uplift"]
    assert uplift["max_feasible_cooperative_units"] == 350
    assert uplift["max_feasible_single_producer_units"] < 350
    assert uplift["uplift_units"] == uplift["max_feasible_cooperative_units"] - uplift["max_feasible_single_producer_units"]
    assert uplift["uplift_units"] > 0

    assert len(data["feature_definitions"]) == 12
    feats = data["economic_features"]
    assert feats["effective_available_capacity_units"] >= 350
    assert 0.0 <= feats["revenue_concentration_hhi"] <= 1.0
    assert feats["delivery_slack_days"] is not None and feats["delivery_slack_days"] >= 0


def test_opportunity_compiler_explainable_infeasibility_budget_and_deadline(client: TestClient):
    r_bud = client.post(
        "/api/opportunities/compile",
        json={
            "items": [{"product_id": "prod-sku-date-box", "quantity": 200}],
            "deadline_days": 5,
            "budget_aed": 6500,
            "enforce_hard_budget": True,
        },
    )
    assert r_bud.status_code == 200
    d_bud = r_bud.json()
    assert d_bud["feasibility_assessment"]["fully_feasible"] is False
    assert d_bud["feasibility_assessment"]["requires_human_acceptance"] is True
    assert d_bud["primary_plan"]["budget_compliant"] is True
    assert d_bud["independent_validation"]["valid"] is True
    codes = [r["code"] for r in d_bud["feasibility_assessment"]["infeasibility_reasons"]]
    assert "inadequate_budget" in codes

    r_dl = client.post(
        "/api/opportunities/compile",
        json={
            "items": [{"product_id": "prod-sku-date-box", "quantity": 200}],
            "deadline_days": 1,
            "budget_aed": 12000,
            "enforce_hard_budget": True,
        },
    )
    assert r_dl.status_code == 200
    d_dl = r_dl.json()
    assert d_dl["feasibility_assessment"]["fully_feasible"] is False
    assert d_dl["feasibility_assessment"]["fulfilment_classification"] == "infeasible_zero_allocation"
    assert d_dl["primary_plan"]["fulfilled_units"] == 0
    dl_codes = [r["code"] for r in d_dl["feasibility_assessment"]["infeasibility_reasons"]]
    assert "impossible_deadline" in dl_codes
    dl_adj = d_dl["feasibility_assessment"]["minimum_adjustments_for_feasibility"]
    assert dl_adj and dl_adj[0]["minimum_required"] >= 2


def test_strict_budget_200_boxes_and_resilience_certificate_n_minus_1(client: TestClient):
    res = client.post(
        "/api/opportunities/compile",
        json={
            "items": [{"product_id": "prod-sku-date-box", "quantity": 200}],
            "deadline_days": 5,
            "budget_aed": 8500,
            "enforce_hard_budget": True,
        },
    )
    assert res.status_code == 200
    d = res.json()
    assert d["primary_plan"]["fulfilled_units"] == 200
    assert d["primary_plan"]["total_cost_aed"] <= 8500.0
    assert d["independent_validation"]["valid"] is True

    cert = d["cooperative_resilience_certificate"]
    assert "NOT an official certification" in cert["analytical_disclaimer"]
    assert cert["full_order_feasibility"] is True
    assert cert["required_human_approval"] is True
    n1 = cert["n_minus_1_resilience"]
    active_prods = {a["producer_id"] for a in d["primary_plan"]["allocations"]}
    # Verify N-1 tested EVERY active supplier individually
    assert n1["tested_active_suppliers"] == len(active_prods)
    assert {r["removed_producer_id"] for r in n1["per_supplier_results"]} == active_prods
    assert cert["n_minus_2_top_suppliers"] is not None


def test_multi_component_bom_and_duplicate_product_lines(client: TestClient):
    # Multi-BOM hamper with duplicate SKU line (60 + 40 = 100 date boxes)
    res = client.post(
        "/api/opportunities/compile",
        json={
            "items": [
                {"product_id": "prod-sku-date-box", "quantity": 60},
                {"product_id": "prod-sku-date-box", "quantity": 40},
                {"product_id": "prod-sku-sidr-honey", "quantity": 40},
                {"product_id": "prod-sku-gahwa", "quantity": 40},
            ],
            "deadline_days": 5,
            "budget_aed": 14000,
            "enforce_hard_budget": True,
        },
    )
    assert res.status_code == 200
    d = res.json()
    assert d["structured_requirements"]["total_requested_units"] == 180
    assert d["primary_plan"]["fulfilled_units"] == 180
    assert d["independent_validation"]["valid"] is True
    assert d["cooperative_opportunity_uplift"]["uplift_units"] > 0


def test_partial_fulfilment_900_boxes_and_human_acceptance_gate(client: TestClient):
    res = client.post(
        "/api/opportunities/compile",
        json={
            "items": [{"product_id": "prod-sku-date-box", "quantity": 900}],
            "deadline_days": 5,
            "budget_aed": 60000,
            "enforce_hard_budget": True,
        },
    )
    assert res.status_code == 200
    d = res.json()
    fa = d["feasibility_assessment"]
    assert fa["fully_feasible"] is False
    assert fa["fulfilment_classification"] == "partial_feasible_allocation"
    assert fa["requires_human_acceptance"] is True
    assert 0 < d["primary_plan"]["fulfilled_units"] < 900
    assert fa["unfulfilled_units"] == 900 - d["primary_plan"]["fulfilled_units"]
    assert d["independent_validation"]["valid"] is True


def test_missing_component_and_below_moq_adjustment(client: TestClient):
    r_miss = client.post(
        "/api/opportunities/compile",
        json={
            "items": [{"product_id": "prod-sku-nonexistent", "quantity": 50}],
            "deadline_days": 5,
            "budget_aed": 5000,
        },
    )
    assert r_miss.status_code == 200
    assert r_miss.json()["primary_plan"]["fulfilled_units"] == 0
    assert "missing_component" in [r["code"] for r in r_miss.json()["feasibility_assessment"]["infeasibility_reasons"]]

    # Quantity below every supplier's MOQ should recommend raising to lowest MOQ (never 0)
    r_moq = client.post(
        "/api/opportunities/compile",
        json={
            "items": [{"product_id": "prod-sku-date-box", "quantity": 1}],
            "deadline_days": 5,
            "budget_aed": 5000,
        },
    )
    assert r_moq.status_code == 200
    d_moq = r_moq.json()
    if d_moq["primary_plan"]["fulfilled_units"] == 0:
        adjs = d_moq["feasibility_assessment"]["minimum_adjustments_for_feasibility"]
        assert all((a.get("minimum_required") or a.get("maximum_feasible", 1)) > 0 for a in adjs)


def test_supplier_cancellation_multi_disruption_and_deterministic_replay(client: TestClient):
    base_req = {
        "items": [{"product_id": "prod-sku-date-box", "quantity": 200}],
        "deadline_days": 5,
        "budget_aed": 11000,
        "enforce_hard_budget": True,
    }
    r1 = client.post("/api/opportunities/compile", json=base_req).json()
    r2 = client.post("/api/opportunities/compile", json=base_req).json()
    # Deterministic replay
    assert r1["primary_plan"]["total_cost_fils"] == r2["primary_plan"]["total_cost_fils"]
    assert r1["primary_plan"]["allocations"] == r2["primary_plan"]["allocations"]

    # Exclude 1 supplier then 2 suppliers
    active = [a["producer_id"] for a in r1["primary_plan"]["allocations"]]
    r_d1 = client.post("/api/opportunities/compile", json={**base_req, "excluded_producer_ids": active[:1]}).json()
    assert r_d1["independent_validation"]["valid"] is True
    assert all(a["producer_id"] != active[0] for a in r_d1["primary_plan"]["allocations"])

    r_d2 = client.post("/api/opportunities/compile", json={**base_req, "excluded_producer_ids": active[:2]}).json()
    assert r_d2["independent_validation"]["valid"] is True
    assert all(a["producer_id"] not in set(active[:2]) for a in r_d2["primary_plan"]["allocations"])


def test_invalid_inputs_rejected(client: TestClient):
    assert client.post("/api/opportunities/compile", json={"items": [], "deadline_days": 5}).status_code == 422
    assert client.post(
        "/api/opportunities/compile",
        json={"items": [{"product_id": "prod-sku-date-box", "quantity": 0}], "deadline_days": 5},
    ).status_code == 422
    assert client.post(
        "/api/opportunities/compile",
        json={"items": [{"product_id": "prod-sku-date-box", "quantity": 50}], "deadline_days": 5, "budget_aed": -10},
    ).status_code == 422


def test_independent_validator_catches_injected_violations(tmp_path: Path):
    db_path = tmp_path / "val_test.db"
    seed_database(db_path=db_path, force=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    # Pick a real producer & product
    row = conn.execute("SELECT producer_id, product_id, min_order_qty, max_order_qty FROM producer_products LIMIT 1").fetchone()
    pid, sku, moq, max_q = row["producer_id"], row["product_id"], int(row["min_order_qty"]), int(row["max_order_qty"])

    # 1. Duplicate producer-SKU + negative quantity
    bad_dup = validate_allocation_independently(
        conn=conn,
        items=[{"product_id": sku, "quantity": 100}],
        allocations=[
            {"producer_id": pid, "product_id": sku, "allocated_units": moq},
            {"producer_id": pid, "product_id": sku, "allocated_units": moq},
            {"producer_id": pid, "product_id": sku, "allocated_units": -5},
        ],
        deadline_days=5,
        budget_aed=50000,
    )
    assert bad_dup["valid"] is False
    assert bad_dup["checks_passed"]["nonnegative_integer_quantities"] is False

    # 2. Over-capacity + budget breach
    bad_cap = validate_allocation_independently(
        conn=conn,
        items=[{"product_id": sku, "quantity": max_q + 500}],
        allocations=[{"producer_id": pid, "product_id": sku, "allocated_units": max_q + 500}],
        deadline_days=5,
        budget_aed=10.0,
        enforce_hard_budget=True,
    )
    assert bad_cap["valid"] is False
    assert bad_cap["checks_passed"]["inventory_and_capacity"] is False
    assert bad_cap["checks_passed"]["budget_hard_cap"] is False

    # 3. Zero-capacity / excluded supplier violation
    bad_excl = validate_allocation_independently(
        conn=conn,
        items=[{"product_id": sku, "quantity": moq}],
        allocations=[{"producer_id": pid, "product_id": sku, "allocated_units": moq}],
        deadline_days=5,
        budget_aed=50000,
        excluded_producer_ids={pid},
    )
    assert bad_excl["valid"] is False
    assert bad_excl["checks_passed"]["quality_eligibility"] is False
    conn.close()


def test_buyer_promise_decision_flagship_and_edge_cases(client: TestClient):
    # 1. Flagship 180-unit multi-BOM: independently validated weakest case is Madinat Zayed Apiary (160/180, 20 Sidr Honey at risk)
    r_flag = client.post(
        "/api/opportunities/compile",
        json={
            "items": [
                {"product_id": "prod-sku-date-box", "quantity": 100},
                {"product_id": "prod-sku-sidr-honey", "quantity": 40},
                {"product_id": "prod-sku-gahwa", "quantity": 40},
            ],
            "deadline_days": 5,
            "budget_aed": 14000,
            "enforce_hard_budget": True,
        },
    )
    assert r_flag.status_code == 200
    bpd = r_flag.json()["cooperative_resilience_certificate"]["buyer_promise_decision"]
    assert bpd["requested_units"] == 180
    assert bpd["guaranteed_units_any_single_outage"] == 160
    assert bpd["quantity_at_risk_units"] == 20
    assert bpd["all_outage_validations_passed"] is True
    assert bpd["weakest_case"]["removed_producer_id"] == "prod-zayed-honey"
    assert any(c["product_id"] == "prod-sku-sidr-honey" and c["shortfall_units"] == 20 for c in bpd["weakest_case"]["affected_components"])

    # 2. Missing component: zero active suppliers -> guaranteed 0, missing component named, valid
    r_miss = client.post(
        "/api/opportunities/compile",
        json={
            "items": [{"product_id": "prod-sku-nonexistent-item", "quantity": 25}],
            "deadline_days": 5,
            "budget_aed": 10000,
            "enforce_hard_budget": True,
        },
    )
    assert r_miss.status_code == 200
    bpd_miss = r_miss.json()["cooperative_resilience_certificate"]["buyer_promise_decision"]
    assert bpd_miss["guaranteed_units_any_single_outage"] == 0
    assert bpd_miss["quantity_at_risk_units"] == 25
    assert bpd_miss["weakest_case"]["affected_components"][0]["product_id"] == "prod-sku-nonexistent-item"

    # 3. No replacement capacity: sole eligible supplier of Sidr Honey (after excluding second honey producer)
    r_sole = client.post(
        "/api/opportunities/compile",
        json={
            "items": [{"product_id": "prod-sku-sidr-honey", "quantity": 10}],
            "deadline_days": 5,
            "budget_aed": 5000,
            "enforce_hard_budget": True,
            "excluded_producer_ids": ["prod-mezairaa-dates"],
        },
    )
    assert r_sole.status_code == 200
    bpd_sole = r_sole.json()["cooperative_resilience_certificate"]["buyer_promise_decision"]
    assert bpd_sole["guaranteed_units_any_single_outage"] == 0
    assert bpd_sole["quantity_at_risk_units"] == 10
    assert bpd_sole["all_outage_validations_passed"] is True

    # 4. Exact-budget case: budget set to exact primary cost of 200-box strict scenario (AED 8,093.50)
    r_exact = client.post(
        "/api/opportunities/compile",
        json={
            "items": [{"product_id": "prod-sku-date-box", "quantity": 200}],
            "deadline_days": 5,
            "budget_aed": 8093.50,
            "enforce_hard_budget": True,
        },
    )
    assert r_exact.status_code == 200
    bpd_exact = r_exact.json()["cooperative_resilience_certificate"]["buyer_promise_decision"]
    assert bpd_exact["all_outage_validations_passed"] is True
    for case in bpd_exact["per_outage_validated_cases"]:
        assert case["recovery_cost_fils"] <= 809350

    # 5. Recovery that ties existing baseline: 50 date boxes (ample alternate date suppliers can match 50/50 under any single outage)
    r_tie = client.post(
        "/api/opportunities/compile",
        json={
            "items": [{"product_id": "prod-sku-date-box", "quantity": 50}],
            "deadline_days": 5,
            "budget_aed": 5000,
            "enforce_hard_budget": True,
        },
    )
    assert r_tie.status_code == 200
    bpd_tie = r_tie.json()["cooperative_resilience_certificate"]["buyer_promise_decision"]
    assert bpd_tie["guaranteed_units_any_single_outage"] == 50
    assert bpd_tie["quantity_at_risk_units"] == 0
    assert bpd_tie["all_outage_validations_passed"] is True

