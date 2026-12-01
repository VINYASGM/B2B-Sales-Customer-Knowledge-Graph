# ADR-0008: Role-Adaptive Dual-Surface UX, Graph-Hairball Prohibition & Trust Calibration

- **Status**: Accepted
- **Date**: 2026-12-01
- **Authors**: User / Antigravity
- **Tags**: #ux #architecture #trust-calibration #accessibility #progressive-disclosure

## Context & Problem Statement
Master-data hubs and knowledge graph products fail sales adoption when their UI mirrors underlying graph storage (full-database node-link webs, Cypher/SPARQL syntax) rather than sellers' high-interruption workflows. Furthermore, HCI research (CHI, Stanford CSCW, Microsoft Research Aether) shows that verbose self-rationalizing AI explanations increase blind overreliance while opaque inaccuracies cause rapid trust collapse.

## Decision Drivers
- Dissolve four seller anxieties: pre-call embarrassment, CRM surveillance, tool-sprawl exhaustion, and AI skepticism.
- Deliver instant Time-to-Value without risky Day-1 CRM write-back or tutorial modals.
- Calibrate user trust via primary evidence inspection, explicit uncertainty states, and human approval gates.
- Ensure accessibility (WCAG 2.2) and mobile/low-connectivity usability for field/industrial reps.

## Considered Options
1. Full-database 3D/force-directed graph explorer + freeform AI chat essay + forced onboarding tour.
2. Role-Adaptive Dual-Surface UX built on Knowledge Cards, Chronological Timelines, scoped 1–2 hop visual/tabular explorers, Shadow-Mode onboarding, and strict CHI/CSCW trust calibration rules.

## Decision Outcome
Chosen Option: **Option 2** — Enforce the following UX and interaction invariants:
1. **No Raw Graph Hairballs**: Default surfaces are Knowledge Cards and Chronological Timelines; visual node-link explorers are strictly on-demand, scoped to `1–2` hops (`<= 15–25` focal nodes), and synchronized with a WCAG 2.2 keyboard-navigable tree/table view.
2. **Role-Adaptive Dual-Surface Model**: Ambient + Action-Queue frontline surfaces (pre-meeting brief push, daily digests, CRM sidebar, MCP) deep-link into the Web Account Hub, Territory Query Studio (NL compiling visibly to editable filter chips), and Stewardship Workbench.
3. **Shadow-Mode Instant Proof Onboarding**: Read-only Day-1 ingestion yields a Graph Health Preview and opens straight onto one familiar flagship account with clickable source proofs.
4. **3-Layer Information Hierarchy**: Layer 1 (5s scan) → Layer 2 (30s structured cards) → Layer 3 (on-demand non-blocking Evidence Inspector Drawer; no hover-only provenance).
5. **5 Trust Calibration Rules**: Primary raw evidence over verbose AI rationales; neutral non-anthropomorphic draft/suggestion framing; side-by-side Conflict Indicators & `>90d` Freshness Decay badges; visual separation of Observed Facts vs. AI Inferences; explicit `"Not Checked"` vs. `"Checked — None Found"` states.
6. **Blast-Radius Automation Gates**: 100% of external customer outreach, borderline merges/splits, conflicting CRM write-backs, and territory boundary shifts require explicit human approval.

### Positive Consequences
- Maximizes frontline adoption among time-pressured reps while protecting buyer credibility and WCAG 2.2 accessibility.

### Negative Consequences / Tradeoffs
- Maintaining synchronized visual + tabular explorers and persisting indexed raw source excerpts adds frontend and storage scope.

## Invariants & Compliance Rules
- No UI surface may expose raw Cypher/SPARQL to reps, render un-scoped `>25`-node graph hairballs by default, hide provenance behind hover-only tooltips, or allow autonomous unreviewed outbound customer messaging.
