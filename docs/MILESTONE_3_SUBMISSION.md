# LiwaLink Nexus — Milestone 3 Submission Package

**Competition:** Tatweer Hackathon Edition 2 — Track 2: Community (*"From visitors to opportunity"*)  
**Team:** The Elites  
**Product:** LiwaLink Nexus (*"Beyond the festival. Beyond the season."*)  
**Milestone 3 Date:** December 15, 2026  

---

## 1. Architecture Diagram

```mermaid
flowchart TB
    subgraph Frontend["Next.js 15 + TypeScript + Tailwind (EN & Arabic RTL)"]
        A[Discover Liwa<br/>QR Passport + Repeat Orders + Explainable Recs]
        B[Nexus Business Copilot<br/>Inventory + Margins + Forecasts + Onboarding]
        C[Regional Command Center<br/>MILP Optimizer + Disruption + MapLibre Twin + Impact + Research]
        D[Nexus Intelligence Drawer<br/>Bilingual 12-Tool AI Assistant]
    end

    subgraph Backend["FastAPI + Pydantic + SQLite (Integer Fils Currency)"]
        E[OR-Tools CBC MILP Solver<br/>Multi-Objective Cooperative Allocation]
        F[Disruption Recovery Engine<br/>Preserved Allocations + Audit Trail + Approval Gate]
        G[Scikit-learn Forecasting<br/>Chronological 80/20 GBR + P10/P90 vs Baselines]
        H[Hybrid Recommendations<br/>TF-IDF Cosine + Deterministic Fallback]
        I[Community Impact & Digital Twin<br/>HHI, Gini, GeoJSON, KPI Formula Registry]
    end

    A & B & C & D -->|/api/* proxy| Backend
    E & F & G & H & I --> DB[(SQLite WAL DB<br/>Idempotent Orders + Audit Trail)]
```

---

## 2. Data Provenance & Transparency

