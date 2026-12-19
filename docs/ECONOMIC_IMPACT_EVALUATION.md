# LiwaLink Nexus — Economic Impact Evaluation, Feature Engineering & Scientific Benchmarks

> **Data Provenance Notice:** All optimization, Cooperative Opportunity Uplift, economic feature, and disruption stress-test metrics below are computed deterministically on the **synthetic Al Dhafra producer dataset (`seed=42`)**. Simulated incremental procurement values use documented catalog prices and **must not** be represented as actual revenue generated. Genuine practitioner acknowledgements (`LL-001`, `LL-002`) are strictly separated in [`docs/STAKEHOLDER_ACKNOWLEDGEMENTS.md`](STAKEHOLDER_ACKNOWLEDGEMENTS.md).

---

## 1. Primary Economic Intelligence KPI: Cooperative Opportunity Uplift

\[
\text{Cooperative Opportunity Uplift} = Q_{\max}^{\text{cooperative}} - Q_{\max}^{\text{single-producer}}
\]

Both \(Q_{\max}^{\text{cooperative}}\) and \(Q_{\max}^{\text{single-producer}}\) are evaluated under **identical** product/BOM requirements, quality eligibility, hard budget cap, delivery deadline, inventory, daily production capacity, and existing commitment constraints via COIN-OR CBC MILP (`backend/app/opportunity_compiler.py` on experimental branch `devin/experimental-opportunity-compiler-and-320px-fix`). Relative uplift \(\frac{Q_{\max}^{\text{coop}} - Q_{\max}^{\text{single}}}{Q_{\max}^{\text{single}}} \times 100\%\) is reported only when \(Q_{\max}^{\text{single}} > 0\).

---

## 2. Advanced Economic Feature Engineering (12 Defensible Features)

All 12 features are derived strictly from SQLite catalog/order state and MILP outputs (no manufactured supplier reliability scores):

| # | Feature | Formula | Units | Key Assumptions | Limitations |
|---|---|---|---|---|---|
| 1 | **Effective Available Capacity** | \(\sum_i \max(0, \min(\text{inv}_i + \text{cap}_i \cdot D, \text{max}_i) - \text{comm}_i)\) | units | Linear daily ramp over deadline \(D\); active commitments deducted | Synthetic capacities; excludes spoilage/changeovers |
| 2 | **Capability Complementarity** | \((\text{SKUs}_{\text{coop}} - \max_i \text{SKUs}_i) / |\text{req SKUs}|\) | ratio (0–1) | Multi-SKU / BOM orders span distinct producer capabilities | 0 for single-SKU orders even when capacity-constrained |
| 3 | **Marginal Fulfilment Contribution** | \(Q_{\text{coop}}(\text{all}) - Q_{\text{coop}}(\text{all}\setminus\{i\})\) | units | First-order removal via identical MILP | Multi-supplier simultaneous outages are non-additive |
| 4 | **Delivery Slack** | \(D - \max_{i\in\text{alloc}} \text{lead}_i\) | days | Deterministic catalog lead times | Excludes stochastic road/transit disruptions |
| 5 | **Supplier Dependency Criticality** | \(\max_i (\text{MFC}_i / Q_{\text{req}})\) | ratio (0–1) | Worst single-point-of-failure share | Sensitive to demand vs reserve ratio |
| 6 | **Existing Commitment Exposure** | \(\sum_i \text{comm}_i / \max(1, \sum_i \text{gross\_cap}_i)\) | ratio (0–1) | Active confirmed allocations overlap current window | Simplified window overlap assumption |
| 7 | **Revenue Concentration** | \(\text{HHI} = \sum_i (r_i / R)^2\) | index (0–1) | Computed on simulated supplier gross revenue shares | HHI alone does **not** prove equitable net margins |
| 8 | **Opportunity Accessibility** | \(\text{participating\_small} / \max(1, \text{eligible\_small})\) | ratio (0–1) | Small/family registry flags | Does not guarantee net profitability without real cost data |
| 9 | **Resilience Reserve** | \(\max(0, \text{EffectiveCap} - Q_{\text{alloc}})\) | units | Unused eligible network capacity within deadline | Reserve capacity may exceed buyer hard budget |
| 10 | **Recovery Cost** | \(\text{Cost}_{\text{post-outage}} - \text{Cost}_{\text{orig}}\) | AED | Primary producer removed; unaffected allocations locked | Null if recovery is infeasible under hard constraints |
| 11 | **Allocation Stability** | \(Q_{\text{preserved}} / \max(1, Q_{\text{orig}})\) | ratio (0–1) | Unaffected committed units preserved during recovery | Single-producer primary outage baseline |
| 12 | **Seasonal Capacity Exposure** | \(\bar{q}_{\text{festival}} / \max(0.01, \bar{q}_{\text{offpeak}})\) | multiplier | Derived from `daily_sales_history` festival vs off-peak rows | Computed from synthetic series; requires real pilot data |

