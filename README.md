# LiwaLink Nexus

**Regional Cooperative Economic Intelligence for Al Dhafra, UAE**  
*Independent businesses. Collective opportunities. Beyond the festival. Beyond the season.*

| Resource | Public Link |
|---|---|
| **Interactive MVP (No Login)** | [https://liwa-link-nexus.vercel.app/](https://liwa-link-nexus.vercel.app/) |
| **Official Product Showcase Video** | [https://youtu.be/B4RBXH9zdKA](https://youtu.be/B4RBXH9zdKA) |
| **Historical Milestone 3 Video** | [https://youtu.be/VkwoJ_pDQF4](https://youtu.be/VkwoJ_pDQF4) |
| **Verified Releases** | [v1.2.0-final-competition-verified](https://github.com/MohammedZaidO/LiwaLink-Nexus/releases/tag/v1.2.0-final-competition-verified) • [v1.1.0-public-vercel-verified](https://github.com/MohammedZaidO/LiwaLink-Nexus/releases/tag/v1.1.0-public-vercel-verified) • [v1.0.0-milestone3-fullstack](https://github.com/MohammedZaidO/LiwaLink-Nexus/releases/tag/v1.0.0-milestone3-fullstack) |
| **License** | [MIT License](LICENSE) |

> **Workspace Provenance:** LiwaLink Nexus is a working software MVP. Its evaluation workspace uses a deterministic synthetic reference dataset (`seed=42`) of Al Dhafra producers and procurement scenarios so judges can reproduce operational, optimization, and resilience capabilities without exposing private commercial records. All commercial scenarios and financial projections are illustrative and do not represent actual revenue or signed contracts.

---

## 1. Regional Economic Problem

Al Dhafra's seasonal festivals generate strong visitor demand for palm farms, productive families, heritage artisans, and local hospitality experiences. Once festivals close, demand drops sharply: independent producers often lack continuous post-festival customer channels and sufficient individual capacity to qualify for recurring corporate, hotel, or institutional procurement orders.

## 2. Working Platform & Three Product Experiences

LiwaLink Nexus connects visitors, independent producers, and commercial buyers in a single bilingual **English / Arabic (RTL)** web application:

1. **Discover Liwa (Visitors & Customers):** Explore Al Dhafra farms, artisans, and off-season experiences; scan producer QR codes to build a consent-based **Digital Liwa Passport**; and place post-festival repeat orders.
2. **Business Copilot (Local Producers):** Manage producer profiles, availability toggles, stock, daily production capacity, 14-day demand forecasts, and bilingual business assistance without enterprise IT overhead.
3. **Regional Command Center (Commercial Buyers & Regional Coordination):** Run the **Regional Economic Opportunity Compiler**, inspect independent constraint validation, review **Cooperative Resilience Assessments (N-1 & N-2)**, explore the **Regional Economic Digital Twin**, and evaluate economic inclusion metrics.

## 3. Flagship Innovation: Regional Economic Opportunity Compiler

Rather than relying on language-model guesses, the Regional Economic Opportunity Compiler (`POST /api/opportunities/compile`) translates multi-component commercial procurement requests into exact mixed-integer linear programming (COIN-OR CBC MILP) allocations across eligible independent producers:

- **Individual vs. Cooperative Feasibility:** Computes **Cooperative Opportunity Uplift** (`Q_max_cooperative - Q_max_single_producer`) under identical hard constraints.
- **Independent Constraint Validation (`backend/app/validator.py`):** Verifies every allocation directly against raw SQLite tables in exact integer fils across demand, inventory, net production windows (`deadline - lead_time`), per-order limits, shared multi-SKU producer capacity, existing commitments, MOQs, eligibility, deadlines, and hard budgets.
- **Explainable Infeasibility:** Never fabricates infeasible plans; reports exact binding constraints and minimum required parameter adjustments.
- **Cooperative Resilience Assessment (N-1 & N-2):** Stress-tests the individual loss of every active allocated supplier (N-1) and top-2 simultaneous outage (N-2), reporting recovery feasibility, incremental loss, cost delta, allocation stability, and mandatory human approval triggers.

## 4. Scientific & Multi-Seed Benchmark Highlights

Evaluated across **60 independent scenarios** (`5` reproducible seeds `[7, 19, 42, 101, 2026]` × `12` network, budget, deadline, multi-BOM, and supplier-outage configurations):

| Strategy | Indep. Validation Pass Rate | Valid Full / Partial / Zero | Fulfilment % Median [IQR] | Producers Median | Runtime p50 / p95 (ms) |
|---|---:|---|---:|---:|---:|
| **A. Best Single Supplier** | 100.00% | 12 / 46 / 2 | 55.56% [33.0, 87.4] | 1.0 | 5.75 / 9.15 |
| **B. Cheapest-First** | 100.00% | 31 / 27 / 2 | 100.00% [76.4, 100.0] | 3.0 | 0.01 / 0.02 |
| **C. Capacity-Proportional** | 76.67% | 23 / 21 / 2 *(14 invalid)* | 100.00% [76.4, 100.0] | 4.0 | 0.01 / 0.01 |
| **D. Existing Soft-Budget MILP** | 5.00% | 1 / 0 / 2 *(57 invalid)* | 100.00% [100.0, 100.0] | 5.0 | 3.83 / 27.62 |
| **E. Enhanced Compiler (v1.2.0)** | **100.00% (60/60)** | **33 / 25 / 2** | **100.00% [76.4, 100.0]** | **4.0** | **1.57 / 4.33** |

- **Flagship Multi-BOM Scenario (180 units, `seed=42`):** Individual limit `100` units → Cooperative fulfilment `180/180` units (**`+80 units / +80.0%` Cooperative Opportunity Uplift**, `6` producers, `AED 11,593.74`, independently validated).
- **Strict Budget Scenario (200 boxes, max `AED 8,500`):** `200/200` units at **`AED 8,093.50`** (`AED 406.50` budget headroom, `4` producers, `N-1 = 75.0%`).
- **Median Cooperative Uplift (60 scenarios):** **`+80.0` units** (`+65.80%` relative uplift across positive single-supplier baselines).

## 5. Architecture

- **Frontend:** Next.js 15, React 19, TypeScript, Tailwind CSS, MapLibre GL, Recharts, `qrcode.react`.
- **Backend & Optimization:** FastAPI, Pydantic, SQLite (exact integer fils), COIN-OR CBC MILP (OR-Tools CBC in full-stack `backend/`; PuLP CBC + NumPy 119 MB bundle in `frontend/api/` for zero-cost Vercel deployment).
- **Forecasting & Recommendations:** Chronological 80/20 Ridge + empirical P10/P90 quantile intervals; 1–2 gram TF-IDF cosine recommendations; 12-tool deterministic bilingual Business Copilot.

## 6. Genuine Stakeholder Consultation

Practical design priorities were informed by written stakeholder consultations (with explicit publication consent; not formal partnerships) from:
- **Ubaid ur Rahman** (`LL-001`) — agricultural products producer and local market operator (~7 years self-reported experience, Al Dhafra / Liwa).
- **Abdullah bin Khalid** (`LL-002`) — farmer with agricultural operations, crop management, and irrigation experience (~8 years self-reported experience, Abu Dhabi).

Full verbatim records: [docs/STAKEHOLDER_ACKNOWLEDGEMENTS.md](docs/STAKEHOLDER_ACKNOWLEDGEMENTS.md).

## 7. Technical Documentation & Evidence

- [Scientific Multi-Seed Benchmark & Independent Validation Report](docs/RELEASE_CANDIDATE_BENCHMARKS.md)
- [Economic Impact Evaluation & 12 Feature Definitions](docs/ECONOMIC_IMPACT_EVALUATION.md)
- [Genuine Stakeholder Acknowledgements](docs/STAKEHOLDER_ACKNOWLEDGEMENTS.md)
- [Stakeholder Requirements Traceability](docs/STAKEHOLDER_REQUIREMENTS_TRACEABILITY.md)
- [Commercial Feasibility & Illustrative Unit Economics](docs/COMMERCIAL_FEASIBILITY.md)
- [Al Dhafra 30/60/90-Day Pilot Adoption Plan](docs/PILOT_ADOPTION_PLAN.md)
- [Evidence Register](docs/EVIDENCE_REGISTER.md)
- [Final Competition Submission Package](docs/FINAL_SUBMISSION.md)

## 8. Limitations & Future Pilot Validation

- **Serverless Persistence:** The public Vercel evaluation workspace uses container-local `/tmp` SQLite per session; state does not replicate across separate concurrent serverless instances without an external PostgreSQL database.
- **Reference Dataset:** All seeded producer profiles, capacities, and procurement scenarios are synthetic (`seed=42`); real Al Dhafra carrier pricing, food-safety certifications, and onboarding validation belong to the proposed 90-day pilot.

## 9. Team

**Team: The Elites** — Tatweer Hackathon Edition 2 (Community Track).
