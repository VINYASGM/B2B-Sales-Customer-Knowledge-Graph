# Technical Requirements Document (TRD)

## Project: Evidence-Backed, Bi-Temporal Customer Knowledge Graph & Revenue Intelligence Layer

### 1. Core Technical Subsystems

1. **Non-Destructive Multi-Source Ingestion Pipeline**
   - Connectors for internal systems (CRM, ERP/Tally, storefront orders, CSV/RFQ/BOM uploads, helpdesk tickets, WhatsApp Business API, email) and licensed public sources (MCA/CIN/DIN, GSTN status, GeM tenders, official company sites, news/funding, job boards).
   - Stores every ingested item as an immutable **Raw Episode** (`episode_id`, `source_system`, `source_record_id`, `ingested_at`, `raw_payload`, `payload_hash`) prior to normalization.
   - **Idempotency & Anomaly Guards**: Strictly idempotent replay behavior (no double-counted invoices/revenue) + bulk null-overwrite detection (`Ghost Erasure` defense).
   - **Suppression Gate**: Evaluates incoming person identifiers against unified opt-out lists and cryptographic **Hashed Suppression Tombstones** before creating/updating active PII nodes.

2. **Hybrid Entity & 4-Layer Hierarchy Resolution Engine**
   - **4-Layer Organizational Model**:
     1. `CommercialGroup` (Ultimate parent conglomerate / institution / university)
     2. `LegalEntity` (`CIN`, `PAN`, registered legal name)
     3. `TaxUnit` (15-char `GSTIN` or `TDS`/`TCS` `TAN` registration; validates chars 3–12, active state codes `01–38` including `26` Dadra & Nagar Haveli and Daman & Diu and `38` Ladakh, special jurisdictions `97` Other Territory and `99` Centre Jurisdiction, and accept-with-warning legacy codes `25` pre-merger Daman & Diu and `28` pre-bifurcation Andhra Pradesh for older Tally exports)
     4. `OperationalSite / BuyingCenter` (plant, branch, warehouse, or autonomous university research lab / student club sharing `@*.ac.in` domain)
   - **Tiered Matching Funnel & Smart Blocking**: Avoids quadratic $n(n-1)/2$ comparisons via blocking keys → deterministic key match (`CIN`, `PAN`, `GSTIN`, verified email/phone) → probabilistic Fellegi-Sunter (`Splink` pattern) / ML / principle-based ER (`Senzing`/`Tilores`) → LLM tie-breaking only for borderline pairs. Handles Indian legal suffixes (`Pvt Ltd`, `Private Limited`, `P. Ltd.`), trade vs. legal name differences, generic webmail, catch-all domains, and non-identifying shared-email blacklists (e.g., national distributors).
   - **Cross-Reference Lineage (`xref`), Survivorship & Reversible Versioning**:
     - Every source shard links via immutable `xref` edges; configurable attribute-level survivorship determines winning values without mutating raw episodes.
     - Borderline pairs enter a `possible_match` queue; rep contestation immediately places clusters in `"Under Resolution Review — Unverified Rollup"`.
     - Canonical clusters carry monotonically incrementing `resolution_version`; derived artifacts (`AccountBrief`, rollups, signals) bind to `source_resolution_version` and invalidate automatically on merge/split.

3. **Bi-Temporal, Provenance-Enforced Knowledge Graph**
   - **Bi-Temporal Coordinates**: `valid_from` / `valid_until` (real-world valid time; `is_current` derived) paired with `ingested_at` / `invalidated_at` (system transaction time).
   - **Async Consolidation + Read-Your-Writes**: Background graph consolidation runs asynchronously (avoiding multi-hour synchronous write blocking per Mem0/Zep findings), paired with immediate **read-your-writes** visibility for human stewardship overrides.
   - **W3C PROV-O-Aligned Provenance & Epistemic Tiering**: Every assertion references `evidence_ids[]` and separates `OBSERVED_FACT` (paid invoices, delivered shipments, statutory filings, verbatim tickets) from `SUBJECTIVE_ASSERTION` (CRM stages, loss codes, forecasts, AI inferences).
   - **Staleness & Contradiction Tracking**: Unverified contacts `>90 days` are tagged `stale = true`; multi-source conflicts are preserved side-by-side (`contradictions[]`).

