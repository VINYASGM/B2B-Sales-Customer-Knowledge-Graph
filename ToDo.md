# ToDo / Roadmap: Customer Knowledge Graph for B2B Sales

## Phase 0: Workspace Setup & Guardrails [COMPLETED]
- [x] Scaffold workspace from `VINYASGM/antigravity-setup` (`main`)
- [x] Configure metadata (`package.json`, `.antigravity/settings.json`, `.agents/settings.json`)
- [x] Initialize fresh Git repository on `main` (`84144c6`) and verify baseline tests (`52 / 52` passing)
- [x] Refresh Graphify AST topology (`.antigravity/graph.json` and `docs/architecture/`)

## Phase 1: Product & Architecture Definition [COMPLETED]
- [x] Document core mandate, 4 interlocking pillars, and scoping boundary (`PRD.md`)
- [x] Capture Mandatory (12), High-Value (8), Optional/Advanced (7), and Non-Obvious Edge-Case (9) requirements (`PRD.md`)
- [x] Capture UI/UX exploration, trust calibration rules, navigation model, and 7 conceptual components (`PRD.md`, `TRD.md`, `Architecture.md`)
- [x] Define stack-agnostic data contracts & architectural invariants (`TRD.md`, `Architecture.md`)
- [x] Record domain architectural invariants ADR (`docs/adr/0007-domain-architecture-invariants.md`) and UX/trust calibration ADR (`docs/adr/0008-ux-dual-surface-and-trust-calibration.md`)
- [x] Confirm tech stack (self-hosted Docker/K8s, Postgres 17 + pgvector/pg_trgm/btree_gist + RLS, Procrastinate, FastAPI + DuckDB/Splink + PydanticAI, HuggingFace TEI `Qwen3-Embedding-0.6B`, Next.js + shadcn/ui + React Flow + Dexie/Serwist, Caddy)
- [x] Confirm initial MVP data sources (Expanded Shadow-Mode CSV/JSON/NDJSON ingestion, Indian statutory normalizer, pluggable `BaseConnector` interfaces defaulting to fixture/replay in `AIRGAPPED_MODE=true`, Synthetic Indian B2B Gold Eval Fixtures)
- [x] Confirm primary MVP delivery surface (Next.js Web Portal + Stateless Streamable-HTTP MCP Server in FastAPI + OpenAPI/REST; Slack/CRM sidebars & WhatsApp bots deferred to v1.1)
- [x] Record data, SLA, security, compliance & WCAG 2.2 baseline ADR (`docs/adr/0009-data-sla-security-compliance-wcag.md`)
- [x] Record stack selection ADR (`docs/adr/0010-tech-stack-mvp-surfaces-and-connectors.md`)

## Phase 2: Contracts, Compliance & Ingestion Substrate (Must-Have MVP) [IN PROGRESS]
- [ ] Formalize module interfaces & schemas (`design-an-interface` skill) covering all 9 conceptual domains & 5 mandatory edge metadata layers
- [ ] Implement strictly idempotent immutable `RawEpisode` store + `Ghost Erasure` bulk-null anomaly guard + visible connector staleness alerts (`FR-M1`, `EC-3`)
- [ ] Implement unified suppression list (`<2%` pre-send hard-bounce gate), DPDP Section 3(c)(ii) & 22-language notice metadata, 90-day grievance & 48-hour pre-erasure workflows, 1-year security/access logs, 72-hour breach readiness, hashed erasure tombstones, and B2C minor/student partitioning (`FR-M12`, `EC-4`)
- [ ] Implement pre-retrieval RBAC/ABAC/ReBAC permission filter + delegated per-user OAuth for agents/MCP + administrative segregation of duties (`FR-M11`)
- [ ] Implement initial internal & licensed public evidence connectors (no credentialed scraping) with URL/hash/timestamp provenance, model tiering, prompt caching, and enrichment spend caps (`FR-M4`)

## Phase 3: Bi-Temporal Graph & Reversible Entity/Hierarchy Resolution (Must-Have MVP) [PENDING]
- [ ] Implement 4-tier hierarchy model: Commercial Group → Legal Entity (PAN/CIN) → Tax Unit (GSTIN/TAN with state codes `26`/`38`) → Site / Academic Lab (`FR-H1`, `EC-2`, `EC-6`)
- [ ] Implement smart blocking (avoiding $O(n^2)$ comparisons), supernode hub isolation (generic webmail / national distributors), + hybrid deterministic/Fellegi-Sunter/fuzzy ER handling Indian legal suffixes, trade names, generic webmail, and catch-all domains (`FR-M2`, `EC-7`)
- [ ] Implement `possible_match` queue, field survivorship precedence, non-identifying shared-email blacklist, `"Under Resolution Review — Unverified Rollup"` contested banner state, and reversible merge/split with `resolution_version` cascade invalidation (`FR-M3`, `EC-5`)
- [ ] Implement async bi-temporal consolidation + immediate read-your-writes human override overlay (`valid_from`/`valid_until`, `ingested_at`/`invalidated_at`, W3C PROV-O), epistemic tiering, contradiction tracking, and `>90d` contact staleness tagging (`FR-M5`, `FR-M10`, `EC-8`)
- [ ] Build human-curated ground-truth precision/recall evaluation suite (no LLM-as-a-judge-only gating)

