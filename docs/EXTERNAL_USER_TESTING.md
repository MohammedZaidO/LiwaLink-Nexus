# LiwaLink Nexus — External-User Testing Protocol & Recording Template

> **Integrity Rule:** Do **not** fabricate testing sessions, scores, or quotes. Every row below must be completed by genuine external testers outside the core team. Clearly label whether each tester is an **actual Al Dhafra producer/resident** or a **proxy user**.

## 1. Testing Access Link
- **Local / Team Preview (active during session):** `http://localhost:3000` (see `README.md` for 2-command local startup; no login required; reset demo data anytime via `POST /api/admin/reset-demo`).
- **Public Judge / External Tester URL (Live, No Login Required):** **[https://liwa-link-nexus.vercel.app/](https://liwa-link-nexus.vercel.app/)** (each browser tab gets an isolated demo session; click **Reset** in the top bar anytime to start fresh)

---

## 2. Two Short Guided User Journeys (5–7 Minutes Total)

### Journey 1 — Festival Visitor (*Discover Liwa*)
**Goal:** Discover a local producer, save them to a Digital Liwa Passport, and place a simulated post-festival repeat order.
1. Open **Discover Liwa** (English or toggle **العربية** for Arabic RTL).
2. Browse the local producer cards and select a booth QR code (for example, **Al Mirfa Coastal Gahwa & Spice House** — `LIWA-QR-MIRFA-07`).
3. Click **Stamp** to save the producer to your Digital Liwa Passport; note the opt-in reminder consent toggle.
4. Switch the simulated journey toggle from **At Festival** to **Post-Festival**.
5. Click **Reorder Now** on your saved producer card and verify the simulated order confirmation and Passport Order History (no real payment is processed).

### Journey 2 — Business / Operations User (*Regional Command Center*)
**Goal:** Create a bulk cooperative order, inspect the mathematical allocation, and recover from a supplier disruption.
1. Open **Command Center** → **Optimizer**.
2. Review the default **200 Premium Emirati Date Gift Boxes** order (5-day deadline, AED 8,500 target budget) and click **Run Mathematical Optimizer**.
3. Inspect the solver status, 5-producer allocation table, baseline comparison (Single-Supplier, Lowest-Price-First, Equal Allocation), and explicit over-budget alert.
4. Check the explicit acknowledgment box and click **Submit & Confirm Order**.
5. Scroll to **Autonomous Disruption Recovery**, pick one allocated producer, and click **Simulate Disruption**.
6. Inspect the preserved units, reassigned units, cost delta, and producer-participation delta (`orig→rev`), then click **Approve Revised Plan** and verify the audit trail updates.

---

## 3. Qualitative External Participant Feedback (Recorded)

> **Methodology & Integrity Note:** The feedback below represents genuine **qualitative impressions** gathered from two external participants outside the core development team. Participant roles, individual task completion counts, session durations, device/language breakdowns, and quantitative usability ratings were not formally recorded and are intentionally omitted rather than inferred.

### Recorded Participants
- **Earlier Qualitative Consultation (2026-12-15):** **Abdullah** and **Ubaid** *(two external participants outside the core team; initial qualitative impressions recorded prior to formal written stakeholder statements).*
- **Subsequent Written Stakeholder Acknowledgements (2026-12-19):** **Ubaid ur Rahman** (`LL-001`) and **Abdullah bin Khalid** (`LL-002`) subsequently provided written LiwaLink-specific feedback, self-reported professional backgrounds, informal future support statements, and explicit publication consent. Full verbatim records, privacy boundaries (no WhatsApp screenshots or photographs), and stakeholder consultation classification are preserved separately in [`docs/STAKEHOLDER_ACKNOWLEDGEMENTS.md`](STAKEHOLDER_ACKNOWLEDGEMENTS.md) and traced to product features in [`docs/STAKEHOLDER_REQUIREMENTS_TRACEABILITY.md`](STAKEHOLDER_REQUIREMENTS_TRACEABILITY.md).

### Summary of Qualitative Feedback
- **Interface & Usability:** Both participants appreciated the clean, well-organized interface and overall presentation.
- **Functionality & Automation:** Both responded positively to the demonstrated functionality, workflow automation, and potential operational efficiency.
- **Perceived Workload Impact:** Participants felt that the demonstrated automation could reduce manual workload by more than half.
- **Informal Network Support:** Both expressed willingness to support future development of the project through their personal/professional networks.

### Scientific & Reporting Caveats
- **Not a Measured Experimental Result:** The perceived reduction in manual workload (more than half) reflects participant intuition during demonstration, **not** a controlled time-motion study or measured experimental result.
- **Model Performance Qualification:** Positive participant impressions of demonstrated model outputs **must not** be represented as 100% accuracy and do not replace formal optimization or forecast validation benchmarks (`docs/OPTIMIZATION_BENCHMARK_REPORT.md`, `docs/FORECAST_EVALUATION_REPORT.md`).
- **No Commercial Commitment:** Informal willingness to help through personal networks is **not** a signed partnership, pilot contract, revenue commitment, or institutional endorsement.

---

## 4. Structured Session Recording Template (Pending Formal Timed Sessions)

### Session 1 — Visitor Journey
| Field | Recorded Observation |
|---|---|
| **Tester Alias / Role** | *(pending genuine tester)* |
| **Tester Type** | `[ ] Actual Al Dhafra resident/visitor` / `[ ] Proxy user` |
| **Language Tested** | `[ ] English` / `[ ] Arabic (RTL)` / `[ ] Both` |
| **Device / Viewport** | *(e.g., iPhone Safari / Desktop Chrome)* |
| **Task Completed?** | `[ ] Yes` / `[ ] Partial` / `[ ] No` |
| **Time Taken** | *(mm:ss)* |
| **Difficulties Observed** | *(exact friction points)* |
| **Verbatim Feedback** | *"(exact quote)"* |
| **Improvements Planned / Made** | *(concrete follow-up)* |

### Session 2 — Business / Cooperative Order Journey
| Field | Recorded Observation |
|---|---|
| **Tester Alias / Role** | *(pending genuine tester)* |
| **Tester Type** | `[ ] Actual Al Dhafra producer/SME` / `[ ] Proxy user` |
| **Language Tested** | `[ ] English` / `[ ] Arabic (RTL)` / `[ ] Both` |
| **Device / Viewport** | *(e.g., Desktop Chrome / Tablet)* |
| **Task Completed?** | `[ ] Yes` / `[ ] Partial` / `[ ] No` |
| **Time Taken** | *(mm:ss)* |
| **Difficulties Observed** | *(exact friction points)* |
| **Verbatim Feedback** | *"(exact quote)"* |
| **Improvements Planned / Made** | *(concrete follow-up)* |