4. **Workflow Execution & Revenue Intelligence Engines**
   - **Account Brief Synthesizer (`Workflow 1`)**: Resolves hierarchy, spend/quote rollups, open operational flags, buying committee, and cached/live public evidence; pins **Active Operational Fire Circuit Breaker** banners (open critical tickets, refund disputes, part-substitution complaints, credit holds) and suppresses commercial upsell nudges while active; enforces `>= 1` `evidence_id` per claim and explicit `"Insufficient Evidence"` disclosures.
   - **Multi-Hop Territory Query Engine (`Workflow 2`)**: Compiles faceted UI inputs and NL prompts against a governed semantic layer (`filter_chips[]`, `hop_constraints[]`, `rollup_mode`, `sort_by`), returning deterministic counts and rejecting unmodeled metric requests rather than guessing.
   - **Lead & Account Discovery Engine (`Workflow 3`)**: Traverses corporate/director networks, unpenetrated sibling divisions/labs, buying-committee gaps, and closed-won lookalikes filtered through unified suppression and `<2%` pre-send hard-bounce checks.
   - **Next-Need Signal Engine (`Workflow 4`)**: Combines internal trends (reorder breaks, catalog whitespace, prototype-to-production progression, renewals) with external triggers (funding, tenders, hiring, NRND/EOL obsolescence, champion moves) behind owner routing, cross-channel deduplication, severity tiers (`critical_push`, `daily_digest`, `weekly_review`), active-fire suppression, and conversion telemetry (targeting 30%–50% actionable rate).

5. **Micro-Stewardship, Modular Vertical Packs & Delivery Surfaces**
   - **Frontline Micro-Stewardship (`Flag-and-Log`)**: 1-click inline actions (`contact_left`, `wrong_parent`, `split_duplicate`, `verified`) drop confidence immediately and notify reps when resolved; RevOps stewards adjudicate high-impact parent splits.
   - **Embedded Surfaces & Permission-Scoped MCP Server**: CRM sidebar, Slack/Teams, WhatsApp/email digests (preview-gated write-back) + MCP server (stateless July 2026+ compatible, delegated per-user OAuth, read-only default, strictly gated writes, tool-call audit logs).
   - **Modular Hardware Design-In Pack**: Optional SKU-to-lifecycle taxonomy (`datasheet/sample → dev-kit → custom PCB/3D-print → DFM → volume BOM/Gerber`) + NRND/EOL obsolescence cross-referencing.

---

### 2. Conceptual Domains, Mandatory Metadata & Draft Canonical Schema

#### 2.1 Nine Conceptual Domains & Five Mandatory Metadata Layers
- **Nine Conceptual Domains**: `Commercial Group (Ultimate Parent)`, `Legal Entity (PAN/CIN/DUNS)`, `Operational Unit / Tax Branch / Academic Lab (GSTIN/site/dept)`, `Stakeholder / Person (role + consent)`, `Catalog Product / Service Line (prototyping vs. production lifecycle)`, `Commercial Transaction / Quote / BOM`, `Operational Issue / Escalation (ticket, refund, credit hold)`, `Public Evidence / Signal (tender, funding, hiring, news)`, and `Immutable Source Episode`.
- **Five Mandatory Metadata Layers** on every resolved attribute & edge: (1) W3C PROV-O lineage (certifying origin, never absolute truth), (2) bi-temporal validity + ingestion windows, (3) epistemic class & authority rank, (4) quantified match/extraction confidence (`Verified Exact`, `High-Confidence Probabilistic`, `Ambiguous`, `Stale`), and (5) privacy/access tags (jurisdiction, DPDP/GDPR lawful basis or exclusion, retention deadline, territory visibility).

#### 2.2 Draft Canonical Entity Contracts (Stack-Agnostic)