---

## 3. Reproducible 5-Baseline Scientific Benchmark Results (`seed=42`)

Reproduced via `backend/scripts/run_final_competition_benchmarks.py` on experimental branch `devin/experimental-opportunity-compiler-and-320px-fix` (preserving `docs/OPTIMIZATION_BENCHMARK_REPORT.md` untouched). Strategies evaluated under equivalent constraints:
- **A:** Best eligible single supplier
- **B:** Cheapest-first greedy allocation
- **C:** Capacity-proportional allocation
- **D:** Existing LiwaLink MILP (`v1.1.0`, soft budget with over-budget warning)
- **E:** Enhanced Opportunity Compiler MILP (hard budget cap, commitment accounting, explainable infeasibility)

### 3.1 Cooperative Opportunity Uplift & Feasibility Summary

| Scenario | Req. Units | Best Single (A) | Max Coop (E) | **Uplift (Units / %)** | Simulated Incr. Value (AED)* | Fully Feasible? | Explainable Infeasibility & Min Adjustment |
|---|---:|---:|---:|---:|---:|---|---|
| **S1:** 200 Date Boxes (5d, AED 10k) | 200 | 200 | 200 | +0 (0.0%) | 0.00 | Yes | — |
| **S2:** 200 Date Boxes (5d, strict AED 8.5k) | 200 | 200 | 200 | +0 (0.0%) | 0.00 | Yes | — |
| **S3:** 350 Date Boxes (5d, AED 18k) | 350 | 260 | 350 | **+90 (+34.62%)** | **3,913.60** | Yes | — |
| **S4:** Multi-BOM Hamper (100 dates + 40 honey + 40 gahwa, AED 14k) | 180 | 116 | 180 | **+64 (+55.17%)** | **3,742.56** | Yes | — |
| **S5:** Infeasible Capacity (900 Date Boxes, AED 60k) | 900 | 260 | 598 | **+338 (+130.0%)** | **15,416.84** | **No** | `insufficient_capacity`: max feasible `598` (`-302` units) |
| **S6:** Infeasible Deadline (200 Date Boxes, 1d, AED 12k) | 200 | 0 | 0 | +0 (n/a) | 0.00 | **No** | `impossible_deadline`: min deadline `2` days (`+1` day) |

*\*Simulated incremental procurement value computed from synthetic catalog prices; not actual revenue.*

### 3.2 Method Comparison (Fulfilment, Cost, Budget Compliance, Participation, HHI, Violations, Runtime)

| Scenario | Method | Fulfilled | Cost (AED) | Budget OK? | Producers | Rev. HHI | Violations | Runtime (ms) |
|---|---|---:|---:|---|---:|---:|---:|---:|
| **S2 (Strict AED 8.5k)** | A. Single Supplier | 200 (100%) | — | — | 1 | 1.000 | 0 | — |
| **S2 (Strict AED 8.5k)** | B. Cheapest-First | 200 (100%) | 7,395.00 | Yes | 1 | 1.000 | 0 | 0.01 |
| **S2 (Strict AED 8.5k)** | C. Capacity-Prop. | 200 (100%) | 8,523.58 | **No** | 6 | 0.230 | **1** | 0.01 |
| **S2 (Strict AED 8.5k)** | D. Existing MILP | 200 (100%) | 9,247.22 | **No** *(soft)* | 5 | 0.202 | 0 | 2.55 |
| **S2 (Strict AED 8.5k)** | **E. Enhanced Compiler** | **200 (100%)** | **8,232.40** | **Yes** | **6** | **0.359** | **0** | **2.00** |
| **S3 (350 Boxes)** | A. Single Supplier | 260 (74.3%) | — | — | 1 | 1.000 | 0 | — |
| **S3 (350 Boxes)** | B. Cheapest-First | 350 (100%) | 13,519.60 | Yes | 2 | 0.590 | 0 | 0.01 |
| **S3 (350 Boxes)** | C. Capacity-Prop. | 350 (100%) | 14,733.37 | Yes | 6 | 0.230 | 0 | 0.01 |
| **S3 (350 Boxes)** | D. Existing MILP | 350 (100%) | 15,204.52 | Yes | 6 | 0.185 | 0 | 2.64 |
| **S3 (350 Boxes)** | **E. Enhanced Compiler** | **350 (100%)** | **14,139.85** | **Yes** | **6** | **0.395** | **0** | **2.09** |
| **S4 (Multi-BOM 180)** | A. Single Supplier | 116 (64.4%) | — | — | 1 | 1.000 | 0 | — |
| **S4 (Multi-BOM 180)** | B. Cheapest-First | 180 (100%) | 11,232.20 | Yes | 3 | 0.366 | 0 | 0.02 |
| **S4 (Multi-BOM 180)** | C. Capacity-Prop. | 180 (100%) | 12,037.83 | Yes | 8 | 0.231 | **2 (MOQ)** | 0.02 |
| **S4 (Multi-BOM 180)** | D. Existing MILP | 180 (100%) | 12,333.96 | Yes | 6 | 0.170 | 0 | 29.58 |
| **S4 (Multi-BOM 180)** | **E. Enhanced Compiler** | **180 (100%)** | **11,887.39** | **Yes** | **8** | **0.241** | **0** | **3.15** |
| **S5 (Infeasible 900)** | D. Existing MILP | 476 (52.9%) | 19,847.62 | Yes | 6 | 0.275 | 0 | 3.79 |
| **S5 (Infeasible 900)** | **E. Enhanced Compiler** | **598 (66.4%)** | **25,022.84** | **Yes** | **6** | **0.227** | **0** | **1.56** |

