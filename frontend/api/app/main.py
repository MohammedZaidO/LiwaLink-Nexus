"""FastAPI application for LiwaLink Nexus — Community Economic Intelligence Platform."""

from __future__ import annotations

import json
import os
import threading
import time
import uuid
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .agent import TOOL_REGISTRY, run_nexus_agent
from .db import DEMO_SESSION_VAR, get_conn, get_db_path, sanitize_session_id
from .disruption import approve_disruption_recovery, simulate_disruption_for_order
from .forecasting import run_demand_forecast
from .impact import get_community_impact, get_digital_twin_geojson
from .optimizer import OptimizationWeights, solve_cooperative_allocation
from .recommendations import get_recommendations
from .seed import seed_database


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    seed_database()
    yield


app = FastAPI(
    title="LiwaLink Nexus API",
    version="1.0.0",
    description="AI-powered regional economic intelligence and cooperative commerce platform for Al Dhafra, UAE.",
    lifespan=lifespan,
)

_allowed_origins_env = os.environ.get("ALLOWED_ORIGINS", "*").strip()
_allowed_origins = (
    ["*"]
    if _allowed_origins_env == "*"
    else [o.strip() for o in _allowed_origins_env.split(",") if o.strip()]
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=_allowed_origins != ["*"],
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["*"],
)

# ---------- Public Demo Hardening: Rate Limiting, Payload Cap & Per-Session Isolation ----------

_RATE_LOCK = threading.Lock()
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
_SESSION_INIT_LOCK = threading.Lock()
_HEAVY_PREFIXES = (
    "/api/optimize",
    "/api/orders",
    "/api/forecast",
    "/api/agent/chat",
    "/api/admin/reset-demo",
)
_GENERAL_LIMIT_PER_MIN = 120
_HEAVY_LIMIT_PER_MIN = 30
_MAX_BODY_BYTES = 100_000


def _check_rate_limit(client_ip: str, path: str) -> bool:
    if os.environ.get("LIWALINK_DISABLE_RATE_LIMIT") == "1" or client_ip == "testclient":
        return True
    now = time.monotonic()
    window_start = now - 60.0
    is_heavy = any(path.startswith(p) for p in _HEAVY_PREFIXES)
    key = f"{client_ip}:{'heavy' if is_heavy else 'general'}"
    limit = _HEAVY_LIMIT_PER_MIN if is_heavy else _GENERAL_LIMIT_PER_MIN
    with _RATE_LOCK:
        q = _RATE_BUCKETS[key]
        while q and q[0] < window_start:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
    return True


@app.middleware("http")
async def public_demo_guard_middleware(request: Request, call_next):
    # 1. Bound payload size
    content_length = request.headers.get("content-length")
    if content_length and content_length.isdigit() and int(content_length) > _MAX_BODY_BYTES:
        return JSONResponse(
            status_code=413,
            content={"detail": "Request payload too large for public demo."},
        )

    # 2. Sliding-window per-IP rate limiting
    fwd = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    client_ip = fwd or (request.client.host if request.client else "unknown")
    if request.method != "OPTIONS" and request.url.path != "/api/health":
        if not _check_rate_limit(client_ip, request.url.path):
            return JSONResponse(
                status_code=429,
                headers={"Retry-After": "60"},
                content={"detail": "Rate limit exceeded. Please wait a moment and try again."},
            )

    # 3. Per-visitor isolated demo SQLite workspace via X-Demo-Session
    sid = sanitize_session_id(request.headers.get("x-demo-session"))
    token = DEMO_SESSION_VAR.set(sid)
    try:
        if sid and not os.environ.get("LIWALINK_DB_PATH"):
            db_path = get_db_path()
            if not db_path.exists():
                with _SESSION_INIT_LOCK:
                    if not db_path.exists():
                        seed_database(db_path=db_path)
        response = await call_next(request)
    finally:
        DEMO_SESSION_VAR.reset(token)

    # 4. Security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


# ---------- Pydantic Request Models ----------

class PassportCreateRequest(BaseModel):
    visitor_alias: str = Field(min_length=1, max_length=80)
    preferred_lang: str = "en"
    consent_followup: bool = False
    consent_channel: str = "none"


class PassportConsentUpdate(BaseModel):
    consent_followup: bool
    consent_channel: str = "none"
    journey_stage: str | None = None


class PassportStampRequest(BaseModel):
    producer_id: str | None = None
    qr_code_token: str | None = None
    note_en: str = ""
    note_ar: str = ""


class OrderItemInput(BaseModel):
    product_id: str
    quantity: int = Field(ge=1, le=2000)


class OptimizationRequest(BaseModel):
    items: list[OrderItemInput] = Field(min_length=1)
    deadline_days: int = Field(default=5, ge=1, le=30)
    destination_town: str = "Abu Dhabi City"
    destination_lat: float = 24.4539
    destination_lon: float = 54.3773
    budget_aed: float | None = Field(default=None, ge=0)
    max_suppliers: int = Field(default=6, ge=1, le=10)
    cost_weight: float = Field(default=0.35, ge=0, le=1)
    resilience_weight: float = Field(default=0.30, ge=0, le=1)
    fairness_weight: float = Field(default=0.35, ge=0, le=1)
    enforce_fairness_cap: bool = True
    max_supplier_share: float = Field(default=0.42, ge=0.2, le=1.0)
    prioritize_small_liwa: bool = True


class CreateOrderRequest(OptimizationRequest):
    idempotency_key: str | None = None
    order_type: str = "cooperative_commercial"
    buyer_name: str = Field(default="Al Dhafra Hospitality Buyer (Simulated)", min_length=1, max_length=120)
    buyer_segment: str = "hotel"
    passport_id: str | None = None
    season_context: str = "festival"
    is_repeat_order: bool = False
    preferred_producer_id: str | None = None
    auto_confirm: bool = False