| Entity / Artifact | Core Fields | Key Invariants |
| :--- | :--- | :--- |
| `RawEpisode` | `episode_id`, `source_system`, `source_id`, `ingested_at`, `payload`, `payload_hash` | Append-only, immutable; never overwritten by ER |
| `CommercialGroup` | `group_id`, `canonical_name`, `institution_type`, `resolution_version` | Rolls up commercial LTV; never holds billing GSTIN |
| `LegalEntity` | `entity_id`, `group_id`, `legal_name`, `pan`, `cin`, `epistemic_tier` | Anchored to statutory registry where available |
| `TaxUnit` | `tax_unit_id`, `entity_id`, `gstin_or_tan`, `state_code`, `status` | Non-inherited billing identity; validates state codes (`26`, `38`, etc.) |
| `OperationalSite` | `site_id`, `tax_unit_id`, `group_id`, `site_name`, `site_type` (`plant`\|`branch`\|`lab`), `territory_id` | Separates university labs / local sites under shared domains |
| `Contact` | `contact_id`, `canonical_name`, `emails[]`, `phones[]`, `title`, `persona`, `verified_at`, `lawful_basis`, `opt_out`, `stale` | Filtered via suppression & tombstones; >90d unverified = `stale` |
| `Assertion` | `assertion_id`, `subject_id`, `predicate`, `object_or_value`, `epistemic_tier`, `valid_from`, `valid_until`, `ingested_at`, `invalidated_at`, `confidence`, `evidence_ids[]` | Bi-temporal; zero ungrounded claims |
| `SuppressionTombstone` | `tombstone_id`, `identifier_hash`, `identifier_type`, `erased_at`, `reason` | Survives PII purge; blocks re-ingestion permanently |
| `AccountBrief` | `brief_id`, `target_id`, `resolution_version`, `active_fires[]`, `sections[]`, `contradictions[]`, `generated_at` | Invalidated if `resolution_version` changes; pins `active_fires` first |
| `NextNeedSignal` | `signal_id`, `account_id`, `owner_id`, `signal_type`, `severity_tier`, `suppressed_by_fire`, `why_now`, `first_action`, `evidence_ids[]` | Suppressed if active operational fire exists; deduplicated per owner |

---

### 3. Frontend, UX & Interaction Technical Requirements
- **Shadow-Mode Read-Only Onboarding**: Accept read-only OAuth or 2–3 raw CSV/JSON exports without write-back scope; compute an immediate **Graph Health & Resolution Preview** and auto-select a high-activity flagship account.
- **Three-Layer Brief Payload Contract**:
  - `layer1_scan`: Canonical identity, parent group, conditional `active_fires[]` banner, 3–4 headline metrics, top cited draft actions.
  - `layer2_cards`: Expandable structured cards with `evidence_ids[]`, `epistemic_tier`, `section_check_status` (`CHECKED_FOUND` | `CHECKED_NONE_FOUND` | `NOT_CHECKED`), `contradictions[]`, and `>90d` staleness flags.
  - `layer3_drawer`: On-demand `/evidence/{evidence_id}` lookup returning raw episode snippet, source URI/ID, `valid_from`/`valid_until`, `ingested_at`, authority rank, and competing assertions (accessible on touch & keyboard; no hover-only provenance).
- **Sub-Second Fuzzy Global Search & NL Query Compiler**: Index trade names, legal MCA names, parent groups, `GSTIN`, `PAN`, `CIN`, contacts, emails, and SKU categories; compile NL territory prompts visibly into editable `filter_chips[]` + `hop_constraints[]` with deterministic counts.
- **Scoped 1–2 Hop Visual + WCAG 2.2 Parity Explorer**: Cap visual graphs at `1–2` hops (`<= 25` focal nodes by default) synchronized with a WCAG 2.2 AA HTML tree/table state model.
- **Bi-Temporal Timeline & Offline Mobile PWA**: Support `as_of_date` timeline querying, routine-event clustering, and category filters (`orders`, `quotes`, `support`, `public`), plus offline brief caching and queued linear-card field capture on mobile/PWA.

---

### 4. Strategic Execution Mode Separation & Target Integrations
- **100% Deterministic Logic**: Exact ID checks, `GSTIN`/`PAN` check-digit & state-code validation, LTV rollups, territory counts, pre-retrieval RBAC/ABAC/ReBAC, opt-out suppression, hashed tombstones.
- **Hybrid Deterministic + Statistical / Graph Algorithms**: Candidate blocking, Fellegi-Sunter linkage, shared-email blacklisting, bi-temporal window filtering, pruned graph walks, signal threshold gating.
- **Constrained, Grounded LLMs**: Unstructured extraction (WhatsApp, emails, news, BOMs), semantic disambiguation, NL-to-chip translation, cited narration, draft outreach angles (strictly schema- and citation-bound).
- **Human-in-the-Loop**: Borderline merge/split adjudication, territory exceptions, commercial negotiation, 100% of external outreach approval.
- **Target Connectors & Admin**: Salesforce, HubSpot, Zoho CRM, Shopify/WooCommerce, Tally/ERP, Zendesk/Freshdesk, Gmail/Outlook, Slack/Teams, WhatsApp Business API, Probe42/Tofler (MCA/CIN/DIN), GSTN, GeM tenders, preview-gated write-back, MCP server, SSO/OIDC/SCIM, API/credit spend caps.

