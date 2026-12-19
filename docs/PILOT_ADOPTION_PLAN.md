# LiwaLink Nexus — Year-Round Al Dhafra Pilot Adoption Strategy

> **Integrity Notice:** This document outlines a **proposed** 90-day pilot strategy. No pilot participants, institutional sponsors, signed contracts, or commercial commitments are claimed today. Informal willingness from Ubaid ur Rahman (`LL-001`) and Abdullah bin Khalid (`LL-002`) to share experience and connect the team where possible is treated strictly as exploratory consultation.

---

## 1. Strategic Objective: Beyond the Festival, Beyond the Season

Al Dhafra's flagship cultural events (such as the Liwa Date Festival and Liwa International Festival) concentrate high visitor footfall and commercial demand into brief seasonal windows. Between peak windows, independent farms, artisans, and productive families often lack continuous sales channels and sufficient individual capacity to bid on recurring corporate or hospitality procurement contracts.

LiwaLink Nexus addresses both sides of the year-round gap:
1. **Festival-to-Year-Round Visitor Retention:** Consent-based Digital Liwa Passports convert one-time booth visits into structured post-festival repeat orders.
2. **Cooperative B2B Commercial Access:** Multi-producer MILP orchestration pools independent producers' real availability so they can fulfil recurring hotel, corporate gifting, and event procurement orders **collectively while retaining full independent ownership**.

---

## 2. Target User Segments in Al Dhafra

| Segment | Core Need | Primary LiwaLink Surface |
|---|---|---|
| **1. Agricultural Producers** (date farms, honey producers) | Visibility, easy stock updates, larger recurring buyers | Business Copilot (EN/AR) |
| **2. Local Artisans** (palm-weaving, heritage crafts) | Post-festival repeat discovery & corporate gift bundles | Discover Liwa + QR Passport |
| **3. Productive Families** (gahwa, spices, sweets) | Low-friction onboarding without enterprise IT burden | Simple 3-control Copilot |
| **4. Festival Vendors** | Turning temporary booth visitors into repeat customers | Digital Liwa Passport QR |
| **5. Local Small Businesses** | Inventory planning & seasonal demand visibility | 14-day Forecast + Nexus AI |
| **6. Hospitality Buyers** (Al Dhafra & Abu Dhabi resorts) | Reliable local sourcing with backup resilience | Regional Command Center |
| **7. Corporate Procurement Teams** | Multi-component UAE heritage gift boxes with budget caps | Opportunity Compiler & Audit Trail |

---

## 3. Proposed 30 / 60 / 90-Day Pilot Progression

### Days 1–30: Stakeholder Discovery & Frictionless Producer Onboarding
- **Activities:** Conduct structured bilingual field interviews with 10–15 Al Dhafra producers (building on informal introductions where participants choose to assist); verify actual product catalogs, realistic daily capacities, food-safety/licensing requirements, and preferred update channels (web vs WhatsApp check-in).
- **Technical Readiness:** Migrate from ephemeral Vercel `/tmp` SQLite demo storage to persistent PostgreSQL + authentication; deploy the 320px mobile polish fix.
- **Exit Gate:** At least 8–10 real producers onboarded with verified bilingual product profiles and self-managed availability updates.

### Days 31–60: Controlled Small Procurement Scenarios & Operational Feedback
- **Activities:** Execute 3–5 small, supervised pilot orders (starting with low-risk non-perishable gift assortments or scheduled weekend repeat orders) with explicit human approval at every step; measure actual producer response times, real transport quotes vs Haversine estimates, and actual workload impact.
- **Technical Readiness:** Calibrate logistics cost parameters and lead times from real Al Dhafra delivery quotes; test real supplier unavailability recovery drill with human coordinator sign-off.
- **Exit Gate:** Documented actual fulfilment rate, real logistics cost variance, and structured usability ratings from real producers and buyers.

### Days 61–90: Commercial Feasibility & Expansion Review (Subject to Participant Agreement)
- **Activities:** Evaluate unit economics using real pilot costs and buyer willingness-to-pay; decide with participating producers whether to formalize recurring hospitality/corporate procurement agreements, introduce persistent cooperative consolidation hubs, or adjust pricing.
- **Exit Gate:** Go/no-go commercialization memo grounded in observed pilot economics rather than synthetic assumptions.

---

## 4. Measurable Pilot KPIs

| KPI | Definition | Target Threshold (90-Day Pilot) |
|---|---|---|
| **Producer Onboarding Completion Time** | Median minutes for a producer to list products & set availability | `< 15 minutes` (EN or AR) |
| **Weekly Availability Freshness** | % of active pilot producers confirming stock at least once/week | `>= 75%` |
| **Pilot Order Fulfilment Rate** | % of confirmed pilot order units delivered within agreed deadline | `>= 90%` |
| **Cooperative Access Share** | % of multi-producer pilot orders including >= 3 independent producers | `>= 60%` |
| **Logistics Cost Calibration Error** | Mean absolute error between model estimate and actual carrier quote | `< 20%` after calibration |
| **Structured Usability Rating** | Median post-session rating from real external testers (1–5 scale) | `>= 4.0 / 5.0` |