class DisruptionRequest(BaseModel):
    unavailable_producer_id: str
    reason: str = "Unexpected harvest/logistics disruption reported by producer"
    mark_producer_unavailable: bool = False


class DisruptionApprovalRequest(BaseModel):
    approved: bool = True
    actor_role: str = "operations_manager"


class InventoryUpdateRequest(BaseModel):
    inventory_units: int = Field(ge=0, le=5000)
    daily_capacity_units: int = Field(ge=0, le=1000)
    lead_time_days: int = Field(ge=1, le=30)
    unit_price_aed: float = Field(gt=0, le=10000)
    unit_cost_aed: float = Field(ge=0, le=10000)


class ProducerAvailabilityRequest(BaseModel):
    is_available: bool


class ProducerOnboardRequest(BaseModel):
    name_en: str = Field(min_length=2, max_length=120)
    name_ar: str = Field(min_length=2, max_length=120)
    town_en: str = "Mezaira'a, Liwa"
    town_ar: str = "مزيرعة، ليوا"
    category: str = "dates"
    story_en: str = "Local Al Dhafra family producer onboarded via Nexus Business Copilot."
    story_ar: str = "منتج عائلي محلي في الظفرة مسجل عبر مساعد نكسس للأعمال."
    is_small_producer: bool = True
    lead_time_days: int = Field(default=3, ge=1, le=14)
    max_total_capacity: int = Field(default=60, ge=5, le=500)
    initial_product_id: str = "prod-sku-date-box"
    initial_inventory: int = Field(default=25, ge=0, le=500)
    initial_daily_capacity: int = Field(default=5, ge=1, le=100)
    initial_unit_price_aed: float = Field(default=38.0, gt=0)
    initial_unit_cost_aed: float = Field(default=22.0, ge=0)


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1500)
    lang: str | None = None
    role: str = "visitor"
    producer_id: str | None = None


# ---------- Health & Metadata ----------

@app.get("/api/health")
def health() -> dict[str, Any]:
    with get_conn() as conn:
        p_count = conn.execute("SELECT COUNT(*) FROM producers").fetchone()[0]
        o_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    return {
        "status": "ok",
        "service": "LiwaLink Nexus API",
        "producers": p_count,
        "orders": o_count,
        "timestamp": _now_iso(),
    }


@app.post("/api/admin/reset-demo")
def reset_demo_data() -> dict[str, Any]:
    seed_database(db_path=get_db_path(), force=True)
    return {
        "status": "reset_complete",
        "session_id": DEMO_SESSION_VAR.get() or "default",
        "timestamp": _now_iso(),
    }


# ---------- Producers & Products ----------

@app.get("/api/producers")
def list_producers(category: str | None = None, small_only: bool = False) -> list[dict[str, Any]]:
    with get_conn() as conn:
        sql = """
            SELECT p.*,
                   COALESCE(SUM(pp.inventory_units), 0) AS total_inventory,
                   COALESCE(SUM(pp.daily_capacity_units), 0) AS total_daily_capacity,
                   COUNT(pp.id) AS sku_count
            FROM producers p
            LEFT JOIN producer_products pp ON pp.producer_id = p.id
            WHERE 1=1
        """
        params: list[Any] = []
        if category:
            sql += " AND p.category = ?"
            params.append(category)
        if small_only:
            sql += " AND p.is_small_producer = 1"
        sql += " GROUP BY p.id ORDER BY p.is_small_producer DESC, p.name_en ASC"
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
        for r in rows:
            r["heritage_tags"] = json.loads(r["heritage_tags"])
            r["is_small_producer"] = bool(r["is_small_producer"])
            r["is_family_business"] = bool(r["is_family_business"])
            r["is_available"] = bool(r["is_available"])
        return rows


@app.get("/api/producers/{producer_id}")
def get_producer_detail(producer_id: str) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM producers WHERE id = ? OR slug = ? OR qr_code_token = ?",
            (producer_id, producer_id, producer_id),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Producer not found")
        p = dict(row)
        p["heritage_tags"] = json.loads(p["heritage_tags"])
        p["is_small_producer"] = bool(p["is_small_producer"])
        p["is_family_business"] = bool(p["is_family_business"])
        p["is_available"] = bool(p["is_available"])

        listings = [
            dict(r)
            for r in conn.execute(
                """
                SELECT pp.*, pr.sku, pr.name_en, pr.name_ar, pr.category,
                       pr.description_en, pr.description_ar, pr.unit_label_en, pr.unit_label_ar,
                       pr.off_season_available, pr.image_motif
                FROM producer_products pp
                JOIN products pr ON pr.id = pp.product_id
                WHERE pp.producer_id = ?
                """,
                (p["id"],),
            ).fetchall()
        ]
        for l in listings:
            l["unit_price_aed"] = round(l["unit_price_fils"] / 100.0, 2)
            l["unit_cost_aed"] = round(l["unit_cost_fils"] / 100.0, 2)
            l["gross_margin_pct"] = (
                round(((l["unit_price_fils"] - l["unit_cost_fils"]) / l["unit_price_fils"]) * 100.0, 1)
                if l["unit_price_fils"] > 0
                else 0.0
            )
        p["products"] = listings
        return p


