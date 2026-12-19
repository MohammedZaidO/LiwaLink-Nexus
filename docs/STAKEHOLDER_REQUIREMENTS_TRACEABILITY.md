# LiwaLink Nexus — Stakeholder Requirements Traceability Matrix

This matrix connects the themes explicitly raised by external practitioners **Ubaid ur Rahman (`LL-001`)** and **Abdullah bin Khalid (`LL-002`)** to verified implemented functionality in the frozen public release (`v1.1.0-public-vercel-verified`, commit `a935279`) and clearly distinguishes proposed future improvements.

---

## 1. Requirements Traceability Matrix

| Req ID | Stakeholder Source | Need Emphasized | Current Implementation Status | Verified Artifact / Endpoint / UI (`v1.1.0`) | Proposed Future Improvement (Not Yet in Production) |
|---|---|---|---|---|---|
| **SR-01** | `LL-001` (Ubaid), `LL-002` (Abdullah) | **Producer & farmer visibility** | **Implemented (Verified)** | Discover Liwa producer directory (`GET /api/producers`, `GET /api/producers/{id}`), bilingual EN/AR profiles, town/settlement tags, Digital Liwa Passport QR codes (`POST /api/passports/{id}/stamps`) | Verified Al Dhafra merchant onboarding with real producer profiles and Arabic voice-guided profile setup |
| **SR-02** | `LL-001` (Ubaid), `LL-002` (Abdullah) | **Product presentation** | **Implemented (Verified)** | Producer detail drawers & catalog cards (`GET /api/products`) showing bilingual product titles, unit pricing in AED, minimum order quantities, and lead times | Real producer photography upload workflow with lightweight mobile compression (explicitly avoiding stock/fabricated photos) |
| **SR-03** | `LL-001` (Ubaid), `LL-002` (Abdullah) | **Product availability updates & management** | **Implemented (Verified)** | One-click producer availability toggle (`PATCH /api/producers/{id}/availability`) and per-SKU stock / daily capacity / price editor (`PATCH /api/producers/{id}/products/{product_id}`) in Business Copilot | Low-friction WhatsApp/SMS availability check-in bot for producers with limited desktop time during harvest/festival peaks |
| **SR-04** | `LL-001` (Ubaid), `LL-002` (Abdullah) | **Customer connections & receiving customer orders** | **Implemented (Verified)** | Consent-based Digital Liwa Passport (`PATCH /api/passports/{id}/consent`) + simulated post-festival repeat purchasing (`POST /api/orders` with producer-specific SKU reconciliation, e.g., Al Mirfa Gahwa `5 × AED 54 + AED 49.25 = AED 319.25`) | Real payment gateway integration, UAE logistics carrier API, and Arabic/English order status notifications (simulated in MVP) |
| **SR-05** | `LL-001` (Ubaid) | **Additional business opportunities beyond individual scale** | **Implemented (Verified)** + **Experimental Extension** | Verified: Cooperative MILP order allocation (`POST /api/optimize`, `POST /api/orders`) splitting 200-box corporate demand across 5 local producers (`HHI 0.202`, `0` violations). Experimental branch (`devin/experimental-opportunity-compiler-and-320px-fix`): Regional Economic Opportunity Compiler (`POST /api/opportunities/compile`) computing Cooperative Opportunity Uplift and explainable infeasibility | Multi-buyer standing corporate/hospitality procurement portals with formal SLA agreements after pilot validation |
| **SR-06** | `LL-001` (Ubaid) | **Practical operational support for local producers** | **Implemented (Verified)** | Business Copilot inventory/margin table, 14-day demand forecast (`GET /api/forecast`), bilingual EN/AR tool-connected Nexus AI (`POST /api/agent/chat`), and human-approved disruption recovery (`POST /api/orders/{id}/disrupt`, `POST /api/disruptions/{id}/approve`) | Fix minor 16px `<select>` overflow at 320px EN Business Copilot (ready on experimental branch); real POS/accounting CSV import for pilot producers |

---

## 2. Onboarding Simplicity Safeguard

A key architectural principle derived from both stakeholders' feedback is that **advanced regional optimization must never complicate basic producer participation**:

- **Producer-Facing Surface (`Business Copilot`):** A local farmer or artisan only needs to manage three everyday controls — **(1) Available / Unavailable toggle**, **(2) Stock & daily capacity numbers**, and **(3) Unit price / lead time** — in English or Arabic RTL.
- **Complexity Encapsulation (`Regional Command Center`):** All mixed-integer linear programming (COIN-OR CBC MILP), fairness concentration bounds, multi-component bill-of-materials matching, and disruption re-optimization run automatically behind the buyer/coordinator interface without requiring producers to understand optimization mathematics.
- **Human-in-the-Loop Governance:** No producer is silently committed to an order or disruption reassignment without explicit confirmation and audit logging.
