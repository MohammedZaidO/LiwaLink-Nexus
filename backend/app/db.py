"""SQLite persistence layer for LiwaLink Nexus.

Uses integer minor currency units (fils; 100 fils = 1 AED) for all monetary
fields, WAL journaling for concurrency, and idempotency keys to prevent
duplicate order creation.
"""

from __future__ import annotations

import os
import re
import sqlite3
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Iterator

_IS_VERCEL = os.environ.get("VERCEL") == "1"
_DATA_ROOT = Path("/tmp/liwalink_data") if _IS_VERCEL else (Path(__file__).resolve().parent.parent / "data")
DEFAULT_DB_PATH = _DATA_ROOT / "liwalink_nexus.db"
SESSIONS_DIR = _DATA_ROOT / "sessions"
MAX_DEMO_SESSIONS = 40 if _IS_VERCEL else 50
_SESSION_RE = re.compile(r"^[a-zA-Z0-9_-]{4,40}$")

DEMO_SESSION_VAR: ContextVar[str | None] = ContextVar("demo_session_id", default=None)


def sanitize_session_id(raw: str | None) -> str | None:
    if not raw:
        return None
    s = raw.strip()
    return s if _SESSION_RE.match(s) else None


def _prune_old_sessions(keep_name: str) -> None:
    if not SESSIONS_DIR.exists():
        return
    dbs = sorted(SESSIONS_DIR.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True)
    for stale in dbs[MAX_DEMO_SESSIONS:]:
        if stale.name == keep_name:
            continue
        for suffix in ("", "-wal", "-shm"):
            target = stale.parent / f"{stale.name}{suffix}"
            try:
                target.unlink(missing_ok=True)
            except OSError:
                pass