---

### 5. Empirical Retrieval Grounding, Unit Economics & Evaluation Constraints
- **Never Discard Raw Source Text**: GraphRAG-Bench (`arXiv:2506.05690`) showed reranked vector RAG beating/matching naive GraphRAG on simple fact lookups (60.9% vs. 49.3% novels; 64.7% vs. 38.6% medical), and MultiHop-RAG (Han et al.) showed bare triplets dropped to `51.0%` vs. `77.6%` for structured graph + raw text + vector hybrid. Always retain links to raw text snippets.
- **Pruned Graph Retrieval**: Avoid naive global GraphRAG's `377×` token cliff (~331,375 vs. ~879 tokens/query; ~75% indexing cost, `40×` indexing time). Use pruned retrieval (`HippoRAG 2` ~1,020 tokens/query; `TERAG` `arXiv:2509.18667` ≥80% accuracy at 3%–11% output tokens; `LazyGraphRAG` 0.1% indexing cost / `>700×` lower query cost) and compact semantic summaries (~500 structured tokens from 100K raw events per Warmly).
- **Benchmark Caveat & Human-Curated Evals**: Distinguish academic studies (Han et al., GraphRAG-Bench) from vendor benchmarks (Clay, dbt Labs, Sequeda et al./data.world, V7 Labs). Because LLM-as-a-judge shows severe bias (90% win-rate variance in Zeng et al. 2025), gate releases on **human-curated ground-truth evaluation sets**.
- **Model Tiering & Budgeted Enrichment**: Route bulk extraction to low-cost models (`\$0.10/\$0.50` per 1M tokens class), reserve reasoning models (`\$2/\$10` per 1M tokens class) for complex synthesis, enable prompt caching, and enforce tiered refresh schedules + spend caps on paid waterfalls (`\$0.75–\$1.25/record`) and statutory APIs (`Probe42`/`Tofler`/`GSTN`) targeting lean variable compute (~`\$7.08/rep/mo` class).

---

### 6. Data Source Taxonomy, Freshness Operating Model & Quality Gauges

| Source Category | Representative Systems | Core Data Captured | Refresh Cadence | Key Governance & Quality Risks |
| :--- | :--- | :--- | :--- | :--- |
| **Authoritative Financial & Transactional** | ERP, Tally, Zoho Books, Shopify/storefront orders, GST invoices, credit/refund ledgers | Legal name, PAN, GSTINs, addresses, SKU lines, order dates, AOV, payment aging, credit limits, refunds | Real-time / Hourly / Daily | High accuracy, often keyed to billing clerks/personal checkout emails; split GSTINs hide group LTV |
| **Commercial Pipeline & CRM** | Salesforce, HubSpot, Zoho CRM, Pipedrive, rep spreadsheets | Owners, territories, stages, deal values, quotes, call logs, contacts, loss reasons | Real-time / Continuous | Staleness (22.5%+ annual), duplicates (44%), missing fields (56%), subjective loss reasons (55.6%) |
| **Operational, Support & Informal** | WhatsApp Business API, Zendesk/Freshdesk, Gmail/Outlook, call transcripts, public storefront reviews | Open complaints, refund disputes, part-substitution friction, specs, urgency, unlogged decision-makers | Real-time / Streaming | High noise, blurred personal/business chat, elevated PII exposure, strict consent rules |
| **Technical & Pre-Sales Artifacts** | BOM CSVs/Excel, Gerber/PCB quote requests, 3D-printing STL/STEP RFQs, sample dispatches, trade-show scans | MPNs, layer counts/quantities, prototype-vs-production cues, design-in notes | Event-driven | 40% annual decay on expo scans; non-standard MPN formatting across BOMs |
| **Statutory & Public Procurement** | India MCA (CIN/LLPIN/DIN/charges via Probe42, Tofler), GSTN lookup, GeM tenders, SEC/Companies House/DUNS | Legal status, incorporation date, paid-up capital, open charges, director webs, sister entities, live tenders | 4-hourly (`GeM`) to Quarterly (filings) | Filing lag; proprietorships & student clubs lack CINs; contract redistribution limits |
| **Live Public Web & Ecosystem** | Company sites, press releases, Tracxn, job postings (e.g., ROS2/Jetson), changelogs, public GitHub/forums, news | Facility expansions, funding rounds, executive hires, tech-stack signals, launches | Daily / Weekly / On-Demand | PR exaggeration, homonymous misattribution, retroactive LinkedIn edits (19.7%), scraping ToS bans |
| **Third-Party Contact Enrichment** | Multi-provider waterfalls for email, direct dial, title verification | Verified business emails, phone numbers, active titles, seniority, department | On-Demand / 90-Day SLA | 15%–35% bounce rates on unverified exports; 60%–73% non-US accuracy; DPDP scrutiny |

