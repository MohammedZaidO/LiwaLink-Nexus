# LiwaLink Nexus — External-User Testing Protocol & Recording Template

> **Integrity Rule:** Do **not** fabricate testing sessions, scores, or quotes. Every row below must be completed by genuine external testers outside the core team. Clearly label whether each tester is an **actual Al Dhafra producer/resident** or a **proxy user**.

## 1. Testing Access Link
- **Local / Team Preview (active during session):** `http://localhost:3000` (see `README.md` for 2-command local startup; no login required; reset demo data anytime via `POST /api/admin/reset-demo`).
- **Public Judge / External Tester URL:** *Pending deployment approval* — Option B (Devin App) requires a Devin organization account due to Devin's authenticating proxy; once Option A (**Vercel + Render free tier**) is approved, paste the public HTTPS URL here: `https://<pending-approval>`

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

## 3. External-User Session Recording Template (Pending Genuine Sessions)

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
