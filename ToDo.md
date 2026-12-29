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

## Phase 2: Contracts, Compliance & Ingestion Substrate (Must-Have MVP) [COMPLETED]
- [x] Formalize module interfaces & schemas (`design-an-interface` skill) covering all 9 conceptual domains & 5 mandatory edge metadata layers (`apps/api/app/graph/contracts.py`)
- [x] Implement strictly idempotent immutable `RawEpisode` store + `Ghost Erasure` bulk-null anomaly guard + visible connector staleness alerts (`FR-M1`, `EC-3`)
- [x] Implement unified suppression list (`<2%` pre-send hard-bounce gate), DPDP Section 3(c)(ii) & 22-language notice metadata, 90-day grievance & 48-hour pre-erasure workflows, 1-year security/access logs, 72-hour breach readiness, hashed erasure tombstones, and B2C minor/student partitioning (`FR-M12`, `EC-4`)
- [x] Implement pre-retrieval RBAC/ABAC/ReBAC permission filter + delegated per-user OAuth for agents/MCP + administrative segregation of duties (`FR-M11`)
- [x] Implement initial internal & licensed public evidence connectors (no credentialed scraping) with URL/hash/timestamp provenance, model tiering, prompt caching, and enrichment spend caps (`FR-M4`) — live HTTP + replay adapters complete for all 8 connectors (`TallyPrime`, `HubSpot`, `ZohoCRM`, `Zendesk`, `Probe42`, `Tofler`, `GSTN`, `GeM`)

## Phase 3: Bi-Temporal Graph & Reversible Entity/Hierarchy Resolution (Must-Have MVP) [COMPLETED]
- [x] Implement 4-tier hierarchy model: Commercial Group → Legal Entity (PAN/CIN) → Tax Unit (GSTIN/TAN with state codes `26`/`38`) → Site / Academic Lab (`FR-H1`, `EC-2`, `EC-6`)
- [x] Implement smart blocking (avoiding $O(n^2)$ comparisons), supernode hub isolation (generic webmail / national distributors), + hybrid deterministic/Fellegi-Sunter/fuzzy ER handling Indian legal suffixes, trade names, generic webmail, and catch-all domains (`FR-M2`, `EC-7`)
- [x] Implement `possible_match` queue, field survivorship precedence, non-identifying shared-email blacklist, `"Under Resolution Review — Unverified Rollup"` contested banner state, and reversible merge/split with `resolution_version` cascade invalidation (`FR-M3`, `EC-5`)
- [x] Implement async bi-temporal consolidation + immediate read-your-writes human override overlay (`valid_from`/`valid_until`, `ingested_at`/`invalidated_at`, W3C PROV-O), epistemic tiering, contradiction tracking, and `>90d` contact staleness tagging (`FR-M5`, `FR-M10`, `EC-8`)
- [x] Build human-curated ground-truth precision/recall evaluation suite (`evals/test_gold_evals.py`)

## Phase 4: Core B2B Sales Workflows (Must-Have MVP) [COMPLETED]
- [x] **Workflow 1 — Account Briefs**: Scannable ~1s pre-call briefs via hybrid pruned graph + raw text/vector retrieval, inline citations, Active Operational Fire circuit breaker, cached-public fallback, and `"Insufficient Evidence"` disclosure (`FR-M6`, `EC-1`, `EC-9`)
- [x] **Workflow 2 — Territory Queries**: Governed semantic-layer NL + faceted multi-hop queries returning deterministic counts and editable filter chips (`FR-M7`, `EC-9`)
- [x] **Workflow 3 — Lead Discovery**: ICP/technographic/network/sibling-division/lookalike & missing buying-committee discovery with suppression gating (`FR-M8`)
- [x] **Workflow 4 — Next-Need Signals**: Internal + external trigger synthesis, owner routing, deduplication, alert-budget tiers, and active-fire suppression (`FR-M9`, `FR-H7`)

