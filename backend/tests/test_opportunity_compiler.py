"""Tests for Experimental Regional Economic Opportunity Compiler, Uplift KPI & Explainable Infeasibility."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_compiler.db"
    os.environ["LIWALINK_DB_PATH"] = str(db_file)
    from app.main import app
    from app.seed import seed_database

    seed_database(db_file, force=True)
    with TestClient(app) as c:
        yield c
    os.environ.pop("LIWALINK_DB_PATH", None)


def test_opportunity_compiler_uplift_and_features(client: TestClient):
    # 350 date gift boxes exceeds every individual producer's 5-day net capacity,
    # proving positive Cooperative Opportunity Uplift under identical constraints.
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
    assert data["primary_plan"]["fulfilled_units"] == 350
    assert data["primary_plan"]["budget_compliant"] is True
    assert data["primary_plan"]["constraint_violations"] == 0

    uplift = data["cooperative_opportunity_uplift"]
    assert uplift["max_feasible_cooperative_units"] == 350
    assert uplift["max_feasible_single_producer_units"] < 350
    assert uplift["uplift_units"] == uplift["max_feasible_cooperative_units"] - uplift["max_feasible_single_producer_units"]
    assert uplift["uplift_units"] > 0

    # All 12 economic features present with definitions
    assert len(data["feature_definitions"]) == 12
    feats = data["economic_features"]
    assert feats["effective_available_capacity_units"] >= 350
    assert 0.0 <= feats["revenue_concentration_hhi"] <= 1.0
    assert feats["delivery_slack_days"] is not None and feats["delivery_slack_days"] >= 0


def test_opportunity_compiler_explainable_infeasibility_budget_and_deadline(client: TestClient):
    # 1. Strict hard budget (AED 6,500) below minimum feasible cost for 200 boxes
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
    assert d_bud["primary_plan"]["budget_compliant"] is True
    assert d_bud["primary_plan"]["constraint_violations"] == 0
    codes = [r["code"] for r in d_bud["feasibility_assessment"]["infeasibility_reasons"]]
    assert "inadequate_budget" in codes
    assert any(a["parameter"] == "budget_aed" for a in d_bud["feasibility_assessment"]["minimum_adjustments_for_feasibility"])

    # 2. Impossible 1-day deadline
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
    assert d_dl["primary_plan"]["fulfilled_units"] == 0
    dl_codes = [r["code"] for r in d_dl["feasibility_assessment"]["infeasibility_reasons"]]
    assert "impossible_deadline" in dl_codes
    assert any(a["parameter"] == "deadline_days" for a in d_dl["feasibility_assessment"]["minimum_adjustments_for_feasibility"])