| Dataset | Provenance Status | Details & Assumptions |
| --- | --- | --- |
| Al Dhafra settlement coordinates (Mezaira'a, Arada, Hameem, Mahdar Bin Usayyan, Shah, Madinat Zayed, Al Mirfa, Ghayathi) | **Verified public geographic references** | Public settlement coordinates in Al Dhafra Region, Abu Dhabi Emirate, UAE. |
| 10 local producers, product inventories, daily capacities, unit prices, unit costs | **Fictional prototype records** | Clearly labeled `fictional_prototype_producer`. Modeled to reflect Al Dhafra date farms, productive families (Talli, Al Sadu, Khoos), desert apiary, coastal gahwa, and off-season youth-led experiences. |
| 180-day daily sales history | **Synthetic dataset** (`is_synthetic=1`, seed `42`) | Generated with UAE weekend peaks (Fri/Sat), July & December Liwa festival multipliers, seasonal wave, and post-festival repeat-customer share. Evaluation metrics validate pipeline methodology only and do **not** claim real-world predictive validity. |
| Geographic distances | **Estimated straight-line (Haversine)** | Explicitly labeled as estimated straight-line km, never as actual road driving routes. |
| Orders & payments | **Simulated (`is_simulated=1`)** | No real payments, no unsolicited notifications, no fabricated jobs/partnerships. |

---

## 3. Actual Automated Test, Build & Model Validation Results

### Automated Tests & Production Build
- **Backend pytest suite (`backend/tests/test_core.py`):** `6 passed, 0 failed` (2.40s) covering Scenario A (QR passport + consent + post-festival repeat order + idempotency key deduplication), Scenario B (OR-Tools CBC MILP 200-box optimization + baseline comparisons + disruption recovery preserving confirmed allocations + human approval gate + audit trail), honest partial fulfilment at 900 units, Scenario C (Business Copilot gross margins + inventory PATCH + onboarding), and bilingual EN/AR 12-tool agent.
- **Frontend Next.js production build (`npm run build`):** Compiled cleanly with 0 TypeScript or lint errors.
- **Real Browser E2E Verification (Chrome CDP / Playwright):** Verified desktop (`1440x900`), mobile (`390x844`, `MOBILE_OVERFLOW: False`), Arabic RTL (`document.documentElement.dir === "rtl"`), Scenarios A, B, and C, Nexus AI tool traces, and `0` console/page errors.

### Solver & Model Validation Snapshot (200 Premium Emirati Date Gift Boxes, 5-Day Deadline)
- **Solver:** Google OR-Tools CBC MILP (`pywraplp`), solved to `OPTIMAL` in ~2.8–4.0 ms with **0 constraint violations**.
- **Cooperative MILP (Balanced):** 200/200 fulfilled across 5 small Liwa producers (100% small-producer share, HHI = `0.202`, est. total AED `9,247.22`).
- **Lowest-Price-First (Greedy) & Single-Supplier Baselines:** 200/200 fulfilled via 1 commercial packer (0 small producers, HHI = `1.000`, est. total AED `7,395.00`).
- **Disruption Recovery (Umm Saeed 42 boxes unavailable):** Preserved unaffected confirmed allocations, re-optimized remaining demand to 200/200 fulfilled (`cost delta: -AED 241.63`), gated behind explicit approval, and logged to `audit_trail`.
- **Forecasting (Chronological 80/20 Holdout on synthetic date-box series):** `GradientBoostingRegressor` with P10/P90 quantile intervals compared against `Seasonal-Naive (t-7)` and `7-Day Moving Average` (live MAE, RMSE, and WAPE rendered in Research & Validation tab).

---

## 4. Local Windows Startup Instructions

Prerequisites: **Python 3.10+** and **Node.js 20+** on Windows (PowerShell).

### Terminal 1 — FastAPI Backend (Port 8000)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Terminal 2 — Next.js Frontend (Port 3000)
```powershell
cd frontend
npm install
npm run build
npm run start
```

Open `http://localhost:3000` in your browser. No API keys or paid credentials are required; the database auto-seeds reproducibly on startup.  
*Optional external LLM:* To enable LLM synthesis on top of the deterministic tool agent, set `NEXUS_LLM_API_KEY` (e.g., from `https://platform.openai.com/api-keys`). Leaving it unset keeps the platform 100% functional at zero cost.

### Demo Credentials / Identifiers
- No login wall is required for the prototype demo.
- Pre-seeded Visitor Passport ID: `passport-demo-01` (*Amina — Abu Dhabi Visitor*)
- Sample Producer QR Tokens: `LIWA-QR-MEZAIRAA-01`, `LIWA-QR-ARADA-02`, `LIWA-QR-HAMEEM-03`, `LIWA-QR-SHAH-05`

---

## 5. Two-to-Three-Minute Demo Walkthrough Script

1. **0:00–0:45 — Scenario A (Discover Liwa & Post-Festival Retention):**  
   Start on *Discover Liwa*. Toggle **EN / العربية** to show genuine Arabic RTL. Select a producer booth QR code (`LIWA-QR-MEZAIRAA-01`), click **Scan QR & Stamp Passport**, verify opt-in consent, switch the simulated journey to **Back Home (Post-Festival)**, and click **Reorder Now (Post-Festival)** to place an idempotent simulated repeat order.
2. **0:45–1:55 — Scenario B (Cooperative MILP Optimization & Disruption Recovery):**  
   Open **Regional Command Center**. Review the 200-box Date Gift Box order solved by **OR-Tools CBC MILP** (5 small Liwa producers, HHI `0.202`, 0 constraint violations) vs Lowest-Price and Single-Supplier baselines (0 small producers, HHI `1.0`). Click **Submit & Confirm Simulated Order**, then select an allocated producer and click **Simulate Producer Unavailable**. Show preserved allocations, replacement deltas, and click **Approve Revised Plan** — highlighting the immutable audit trail.
3. **1:55–2:30 — Scenario C (Business Copilot) & Nexus AI:**  
   Switch to **Business Copilot** to show prioritized Next Actions, editable inventory/gross-margin table, and 14-day demand forecast with P10/P90 uncertainty bands and scenario sliders. Open **Nexus AI** drawer and click the 200-box AED 8,000 corporate prompt to display live tool execution traces and the explicit confirmation gate.

---

## 6. External-User Testing Protocol & Recording Template

Per Tatweer Hackathon Milestone 3 rules, **two genuine people outside the team** must personally test the working core. Clearly note if testers are proxy users rather than actual Al Dhafra producers. **Do not fabricate sessions or feedback.**

### Tasks
- **Tester 1 (Proxy Visitor / Customer):** Discover a Liwa producer, scan a booth QR code to stamp the Digital Passport, switch to Post-Festival mode, and place a simulated repeat order.
- **Tester 2 (Proxy Small-Business / Operations User):** Open Business Copilot to review stockout risk and update inventory, then run a 200-box cooperative allocation and approve a disruption recovery plan in Command Center.

### Recording Table (Pending Live Sessions)
| Field | Tester 1 (Pending) | Tester 2 (Pending) |
| --- | --- | --- |
| Tester role (actual vs proxy) | *[Record actual role & proxy status]* | *[Record actual role & proxy status]* |
| Task attempted | Scenario A — QR Passport & Post-Festival Repeat Order | Scenario C & B — Business Copilot & Disruption Recovery |
| Task succeeded (Yes/No) | *Pending* | *Pending* |
| Time taken | *Pending* | *Pending* |
| Difficulties encountered | *Pending* | *Pending* |
| Actual verbatim feedback | *Pending* | *Pending* |
| What we learned | *Pending* | *Pending* |
| Improvements made | *Pending* | *Pending* |

---

## 7. Implemented vs Simulated vs Incomplete Feature Matrix

| Capability | Status | Notes |
| --- | --- | --- |
| OR-Tools CBC MILP Cooperative Optimizer | **Implemented (Real)** | Exact integer variables, MOQ, capacity, deadlines, logistics, max-supplier, fairness cap, baselines, 0 violations. |
| Autonomous Disruption Recovery + Audit Trail + Approval Gate | **Implemented (Real)** | Preserves unaffected allocations, re-optimizes via MILP, requires explicit approval. |
| Demand Forecasting (GBR + P10/P90 vs Baselines) | **Implemented on Synthetic Data** | Chronological 80/20 split, MAE/RMSE/WAPE, interactive scenario simulator. |
| Hybrid Explainable Recommendations (TF-IDF + Fallback) | **Implemented (Real)** | Cold-start handling & explanations; live personalization accuracy not claimed. |
| Bilingual EN/AR Tool-Connected Nexus AI Agent (12 Tools) | **Implemented (Deterministic)** | Live tool traces + confirmation gate; zero API cost. |
| Discover Liwa + QR Passport + Post-Festival Repeat Orders | **Implemented (Simulated Payments)** | Real QR generation, consent tracking, idempotent simulated orders. |
| Business Copilot (Inventory, Margins, Onboarding) | **Implemented (Real Persistence)** | Live SQLite updates, explicit unit-cost margins, new producer QR onboarding. |
| Regional Digital Twin (MapLibre GL + GeoJSON) | **Implemented (Estimated Distances)** | Public settlement hubs + fictional producers + Haversine arcs. |
| Real payment gateway / SMS / WhatsApp dispatch | **Simulated / Excluded by Design** | Explicitly excluded in prototype to avoid charges and unsolicited messaging. |
| Road-network routing (OSRM) & Role-Based Auth | **Incomplete / Planned for Dec 19** | Tracked on Final Submission Roadmap below. |

---

## 8. Public Deployment Proposal (Awaiting Your Approval)

No public deployment or paid hosting has been provisioned yet. Upon your approval, we recommend:
- **Option A (Zero-cost Hackathon Demo):** Deploy FastAPI backend to **Render (Free tier)** or **Fly.io** with SQLite/PostgreSQL, and Next.js frontend to **Vercel (Hobby free tier)** pointing `BACKEND_INTERNAL_URL` to the backend.
- **Option B (Devin App Managed Hosting):** Serve directly via `deploy_devin_app` for instant team & external-tester access with zero external account setup.

---

## 9. December 19 Final Submission Improvement Roadmap

1. **External User Testing Evidence (Dec 15–16):** Complete and log 2+ genuine non-team user tests and incorporate usability fixes.
2. **Road-Network Routing & Cold-Chain Consolidation (Dec 16–17):** Replace Haversine straight-line distance estimates with open road-network routing (OSRM/OpenRouteService) for Al Dhafra highways (E11, E45, E90).
3. **Voice-Assisted Arabic Producer Onboarding (Dec 17):** Add Web Speech API / Whisper-based Arabic voice input for low-tech family producers.
4. **Role-Based Authentication & Multi-Product Bill-of-Materials Hamper Solver (Dec 18):** Add separate Visitor / Producer / Regional Operator auth tokens and multi-component corporate hamper BOM optimization.
5. **Final Polish, Demo Video & Judging Deck (Dec 19):** Freeze code, record 3-minute walkthrough, and finalize judging submission.