## Phase 5: High-Value Revenue, UX & Stewardship Workflows (Should-Have v1.1) [COMPLETED — Live Credentials/Traffic Pending]
- [x] Shadow-Mode read-only onboarding pipeline (2–3 CSV/read-only connectors → Graph Health Preview → flagship account brief)
- [x] 3-layer **Account Brief Knowledge Card Stack** + non-blocking **Inline Provenance & Temporal Inspector Drawer** (`Observed` vs. `Inference`, `Checked — None Found` vs. `Not Checked`, side-by-side conflicts, `>90d` staleness)
- [x] **NL-to-Structured Territory Query Bar** with visible editable filter chips, hop pills, and sub-second fuzzy global search
- [x] **Scoped Relationship & Hierarchy Explorer** (`1–2` hops, `<= 25` nodes) synchronized with WCAG 2.2 AA HTML data table, roving-tabindex keyboard nav, non-color redundant encoding, `>= 24×24 px` targets, and `200%–400%` zoom reflow
- [x] **Bi-Temporal Account Timeline Scrubber** with event clustering, category filters, and `"As-Of Date"` historical view
- [x] **Stewardship Merge / Split Diff Workbench** + 1-click inline `"Flag-and-Log"` micro-stewardship loop with RevOps adjudication & rep notifications (`FR-H3`)
- [x] **Signal Triage Feed** with burn-budget controls (`>30%` actionability target), owner routing, and digest batching (`FR-H7`)
- [x] Informal/operational channel parser + signed HMAC-SHA256 webhook endpoint (`apps/api/app/ingestion/bom_rfq.py`, `POST /api/onboarding/channel-message`, `POST /api/onboarding/webhooks/{channel}` fail-closed with ±300s replay guard) (`FR-H2`)
- [x] Whitespace & cross-sell account landscape matrix API + `/whitespace` UI (`FR-H6`, `GET /api/accounts/whitespace`)
- [x] Preview-gated connector write-back planner, hash-bound approval, replay/live HTTP executor, PostgreSQL 17 RLS table (`ckg_writeback_plans`, migration `0007`), and `/stewardship` UI panel (`FR-H4`)
- [x] Enterprise admin & monitoring: SSO/OIDC/SCIM, 5 Data-Health gauges, and Signal-to-Meeting analytics API (`GET /api/signals/analytics`); pilot empirical p50/p95 SLA calibration requires live traffic
- [x] Permission-scoped MCP server exposure (stateless-compatible, per-user OAuth, read-only default, tool-call audit trails) (`FR-H5`)
- [x] Indian statutory & public tender connectors (MCA/CIN/DIN via Probe42/Tofler, GSTN, GeM) live HTTP + replay adapters (`FR-H8`; live credentials/redistribution config external)

## Phase H: Live Stack Boot & Verification [COMPLETED]
- [x] Generate `deploy/.env` (gitignored, 5 CSPRNG 36-char secrets, zero assignment placeholders)
- [x] Validate deploy shell scripts (`bash -n deploy/scripts/*.sh deploy/postgres/01-init-roles.sh` exit `0`)
- [x] Validate Compose config (`docker compose --env-file deploy/.env -f deploy/docker-compose.yml config --quiet` exit `0`) & `test_phase10_deploy_auth_contract.py` (`5 passed`)
- [x] Start live stack (`docker compose up --build -d`) with `ckg-postgres`, `ckg-keycloak`, `ckg-keycloak-db`, `ckg-tei`, `ckg-api`, `ckg-worker`, `ckg-web`, `ckg-caddy` healthy/running
- [x] Verify `migrate` exits `0` (`0007_writebacks_and_phase6_rls`), `/ready` 200 (`postgres` + `tei`), `/metrics` internal-only (`404` external / `200` internal), `/admin` blocked (`404`), `/realms/thinkgraph/.well-known/openid-configuration` `200`, unauthenticated `/api/accounts` & `/api/accounts/whitespace` `401` (OIDC logout Dexie purge covered in `oidc-auth.test.ts`; interactive browser SSO flow recommended)
- [x] Run live PostgreSQL 17 RLS isolation checks against `ckg_app` (`rolbypassrls = f`) across projections, flags, write-backs, snapshots, notes, and decision logs + backup/restore drill (`31` RLS tables restored, SHA-256 verified)

