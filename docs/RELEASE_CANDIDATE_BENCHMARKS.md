# LiwaLink Nexus — Release Candidate Multi-Seed Scientific Benchmark & Independent Validation Report

> **Branch:** `devin/experimental-opportunity-compiler-and-320px-fix` (PR #7 — Release Candidate, NOT yet merged to production)  
> **Data Provenance:** All scenarios run on deterministic synthetic Al Dhafra producer networks (`seeds = [7, 19, 42, 101, 2026]`). Zero actual commercial transactions or revenue are claimed.  
> **Reproduce:** `cd backend && PYTHONPATH=. .venv/bin/python scripts/run_multiseed_benchmarks.py`

---

## 1. Scientific Integrity Note: Pre-Fix vs. Post-Fix Seed-42 Reconciliation

During automated code review and independent raw-SQLite validation on PR #7, three subtle capacity bugs were caught and fixed in `opportunity_compiler.py`:
1. Existing confirmed/revised orders in SQLite were not fully reserved against available capacity.
2. Per-order catalog limits (`max_order_qty`) were not capped in `_gather_supply_pool`.
3. Production windows used full `deadline_days` instead of net `max(0, deadline_days - lead_time_days)`.

Fixing those bugs **tightened** true feasible capacity (making the compiler 100% consistent with raw SQLite business rules) and updated the canonical `seed=42` numbers transparently:

| Scenario (`seed=42`) | Pre-Fix Compiler | **Post-Fix Independently Validated RC** | Best Single Supplier (A) | **Verified Cooperative Uplift** | N-1 Pass Rate |
|---|---:|---:|---:|---:|---:|
| **C01:** 200 Boxes (5d, strict AED 8.5k) | 200 (`AED 8,232.40`) | **200 (`AED 8,093.50`, 4 prods)** | 200 | +0 (0.0%) | **75.0%** |
| **C03:** 350 Boxes (5d, AED 18k) | 350 (`+90 / +34.62%`) | **350 (`AED 14,137.10`, 4 prods)** | 220 | **+130 (+59.09%)** | 0.0% |
| **C04:** 180 Multi-BOM Hamper (5d, AED 14k) | 180 (`+64 / +55.17%`) | **180 (`AED 11,593.74`, 6 prods)** | 100 | **+80 (+80.00%)** | **66.7%** |
| **C11:** 900 Capacity-Constrained (5d, AED 60k) | 598 (`+338 / +130.0%`) | **372 (`AED 15,081.48`, 4 prods)** | 220 | **+152 (+69.09%)** | 0.0% |
| **C12:** 200 Impossible Deadline (1d) | 0 (`0%`) | **0 (`0%`, exact `impossible_deadline`)** | 0 | +0 (n/a) | n/a |

**Formulation Transparency (`AED 9,247.22` vs `AED 8,093.50`):** Existing LiwaLink MILP (D) uses a *soft-budget, fairness-weighted* objective (`AED 9,247.22`, 5 producers) without deducting seeded confirmed commitments, whereas the Enhanced Opportunity Compiler (E) enforces a *hard integer-fils budget cap*, *existing commitment reservation*, *shared producer capacity*, and *`max_order_qty`*. Therefore the `-12.48%` cost difference (`AED 8,093.50` vs `AED 9,247.22`) reflects a **different constraint & objective formulation**, not an apples-to-apples solver speedup on an identical objective.

---

## 2. Multi-Seed, Multi-Network Distribution Results (60 Scenarios: 5 Seeds × 12 Configs)

All 5 methods were evaluated across `seeds = [7, 19, 42, 101, 2026]` (deterministically varying inventory, daily capacity, unit prices, lead times, MOQs, order sizes `120–900`, single/multi-SKU BOMs, strict budgets, tight deadlines, and `0–2` supplier outages). **Every allocation from every method was verified independently by `backend/app/validator.py` against raw SQLite tables in exact integer fils.**

| Strategy | Indep. Valid Pass Rate | Full / Partial / Zero | Fulfilment % Median [IQR] (Min) | Producers Median | Runtime p50 / p95 / Max (ms) |
|---|---:|---|---:|---:|---:|
| **A. Best Single Supplier** | 100.00% | 12 / 46 / 2 | 55.56% [33.0, 87.4] (0.0%) | 1.0 | 5.75 / 9.15 / 17.87 |
| **B. Cheapest-First (Greedy)** | 100.00% | 31 / 27 / 2 | 100.00% [76.4, 100.0] (0.0%) | 3.0 | 0.01 / 0.02 / 0.03 |
| **C. Capacity-Proportional** | **76.67%** *(14 viol.)* | 34 / 24 / 2 | 100.00% [76.4, 100.0] (0.0%) | 4.0 | 0.01 / 0.01 / 0.01 |
| **D. Existing LiwaLink MILP** | **5.00%** *(57 viol.)* | 46 / 12 / 2 | 100.00% [100.0, 100.0] (0.0%) | 5.0 | 3.83 / 27.62 / 44.36 |
| **E. Enhanced Compiler (RC)** | **100.00% (60/60)** | **33 / 25 / 2** | **100.00% [76.4, 100.0] (0.0%)** | **4.0** | **1.57 / 4.33 / 15.97** |

### Key Distribution Findings
- **Independent Constraint Integrity:** Only **A, B, and E** achieved `100.00%` (`60/60`) independent raw-SQLite validation with zero violations. Capacity-proportional (C) failed `23.33%` of scenarios (MOQ/budget/shared-capacity violations), and Existing MILP (D) failed `95.00%` under strict commitment & hard-budget validation because D was not designed to reserve existing confirmed orders or enforce hard budget caps.
- **Cooperative Opportunity Uplift Distribution (60 scenarios):**
  - **Units:** Median **`+80.0` units**, IQR `[0.0, 106.25]`, Mean `+71.12`, Max `+188.0`.
  - **Relative %:** Median **`+65.80%`**, IQR `[5.82%, 82.17%]`, Mean `+58.84%`, Max `+175.00%`.
- **Inclusion vs. Cost Trade-Off:** Compared to Cheapest-First (B), Enhanced Compiler (E) fulfilled **more full orders** (`33` vs `31`) while engaging **more independent local producers** (median `4.0` vs `3.0`) at `1.57 ms` median solve time (`p95 = 4.33 ms`).
- **N-1 Supplier Failure Resilience (60 scenarios):** Across all tested scenarios (including heavily stressed outage and capacity-limited configs), N-1 pass rate median was `22.5%` (IQR `[0.0%, 66.67%]`, max `100.0%`), demonstrating why explicit **Cooperative Resilience Certificates** are essential to warn buyers before confirming tight orders.