@app.post("/api/producers")
def onboard_producer(req: ProducerOnboardRequest) -> dict[str, Any]:
    pid = f"prod-{uuid.uuid4().hex[:8]}"
    slug = f"al-dhafra-{uuid.uuid4().hex[:6]}"
    qr_token = f"LIWA-QR-{uuid.uuid4().hex[:6].upper()}"
    now = _now_iso()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO producers (
                id, slug, name_en, name_ar, town_en, town_ar, region_zone,
                latitude, longitude, geo_provenance, data_provenance,
                category, story_en, story_ar, heritage_tags,
                is_small_producer, is_family_business, is_available,
                lead_time_days, max_total_capacity, consolidation_fee_fils,
                reliability_score, founded_year, qr_code_token, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'Liwa Core', 23.1360, 53.7880,
                      'verified_public_settlement', 'fictional_prototype_producer',
                      ?, ?, ?, ?, ?, 1, 1, ?, ?, 4200, 0.94, 2026, ?, ?)
            """,
            (
                pid, slug, req.name_en, req.name_ar, req.town_en, req.town_ar,
                req.category, req.story_en, req.story_ar, json.dumps(["New Onboarded", "Al Dhafra"]),
                1 if req.is_small_producer else 0, req.lead_time_days, req.max_total_capacity,
                qr_token, now,
            ),
        )
        conn.execute(
            """
            INSERT INTO producer_products (
                producer_id, product_id, inventory_units, daily_capacity_units,
                unit_price_fils, unit_cost_fils, min_order_qty, max_order_qty,
                lead_time_days, is_compatible
            ) VALUES (?, ?, ?, ?, ?, ?, 5, ?, ?, 1)
            """,
            (
                pid, req.initial_product_id, req.initial_inventory, req.initial_daily_capacity,
                int(round(req.initial_unit_price_aed * 100)),
                int(round(req.initial_unit_cost_aed * 100)),
                req.max_total_capacity, req.lead_time_days,
            ),
        )
        conn.execute(
            """
            INSERT INTO audit_trail (entity_type, entity_id, action, actor_role, payload_json, created_at)
            VALUES ('producer', ?, 'producer_onboarded', 'business_owner', ?, ?)
            """,
            (pid, json.dumps({"name_en": req.name_en, "town_en": req.town_en}), now),
        )
    return {"id": pid, "qr_code_token": qr_token, "status": "onboarded"}


@app.patch("/api/producers/{producer_id}/availability")
def set_producer_availability(producer_id: str, req: ProducerAvailabilityRequest) -> dict[str, Any]:
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE producers SET is_available = ? WHERE id = ?",
            (1 if req.is_available else 0, producer_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Producer not found")
    return {"producer_id": producer_id, "is_available": req.is_available}


@app.patch("/api/producers/{producer_id}/products/{product_id}")
def update_producer_inventory(producer_id: str, product_id: str, req: InventoryUpdateRequest) -> dict[str, Any]:
    with get_conn() as conn:
        cur = conn.execute(
            """
            UPDATE producer_products
            SET inventory_units = ?, daily_capacity_units = ?, lead_time_days = ?,
                unit_price_fils = ?, unit_cost_fils = ?
            WHERE producer_id = ? AND product_id = ?
            """,
            (
                req.inventory_units,
                req.daily_capacity_units,
                req.lead_time_days,
                int(round(req.unit_price_aed * 100)),
                int(round(req.unit_cost_aed * 100)),
                producer_id,
                product_id,
            ),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Producer product listing not found")
    return {"status": "updated", "producer_id": producer_id, "product_id": product_id}


@app.get("/api/products")
def list_products(category: str | None = None, off_season_only: bool = False) -> list[dict[str, Any]]:
    with get_conn() as conn:
        sql = """
            SELECT pr.*,
                   COALESCE(SUM(CASE WHEN p.is_available = 1 THEN pp.inventory_units ELSE 0 END), 0) AS total_inventory,
                   COUNT(CASE WHEN p.is_available = 1 THEN pp.id END) AS supplier_count,
                   MIN(pp.unit_price_fils) AS min_price_fils
            FROM products pr
            LEFT JOIN producer_products pp ON pp.product_id = pr.id
            LEFT JOIN producers p ON p.id = pp.producer_id
            WHERE 1=1
        """
        params: list[Any] = []
        if category:
            sql += " AND pr.category = ?"
            params.append(category)
        if off_season_only:
            sql += " AND pr.off_season_available = 1"
        sql += " GROUP BY pr.id ORDER BY pr.is_festival_featured DESC, pr.name_en ASC"
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
        for r in rows:
            r["heritage_tags"] = json.loads(r["heritage_tags"])
            r["base_price_aed"] = round(r["base_price_fils"] / 100.0, 2)
            r["min_price_aed"] = round((r["min_price_fils"] or r["base_price_fils"]) / 100.0, 2)
            r["is_festival_featured"] = bool(r["is_festival_featured"])
            r["off_season_available"] = bool(r["off_season_available"])
        return rows


# ---------- Visitor Digital Liwa Passport & QR ----------

@app.post("/api/passports")
def create_passport(req: PassportCreateRequest) -> dict[str, Any]:
    pid = f"passport-{uuid.uuid4().hex[:8]}"
    now = _now_iso()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO passports (id, visitor_alias, preferred_lang, consent_followup, consent_channel, journey_stage, created_at)
            VALUES (?, ?, ?, ?, ?, 'at_festival', ?)
            """,
            (
                pid, req.visitor_alias, req.preferred_lang,
                1 if req.consent_followup else 0,
                req.consent_channel if req.consent_followup else "none",
                now,
            ),
        )
    return get_passport(pid)