## Phase 6: Advanced & Vertical Extensions (Could-Have / Future) [COMPLETED]
- [x] Modular **Hardware Design-In Pack**: Prototype-to-production signal engine (`datasheet_sample → dev_kit → custom_pcb_3d → dfm_review → volume_bom`) + NRND/EOL part obsolescence alerts (`apps/api/app/packs/hardware_design_in.py`, `/api/accounts/{id}/hardware-design-in*`, Account Hub tab) (`FR-A1`)
- [x] Collaborative live brief snapshots & cross-functional handoff notes (`@mentions` across AE ↔ FAE ↔ Support) with `INTERNAL_NOTE` / `SNAPSHOT_POINT_IN_TIME` separated from `OBSERVED_FACT`, RLS-backed (`ckg_brief_snapshots`, `ckg_account_notes`) (`Domain 10`, `FR-A6`)
- [x] Champion movement & multi-hop warm-intro graph across authorized accounts only (DPDP-suppressed & B2C minor/student excluded, zero unauthorized scraping) (`apps/api/app/workflows/champion_graph.py`, `GET /api/accounts/{id}/warm-intros`) (`FR-A2`)
- [x] What-if territory & quota capacity simulator (`apps/api/app/workflows/territory_simulator.py`, `POST /api/territory/simulate`, `/territory` UI panel) (`FR-A3`)
- [x] Mobile/offline PWA brief cache & field/trade-show capture companion (Dexie v2 `fieldCaptures` queue purged on logout/`401`/`403`, optional Web Speech fallback, `POST /api/onboarding/field-capture`, `/field-capture` route) (`FR-A4`)
- [x] Outcome-linked decision logs & aggregate signal-bucket calibration (RLS-backed `ckg_decision_logs`, EU AI Act compliant non-individual scoring) and pre-call objection/readiness coach (`AI_INFERENCE` + Art. 50 disclosure + `"Insufficient Evidence"` state) (`FR-A5`, `FR-A7`)


## Phase 11: Full-Canvas `/graph`, Rich Multi-Entity Data, Per-Node Evidence & Dual Bi-Temporal Time-Travel [COMPLETED — Browser Visual QA Pending Remote Debug]
- [x] `ADR-0015` + `DESIGN.md` dual theme (dark violet/cyan/mint default + WCAG 2.2 AA light theme)
- [x] Frozen domain contracts (`contracts.py`, `domain.ts`) + expand-only Alembic migration `0008_evidence_reviews_docs` (`ckg_evidence_reviews`, `ckg_source_documents`, RLS forced)
- [x] Upgraded `scripts/seed-showcase.py` (6 conglomerates, 14 accounts, 114 unique nodes, 287 relational edges w/ 0 orphan UUIDs, 370 unique provenance records, 28 source docs, 24–36 mo bi-temporal history) + `seed.py` & `fixtures.ts`
- [x] Upgraded `ckg.bundle.v1` ingestion pipeline, per-item flat CSV provenance, `scripts/showcase_bundle.json`, packaged samples in `apps/api/app/ingestion/samples/`, and `GET /api/onboarding/samples/{kind}`
- [x] Implemented `bitemporal_query.py`, `GET /api/graph`, dual `as_of` + `system_as_of` `/api/accounts/{id}`, `GET /api/accounts/{id}/evidence`, `POST /api/accounts/{id}/evidence/{provenance_id}/review` (RBAC + audited + RLS)
- [x] Installed `d3-force` + `@types/d3-force`, added `layouts.ts`, `BiTemporalControlBar.tsx`, `GlobalGraphCanvas.tsx`, `/graph` route, theme-aware `globals.css`, upgraded `EvidenceDrawer.tsx`, `ScopedGraphExplorer.tsx` (`<=25` cap + edge clicks + table zoom), `AccountTimeline.tsx`, `accounts/[id]/page.tsx` (Commercial & Activity tab + synced time travel), and `onboarding/page.tsx`
- [x] Rebuilt live Docker stack (`migrate` exit `0`, `api`/`worker`/`web` healthy), reseeded Postgres 17, verified `33` RLS-forced tables, `0` orphan edge endpoints/evidence IDs, distinct Sahyadri hashes (`5d364844` vs `c9db1e70`), and refreshed Graphify (`2898` nodes, `8210` edges)
- [ ] Run interactive live browser QA on `/graph`, `/accounts/sahyadri-aerospace-foundry?tab=graph`, and `/onboarding` once Chrome remote debugging is enabled (`chrome://inspect/#remote-debugging`)

