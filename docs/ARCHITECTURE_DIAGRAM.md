# LiwaLink Nexus — System Architecture Diagram

```mermaid
flowchart TB
    subgraph FE["Frontend — Next.js 15 • React 19 • TypeScript • Tailwind CSS (EN + Arabic RTL)"]
        V["Discover Liwa\n(Visitor Storefront, QR Booth Scanner,\nConsent-First Digital Passport,\nPost-Festival Repeat Orders)"]
        B["Nexus Business Copilot\n(Inventory, Gross Margins,\nIncoming Cooperative Orders,\n14-Day Forecast & Next Actions)"]
        C["Regional Command Center\n(OR-Tools MILP Studio, Budget Governance,\nDisruption Recovery & Audit Trail,\nMapLibre Digital Twin, Impact, Research)"]
        A["Nexus Intelligence Drawer\n(Bilingual EN/AR Chat,\nLive Tool Traces,\nExplicit Draft Confirmation Gate)"]
    end

    subgraph API["Backend API — FastAPI + Pydantic v2 (Port 8000, Integer Minor Currency: fils)"]
        R1["Catalog, Passport & QR Routes\n/api/producers • /api/products • /api/passports"]
        R2["Optimization, Orders & Recovery\n/api/optimize • /api/orders • /api/orders/{id}/disrupt"]
        R3["Analytics, Twin & Research\n/api/business • /api/forecast • /api/impact • /api/digital-twin"]
        R4["Deterministic 12-Tool AI Agent\n/api/agent/chat (Zero External LLM Cost)"]
    end

    subgraph CORE["Scientific & Intelligence Core"]
        MILP["Google OR-Tools CBC MILP\nExact x[s,p], z[s,p], y[s], u[p], M\n+ 3 Baselines + 0-Violation Verifier"]
        DISR["Autonomous Disruption Recovery\nLocks Unaffected Allocations,\nRe-Optimizes Remainder, Human Approval Gate"]
        FC["scikit-learn Demand Forecaster\nChronological 80/20 Split,\nGBR + P10/P90 Quantiles vs Naive/MA7"]
        REC["Hybrid TF-IDF Recommender\nSemantic Retrieval + Budget/Season/Passport"]
        IMP["Impact & GeoJSON Digital Twin\nHHI, Gini, Local Value Retained,\nStraight-Line Haversine Distance Estimates"]
    end

    subgraph DB["Persistence — SQLite WAL Mode (Foreign Keys Enforced)"]
        T1[("producers & products\n10 Fictional Al Dhafra Producers\nVerified Public Settlement Coords")]
        T2[("passports & passport_stamps\nZero-PII Consent Tracking")]
        T3[("orders, order_allocations,\ndisruption_events, audit_trail\nIdempotent Simulated Orders")]
        T4[("daily_sales_history\n180-Day Synthetic Series (seed=42)")]
    end

    V --> R1
    V --> R2
    B --> R3
    C --> R2
    C --> R3
    A --> R4

    R2 --> MILP
    R2 --> DISR
    R3 --> FC
    R3 --> IMP
    R1 --> REC
    R4 --> MILP
    R4 --> DISR
    R4 --> FC
    R4 --> REC
    R4 --> IMP

    MILP --> DB
    DISR --> DB
    FC --> DB
    REC --> DB
    IMP --> DB
```

## Key Architectural Guarantees
- **Financial Precision:** All monetary values are stored and computed in integer **fils** (`100 fils = 1 AED`) with idempotency keys on order creation.
- **No Silent Mutations:** Disruption recovery preserves all unaffected confirmed allocations and keeps revised plans in `pending_approval` until explicit human sign-off commits Plan v2 to `audit_trail`.
- **No Silent Infeasible / Over-Budget Confirmations:** Parameter edits invalidate stale previews; 0-unit infeasible plans are blocked; over-budget or partially fulfilled plans require explicit operator acknowledgment before confirmation.
- **Zero-PII Privacy & Zero Real Payments:** Digital Passports collect no personal phone/email without opt-in consent, and all orders are explicitly marked simulated.
