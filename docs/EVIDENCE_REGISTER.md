# LiwaLink Nexus — Master Evidence Register

**Repository:** `https://github.com/MohammedZaidO/LiwaLink-Nexus` (Public, MIT License)  
**Fresh Audit Date:** 19 December 2026  
**Team:** The Elites — Tatweer Hackathon Edition 2 (Community Track)

---

## 1. Verified Release & Deployment Artifacts (Frozen Baseline)

| Artifact | Verified Reference / URL | Audit Status (2026-12-19) |
|---|---|---|
| **Frozen Software Baseline Commit** | `a935279f07a7aa59577821ee255c330a89fbc802` (PR #4 merged) | Verified intact |
| **Verified Public Release Tag** | `v1.1.0-public-vercel-verified` → `a935279` | Verified intact |
| **Full-Stack Fallback Tag** | `v1.0.0-milestone3-fullstack` → `ac5b8d4d5025414ffe4f2e4576da24a1a40ef43f` | Verified intact (`backend/` preserved) |
| **Latest Approved Docs Merge on `main`** | `8790509` (PR #5 merged, docs commit `f30f46a`) | Verified intact |
| **Live Public Deployment (No Login)** | `https://liwa-link-nexus.vercel.app/` | Verified live (`HTTP 200`; cold `2.13s`, warm `134–161ms`) |
| **Official 1080p Narrated Demo Video** | `https://youtu.be/VkwoJ_pDQF4` (`5m 05s`, burned captions + SRT) | Verified reachable (`HTTP 303` YouTube redirect) |
| **Open-Source License** | `LICENSE` (MIT) | Verified present |
| **Secrets & Credentials Scan** | Tracked repo grep (`sk-`, `ghp_`, `AKIA`, private keys, tokens) | `SECRET_SCAN_CLEAN` |

---

## 2. Fresh Software & Live Deployment Audit (2026-12-19)

| Check | Result | Exact Evidence |
|---|---|---|
| **Automated Backend Suite (`pytest -v`)** | **8 / 8 Passed** (`2.35s`) | `backend/tests/test_core.py` on `main` |
| **Live Public Health & Security Headers** | **Pass (`HTTP 200`)** | `10` synthetic producers, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin` |
| **Live Producer Availability & Repeat Order** | **Pass (`HTTP 200`)** | `PATCH /api/producers/prod-mirfa-spices/availability` (`200`); Al Mirfa stamp + repeat order `prod-sku-gahwa`, `5` units, `AED 319.25` |
| **Live 200-Box Cooperative MILP** | **Pass (`HTTP 200`, `133.9ms`)** | `OPTIMAL`, `200/200` fulfilled, `AED 9,247.22`, `over_budget` (`-AED 747.22`), `HHI 0.202`, **`0` constraint violations** *(note: applies to this verified scenario; does not claim universal optimality across arbitrary untested inputs)* |
| **Live Disruption Recovery & Human Approval** | **Pass (`HTTP 200`)** | `pending_approval` → approved; cost delta `-AED 241.63`, small-producer delta `-1` |
| **Live Copilot, Forecast, Twin, Arabic AI** | **Pass (`HTTP 200`)** | 14-day forecast, Digital Twin, Impact, Research Validation, Business Dashboard, Arabic AI (`lang=ar`, `4` tool executions) |
| **Live Browser Responsive Matrix (30 checks)** | **29 / 30 Pass (`0` page errors)** | `0px` overflow across `375px, 390px, 768px, 1440px` EN & AR and `320px` AR; **1 known low-severity issue reproduced:** `16px` horizontal overflow on EN Business Copilot producer `<select>` at `320px` only (fix ready on experimental branch) |

---

## 3. Stakeholder, Scientific & Commercial Documentation Index

| Document | Provenance Classification | Purpose |
|---|---|---|
| `docs/STAKEHOLDER_ACKNOWLEDGEMENTS.md` | **Genuine Practitioner Written Statements (Self-Reported)** | Verbatim written feedback, future support statements, and publication consent from Ubaid ur Rahman (`LL-001`) and Abdullah bin Khalid (`LL-002`) |
| `docs/EXTERNAL_USER_TESTING.md` | **Genuine Qualitative Impressions + Unfilled Timed Templates** | Preserves earlier qualitative impressions separately from written statements; zero fabricated timed sessions |
| `docs/STAKEHOLDER_REQUIREMENTS_TRACEABILITY.md` | **Engineering Traceability** | Maps stakeholder themes to verified `v1.1.0` capabilities vs proposed improvements |
| `docs/OPTIMIZATION_BENCHMARK_REPORT.md` | **Synthetic Reproducible Benchmark (`seed=42`)** | Verified baseline 5-scenario MILP benchmark |
| `docs/FORECAST_EVALUATION_REPORT.md` | **Synthetic Chronological Holdout (`seed=42`)** | 80/20 demand forecast evaluation with explicit synthetic-data caveat |
| `docs/ECONOMIC_IMPACT_EVALUATION.md` | **Synthetic Reproducible Benchmark + Experimental Compiler** | 12 economic features, Cooperative Opportunity Uplift KPI, 5-baseline A–E comparison, 7 disruption stress tests |
| `docs/COMMERCIAL_FEASIBILITY.md` | **Illustrative Financial Modeling (AED)** | Transparent unit economics and break-even scenarios (strictly separated from actuals; zero revenue claimed) |
| `docs/PILOT_ADOPTION_PLAN.md` | **Proposed Field Strategy** | 30/60/90-day Al Dhafra pilot plan and KPIs (zero invented pilot contracts) |
| `docs/FINAL_COMPETITION_VIDEO_PACKAGE.md` | **Presentation Production Package** | ~3-minute competition script, storyboard, recording guide, SRT, and text-based stakeholder cards |
| `docs/FINAL_SUBMISSION.md` | **Final Portal Submission Text** | Verified <2,000-character project description and exact competition links |