## Phase 13: Pre-Evals & 6 Bonus Features (Strict TDD) [COMPLETED — Browser Visual QA Pending]
- [x] Created isolated feature branch `feat/pre-evals-and-bonus-features` from `main` (unrelated dirty files preserved) and recorded `docs/adr/0017-pre-evals-and-bonus-features.md` (`ADR-0016` already occupied by commerce/DPDP DSR ADR)
- [x] **WP1 — Indian Naming Edge Cases** (`normalizer.py`, `blocking.py`, `matcher.py`): legal suffix rules, `_ABBREVIATION_MAP`, `_INDIAN_TOKEN_ALIASES`, `transliterate_indian_name`, `phonetic_company_key`, `phonetic:<key>` blocking, core-brand conflict guard, and role-email domain anchor fix
- [x] **WP2 — Resilient PIN-to-District Reasoning** (`normalizer.py`, `matcher.py`, `territory_query.py`): `PIN_PREFIX3_DISTRICTS`, `PIN_PREFIX2_REGIONS`, `resolve_indian_pin_location` (1-digit typo repair w/ penalty+warning; fail-closed on `0`/`9` or `>=2` diffs), soft `postal_district` corroboration, and territory district enrichment
- [x] **WP3 — Harder Labelled ER Benchmark** (`evals/fixtures/hard_messy_er_benchmark.json`, `evals/run_er_benchmark.py`, `evals/test_hard_er_benchmark.py`): 128 pairs across 8 adversarial categories — **98.44% Match Rate, 0.00% False-Merge Rate, 100.00% Precision & Recall, 0 supernode / 0 PIN-only false merges**
- [x] **WP4 — Explain Inferred Facts & Explicit `"unknown"` State** (`contracts.py`, `apps/api/app/graph/explanations.py`, `corroboration.py`, `next_need_signals.py`, `account_brief.py`, `lead_discovery.py`, `objection_coach.py`, `domain.ts`, `AccountBriefSections.tsx`): plain-English `explanation` on all inferred objects + explicit `"unknown"` state for thin-evidence accounts (`0` orders/sessions/signals/claims or single weak source `< 45%`)
- [x] **WP5 — One-Screen Mobile Prep & Latency Harness** (`MobileOneScreenBrief.tsx`, `accounts/[id]/page.tsx`, `scripts/benchmark_latency.py`): `100dvh` safe-area layout, `>= 44px` tap targets, DPDP contact filter, 1-tap `See proof`, `Phone 1-screen` / `Full brief` toggle, and reproducible p50/p95 latency harness
- [x] Verification passed: `evals/` `7/7`, API unit `282/282` non-docker + `5/5` deploy contract = `287/287`, web tests `34/34`, `typecheck`/`lint`/`build` exit `0` (`14/14` static pages), `graphify` refreshed (`2860` nodes, `7055` edges)
- [x] Run interactive live browser QA on `MobileOneScreenBrief` (375px viewport) and `AccountBriefSections` `Why:`/fire-paused UI (verified via browser subagent; fixed duplicate hero `<header>` in `Phone 1-screen` mode, `top: 736px → 188px`)
- [ ] Optional polish: tighten `MobileOneScreenBrief` vertical padding so bottom `See proof`/`Full brief` CTAs sit above fixed `"Phone menu"` without scroll on `375×812`, promote card title to `<h1>` when in `Phone 1-screen` mode, add `favicon.ico`, and fix pre-existing `AppShell.tsx` 375px header truncation (`ThinkGra...`) / `"Knowledge Graph"` wrap

## Phase 14: User Documentation & Citation-Backed Doc Sync [COMPLETED — Follow-Up Fixes Noted]
- [x] Author root [README.md](README.md) (Path A local dev + Path B Docker Compose quickstart, 12-route UI guide, sample/ingestion flows, 7-tool MCP examples, config table, test/eval commands, doc index)
- [x] Author [docs/user-guide.md](docs/user-guide.md) (Diátaxis How-To Guide across sign-in/roles, Shadow Mode import, call prep, `/graph` + bi-temporal travel, territory/leads/whitespace/signals, stewardship/write-backs, offline notes, DPDP DSR, MCP)
- [x] Author [docs/api-reference.md](docs/api-reference.md) (code-verified REST, SSE, MCP, connector env vars, Procrastinate tasks, Alembic `0001`–`0009`) and [CHANGELOG.md](CHANGELOG.md) (Keep a Changelog 2.0.0 `[Unreleased]`)
- [x] Sync `PRD.md`, `TRD.md`, `Architecture.md` (C4 Level-2 container diagram), `docs/ia-spec.md` (12 real routes + `AppShell.tsx` labels), `deploy/RUNBOOK.md` (Alembic `0009`, Keycloak user provisioning, showcase seed), `State.md`, and `context.md` (fixed stale repo path and branch)
- [ ] Wire `GET /.well-known/oauth-protected-resource` in `apps/api/app/main.py` calling existing `build_protected_resource_metadata()` (`apps/api/app/core/auth.py:44`)
- [ ] Pass `CKG_WEBHOOK_SECRET` through `api.environment` in `deploy/docker-compose.yml` when enabling signed webhooks
- [ ] Note minor typo in immutable `docs/adr/0017-pre-evals-and-bonus-features.md:58` (`workflows/explanations.py` -> actual path is `apps/api/app/graph/explanations.py`)