@app.get("/api/passports/{passport_id}")
def get_passport(passport_id: str) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM passports WHERE id = ?", (passport_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Passport not found")
        p = dict(row)
        p["consent_followup"] = bool(p["consent_followup"])
        stamps = [
            dict(r)
            for r in conn.execute(
                """
                SELECT ps.*, pr.name_en AS producer_name_en, pr.name_ar AS producer_name_ar,
                       pr.town_en, pr.town_ar, pr.category, pr.qr_code_token, pr.story_en, pr.story_ar,
                       (
                           SELECT pp.product_id
                           FROM producer_products pp
                           WHERE pp.producer_id = ps.producer_id AND pp.is_compatible = 1
                           ORDER BY CASE WHEN pp.lead_time_days <= 5 THEN 0 ELSE 1 END, pp.inventory_units DESC, pp.unit_price_fils ASC
                           LIMIT 1
                       ) AS primary_product_id,
                       (
                           SELECT p.name_en
                           FROM producer_products pp
                           JOIN products p ON p.id = pp.product_id
                           WHERE pp.producer_id = ps.producer_id AND pp.is_compatible = 1
                           ORDER BY CASE WHEN pp.lead_time_days <= 5 THEN 0 ELSE 1 END, pp.inventory_units DESC, pp.unit_price_fils ASC
                           LIMIT 1
                       ) AS primary_product_name_en,
                       (
                           SELECT p.name_ar
                           FROM producer_products pp
                           JOIN products p ON p.id = pp.product_id
                           WHERE pp.producer_id = ps.producer_id AND pp.is_compatible = 1
                           ORDER BY CASE WHEN pp.lead_time_days <= 5 THEN 0 ELSE 1 END, pp.inventory_units DESC, pp.unit_price_fils ASC
                           LIMIT 1
                       ) AS primary_product_name_ar,
                       (
                           SELECT ROUND(pp.unit_price_fils / 100.0, 2)
                           FROM producer_products pp
                           WHERE pp.producer_id = ps.producer_id AND pp.is_compatible = 1
                           ORDER BY CASE WHEN pp.lead_time_days <= 5 THEN 0 ELSE 1 END, pp.inventory_units DESC, pp.unit_price_fils ASC
                           LIMIT 1
                       ) AS primary_product_price_aed,
                       (
                           SELECT pp.min_order_qty
                           FROM producer_products pp
                           WHERE pp.producer_id = ps.producer_id AND pp.is_compatible = 1
                           ORDER BY CASE WHEN pp.lead_time_days <= 5 THEN 0 ELSE 1 END, pp.inventory_units DESC, pp.unit_price_fils ASC
                           LIMIT 1
                       ) AS primary_product_moq,
                       (
                           SELECT pp.lead_time_days
                           FROM producer_products pp
                           WHERE pp.producer_id = ps.producer_id AND pp.is_compatible = 1
                           ORDER BY CASE WHEN pp.lead_time_days <= 5 THEN 0 ELSE 1 END, pp.inventory_units DESC, pp.unit_price_fils ASC
                           LIMIT 1
                       ) AS primary_product_lead_time_days
                FROM passport_stamps ps
                JOIN producers pr ON pr.id = ps.producer_id
                WHERE ps.passport_id = ?
                ORDER BY ps.stamped_at DESC
                """,
                (passport_id,),
            ).fetchall()
        ]
        orders = [
            dict(r)
            for r in conn.execute(
                """
                SELECT id, order_type, season_context, is_repeat_order, status,
                       total_cost_fils, requested_units, fulfilled_units, created_at
                FROM orders
                WHERE passport_id = ?
                ORDER BY created_at DESC
                """,
                (passport_id,),
            ).fetchall()
        ]
        for o in orders:
            o["total_cost_aed"] = round(o["total_cost_fils"] / 100.0, 2)
        p["stamps"] = stamps
        p["orders"] = orders
        return p


@app.patch("/api/passports/{passport_id}/consent")
def update_passport_consent(passport_id: str, req: PassportConsentUpdate) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM passports WHERE id = ?", (passport_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Passport not found")
        stage = req.journey_stage or row["journey_stage"]
        conn.execute(
            """
            UPDATE passports
            SET consent_followup = ?, consent_channel = ?, journey_stage = ?
            WHERE id = ?
            """,
            (
                1 if req.consent_followup else 0,
                req.consent_channel if req.consent_followup else "none",
                stage,
                passport_id,
            ),
        )
    return get_passport(passport_id)


@app.post("/api/passports/{passport_id}/stamps")
def stamp_passport(passport_id: str, req: PassportStampRequest) -> dict[str, Any]:
    with get_conn() as conn:
        if not conn.execute("SELECT 1 FROM passports WHERE id = ?", (passport_id,)).fetchone():
            raise HTTPException(status_code=404, detail="Passport not found")
        producer = None
        if req.qr_code_token:
            producer = conn.execute(
                "SELECT * FROM producers WHERE qr_code_token = ?", (req.qr_code_token,)
            ).fetchone()
        elif req.producer_id:
            producer = conn.execute(
                "SELECT * FROM producers WHERE id = ?", (req.producer_id,)
            ).fetchone()
        if not producer:
            raise HTTPException(status_code=404, detail="Producer QR code not recognized")

        now = _now_iso()
        conn.execute(
            """
            INSERT INTO passport_stamps (passport_id, producer_id, scanned_via, note_en, note_ar, stamped_at)
            VALUES (?, ?, 'qr_code', ?, ?, ?)
            ON CONFLICT(passport_id, producer_id) DO UPDATE SET stamped_at = excluded.stamped_at
            """,
            (
                passport_id,
                producer["id"],
                req.note_en or f"Scanned {producer['name_en']} QR at Liwa",
                req.note_ar or f"تم مسح رمز {producer['name_ar']} في ليوا",
                now,
            ),
        )
    return get_passport(passport_id)


# ---------- Cooperative Optimization, Orders & Disruption Recovery ----------

