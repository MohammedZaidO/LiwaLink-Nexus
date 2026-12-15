# LiwaLink Nexus

**Beyond the festival. Beyond the season.**  
*AI-powered regional economic intelligence and cooperative commerce platform for Al Dhafra, UAE.*

The Elites | Tatweer Hackathon Edition 2 | Track 2: Community (*"From visitors to opportunity"*)

## Official Product Demonstration & Live Access
- **Official 1080p Narrated Demo Video (YouTube):** [Watch LiwaLink Nexus Milestone 3 Demo (5m 05s)](https://youtu.be/VkwoJ_pDQF4)
- **Live Public Application (Vercel — No Login Required):** **[https://liwa-link-nexus.vercel.app/](https://liwa-link-nexus.vercel.app/)** — see [Vercel Deployment Guide](docs/VERCEL_DEPLOYMENT_GUIDE.md)
- **Verified Full-Stack Fallback Tag:** [`v1.0.0-milestone3-fullstack`](https://github.com/MohammedZaidO/LiwaLink-Nexus/releases/tag/v1.0.0-milestone3-fullstack) (local/Render full `backend/` with OR-Tools + scikit-learn)

> **Data Provenance:** All 10 Al Dhafra producer profiles, 8 SKU catalogs, 180-day sales histories (`seed=42`), and simulated visitor/commercial orders are fictional/synthetic prototype data anchored to verified public Al Dhafra settlement coordinates. No real payments, live partnerships, or real revenue are claimed.

## What is built (Milestone 3 Working Core)
LiwaLink Nexus connects three bilingual (**English & Arabic RTL**) experiences on a modular **Next.js 15 + FastAPI + SQLite + Google OR-Tools + scikit-learn + MapLibre GL** stack:

1. **Discover Liwa (Visitor Experience):** Mobile-first discovery of Al Dhafra date farms, productive families, artisans, and off-season experiences; scannable producer booth QR codes; consent-based **Digital Liwa Passport**; simulated post-festival repeat ordering; and explainable TF-IDF hybrid recommendations.
2. **Nexus Business Copilot (Local Producers):** Prioritized next actions, editable inventory/capacity/price/cost with live gross-margin calculation, incoming cooperative orders, simplified business onboarding with QR generation, and 14-day demand forecasting with P10/P90 uncertainty bands and interactive scenario sliders.
3. **Nexus Regional Command Center:**
   - **OR-Tools CBC MILP Cooperative Optimizer** balancing fulfilment, procurement + estimated straight-line logistics cost, supply resilience, and small-producer fairness against greedy, equal-split, and single-supplier baselines.
   - **Autonomous Disruption Recovery** preserving unaffected confirmed allocations, re-optimizing remaining demand, logging an immutable audit trail, and requiring explicit human approval.
   - **Regional Economic Digital Twin** (MapLibre GL + GeoJSON) and **Community Impact Intelligence** (HHI, Gini, local value retained, documented KPI formulas).
   - **Research & Model Validation Dashboard** (MILP formulation, live fairness–cost trade-offs, chronological 80/20 forecasting holdout evaluation).
4. **Nexus Intelligence (Bilingual Agent):** 12 Pydantic-validated live application tools with visible execution traces and explicit confirmation gates, running 100% deterministically with zero external API cost.

## Quick Start
- **Backend:** `cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/uvicorn app.main:app --port 8000`
- **Frontend:** `cd frontend && npm install && npm run build && npm run start`
- **Tests:** `cd backend && .venv/bin/pytest -v`

## Milestone 3 Evidence & Deliverables
- **[Official YouTube Demo Video](https://youtu.be/VkwoJ_pDQF4)** (`5m 05s`, 1080p narrated + subtitles)
- **[Milestone 3 Verification & Evidence Hub](docs/MILESTONE_3_EVIDENCE.md)**
- **[Vercel-Only Serverless Deployment Guide](docs/VERCEL_DEPLOYMENT_GUIDE.md)**
- **[Scientific Optimization Benchmark Report](docs/OPTIMIZATION_BENCHMARK_REPORT.md)** (`backend/scripts/run_benchmarks.py`)
- **[Demand Forecast Evaluation Report](docs/FORECAST_EVALUATION_REPORT.md)**
- **[System Architecture Diagram](docs/ARCHITECTURE_DIAGRAM.md)**
- **[Demo Voice-Over Script](docs/VOICEOVER_SCRIPT.md)** & **[English Subtitles (SRT)](docs/LiwaLink_Nexus_Milestone3_Demo_1080p.srt)**
- **[External-User Testing Protocol & Template](docs/EXTERNAL_USER_TESTING.md)**
- **[Milestone 3 Submission Package](docs/MILESTONE_3_SUBMISSION.md)** (Windows setup, provenance, feature matrix, roadmap)
- **[MIT Open-Source License](LICENSE)**

## Serverless Deployment Notes & Limitations (Vercel Hobby $0)
- **Session Isolation & Cross-Instance Disclosure:** Each browser tab sends an `X-Demo-Session` header mapped to an isolated SQLite database in `/tmp` (with an instant **Reset** button in the navbar). State persists across warm requests in the same serverless container (~5–15 min), **but does not replicate across separate concurrent or newly spun-up cold serverless instances** because no paid external database is attached. Cold instances automatically re-seed deterministically (`seed=42`).
- **Cold-Start Latency:** Initial Python serverless invocation after idle takes ~1.5–3.5 s; warm requests complete in ~10–80 ms.
- **Abuse Protection:** Built-in per-IP sliding-window rate limiting (`120 req/min` general, `30 req/min` heavy compute), `100 KB` payload cap (`413`), and security headers.

Previous design: [Check-in 2 engineering plan](docs/CHECKIN_2.md).

## AI Disclosure
AI tools (including ChatGPT for Check-in 2 design and Devin for Milestone 3 engineering implementation) assisted development in accordance with Tatweer Hackathon Edition 2 Fair Play rules. All solver outputs, forecasts, and tests are executed and verified locally.