def get_db_path() -> Path:
    env_path = os.environ.get("LIWALINK_DB_PATH")
    if env_path:
        path = Path(env_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path
    sid = DEMO_SESSION_VAR.get()
    if sid:
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        path = SESSIONS_DIR / f"{sid}.db"
        if not path.exists():
            _prune_old_sessions(path.name)
        return path
    DEFAULT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return DEFAULT_DB_PATH


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or get_db_path()
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def get_conn(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS producers (
    id TEXT PRIMARY KEY,
    slug TEXT UNIQUE NOT NULL,
    name_en TEXT NOT NULL,
    name_ar TEXT NOT NULL,
    town_en TEXT NOT NULL,
    town_ar TEXT NOT NULL,
    region_zone TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    geo_provenance TEXT NOT NULL,
    data_provenance TEXT NOT NULL,
    category TEXT NOT NULL,
    story_en TEXT NOT NULL,
    story_ar TEXT NOT NULL,
    heritage_tags TEXT NOT NULL,
    is_small_producer INTEGER NOT NULL DEFAULT 1,
    is_family_business INTEGER NOT NULL DEFAULT 1,
    is_available INTEGER NOT NULL DEFAULT 1,
    lead_time_days INTEGER NOT NULL DEFAULT 3,
    max_total_capacity INTEGER NOT NULL DEFAULT 100,
    consolidation_fee_fils INTEGER NOT NULL DEFAULT 4500,
    reliability_score REAL NOT NULL DEFAULT 0.94,
    founded_year INTEGER NOT NULL DEFAULT 2016,
    qr_code_token TEXT UNIQUE NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id TEXT PRIMARY KEY,
    sku TEXT UNIQUE NOT NULL,
    name_en TEXT NOT NULL,
    name_ar TEXT NOT NULL,
    category TEXT NOT NULL,
    description_en TEXT NOT NULL,
    description_ar TEXT NOT NULL,
    unit_label_en TEXT NOT NULL,
    unit_label_ar TEXT NOT NULL,
    base_price_fils INTEGER NOT NULL,
    base_cost_fils INTEGER NOT NULL,
    is_festival_featured INTEGER NOT NULL DEFAULT 1,
    off_season_available INTEGER NOT NULL DEFAULT 1,
    heritage_tags TEXT NOT NULL,
    image_motif TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS producer_products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    producer_id TEXT NOT NULL REFERENCES producers(id) ON DELETE CASCADE,
    product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    inventory_units INTEGER NOT NULL DEFAULT 0,
    daily_capacity_units INTEGER NOT NULL DEFAULT 10,
    unit_price_fils INTEGER NOT NULL,
    unit_cost_fils INTEGER NOT NULL,
    min_order_qty INTEGER NOT NULL DEFAULT 1,
    max_order_qty INTEGER NOT NULL DEFAULT 200,
    lead_time_days INTEGER NOT NULL DEFAULT 3,
    is_compatible INTEGER NOT NULL DEFAULT 1,
    UNIQUE(producer_id, product_id)
);

CREATE TABLE IF NOT EXISTS passports (
    id TEXT PRIMARY KEY,
    visitor_alias TEXT NOT NULL,
    preferred_lang TEXT NOT NULL DEFAULT 'en',
    consent_followup INTEGER NOT NULL DEFAULT 0,
    consent_channel TEXT NOT NULL DEFAULT 'none',
    journey_stage TEXT NOT NULL DEFAULT 'at_festival',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS passport_stamps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    passport_id TEXT NOT NULL REFERENCES passports(id) ON DELETE CASCADE,
    producer_id TEXT NOT NULL REFERENCES producers(id) ON DELETE CASCADE,
    scanned_via TEXT NOT NULL DEFAULT 'qr_code',
    note_en TEXT NOT NULL DEFAULT '',
    note_ar TEXT NOT NULL DEFAULT '',
    stamped_at TEXT NOT NULL,
    UNIQUE(passport_id, producer_id)
);

CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    idempotency_key TEXT UNIQUE,
    order_type TEXT NOT NULL,
    buyer_name TEXT NOT NULL,
    buyer_segment TEXT NOT NULL,
    passport_id TEXT REFERENCES passports(id),
    season_context TEXT NOT NULL DEFAULT 'festival',
    is_repeat_order INTEGER NOT NULL DEFAULT 0,
    is_simulated INTEGER NOT NULL DEFAULT 1,
    destination_town TEXT NOT NULL DEFAULT 'Abu Dhabi City',
    destination_lat REAL NOT NULL DEFAULT 24.4539,
    destination_lon REAL NOT NULL DEFAULT 54.3773,
    deadline_days INTEGER NOT NULL DEFAULT 5,
    budget_fils INTEGER,
    status TEXT NOT NULL DEFAULT 'pending_approval',
    total_procurement_fils INTEGER NOT NULL DEFAULT 0,
    total_logistics_fils INTEGER NOT NULL DEFAULT 0,
    total_cost_fils INTEGER NOT NULL DEFAULT 0,
    requested_units INTEGER NOT NULL DEFAULT 0,
    fulfilled_units INTEGER NOT NULL DEFAULT 0,
    unmet_units INTEGER NOT NULL DEFAULT 0,
    weights_json TEXT NOT NULL DEFAULT '{}',
    solver_metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id TEXT NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS order_allocations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id TEXT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    plan_version INTEGER NOT NULL DEFAULT 1,
    producer_id TEXT NOT NULL REFERENCES producers(id),
    product_id TEXT NOT NULL REFERENCES products(id),
    allocated_units INTEGER NOT NULL,
    unit_price_fils INTEGER NOT NULL,
    procurement_cost_fils INTEGER NOT NULL,
    estimated_distance_km REAL NOT NULL,
    logistics_cost_fils INTEGER NOT NULL,
    is_preserved INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'proposed'
);

CREATE TABLE IF NOT EXISTS disruption_events (
    id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    unavailable_producer_id TEXT NOT NULL REFERENCES producers(id),
    reason TEXT NOT NULL,
    affected_units INTEGER NOT NULL,
    original_plan_json TEXT NOT NULL,
    revised_plan_json TEXT NOT NULL,
    cost_delta_fils INTEGER NOT NULL,
    fulfilment_delta_units INTEGER NOT NULL,
    approval_status TEXT NOT NULL DEFAULT 'pending_approval',
    created_at TEXT NOT NULL,
    resolved_at TEXT
);

CREATE TABLE IF NOT EXISTS audit_trail (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    action TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_sales_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_date TEXT NOT NULL,
    product_id TEXT NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    producer_id TEXT NOT NULL REFERENCES producers(id) ON DELETE CASCADE,
    units_sold INTEGER NOT NULL,
    revenue_fils INTEGER NOT NULL,
    is_festival_period INTEGER NOT NULL DEFAULT 0,
    repeat_customer_units INTEGER NOT NULL DEFAULT 0,
    is_synthetic INTEGER NOT NULL DEFAULT 1,
    UNIQUE(sale_date, product_id, producer_id)
);
"""


def init_db(db_path: Path | None = None) -> None:
    with get_conn(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