- **Freshness SLAs & Bounce Gate**: Account for ~2.1%/month decay (6.3% at 90d, 12.6% at 180d); run real-time pre-send verification keeping hard bounces **`<2%`** (below HubSpot's 5% ceiling). Active pipeline/flagship accounts use continuous internal ingestion + 30–90d external checks; long-tail accounts use quarterly refreshes + on-demand brief-open checks.
- **Five Continuous Health Gauges**: Duplicate rate (incl. partial fuzzy), routing-field completeness, contact-employer accuracy, taxonomy consistency, and freshness age distribution.

---

### 7. Performance, Latency, Reliability & Scalability Specifications

| Operation Tier | Execution Mode | Target Latency | Progress / UX Feedback | Graceful Degradation |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1**: UI nav, tab switches, filter toggles, provenance drawer open, cached typeahead | Synchronous (Client / Local Cache) | `<= 0.1s – 0.3s` | Immediate direct manipulation | Fall back to local search index; never block input |
| **Tier 2**: Pre-resolved Account Brief, scoped 1–2 hop hierarchy, standard territory filters | Synchronous (Pre-Resolved Graph Read) | `<= 1.0s` (sub-200ms p95 graph lookup feasible) | Lightweight skeleton only if `>300ms` | Serve latest verified snapshot stamped with exact age (`"Synced 3 hours ago"`) |
| **Tier 3**: NL multi-hop territory query translation & execution; on-demand brief regeneration | Synchronous with Streaming | `1.0s – 8.0s` (filter chips `<1.5s`, full `<10s`) | Stream interpreted filter pills → deterministic table/counts → cited narrative | Deliver deterministic matched table immediately if LLM summary fails/times out (`"Summary unavailable — inspect matched records below"`) |
| **Tier 4**: Cold-account live web research, 3P enrichment waterfall, batch ingestion/ER, full whitespace rebuild | Asynchronous Background Job | `10s – Minutes` | Non-blocking progress bar (`"2 of 4 sources complete"`), cancel control, completion notice | Commit succeeded sources cleanly; flag throttled/failed sources (`"Registry lookup queued for retry"`) without discarding partial results |

- **Empirical SLA Calibration**: Production `p50`/`p95` targets for bespoke multi-hop queries and Indian statutory waterfalls must be calibrated empirically during pilot evaluation rather than invented in the abstract.
- **Reliability & Three-Stage Scalability Horizons**:
  - *Idempotency & Resilience*: Replay-safe ingestion, RevOps connector-staleness alerts, local persistence + optimistic UI + durable retry queues for micro-stewardship/field notes.
  - *Stage 1 (1K–10K accounts, 5–20 reps)*: Sparsity ("snowstorm" islands) & cold-start noise.
  - *Stage 2 (10K–250K accounts, 20–150 reps, 1M+ events)*: Quadratic matching (`blocking`), stewardship queue drift, **supernode hubs** (`@gmail.com`, national distributors), runaway enrichment credits.
  - *Stage 3 (1M+ accounts, 500+ reps, multi-region)*: Cross-tenant isolation across graph/vector/MCP, continuous archival of `xref`/bi-temporal logs, regional residency & model availability, low-latency query-time auth.

---

### 8. Security, Privacy, Compliance & Accessibility (WCAG 2.2 AA)
- **Fine-Grained Auth & Segregation of Duties**: Pre-retrieval `RBAC` (Admin, Steward, Manager, Rep, Viewer) + `ABAC` (territory, BU, sensitivity) + `ReBAC` (ownership, parent-team); delegated per-user OAuth (`"act as the user"`) for agents/MCP; administrative segregation of duties across matching-rule authoring, merge/split approval, and CRM write-back publishing.
- **India DPDP Act 2023 & Rules 2025** (MeitY Nov 14, 2025; corrigendum Dec 16, 2025; Rule 4 Consent Manager Nov 13, 2026; full enforcement May 13, 2027; ₹250 Cr safeguard penalties):
  1. Per-contact origin, collection method, plain-language notice version (**22 scheduled languages on request**), and lawful basis or Section 3(c)(ii) tag.
  2. One globally synchronized opt-out/suppression list across email, WhatsApp, LinkedIn, phone, and lead discovery.
  3. Self-service Data Principal rights (access summary, correction, erasure, withdrawal, **90-day grievance redressal**) + purpose-bound retention with **48-hour pre-erasure notices** where applicable.
  4. Minimum **1-year retention** of specified security/access logs + ISO 27001-grade safeguards.
  5. **Immediate intimation + 72-hour detailed breach reporting** readiness to Data Protection Board of India.
  6. Strict partitioning of **B2C minor/student accounts** (school STEAM buyers) out of B2B profiling graphs (verifiable parental consent + ban on behavioral monitoring/targeted ads at children).
- **Global Privacy, Scraping & EU AI Act**:
  - **CCPA**: Honor expired B2B exemption with notice + `"Do Not Sell or Share"` opt-out.
  - **GDPR Art. 17 vs. 6–7 Year Financial Retention**: Tiered retention + single-record PII anonymization/pseudonymization keeping anonymized corporate aggregates, legal financial ledgers, and **hashed suppression tombstones**.
  - **Zero Unauthorized Scraping**: Strictly prohibit LinkedIn password collection or logged-in bots (`hiQ v. LinkedIn` $500K judgment/injunction; Artisan ban).
  - **EU AI Act (Reg EU 2024/1689 & 2026/1744)**: Stay Minimal/Limited Risk—prohibit individual creditworthiness scoring of natural persons, job-candidate screening, and **workplace emotion recognition on sales/support calls** (Article 5 ban: €35M / 7%); enforce **Article 50 transparency** (active Aug 2, 2026; €15M / 3%) + **Article 4** AI literacy & score-weight transparency.
- **WCAG 2.2 Level AA**: Redundant non-color encoding; synchronized accessible HTML tables + takeaway summaries for every explorer, timeline, and whitespace matrix; full keyboard operability with **roving-tabindex** focus management, focus/touch tooltips (no hover-only), click alternatives to drag/pan, `>= 4.5:1` / `>= 3:1` contrast (`SC 2.4.11/2.4.13`), `>= 24×24 CSS-px` targets, reduced-motion toggles, and `200%–400%` zoom vertical reflow.

---

### 9. Selected Technical Stack & MVP Scope (`ADR-0010`)
1. **Deployment, Ingress & Monorepo Layout**:
   - Self-hostable Docker Compose / K8s stack supporting private India VPC and air-gapped on-prem (`AIRGAPPED_MODE=true`) with zero external SaaS control plane.
   - **Caddy** single-origin reverse proxy routing `/api/*`, `/mcp`, `/.well-known/*`, and `/scim/v2/*` to FastAPI and `/*` to Next.js (`flush_interval -1`, `text/event-stream` excluded from compression; ACME TLS in VPC mode, `tls internal`/customer PKI in air-gapped mode).
   - Monorepo layout: `apps/api/` (`uv`, Python 3.13), `apps/web/` (Next.js standalone), `deploy/` (Compose/Caddy/K8s), `evals/` (Gold Eval fixtures).
2. **Primary Runtime, Database & Transactional Queue**:
   - **Backend**: Python 3.13 + **FastAPI** + **Pydantic v2** (`ruff`, `pyright`, `pytest`, `structlog` JSON stdout).
   - **Storage**: Self-hosted **PostgreSQL 17** (`pgvector` HNSW, `pg_trgm`, `btree_gist` bi-temporal exclusions, adjacency/bi-temporal tables, native RLS via `NOBYPASSRLS` app role + `FORCE ROW LEVEL SECURITY` + transaction-scoped `SET LOCAL`).
   - **Data Access & Migrations**: **SQLAlchemy 2.0 Async + `psycopg 3`** + **Alembic** (owner role with explicit SQL for RLS/constraints/HNSW; `procrastinate` schema excluded via `include_object`).
   - **Async Queue**: **Procrastinate** (Postgres-backed, zero Redis); for atomic job deferral inside an open SQLAlchemy `AsyncSession`, call Procrastinate's underlying SQL defer function directly on the active session (or via a thin non-committing connection adapter, since `PsycopgConnector` expects to own an `AsyncConnectionPool`) so neither side commits or closes the transaction early.
   - **Audit Log**: Monthly-partitioned `security_audit_logs` (`REVOKE UPDATE, DELETE, TRUNCATE` + blocking trigger + per-tenant hash chain, pseudonymous IDs/metadata only) with Procrastinate partition maintenance past 12 months.
3. **Identity, SCIM & Pre-Retrieval Auth**:
   - FastAPI as pure **OIDC / OAuth 2.1 Resource Server** (JWKS, RFC 9728 Protected Resource Metadata, RFC 8707 `aud`/scope enforcement for delegated MCP calls; bundled Keycloak 26 in Compose + local OIDC dev stub disabled in production) + minimal **SCIM 2.0** receiver endpoints.
   - Pre-retrieval RLS prior to `pgvector` and DuckDB subgraph extraction; deterministic Python policy evaluator for field-level masking and privileged action auth.
4. **Entity Resolution, Graph Retrieval & AI Model Stack**:
   - **ER & Graph**: In-process **Python + DuckDB** for **Splink** (Fellegi-Sunter) + `rapidfuzz`, preceded by a deterministic Indian statutory normalizer (GSTIN checksum, active state codes `01–38` incl. `26`/`38` + `97`/`99` + accept-with-warning legacy `25`/`28`, embedded 10-char PAN extraction, `+91` E.164, legal-suffix canonicalization) + `HippoRAG 2` Personalized PageRank.
   - **LLM Routing**: **PydanticAI** directly (no LiteLLM proxy) routing between strict India-only regional endpoints (**Bedrock Mumbai/Hyderabad** or **Vertex `asia-south1`**) in VPC mode and local **vLLM/Ollama** in `AIRGAPPED_MODE=true`, with explicit extraction vs. synthesis model tiering.
   - **Embeddings**: Dedicated **HuggingFace TEI** container (`cpu` default, `gpu` override) serving **`Qwen/Qwen3-Embedding-0.6B`** at fixed **1024 dims** (`HF_HUB_OFFLINE=1`, last-token pooling, L2 norm, `--auto-truncate`, bounded `MAX_BATCH_TOKENS`, asymmetric `Instruct: ...\nQuery: ...` prefix on retrieval queries only).
5. **Frontend, Visualization & Offline PWA**:
   - **Next.js App Router (TypeScript)** (`output: "standalone"`) + **Tailwind CSS** + **shadcn/ui** (Radix UI) + **TanStack Query** + **TanStack Table**.
   - Scoped `1–2` hop (`<= 25` nodes) explorer via **React Flow (`@xyflow/react`)** + **`@dagrejs/dagre`** sharing unified selection/filter state with a semantic TanStack `<table>` for WCAG 2.2 AA parity.
   - **Serwist** (`@serwist/turbopack` or `--webpack` aligned with standalone) caching static shell only (never `/api/*`) + **Dexie.js** (IndexedDB) tenant+user-scoped offline briefs & capture queue purged immediately on logout / `401` / `403`.
6. **MVP Surfaces & Initial Ingestion Connectors (Phase 2–4)**:
   - **Surfaces**: Next.js Web Portal (`Account Hub`, `Territory Query Studio`, `Stewardship Workbench`, `Evidence Drawer`, `Timeline`) + Stateless Streamable-HTTP **MCP Server** (FastAPI, OAuth-delegated read-only tools) + OpenAPI/REST *(Slack/Teams, CRM sidebars, WhatsApp bots deferred to v1.1)*.
   - **Ingestion**: Expanded Shadow-Mode CSV/JSON/NDJSON ingestion (CRM, ERP/Tally, Helpdesk, BOMs, anonymous web/quote-intent logs, email/call notes -> SHA-256 `RawEpisode`); pluggable typed `BaseConnector` interfaces (`Probe42`/`Tofler`, `GSTN`, `GeM`, `Zoho`/`HubSpot`) defaulting to local fixture/replay mode when `AIRGAPPED_MODE=true`; seeded Synthetic Indian B2B Gold Eval Fixtures (`evals/`).

---

### 10. Workspace Runtime & Guardrail Contracts (Active)
- Antigravity hooks run synchronously via `cmd /c` on Windows (`.antigravity/hooks.json`).
- Verification commands: `npm test` (`node ./tests/test-hooks.js`), `npm run graphify` (`node ./scripts/graphify-cli.js`).

---

### 11. Phase 13 Technical Contracts (`ADR-0017`)
- **Indian ER Normalizer & Phonetic Blocking** (`apps/api/app/er/normalizer.py`, `blocking.py`, `matcher.py`): `_ABBREVIATION_MAP`, `_INDIAN_TOKEN_ALIASES`, `_PHONETIC_RULES`, `GENERIC_COMPANY_TOKENS`, `transliterate_indian_name`, `phonetic_company_key`, `core_brand_tokens`, `phonetic:<key>` blocking keys, guarded `phonetic_name` scoring, and role-email domain exclusion (prevents bypassing `shared_email_blocked` via `sales@sharedcorp.in`).
- **PIN-to-District Repair** (`normalizer.py`, `territory_query.py`, `matcher.py`): `PIN_PREFIX3_DISTRICTS`, `PIN_PREFIX2_REGIONS`, `PinLocationResult`, and `resolve_indian_pin_location(raw_pin, *, city_hint=None, known_pins=())`; enriches territory district queries and adds weak `postal_district` corroboration (never auto-merges alone).
- **Pre-Eval Benchmarks & Latency Harness**: `evals/fixtures/hard_messy_er_benchmark.json` (128 pairs, 8 categories), `evals/run_er_benchmark.py`, `evals/test_hard_er_benchmark.py`, and `scripts/benchmark_latency.py`.
- **Explainability & Explicit `"unknown"` Contracts** (`contracts.py`, `apps/api/app/graph/explanations.py`, `corroboration.py`, `next_need_signals.py`, `account_brief.py`, `lead_discovery.py`, `objection_coach.py`, `apps/web/src/types/domain.ts`): `"unknown"` added to `UncertaintyLabel`; `explanation: str | None = None` on `ClaimItem`, `CorroborationSummary`, `NextNeedItem`, `LookalikeLeadCandidate`, `ObjectionPrompt`, and `ReadinessCoachResponse`; `uncertainty_label`, `stage_explanation`, and `industry_explanation` on `AccountNeedInference` and `what_to_pitch` (`status: "ready" | "suppressed_by_fire" | "unknown"`).
- **Single-Screen Mobile Brief** (`apps/web/src/components/MobileOneScreenBrief.tsx`): `100dvh` safe-area layout, `>= 44px` tap targets, DPDP-filtered contact, `See proof` trigger opening `EvidenceDrawer`, and `Phone 1-screen` / `Full brief` toggle in `apps/web/src/app/accounts/[id]/page.tsx`.

---

### 12. Phase 11–12 Technical Contracts & Known Contract Gaps (`ADR-0015`, `ADR-0016`)
- **Database Schema Head**: Alembic head is `0009_commerce_er_prospects_dpdp.py` (extends `0008_evidence_reviews_and_source_docs.py` with `ckg_entity_types`, `ckg_custom_entities`, `ckg_public_prospects` enforcing `order_count = 0`, `ckg_source_health`, and widened `identifier_type` CHECKs for `ip_address` and `device_id` — all `ENABLE` + `FORCE ROW LEVEL SECURITY`).
- **Corroboration & Shared-IP ER Guards**: `Noisy-OR` independence-weighted corroboration deduplicates mirror families (e.g., `probe42` / `mca_mirror`), applies `0.70` staleness decay (`>90d`) and `0.65` unreachable penalty, and discounts leader confidence on conflicting independent values (`1 - 0.55 * p(runner_up)`). `SharedIpRegistry` blocks NAT/gateway IPs seen across `>= 3` distinct legal names/PANs from producing `AUTO_MERGE`.
- **MCP Surface (`apps/api/app/mcp/server.py`)**: Exposes **7** read-only JSON-RPC tools at `POST /mcp` (`get_account_brief`, `query_territory`, `list_signals`, `discover_leads`, `lookup_account`, `discover_public_leads`, `get_next_need_inference`). `GET /mcp` returns `405`.
- **Known Live Contract Gaps (Doc-Audit Verified 2026-12-29)**:
  1. `build_protected_resource_metadata()` exists in `apps/api/app/core/auth.py` and `401` challenges reference `/.well-known/oauth-protected-resource`, but that route is not currently mounted in `apps/api/app/main.py`.
  2. `POST /api/onboarding/webhooks/{channel}` reads `CKG_WEBHOOK_SECRET` (`503` when unset), but `deploy/docker-compose.yml` does not yet forward `CKG_WEBHOOK_SECRET` into the `api` container.
  3. Full endpoint, connector env var, migration, and worker task reference lives in [docs/api-reference.md](docs/api-reference.md).
