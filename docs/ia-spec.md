# Information Architecture Specification

> **Skill:** `information-architecture` (Stage 2 of `ui-new-product`)  
> **Ground Truth Sources:** `docs/ux-research.md`, `PRD.md`, `ADR-0008`, `ADR-0010`

---

## 1. Plain-Language Site Map & Route Tree

Every route uses plain, user-centric labels (1–2 words, zero graph/Cypher jargon):

| Route | Nav Label | Primary User(s) | Primary Objective (1 per view) | URL Query State Contract |
| :--- | :--- | :--- | :--- | :--- |
| `/` | **Accounts** | Rohan, Karthik, All | Sub-second account search, portfolio overview, & flagship quick-jump | `?q=...&status=all\|fire\|contested&tier=...` |
| `/accounts/[id]` | **Account Brief** | Rohan, Karthik | 3-layer pre-call brief, scoped 1–2 hop explorer + table, bi-temporal timeline, Evidence Drawer | `?tab=brief\|graph\|timeline&asOf=YYYY-MM-DD&evidence=CLAIM_ID&hop=1\|2` |
| `/territory` | **Territory** | Vikram, Ananya | NL-to-chip governed multi-hop territory queries & deterministic account counts | `?q=...&chips=...&hops=1\|2&sort=...` |
| `/signals` | **Signals** | Ananya, Rohan | Next-Need Signals & Lead Discovery triage with suppression & human-approval draft gate | `?filter=all\|actionable\|suppressed&bucket=...` |
| `/stewardship` | **Stewardship** | Meera | `possible_match` Merge/Split Diff Workbench, Flag-and-Log queue, & 5 Data-Health gauges | `?queue=matches\|flags\|health&case=ID` |
| `/onboarding` | **Import** | Meera, Vikram | Shadow-Mode read-only CSV/JSON/NDJSON preview → Graph Health Preview → flagship account | `?step=upload\|preview\|ready` |

---

## 2. Navigation Model (Desktop & Mobile)

- **Desktop (`>= 1024px`):** Persistent left navigation rail (`240px` wide, collapsible to icon+label or compact rail) with:
  - Brand mark + Workspace/Mode indicator (`Shadow Mode` / `Air-Gapped Ready`)
  - Global `⌘ K` Quick Account Search trigger
  - 5 primary `<nav>` links (`Accounts`, `Territory`, `Signals`, `Stewardship`, `Import`) using `<a>` + `aria-current="page"` (never `role="menu"`).
  - Compact Data-Health & Stewardship badge count on `Stewardship` and `Signals`.
- **Mobile (`320px–1023px`):**
  - Sticky top header (`56px`) with current page title, `Search` button, and **Skip to main content** link (first focusable element).
  - Persistent bottom tab bar (`56px` + safe-area inset) with the 4 high-frequency destinations (`Accounts`, `Territory`, `Signals`, `Stewardship`) + `Import` accessible from header/menu. Every tap target `>= 44x44px`.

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