**Key Trade-off Finding:** Cheapest-first (B) achieves the lowest nominal cost on S2 (`AED 7,395`) by concentrating 100% of volume in 1 supplier (`HHI = 1.000`, zero small-producer access). Capacity-proportional (C) violates hard budget on S2 (`1` violation) and MOQ constraints on S4 (`2` violations). The Enhanced Opportunity Compiler (E) enforces hard budgets strictly (`AED 8,232.40 <= AED 8,500` on S2 with `6` participating producers), solves multi-BOM orders 9× faster than D (`3.15 ms` vs `29.58 ms`), recovers `+122` additional feasible units on capacity-constrained S5 (`598` vs `476`), and never fabricates a feasible plan on impossible S6 (`0/200` with exact `+1 day` diagnosis).

---

## 4. Seven Disruption Stress Tests (200-Box Baseline, AED 10,000 Hard Budget)

| Disruption Mode | Feasible? | Fulfilled | Cost (AED) | Recovery Delta (AED) | Producers | Violations | Infeasibility Diagnosis |
|---|---|---:|---:|---:|---:|---:|---|
| **1. Primary Supplier Cancellation** | Yes | 200 / 200 | 9,064.22 | +831.82 | 5 | 0 | — |
| **2. 50% Capacity Reduction** | Yes | 200 / 200 | 8,232.40 | 0.00 | 6 | 0 | — |
| **3. 50% Inventory Shortage** | Yes | 200 / 200 | 8,232.40 | 0.00 | 6 | 0 | — |
| **4. Missing Component (BOM)** | **No** | 100 / 150 | 4,094.55 | -4,137.85 | 4 | 0 | `missing_component` |
| **5. +2 Day Delivery Delay** | Yes | 200 / 200 | 8,134.90 | -97.50 | 5 | 0 | — |
| **6. +25% Unit Cost Shock** | Yes | 200 / 200 | 9,995.10 | +1,762.70 | 6 | 0 | — |
| **7. Multi-Supplier Failure (Top 2 Out)** | Yes | 200 / 200 | 9,225.42 | +993.02 | 4 | 0 | — |

---

## 5. Regional Economic Digital Twin Decision Audit

| Capability | Current Status (`v1.1.0`) | Decision Usefulness & Limitations |
|---|---|---|
| Available producer capacity & town hubs | **Implemented** (`GET /api/digital-twin`, MapLibre GeoJSON) | Displays 10 synthetic producers across Al Dhafra hubs (Liwa/Mezaira'a, Madinat Zayed, Al Mirfa, Ghayathi, Ruwais) with live capacity and availability toggles |
| Active commercial opportunities & fulfilment links | **Implemented** | Renders origin-to-destination fulfilment arcs and order counts |
| Disruption risk & recovery alternatives | **Implemented** | Tracks disruption events and human-approved recovery versions |
| Dependency bottlenecks & seasonal utilization | **Computed in Experimental Compiler** | Exposed via `supplier_dependency_criticality`, `resilience_reserve_units`, and `seasonal_capacity_exposure_ratio` |
| Real vs Synthetic Boundary | **Enforced** | All Digital Twin map entities are explicitly labeled synthetic; Ubaid and Abdullah are **never** modeled as fake businesses |