@app.post("/api/optimize")
def preview_optimization(req: OptimizationRequest) -> dict[str, Any]:
    with get_conn() as conn:
        budget_fils = int(round(req.budget_aed * 100)) if req.budget_aed is not None else None
        return solve_cooperative_allocation(
            conn=conn,
            items=[it.model_dump() for it in req.items],
            deadline_days=req.deadline_days,
            dest_lat=req.destination_lat,
            dest_lon=req.destination_lon,
            budget_fils=budget_fils,
            max_suppliers=req.max_suppliers,
            weights=OptimizationWeights(
                cost=req.cost_weight,
                resilience=req.resilience_weight,
                fairness=req.fairness_weight,
            ),
            enforce_fairness_cap=req.enforce_fairness_cap,
            max_supplier_share=req.max_supplier_share,
            prioritize_small_liwa=req.prioritize_small_liwa,
        )


@app.post("/api/orders")
def create_order(req: CreateOrderRequest) -> dict[str, Any]:
    with get_conn() as conn:
        # Idempotency check to prevent duplicate orders
        if req.idempotency_key:
            existing = conn.execute(
                "SELECT id FROM orders WHERE idempotency_key = ?",
                (req.idempotency_key,),
            ).fetchone()
            if existing:
                return get_order_detail(existing["id"])

        budget_fils = int(round(req.budget_aed * 100)) if req.budget_aed is not None else None

        # If visitor chose a single preferred producer (e.g. post-festival repeat order from Passport),
        # restrict candidates to that producer when feasible; otherwise run full cooperative MILP.
        excluded: set[str] | None = None
        if req.preferred_producer_id:
            all_pids = {
                r["id"] for r in conn.execute("SELECT id FROM producers").fetchall()
            }
            if req.preferred_producer_id in all_pids:
                excluded = all_pids - {req.preferred_producer_id}

        plan = solve_cooperative_allocation(
            conn=conn,
            items=[it.model_dump() for it in req.items],
            deadline_days=req.deadline_days,
            dest_lat=req.destination_lat,
            dest_lon=req.destination_lon,
            budget_fils=budget_fils,
            max_suppliers=1 if req.preferred_producer_id else req.max_suppliers,
            weights=OptimizationWeights(
                cost=req.cost_weight,
                resilience=req.resilience_weight,
                fairness=req.fairness_weight,
            ),
            enforce_fairness_cap=False if req.preferred_producer_id else req.enforce_fairness_cap,
            max_supplier_share=req.max_supplier_share,
            prioritize_small_liwa=req.prioritize_small_liwa,
            excluded_producer_ids=excluded,
        )

        order_id = f"ord-{uuid.uuid4().hex[:8]}"
        now = _now_iso()
        s = plan["summary"]
        if int(s["requested_units"]) > 0 and int(s["fulfilled_units"]) == 0:
            raise HTTPException(
                status_code=400,
                detail="Order could not be fulfilled: no matching available producer capacity for the requested item(s).",
            )
        status = "confirmed" if req.auto_confirm else "pending_approval"

        conn.execute(
            """
            INSERT INTO orders (
                id, idempotency_key, order_type, buyer_name, buyer_segment, passport_id,
                season_context, is_repeat_order, is_simulated, destination_town,
                destination_lat, destination_lon, deadline_days, budget_fils, status,
                total_procurement_fils, total_logistics_fils, total_cost_fils,
                requested_units, fulfilled_units, unmet_units,
                weights_json, solver_metadata_json, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_id, req.idempotency_key, req.order_type, req.buyer_name, req.buyer_segment,
                req.passport_id, req.season_context, 1 if req.is_repeat_order else 0,
                req.destination_town, req.destination_lat, req.destination_lon,
                req.deadline_days, budget_fils, status,
                int(s["total_procurement_fils"]), int(s["total_logistics_fils"]), int(s["total_cost_fils"]),
                int(s["requested_units"]), int(s["fulfilled_units"]), int(s["unmet_units"]),
                json.dumps(plan["solver"]["weights"]), json.dumps(plan["solver"]), now, now,
            ),
        )
        for it in req.items:
            conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity) VALUES (?, ?, ?)",
                (order_id, it.product_id, it.quantity),
            )
        for a in plan["allocations"]:
            conn.execute(
                """
                INSERT INTO order_allocations (
                    order_id, plan_version, producer_id, product_id, allocated_units,
                    unit_price_fils, procurement_cost_fils, estimated_distance_km,
                    logistics_cost_fils, is_preserved, status
                ) VALUES (?, 1, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (
                    order_id, a["producer_id"], a["product_id"], int(a["allocated_units"]),
                    int(a["unit_price_fils"]), int(a["procurement_cost_fils"]),
                    float(a["estimated_distance_km"]), int(a["logistics_cost_fils"]),
                    "confirmed" if req.auto_confirm else "proposed",
                ),
            )
        conn.execute(
            """
            INSERT INTO audit_trail (entity_type, entity_id, action, actor_role, payload_json, created_at)
            VALUES ('order', ?, 'order_created', ?, ?, ?)
            """,
            (order_id, req.buyer_segment, json.dumps({"status": status, "requested_units": s["requested_units"], "total_cost_aed": s["total_cost_aed"]}), now),
        )

    detail = get_order_detail(order_id)
    detail["optimization"] = plan
    return detail


@app.get("/api/orders")
def list_orders(limit: int = Query(default=25, ge=1, le=100)) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM orders ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        ]
        for r in rows:
            r["total_cost_aed"] = round(r["total_cost_fils"] / 100.0, 2)
            r["total_procurement_aed"] = round(r["total_procurement_fils"] / 100.0, 2)
            r["total_logistics_aed"] = round(r["total_logistics_fils"] / 100.0, 2)
            r["is_repeat_order"] = bool(r["is_repeat_order"])
            r["is_simulated"] = bool(r["is_simulated"])
            r["allocations_count"] = conn.execute(
                "SELECT COUNT(*) FROM order_allocations WHERE order_id = ? AND status != 'superseded'",
                (r["id"],),
            ).fetchone()[0]
        return rows


