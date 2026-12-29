# Information Architecture Specification

> **Skill:** `information-architecture` (Stage 2 of `ui-new-product`)  
> **Ground Truth Sources:** `docs/ux-research.md`, `PRD.md`, `ADR-0008`, `ADR-0010`

---

## 1. Plain-Language Site Map & Route Tree

Every route uses plain, user-centric labels (1–2 words, zero graph/Cypher jargon):

| Route | Nav Label | Primary User(s) | Primary Objective (1 per view) | URL Query State Contract |
| :--- | :--- | :--- | :--- | :--- |
| `/` | **Accounts** | Rohan, Karthik, All | Sub-second account search, portfolio overview, & flagship quick-jump | `?q=...&status=all\|fire\|contested&tier=...` |
| `/accounts/[id]` | **Account Brief** | Rohan, Karthik | 3-layer pre-call brief, `Phone 1-screen` mode, `Why:` explanations, scoped 1–2 hop explorer + table, bi-temporal timeline, Hardware Design-In, Evidence Drawer | `?tab=brief\|graph\|timeline\|...&asOf=YYYY-MM-DD&evidence=CLAIM_ID&hop=1\|2` |
| `/graph` | **Knowledge Graph** | All | Full-canvas clustered `d3-force`, `Company Tree`, & `Focus` layouts with `Graph \| Heatmap \| Split`, table parity, and dual bi-temporal time travel | *(graph filter / `as_of` / `system_as_of` state)* |
| `/territory` | **Regions** | Vikram, Ananya | NL-to-chip governed multi-hop territory queries, district/PIN lookup, & what-if quota simulator | `?q=...&chips=...&hops=1\|2&sort=...` |
| `/leads` | **Find leads** | Ananya, Rohan | Public lookalike discovery (`order_count = 0`) & DPDP-gated buying-committee candidates | *(industry / PIN prefix / ICP filters)* |
| `/whitespace` | **Sales gaps** | Vikram, Rohan | Account-by-product-category whitespace & cross-sell matrix | *(matrix filter state)* |
| `/signals` | **Alerts** | Ananya, Rohan | Next-Need Signals triage, active-fire pause, draft approval gate, decisions, & calibration | `?filter=all\|actionable\|suppressed&bucket=...` |
| `/stewardship` | **Fix data** | Meera | `possible_match` Merge/Split Diff Workbench, rollback, Flag-and-Log queue, preview-gated write-backs, & 5 Data-Health gauges | `?queue=matches\|flags\|health&case=ID` |
| `/onboarding` | **Import** | Meera, Vikram | Shadow-Mode read-only CSV/JSON/NDJSON/bundle preview, downloadable samples, & incremental events | `?step=upload\|preview\|ready` |
| `/field-capture` | **Notes** | Rohan, Karthik | Offline-capable Dexie-backed field/expo note capture (purged on logout/`401`/`403`) | *(local capture queue)* |
| `/compliance` | **Privacy** | DPO, Admin | DPDP 22-language notices, suppressions, DSR lookup (`ip_address`/`device_id`), 48h erasure jobs, & 90-day grievances | *(tab / lookup state)* |
| `/auth/callback` | *(Callback)* | System | OIDC Authorization Code + PKCE callback handler | `?code=...&state=...` |

---

## 2. Navigation Model (Desktop & Mobile)

- **Desktop (`>= 1024px`):** Persistent left navigation rail (`240px` wide) with:
  - Brand mark + Workspace/Mode indicator (`Demo` / `Live OIDC`)
  - Global `⌘ K` Quick Account Search trigger
  - 10 primary `<nav>` links matching `apps/web/src/components/AppShell.tsx` (`Accounts`, `Knowledge Graph`, `Regions`, `Find leads`, `Sales gaps`, `Alerts`, `Fix data`, `Import`, `Notes`, `Privacy`) using `<a>` + `aria-current="page"` (never `role="menu"`).
  - Compact badge counts on `Alerts` (`Signals`) and `Fix data` (`Stewardship`).
- **Mobile (`320px–1023px`):**
  - Sticky top header with current page title, `Search` button, and **Skip to main content** link (first focusable element).
  - Mobile menu / bottom nav giving `>= 44x44px` tap targets across primary views. *(Note: `Phone 1-screen` mode inside `/accounts/[id]` provides a `100dvh`-fitted call-prep card with `See proof` and `Full brief` toggle.)*

---

## 3. Per-Screen Content Hierarchy & Progressive Disclosure

### `/accounts/[id]` (Flagship Account Brief)
- **Layer 1 — 5-Second Scan Header:**
  - Account Name, 4-tier hierarchy breadcrumb (`Commercial Group → Legal Entity [PAN/CIN] → Tax Unit [GSTIN] → Site`), Owner, and `As-Of` date indicator.
  - **Circuit Breakers (Conditional Top Banners):**
    - `Active Operational Fire` (red semantic banner: blocks/gates outreach actions until acknowledged/resolved).
    - `Under Resolution Review — Unverified Rollup` (amber semantic banner: warns of contested entity merge).
  - Primary CTA: **Approve Outreach Draft** (disabled/gated if Active Fire or Suppressed) | Secondary: **Flag Issue** (`Flag-and-Log`).
- **Layer 2 — 30-Second Structured Tabs (`Brief` | `Graph & Table` | `Timeline`):**
  - **Brief Tab:** Role-adapted Knowledge Cards (Commercial Snapshot, Buying Committee with `>90d` staleness tags & DPDP suppression status, Recent Signals & Operational Context, Open Gaps showing `"Checked — None Found"` vs. `"Not Checked"`). Every fact chip has a clickable citation badge (`[1]`, `[2]`) that opens Layer 3.
  - **Graph & Table Tab:** Scoped `1–2` hop React Flow + Dagre explorer (`<= 25` nodes) **side-by-side or toggled** with a synchronized WCAG 2.2 AA TanStack Table (`<table>`) sharing exact selection/filter state.
  - **Timeline Tab:** Bi-temporal chronological feed with `"As-Of Date"` scrubber and category filters (`Commercial`, `Support`, `Statutory`, `Stewardship`).
- **Layer 3 — On-Demand Non-Blocking Evidence Inspector Drawer:**
  - Slides over right edge on desktop (`420px`), full-height sheet on mobile.
  - Displays: Epistemic badge (`Observed Fact` vs. `AI Inference`), W3C PROV-O source metadata (connector, URL/file, SHA-256 prefix, `valid_from`, `ingested_at`), raw verbatim excerpt, side-by-side conflicting claims (if any), and 1-click **Flag-and-Log** form.
