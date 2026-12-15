# LiwaLink Nexus

**Beyond the festival. Beyond the season.**  
*AI-powered regional economic intelligence and cooperative commerce platform for Al Dhafra, UAE.*

The Elites | Tatweer Hackathon Edition 2 | Track 2: Community (*"From visitors to opportunity"*)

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
- **[Milestone 3 Verification & Evidence Hub](docs/MILESTONE_3_EVIDENCE.md)**
- **[Scientific Optimization Benchmark Report](docs/OPTIMIZATION_BENCHMARK_REPORT.md)** (`backend/scripts/run_benchmarks.py`)
- **[Demand Forecast Evaluation Report](docs/FORECAST_EVALUATION_REPORT.md)**
- **[System Architecture Diagram](docs/ARCHITECTURE_DIAGRAM.md)**
- **[Demo Voice-Over Script](docs/VOICEOVER_SCRIPT.md)** & **[English Subtitles (SRT)](docs/LiwaLink_Nexus_Milestone3_Demo_1080p.srt)**
- **[External-User Testing Protocol & Template](docs/EXTERNAL_USER_TESTING.md)**
- **[Milestone 3 Submission Package](docs/MILESTONE_3_SUBMISSION.md)** (Windows setup, provenance, feature matrix, roadmap)
- **[MIT Open-Source License](LICENSE)**

Previous design: [Check-in 2 engineering plan](docs/CHECKIN_2.md).

## AI Disclosure
AI tools (including ChatGPT for Check-in 2 design and Devin for Milestone 3 engineering implementation) assisted development in accordance with Tatweer Hackathon Edition 2 Fair Play rules. All solver outputs, forecasts, and tests are executed and verified locally.