@app.get("/api/orders/{order_id}")
def get_order_detail(order_id: str) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Order not found")
        o = dict(row)
        o["total_cost_aed"] = round(o["total_cost_fils"] / 100.0, 2)
        o["total_procurement_aed"] = round(o["total_procurement_fils"] / 100.0, 2)
        o["total_logistics_aed"] = round(o["total_logistics_fils"] / 100.0, 2)
        o["weights"] = json.loads(o["weights_json"] or "{}")
        o["solver_metadata"] = json.loads(o["solver_metadata_json"] or "{}")

        o["items"] = [
            dict(r)
            for r in conn.execute(
                """
                SELECT oi.*, pr.name_en, pr.name_ar
                FROM order_items oi JOIN products pr ON pr.id = oi.product_id
                WHERE oi.order_id = ?
                """,
                (order_id,),
            ).fetchall()
        ]
        o["allocations"] = [
            dict(r)
            for r in conn.execute(
                """
                SELECT oa.*, p.name_en AS producer_name_en, p.name_ar AS producer_name_ar,
                       p.town_en, p.town_ar, p.is_small_producer,
                       pr.name_en AS product_name_en, pr.name_ar AS product_name_ar
                FROM order_allocations oa
                JOIN producers p ON p.id = oa.producer_id
                JOIN products pr ON pr.id = oa.product_id
                WHERE oa.order_id = ? AND oa.status != 'superseded'
                ORDER BY oa.allocated_units DESC
                """,
                (order_id,),
            ).fetchall()
        ]
        for a in o["allocations"]:
            a["unit_price_aed"] = round(a["unit_price_fils"] / 100.0, 2)
            a["procurement_cost_aed"] = round(a["procurement_cost_fils"] / 100.0, 2)

        o["disruptions"] = [
            dict(r)
            for r in conn.execute(
                "SELECT id, unavailable_producer_id, reason, affected_units, cost_delta_fils, fulfilment_delta_units, approval_status, created_at, resolved_at FROM disruption_events WHERE order_id = ? ORDER BY created_at DESC",
                (order_id,),
            ).fetchall()
        ]
        o["audit_trail"] = [
            dict(r)
            for r in conn.execute(
                """
                SELECT * FROM audit_trail
                WHERE (entity_type = 'order' AND entity_id = ?)
                   OR (entity_type = 'disruption_event' AND payload_json LIKE ?)
                ORDER BY id DESC LIMIT 20
                """,
                (order_id, f"%{order_id}%"),
            ).fetchall()
        ]
        return o


@app.post("/api/orders/{order_id}/confirm")
def confirm_order(order_id: str) -> dict[str, Any]:
    now = _now_iso()
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Order not found")
        conn.execute("UPDATE orders SET status = 'confirmed', updated_at = ? WHERE id = ?", (now, order_id))
        conn.execute(
            "UPDATE order_allocations SET status = 'confirmed' WHERE order_id = ? AND status = 'proposed'",
            (order_id,),
        )
        conn.execute(
            """
            INSERT INTO audit_trail (entity_type, entity_id, action, actor_role, payload_json, created_at)
            VALUES ('order', ?, 'order_confirmed', 'user', ?, ?)
            """,
            (order_id, json.dumps({"confirmed_at": now}), now),
        )
    return get_order_detail(order_id)