## Phase 4: Core B2B Sales Workflows (Must-Have MVP) [PENDING]
- [ ] **Workflow 1 — Account Briefs**: Scannable ~1s pre-call briefs via hybrid pruned graph + raw text/vector retrieval, inline citations, Active Operational Fire circuit breaker, cached-public fallback, and `"Insufficient Evidence"` disclosure (`FR-M6`, `EC-1`, `EC-9`)
- [ ] **Workflow 2 — Territory Queries**: Governed semantic-layer NL + faceted multi-hop queries returning deterministic counts and editable filter chips (`FR-M7`, `EC-9`)
- [ ] **Workflow 3 — Lead Discovery**: ICP/technographic/network/sibling-division/lookalike & missing buying-committee discovery with suppression gating (`FR-M8`)
- [ ] **Workflow 4 — Next-Need Signals**: Internal + external trigger synthesis, owner routing, deduplication, alert-budget tiers, and active-fire suppression (`FR-M9`, `FR-H7`)

## Phase 5: High-Value Revenue, UX & Stewardship Workflows (Should-Have v1.1) [PENDING]
- [ ] Shadow-Mode read-only onboarding pipeline (2–3 CSV/read-only connectors → Graph Health Preview → flagship account brief)
- [ ] 3-layer **Account Brief Knowledge Card Stack** + non-blocking **Inline Provenance & Temporal Inspector Drawer** (`Observed` vs. `Inference`, `Checked — None Found` vs. `Not Checked`, side-by-side conflicts, `>90d` staleness)
- [ ] **NL-to-Structured Territory Query Bar** with visible editable filter chips, hop pills, and sub-second fuzzy global search
- [ ] **Scoped Relationship & Hierarchy Explorer** (`1–2` hops, `<= 25` nodes) synchronized with WCAG 2.2 AA HTML data table, roving-tabindex keyboard nav, non-color redundant encoding, `>= 24×24 px` targets, and `200%–400%` zoom reflow
- [ ] **Bi-Temporal Account Timeline Scrubber** with event clustering, category filters, and `"As-Of Date"` historical view
- [ ] **Stewardship Merge / Split Diff Workbench** + 1-click inline `"Flag-and-Log"` micro-stewardship loop with RevOps adjudication & rep notifications (`FR-H3`)
- [ ] **Signal Triage Feed** with burn-budget controls (`>30%` actionability target), owner routing, and digest batching (`FR-H7`)
- [ ] Informal/operational channel ingestion (WhatsApp Business API, helpdesk, email, BOM/RFQ docs) (`FR-H2`)
- [ ] Whitespace & cross-sell account landscape matrix (`FR-H6`)
- [ ] Native connector integrations (Salesforce, HubSpot, Zoho CRM, Shopify/WooCommerce, Tally/ERP, Zendesk/Freshdesk, Gmail/Outlook, Slack/Teams) with preview-gated write-back (`FR-H4`)
- [ ] Enterprise admin & monitoring: SSO/OIDC/SCIM, API/credit spend caps, 5 Data-Health gauges (duplicate rate, routing completeness, employer accuracy, taxonomy consistency, freshness distribution), pilot empirical p50/p95 SLA calibration, and Signal-to-Meeting analytics
- [ ] Permission-scoped MCP server exposure (stateless-compatible, per-user OAuth, read-only default, tool-call audit trails) (`FR-H5`)
- [ ] Indian statutory & public tender connectors (MCA/CIN/DIN via Probe42/Tofler, GSTN, GeM) with tiered refresh & redistribution controls (`FR-H8`)

## Phase 6: Advanced & Vertical Extensions (Could-Have / Future) [PENDING]
- [ ] Modular **Hardware Design-In Pack**: Prototype-to-production signal engine (`datasheet/sample → dev-kit → custom PCB/3D print → DFM → volume BOM/Gerber ingestion`) + NRND/EOL part obsolescence alerts (`FR-A1`)
- [ ] Collaborative live brief snapshots (`@mentions` across AE ↔ Application Engineer ↔ Support) with internal notes separated from observed facts (`Domain 10`)
- [ ] Champion movement & multi-hop warm-intro graph (via licensed data partners or opt-in communities—zero unauthorized scraping) (`FR-A2`)
- [ ] What-if territory & quota capacity simulator (`FR-A3`)
- [ ] Mobile/offline PWA brief cache & linear Knowledge Card + voice/text field/trade-show capture companion (`FR-A4`)
- [ ] Outcome-linked decision logs, collaborative handoff rooms, and pre-call objection coach (`FR-A5`–`FR-A7`)
