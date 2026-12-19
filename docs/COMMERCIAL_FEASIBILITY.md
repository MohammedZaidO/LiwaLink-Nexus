# LiwaLink Nexus — Commercial Feasibility & Unit Economics (Illustrative Model)

> **Strict Disclosure:** LiwaLink Nexus is an early-stage hackathon prototype with **AED 0 actual revenue, 0 live commercial contracts, and 0% claimed market share**. Every financial figure below is an **illustrative planning assumption in UAE Dirhams (AED)** designed to evaluate whether cooperative procurement orchestration can be economically sustainable while remaining affordable for small Al Dhafra producers.

---

## 1. Illustrative Revenue Architecture (4 Composable Models)

| Model | Target Payer | Illustrative Pricing (AED) | Small-Producer Affordability Safeguard |
|---|---|---|---|
| **1. Procurement Orchestration Fee** | Commercial buyer (hotel, corporate gifting, event organizer) | **3.0%–4.0%** of fulfilled cooperative order value (buyer-side fee) | **0% listing fee** and **0% subscription** for small local producers/farmers during pilot |
| **2. Buyer SaaS Subscription** | Recurring hospitality / corporate procurement teams | **AED 750–1,500 / month** per buyer organization (unlimited MILP compilations, disruption alerts, audit exports) | Subsidizes free Business Copilot access for small producers |
| **3. Enterprise Procurement Integration** | Large regional anchors (municipal event organizers, hotel groups) | **AED 15,000–30,000** one-time ERP/PO integration + annual support | Funded by enterprise IT budgets, not micro-producers |
| **4. Optional Producer Support Services** | Opt-in producers seeking extra services | Pass-through or small margin on consolidated cold-chain pickup, gift packaging, or bilingual catalog photography | Strictly **opt-in**; core visibility, availability updates, and order receipt remain free |

---

## 2. Illustrative Unit Economics per Cooperative Procurement Opportunity (AED)

*Baseline illustrative scenario: 1 cooperative corporate order of 200 regional gift boxes (`~AED 9,000` gross merchandise value, matching the simulated benchmark scale).*

| Line Item | Illustrative Assumption (AED) | Basis / Notes |
|---|---:|---|
| **Illustrative Order Value (GMV)** | 9,000 | Simulated 200-box corporate procurement scenario |
| **Buyer Orchestration Fee (3.5%)** | **315** | Paid by commercial buyer on verified fulfilment |
| **Variable Cloud / Compute Cost** | -5 | COIN-OR CBC solves in `<5 ms`; serverless/VPS compute is negligible per order |
| **Variable Coordination & QA Support Cost** | -90 | ~1.5 hrs local coordinator verification & dispatch confirmation (`AED 60/hr` illustrative) |
| **Payment / Settlement Gateway (~1.5% if handled)** | -135 | Optional — `AED 0` if buyer settles directly via bank transfer/LPO in B2B pilot |
| **Contribution Margin (B2B Direct LPO)** | **+220 (69.8%)** | Without card-gateway drag (standard UAE B2B corporate LPO model) |
| **Contribution Margin (Card-Processed)** | **+85 (27.0%)** | If platform processes consumer/SME card payments directly |

---

## 3. Producer Onboarding & Monthly Fixed Operating Costs (Illustrative Lean Pilot)

| Cost Category | Illustrative Cost (AED) | Notes |
|---|---:|---|
| **Producer Onboarding Cost (CAC)** | **AED 150–250 / producer** | 1-on-1 bilingual field onboarding + QR passport print card + catalog setup (can drop below AED 100 via community referrals) |
| **Cloud Infrastructure (Production VPS + Managed DB)** | **AED 350 / month** | Replaces free Vercel `/tmp` demo tier with persistent PostgreSQL + automated backups |
| **Part-Time Operations & Bilingual Support** | **AED 4,500 / month** | Local coordinator supporting producer availability check-ins and buyer fulfilment |
| **Total Monthly Lean Fixed Cost** | **~AED 4,850 / month** | Excludes founder equity time during initial pilot |

---

## 4. Illustrative Break-Even Scenarios (Lean Operating Tier)

| Scenario | Monthly Revenue Mix (Illustrative) | Monthly Contribution | Break-Even Status vs AED 4,850 Fixed Cost |
|---|---|---:|---|
| **Early Pilot (Months 1–3)** | 5 B2B cooperative orders (`AED 9k` avg) + 0 paid subscriptions | ~AED 1,100 | Grant / incubator-supported learning phase |
| **Lean Operating Break-Even** | 14 B2B cooperative orders (`AED 220` margin = `AED 3,080`) + 2 Buyer Subscriptions (`AED 1,000` each) | **AED 5,080** | **Break-even achieved (~105% fixed coverage)** |
| **Regional Year-Round Scale** | 30 B2B cooperative orders (`AED 6,600`) + 5 Buyer Subscriptions (`AED 5,000`) | **AED 11,600** | Sustainable funding for full-time Al Dhafra field operations |

---

## 5. Key Commercial Risks & Honest Validation Gaps

1. **Buyer Acquisition Lead Time:** Hospitality and corporate procurement cycles in Abu Dhabi require vendor registration, food-safety/municipality compliance verification, and invoice terms (Net 30–60), which are **not** yet validated in live commerce.
2. **Producer Digital Friction:** As highlighted by Ubaid (`LL-001`) and Abdullah (`LL-002`), producers are busiest during harvest and festival peaks; if updating availability takes too long, stock data will go stale.
3. **Logistics Consolidation Reality:** The prototype uses Haversine straight-line distance estimates (`AED 0.035/km/unit`); real refrigerated transport quotes between Liwa, Madinat Zayed, Al Mirfa, and Abu Dhabi must be negotiated before pricing live orders.