@app.post("/api/orders/{order_id}/disrupt")
def trigger_disruption(order_id: str, req: DisruptionRequest) -> dict[str, Any]:
    with get_conn() as conn:
        try:
            return simulate_disruption_for_order(
                conn=conn,
                order_id=order_id,
                unavailable_producer_id=req.unavailable_producer_id,
                reason=req.reason,
                mark_producer_unavailable_in_db=req.mark_producer_unavailable,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/disruptions/{disruption_id}/approve")
def resolve_disruption(disruption_id: str, req: DisruptionApprovalRequest) -> dict[str, Any]:
    with get_conn() as conn:
        try:
            return approve_disruption_recovery(
                conn=conn,
                disruption_id=disruption_id,
                approved=req.approved,
                actor_role=req.actor_role,
            )
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc


# ---------- Business Copilot Dashboard ----------

@app.get("/api/business/{producer_id}/dashboard")
def business_dashboard(producer_id: str) -> dict[str, Any]:
    with get_conn() as conn:
        prod = conn.execute("SELECT * FROM producers WHERE id = ?", (producer_id,)).fetchone()
        if not prod:
            raise HTTPException(status_code=404, detail="Producer not found")
        p = dict(prod)
        p["heritage_tags"] = json.loads(p["heritage_tags"])
        p["is_available"] = bool(p["is_available"])
        p["is_small_producer"] = bool(p["is_small_producer"])

        listings = [
            dict(r)
            for r in conn.execute(
                """
                SELECT pp.*, pr.sku, pr.name_en, pr.name_ar, pr.category
                FROM producer_products pp
                JOIN products pr ON pr.id = pp.product_id
                WHERE pp.producer_id = ?
                """,
                (producer_id,),
            ).fetchall()
        ]
        cost_map = {l["product_id"]: int(l["unit_cost_fils"]) for l in listings}
        for l in listings:
            l["unit_price_aed"] = round(l["unit_price_fils"] / 100.0, 2)
            l["unit_cost_aed"] = round(l["unit_cost_fils"] / 100.0, 2)
            l["gross_margin_aed"] = round((l["unit_price_fils"] - l["unit_cost_fils"]) / 100.0, 2)
            l["gross_margin_pct"] = (
                round(((l["unit_price_fils"] - l["unit_cost_fils"]) / l["unit_price_fils"]) * 100.0, 1)
                if l["unit_price_fils"] > 0
                else 0.0
            )

        incoming = [
            dict(r)
            for r in conn.execute(
                """
                SELECT oa.*, o.buyer_name, o.order_type, o.season_context, o.is_repeat_order,
                       o.status AS order_status, o.deadline_days, o.created_at,
                       pr.name_en AS product_name_en, pr.name_ar AS product_name_ar
                FROM order_allocations oa
                JOIN orders o ON o.id = oa.order_id
                JOIN products pr ON pr.id = oa.product_id
                WHERE oa.producer_id = ? AND oa.status != 'superseded'
                ORDER BY o.created_at DESC
                """,
                (producer_id,),
            ).fetchall()
        ]
        for inc in incoming:
            inc["procurement_cost_aed"] = round(inc["procurement_cost_fils"] / 100.0, 2)

        rev_fils = sum(int(i["procurement_cost_fils"]) for i in incoming)
        cogs_fils = sum(int(i["allocated_units"]) * cost_map.get(i["product_id"], 0) for i in incoming)
        margin_fils = rev_fils - cogs_fils
        repeat_count = sum(1 for i in incoming if i["is_repeat_order"])
        coop_count = sum(1 for i in incoming if i["order_type"] == "cooperative_commercial")

        # Forecast primary product for this producer (fallback to platform date box if not in sales history)
        primary_prod = listings[0]["product_id"] if listings else "prod-sku-date-box"
        try:
            forecast = run_demand_forecast(conn, product_id=primary_prod, producer_id=producer_id, horizon_days=14)
        except ValueError:
            forecast = run_demand_forecast(conn, product_id="prod-sku-date-box", producer_id=None, horizon_days=14)

        # Actionable next recommendations (clear, concise, non-overwhelming)
        actions: list[dict[str, Any]] = []
        outlook = forecast["inventory_outlook"]
        if outlook["stockout_risk_level"] in ("high", "medium"):
            actions.append({
                "priority": "high",
                "title_en": f"Prepare +{max(10, int(outlook['total_expected_demand'] - outlook['starting_inventory']))} units before peak demand",
                "title_ar": f"جهّز +{max(10, int(outlook['total_expected_demand'] - outlook['starting_inventory']))} وحدة قبل ذروة الطلب",
                "detail_en": f"14-day forecast projects {outlook['total_expected_demand']} units vs {outlook['starting_inventory']} in stock ({outlook['stockout_days']} stockout risk days).",
                "detail_ar": f"توقعات ١٤ يوماً تشير إلى {outlook['total_expected_demand']} وحدة مقابل مخزون {outlook['starting_inventory']} وحدة.",
            })
        actions.append({
            "priority": "medium",
            "title_en": "Keep cooperative capacity updated for hotel & corporate tenders",
            "title_ar": "حدّث الطاقة الإنتاجية للطلبات التعاونية للفنادق والشركات",
            "detail_en": f"Your farm is eligible for multi-producer corporate date orders (current margin: {round((margin_fils/rev_fils)*100,1) if rev_fils else listings[0]['gross_margin_pct'] if listings else 40.0}%).",
            "detail_ar": "مزرعتك مؤهلة للمشاركة في الطلبات التعاونية الكبرى للشركات والفنادق.",
        })
        actions.append({
            "priority": "normal",
            "title_en": "Display your Liwa Passport QR card at festival & farm visits",
            "title_ar": "اعرض بطاقة QR الخاصة بجواز ليوا للزوار",
            "detail_en": f"QR Token {p['qr_code_token']} lets visitors save your business and reorder after leaving Al Dhafra.",
            "detail_ar": f"رمز {p['qr_code_token']} يتيح للزوار حفظ نشاطك وإعادة الطلب بعد مغادرة الظفرة.",
        })

        stamps_count = conn.execute(
            "SELECT COUNT(*) FROM passport_stamps WHERE producer_id = ?", (producer_id,)
        ).fetchone()[0]

        return {
            "producer": p,
            "kpis": {
                "recorded_revenue_aed": round(rev_fils / 100.0, 2),
                "recorded_cogs_aed": round(cogs_fils / 100.0, 2),
                "recorded_gross_margin_aed": round(margin_fils / 100.0, 2),
                "gross_margin_pct": round((margin_fils / rev_fils) * 100.0, 1) if rev_fils > 0 else (listings[0]["gross_margin_pct"] if listings else 0.0),
                "incoming_orders_count": len(incoming),
                "cooperative_orders_count": coop_count,
                "repeat_orders_count": repeat_count,
                "passport_saves_count": int(stamps_count),
                "stockout_risk_level": outlook["stockout_risk_level"],
            },
            "inventory": listings,
            "incoming_orders": incoming,
            "forecast": forecast,
            "next_actions": actions,
        }


# ---------- Forecasting, Recommendations, Impact, Digital Twin, Research, Agent ----------

@app.get("/api/forecast")
def get_forecast(
    product_id: str = "prod-sku-date-box",
    producer_id: str | None = None,
    horizon_days: int = Query(default=14, ge=3, le=30),
    festival_multiplier: float = Query(default=1.0, ge=0.5, le=2.5),
    repeat_lift_pct: float = Query(default=0.0, ge=-30.0, le=100.0),
    daily_capacity_override: int | None = Query(default=None, ge=0, le=500),
) -> dict[str, Any]:
    with get_conn() as conn:
        try:
            return run_demand_forecast(
                conn=conn,
                product_id=product_id,
                producer_id=producer_id,
                horizon_days=horizon_days,
                scenario_festival_multiplier=festival_multiplier,
                scenario_repeat_lift_pct=repeat_lift_pct,
                scenario_daily_capacity_override=daily_capacity_override,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/recommendations")
def recommendations_endpoint(
    query: str = "",
    passport_id: str | None = None,
    budget_aed: float | None = None,
    max_lead_time_days: int | None = None,
    category: str | None = None,
    region: str | None = None,
    season_context: str = "post_festival",
    limit: int = Query(default=6, ge=1, le=12),
) -> dict[str, Any]:
    with get_conn() as conn:
        return get_recommendations(
            conn=conn,
            query=query,
            passport_id=passport_id,
            budget_aed=budget_aed,
            max_lead_time_days=max_lead_time_days,
            preferred_category=category,
            preferred_region=region,
            season_context=season_context,
            limit=limit,
        )


@app.get("/api/impact")
def impact_endpoint() -> dict[str, Any]:
    with get_conn() as conn:
        return get_community_impact(conn)


@app.get("/api/digital-twin")
def digital_twin_endpoint() -> dict[str, Any]:
    with get_conn() as conn:
        return get_digital_twin_geojson(conn)


@app.get("/api/research/validation")
def research_validation() -> dict[str, Any]:
    """Live reproducible research & MSc-level validation benchmark (zero fabricated metrics)."""
    with get_conn() as conn:
        # Run 3 live reproducible MILP trade-off points (Cost-focused, Balanced, Fairness-focused)
        scenarios = [
            ("Cost-Focused", OptimizationWeights(cost=0.80, resilience=0.10, fairness=0.10), False),
            ("Balanced Cooperative", OptimizationWeights(cost=0.35, resilience=0.30, fairness=0.35), True),
            ("Fairness & Resilience Priority", OptimizationWeights(cost=0.15, resilience=0.35, fairness=0.50), True),
        ]
        tradeoffs = []
        balanced_full = None
        for name, w, prio in scenarios:
            res = solve_cooperative_allocation(
                conn=conn,
                items=[{"product_id": "prod-sku-date-box", "quantity": 200}],
                deadline_days=5,
                weights=w,
                prioritize_small_liwa=prio,
            )
            if name == "Balanced Cooperative":
                balanced_full = res
            tradeoffs.append({
                "scenario": name,
                "weights": res["solver"]["weights"],
                "status": res["solver"]["status"],
                "runtime_ms": res["solver"]["runtime_ms"],
                "constraint_violations": res["solver"]["constraint_violations_count"],
                "summary": res["summary"],
            })

        forecast_eval = run_demand_forecast(conn, product_id="prod-sku-date-box", horizon_days=14)

        return {
            "optimization_formulation": balanced_full["solver"]["formulation"] if balanced_full else {},
            "fairness_cost_tradeoffs": tradeoffs,
            "baseline_comparison": balanced_full["baselines"] if balanced_full else [],
            "forecasting_validation": {
                "data_provenance": forecast_eval["data_provenance"],
                "evaluation": forecast_eval["evaluation"],
                "feature_importance": forecast_eval["feature_importance"],
            },
            "limitations_and_pending": [
                "Producer capacities, prices, and 180-day sales series are synthetic prototype datasets; real Al Dhafra field data calibration is pending.",
                "Logistics costs use Haversine straight-line distance estimates; road-network routing (OSRM/Valhalla) is planned for Final Submission (Dec 19).",
                "Recommendation personalization accuracy requires live visitor click/order evaluation (marked pending; not claimed).",
                "External real-user testing sessions with 2+ non-team testers are scheduled using the Milestone 3 testing protocol.",
            ],
        }


@app.post("/api/agent/chat")
def agent_chat(req: AgentChatRequest) -> dict[str, Any]:
    with get_conn() as conn:
        return run_nexus_agent(
            conn=conn,
            message=req.message,
            lang=req.lang,
            role=req.role,
            producer_id=req.producer_id,
        )


@app.get("/api/agent/tools")
def list_agent_tools() -> list[dict[str, Any]]:
    return TOOL_REGISTRY


class CompileOpportunityRequest(BaseModel):
    items: list[OrderItemInput] = Field(..., min_length=1, max_length=10)
    deadline_days: int = Field(default=5, ge=1, le=30)
    budget_aed: float | None = Field(default=None, gt=0)
    enforce_hard_budget: bool = True
    destination_lat: float = 24.4539
    destination_lon: float = 54.3773
    require_small_producer: bool = False
    min_quality_tier: str | None = None
    respect_existing_commitments: bool = True
    excluded_producer_ids: list[str] | None = None


@app.post("/api/opportunities/compile")
def compile_regional_opportunity(req: CompileOpportunityRequest) -> dict[str, Any]:
    from app.opportunity_compiler import compile_opportunity

    with get_conn() as conn:
        return compile_opportunity(
            conn=conn,
            items=[it.model_dump() for it in req.items],
            deadline_days=req.deadline_days,
            budget_aed=req.budget_aed,
            enforce_hard_budget=req.enforce_hard_budget,
            dest_lat=req.destination_lat,
            dest_lon=req.destination_lon,
            require_small_producer=req.require_small_producer,
            min_quality_tier=req.min_quality_tier,
            excluded_producer_ids=set(req.excluded_producer_ids) if req.excluded_producer_ids else None,
            respect_existing_commitments=req.respect_existing_commitments,
        )
