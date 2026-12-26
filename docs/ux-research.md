# UX Research Brief — Customer Knowledge Graph for B2B Sales

> **Skill:** `ui-research` (Stage 1 of `ui-new-product`)  
> **Ground Truth Sources:** `PRD.md`, `ADR-0008`, `ADR-0009`, `ADR-0010`

---

## 1. Verified Product Context & Real-World Constraints

- **Product:** Evidence-Backed, Bi-Temporal Customer Knowledge Graph & Revenue Intelligence Layer for Indian & global B2B sales teams (hardware/industrial, robotics, IoT, EV, academic/enterprise).
- **Deployment & Network Reality (`ADR-0010`):** Self-hosted Docker/K8s in private India VPC or `AIRGAPPED_MODE=true`. Field reps (`Rohan`, `Karthik`) check pre-call briefs on 4 GB RAM Android smartphones over intermittent mobile networks; RevOps (`Meera`) and VPs (`Vikram`) run multi-hop queries and merge/split workbenches on desktop.
- **Hard UX & Compliance Floor (`ADR-0008`, `ADR-0009`):**
  - **No Graph Hairballs:** Default to Knowledge Cards + Chronological Timelines. Scoped visual explorer strictly `1–2` hops (`<= 25` nodes) paired with a WCAG 2.2 AA keyboard-navigable `<table>`.
  - **Trust Calibration:** Primary raw evidence over AI prose; `Observed Fact` vs. `AI Inference` visual separation; side-by-side conflicts; `>90d` staleness badges; explicit `"Checked — None Found"` vs. `"Not Checked"`.
  - **Blast-Radius Gate:** 100% human approval for external outreach, borderline merges/splits, and CRM write-backs.
  - **Accessibility:** WCAG 2.2 Level AA (4.5:1 text / 3:1 UI contrast, APCA Lc 75 body / Lc 60 display, `>= 24x24 px` targets with `44–48 px` touch goal, `200%–400%` zoom reflow, `prefers-reduced-motion`).

---

## 2. Primary User Roles & Jobs-to-be-Done (JTBD)

| Persona (Verified `PRD.md`) | Frequency & Context | Core Job-to-be-Done | Failure Tolerance |
| :--- | :--- | :--- | :--- |
| **Rohan** (Technical AE / KAM) | Daily, 15 min pre-call (mobile & desktop) | Scan account hierarchy, active support fires, recent orders, and buying committee in `< 1s` without pre-call embarrassment. | **Zero** tolerance for stale contacts, missed escalations, or hallucinated facts. |
| **Ananya** (Outbound SDR) | Daily high-volume desktop | Discover lookalike/sibling-division leads & act on Next-Need Signals while respecting DPDP suppression (`<2%` bounce gate). | **Zero** tolerance for emailing suppressed or unverified contacts. |
| **Vikram** (VP Sales) | Weekly/daily desktop | Run NL + faceted multi-hop territory queries with deterministic counts and inspect pipeline/signal-to-meeting health. | **Low** tolerance for opaque "black-box" counts or uneditable AI filters. |
| **Meera** (RevOps / Data Steward) | Daily desktop | Adjudicate `possible_match` merges/splits, resolve GSTIN/PAN/CIN hierarchy conflicts, and monitor 5 Data-Health gauges. | **Zero** tolerance for irreversible merges or lost provenance. |
| **Karthik** (Application / Pre-Sales Engineer) | Pre-call / DFM review | Inspect technical hardware/BOM/support context and collaborate with AEs via cited brief snapshots. | **Low** tolerance for mixing unverified internal notes with observed facts. |

---

## 3. Critical User Journeys & Error/Edge-Case Recovery

1. **Pre-Call Account Brief Scan (`Rohan`):**
   - *Entry:* Search or click flagged account → **Layer 1 (5s scan):** Account identity, 4-tier hierarchy badge (`Commercial Group → Legal Entity [PAN/CIN] → Tax Unit [GSTIN] → Site`), **Active Operational Fire** banner (if P1 ticket/overdue escalation exists, blocks outreach CTA), **Contested Cluster** banner (`"Under Resolution Review — Unverified Rollup"` if unverified merge exists).
   - *Error/Edge Recovery:* If external enrichment is offline/air-gapped, show cached public evidence with explicit `"Not Checked"` / `"Cached"` timestamp—never block the brief.
2. **Evidence & Contradiction Verification (`Rohan` / `Meera`):**
   - *Trigger:* Click any claim or conflict badge → **Layer 3 (Non-blocking Evidence Inspector Drawer):** Shows raw source excerpt, W3C PROV-O source URL/hash/timestamp, `Observed` vs. `Inference` tag, side-by-side conflicting values, and 1-click **"Flag-and-Log"** micro-stewardship action.
3. **NL-to-Structured Territory Query (`Vikram`):**
   - *Trigger:* Type natural language query → Compiles visibly into **editable filter chips** and **hop pills** (`1-hop`, `2-hop`) + deterministic count + TanStack Table results.
   - *Error/Edge Recovery:* Zero results or ambiguous term → Clear explanation + 1-click chip removal/reset, never raw Cypher/SQL.
4. **Reversible Merge / Split Adjudication (`Meera`):**
   - *Trigger:* Open `possible_match` queue → Side-by-side field survivorship diff (PAN/CIN/GSTIN/Email) + shared-email blacklist warning + **Approve Merge** or **Split & Invalidate Rollup** (`resolution_version` cascade).

---

## 4. Ranked UX Gaps & Mitigations (P0 / P1 / P2)

- **P0 — Pre-Call Embarrassment / Active Fire Blindness:** Mitigated by prominent top-of-brief **Active Operational Fire** circuit breaker that visually gates outreach actions.
- **P0 — AI Hallucination & Overreliance:** Mitigated by inline citations opening the non-blocking **Evidence Drawer** + strict **Observed Fact vs. AI Inference** visual badges.
- **P0 — Graph Hairball Cognitive Overload & A11y Failure:** Mitigated by `<= 25` node 1–2 hop React Flow explorer synchronized 1:1 with a WCAG 2.2 AA `<table>`.
- **P1 — Opaque NL Query Counts:** Mitigated by visible, editable filter chips + deterministic count badge.
- **P1 — Stale / Contested Entity Rollups:** Mitigated by `>90d` freshness decay tags and `"Under Resolution Review — Unverified Rollup"` banner.
- **P2 — Onboarding Friction:** Mitigated by Shadow-Mode read-only preview jumping straight to a flagship familiar account.

---

## 5. Explicit Assumptions & Open Questions
- **Assumed (for standalone frontend MVP):** Until `apps/api/` is wired, the frontend runs against typed domain contracts backed by realistic **Synthetic Indian B2B Gold Eval Fixtures** (`Bajaj Precision Robotics`, `Aether EV Systems`, `IIT Madras Robotics Lab`, `Vardhman Industrial Drives`) with full interactive state (flagging, merging, splitting, filtering, as-of date scrubbing, draft approval).
