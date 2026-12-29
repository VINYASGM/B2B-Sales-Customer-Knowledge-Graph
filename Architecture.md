# Architecture Document

## Project: Evidence-Backed, Bi-Temporal Customer Knowledge Graph & Revenue Intelligence Layer

### 1. System Architecture Overview

```mermaid
flowchart TB
    subgraph Sources["1. Fragmented Internal & Public Inputs"]
        Int["Internal Channels<br/>CRM, ERP/Tally, Storefront, BOM/RFQ,<br/>Helpdesk, WhatsApp Business, Email"]
        Pub["Public Evidence<br/>MCA/CIN/DIN, GSTN, GeM Tenders,<br/>Official Sites, News/Funding, Jobs"]
    end

    subgraph Ingestion["2. Non-Destructive Capture & Compliance Gates"]
        EpStore[("Immutable Raw Episode Store<br/>(Valid Time + Ingestion Time + Hash)")]
        Tomb["Hashed Suppression Tombstones<br/>& Lawful Basis Filter (DPDP/GDPR)"]
        Ghost["Sync-Wiped Field Guard<br/>(Bulk Null-Overwrite Protection)"]
    end

    subgraph Resolution["3. Hybrid Entity & 4-Tier Hierarchy Resolution"]
        ER["Deterministic + Probabilistic ER<br/>(PAN/CIN/GSTIN, Suffixes, Webmail, Labs)"]
        Queue["Possible Match Queue &<br/>Configurable Survivorship"]
        Ver["Resolution Versioner &<br/>Unmerge Cascade Invalidator"]
    end

    subgraph Graph["4. Bi-Temporal Provenance Graph"]
        Hier["4-Tier Hierarchy<br/>Commercial Group -> Legal Entity -> Tax Unit (GSTIN/TAN) -> Site / Lab"]
        Assert["Bi-Temporal Assertions (W3C PROV-O)<br/>Observed Facts vs. Subjective Assertions<br/>Contradictions & >90d Staleness"]
    end

    subgraph Policy["5. Pre-Retrieval Policy & Signal Gates"]
        Auth["Pre-Retrieval Auth (RBAC/ABAC/ReBAC)<br/>& Tenant Isolation"]
        Fire["Active Operational Fire Circuit Breaker<br/>(Tickets, Refunds, Credit Holds)"]
        Budget["Signal Owner Router, Deduplication<br/>& Alert-Budget Governance"]
    end

    subgraph Workflows["6. Workflow-Native Execution & Micro-Stewardship"]
        W1["Account Briefs<br/>(Cited + Cached Public Fallback)"]
        W2["Territory Queries<br/>(NL/Faceted + Editable Filter Chips)"]
        W3["Lead Discovery<br/>(Sibling Labs, Network, Lookalikes)"]
        W4["Next-Need Signals<br/>(Internal + External Triggers)"]
        Steward["1-Click Inline Micro-Stewardship<br/>(Left, Wrong Parent, Split, Verified)"]
        MCP["Permission-Scoped MCP Server<br/>& CRM/Slack/Digest Surfaces"]
    end

    Int --> Tomb --> Ghost --> EpStore
    Pub --> EpStore
    EpStore --> ER
    ER --> Queue
    ER --> Ver
    Ver --> Hier
    Ver --> Assert

    Hier --> Auth
    Assert --> Auth
    Auth --> Fire
    Auth --> W2
    Auth --> W3
    Fire --> W1
    Fire --> Budget --> W4

    W1 --> Steward --> Queue
    W1 & W2 & W3 & W4 --> MCP
```

---

### 2. Key Architectural Mechanisms

#### 2.1 Four-Tier Corporate, Tax & Institutional Hierarchy
```mermaid
flowchart TD
    Group["1. Commercial Ultimate Parent<br/>(Conglomerate / University / Group LTV)"]
    Legal["2. Legal Entity<br/>(PAN / CIN / Registered Legal Name)"]
    Tax["3. Tax Registration Unit<br/>(15-char GSTIN or TDS/TCS TAN; non-inherited billing)"]
    Site["4. Operational Site / Buying Center<br/>(Plant, Branch, Warehouse, or @iitb.ac.in Research Lab)"]

    Group --> Legal --> Tax --> Site
```
- Prevents collapsing state GSTINs into one billing record while rolling up commercial spend across the group.
- Isolates autonomous university research labs/clubs beneath an institutional parent so shared academic domains do not become noisy flat buckets.

#### 2.2 Bi-Temporal Provenance & Version-Bound Invalidation
- Every assertion tracks **Valid Time** (`valid_from`, `valid_to`) and **Ingestion Time** (`ingested_at`, `superseded_at`), anchored to immutable `RawEpisode` or `PublicEvidence` nodes.
- Derived artifacts (`AccountBrief`, territory cache, `NextNeedSignal`) record `resolution_version`. When a human triggers an unmerge/split, affected downstream artifacts are immediately invalidated and recomputed.

#### 2.3 Epistemic Separation & Graceful Degradation
- **Observed Facts** (invoices, shipments, statutory filings, verbatim tickets) are stored and ranked separately from **Subjective Assertions** (rep stages, loss reasons, AI scores).
- Live external API failures never block pre-call Account Briefs: the brief renders internal graph truth + timestamped cached public snapshots and explicitly flags `"Insufficient Evidence"` where data is missing.

#### 2.4 Active Operational Fire Circuit Breaker & Micro-Stewardship
- Critical unresolved operational issues (refund delays, active escalations, part-substitution disputes, credit holds) are pinned to the top of Account Briefs and suppress commercial expansion/reorder signals until closed.
- One-click inline contestability (`"Contact left"`, `"Wrong parent"`, `"Split duplicate"`, `"Verified"`) lowers confidence immediately, routes to RevOps review, and notifies the rep upon closure.
- **Segregation of Duties**: Frontline reps can drop confidence and flag defects, while designated RevOps stewards adjudicate high-impact corporate parent splits.

#### 2.5 Pruned Graph Retrieval, DPDP-Native Compliance & Modular Vertical Packs
- **Pruned Graph Retrieval & ~1s Read Path**: Combines Zep/Graphiti-style bi-temporal episode memory with pruned graph retrieval (`HippoRAG 2` / `LazyGraphRAG` / `TERAG` patterns) and async write-time conflict resolution to avoid ~377× naive GraphRAG token blowups while targeting ~1s pre-call brief latency.
- **DPDP-Native Compliance**: Stores Section 3(c)(ii) exclusion tags, consent receipts, 1-year retention audit logs, and hashed suppression tombstones natively in graph metadata.
- **Modular Vertical Packs**: Core horizontal B2B graph remains domain-agnostic while vertical capabilities (e.g., Hardware Prototype-to-Production Design-In & NRND/EOL Obsolescence pack) plug in via typed SKU-lifecycle extensions.

#### 2.6 Role-Adaptive Dual-Surface UX & 3-Layer Progressive Disclosure
- **No Exposed Graph Hairballs**: Reps never see raw full-DB node-link webs or Cypher/SPARQL syntax. Default UX uses **Knowledge Cards** + **Chronological Timelines**; visual graphs are strictly scoped to `1–2` hops (`<= 15–25` nodes) alongside a synchronized WCAG 2.2 tree/table view.
- **Dual-Surface Loop**:
  1. *Frontline Ambient & Action-Queue Surface* (Morning Command, pre-meeting push, CRM sidebar, Slack/WhatsApp digest, MCP server) for zero-login daily triggers and draft talking points.
  2. *Deep Web Investigation & Governance Surface* (`Account Hub` 3-layer stack + `Evidence Drawer`, `Territory Query Studio` with NL-to-editable-chips, `Bi-Temporal Timeline Scrubber`, and `Stewardship Merge/Split Diff Workbench`).
- **Role-Aware & Shadow-Mode Onboarding**: Read-only Day-1 ingestion renders a Graph Health Preview and drops reps straight onto one familiar flagship account; power-user controls (multi-hop chips, survivorship, bulk queues, MCP tokens) progressively unlock by role/intent.

#### 2.7 Execution Mode Separation & Contested-Cluster Safety
- **Three-Tier Execution Boundary**: Arithmetic/GSTIN/RBAC/suppression run in **100% deterministic code**; blocking, Fellegi-Sunter scoring, and pruned graph walks run in **statistical/graph algorithms**; noisy text/BOM extraction, NL-to-chip compilation, and cited narration run in **schema-bound grounded LLMs**; borderline merges and all external messaging remain **human-in-the-loop**.
- **Contested-Cluster Safety State**: Reporting a wrong merge immediately flags the cluster with an `"Under Resolution Review — Unverified Rollup"` banner so no rep quotes distorted totals while RevOps splits the entities and blacklists non-identifying shared emails.

#### 2.8 Hybrid Graph+Text Retrieval, Async Write Consolidation & Unit-Economics Architecture
- **Hybrid Graph + Raw Text + Vector Retrieval**: Never strip raw text snippets (`51.0%` bare triplets vs. `77.6%` graph + source text + vector hybrid); pair pruned graph walks (`HippoRAG 2`/`TERAG`/`LazyGraphRAG`) with compact deterministic semantic metrics.
- **Async Write Path with Read-Your-Writes Override**: Background LLM extraction/consolidation runs asynchronously (preventing multi-hour write blocking), while human stewardship actions (merges, splits, `"Contact left"` flags) reflect immediately via read-your-writes overlay.
- **Tiered Models & Budgeted Enrichment**: High-volume extraction routes to low-cost models with prompt caching; external paid enrichment (`Probe42`/`Tofler`/waterfalls) executes behind tiered refresh schedules and hard tenant spend caps.
- **Mobile PWA Offline Degradation & Data Segregation**: Wide tables/1–2 hop explorers degrade cleanly into linear Knowledge Cards + queued voice/text capture on mobile/low-connectivity; B2C minor/student data is strictly segregated from B2B profiling.

#### 2.9 Reliability, Supernode Protection & Compliance Architecture
- **Idempotent Ingestion & Non-Silent Staleness**: Replay-safe ERP/CRM ingestion prevents double-counted revenue; stalled connectors raise RevOps health alerts and stamp exact `"Synced X ago"` ages; optimistic local persistence + durable retry queues protect field/micro-stewardship inputs.
- **4-Tier Latency & Streaming Architecture**: Client cache (`<=0.3s`) → pre-resolved graph read (`<=1.0s`) → streaming NL-to-chips + deterministic table (`1–8s`, independent of LLM summary success) → async background enrichment (`10s+`, partial commits on throttled sources).
- **Scale & Supernode Isolation**: Guard against Stage-2 supernode hubs (generic webmail, national distributors) creating false edges, enforce Stage-3 cross-tenant isolation across graph/vector/MCP layers, and separate matching-rule authoring, merge/split approval, and CRM write-back publishing via administrative segregation of duties.
- **DPDP/GDPR/EU AI Act & WCAG 2.2 AA By Construction**: Support 22-language DPDP notice versions, 90-day grievance & 72-hour breach readiness, B2C minor partitioning, GDPR Art. 17 anonymization + hashed tombstones, Art. 50 AI disclosures (no emotion recognition/individual credit scoring), and roving-tabindex keyboard + synchronized HTML table parity.

#### 2.10 Selected Infrastructure, Runtime & Delivery Stack (`ADR-0010`)
- **Self-Hostable Topology (`deploy/`)**: Single Docker Compose / K8s stack supporting private India VPC or strict air-gapped on-prem (`AIRGAPPED_MODE=true`). **Caddy** serves as single-origin TLS ingress (`/api/*`, `/mcp`, `/.well-known/*`, `/scim/v2/*` → FastAPI; `/*` → Next.js standalone) with `flush_interval -1` and no compression on `text/event-stream`.
- **Core Backend (`apps/api/`)**: Python 3.13 + **FastAPI** + **Pydantic v2** + **SQLAlchemy 2.0 Async (`psycopg 3`)** + **Alembic**. Async jobs run via **Procrastinate** in a dedicated `procrastinate` Postgres schema (no Redis); atomic deferrals inside an open SQLAlchemy `AsyncSession` invoke Procrastinate's underlying SQL defer function on the active session (or a thin non-committing connection adapter, avoiding `PsycopgConnector` pool ownership/early commits).
- **Unified Database (`PostgreSQL 17`)**: Self-hosted with `pgvector` (HNSW 1024d), `pg_trgm`, `btree_gist`, native RLS (`NOBYPASSRLS` + `FORCE ROW LEVEL SECURITY` + `SET LOCAL`), and monthly-partitioned `INSERT`-only `security_audit_logs` (hash-chained, pseudonymous metadata only, 12-month Procrastinate partition lifecycle).
- **ER, Graph & AI Serving**: In-process **Python + DuckDB** (`Splink`, `rapidfuzz`, Indian GSTIN [`01–38`, `97`/`99`, accept-with-warning legacy `25`/`28`]/PAN/`+91`/suffix normalizer, `HippoRAG 2` Personalized PageRank). **PydanticAI** routes structured extraction/synthesis between strict India-only regional endpoints (Bedrock Mumbai/Hyderabad, Vertex `asia-south1`) and local `vLLM`/`Ollama`. A decoupled **HuggingFace TEI** container (`HF_HUB_OFFLINE=1`) serves **`Qwen/Qwen3-Embedding-0.6B`** (1024 dims).
- **Auth & MCP**: OIDC / OAuth 2.1 Resource Server (JWKS, RFC 9728, RFC 8707) + minimal SCIM 2.0 receiver + Stateless Streamable-HTTP MCP Server in FastAPI.
- **Frontend & Offline PWA (`apps/web/`)**: Next.js App Router (`output: "standalone"`) + Tailwind + `shadcn/ui` (Radix) + TanStack Query/Table + `@xyflow/react` (`@dagrejs/dagre` `<=25`-node scoped explorer synced to semantic HTML table) + Serwist (static shell only) + Dexie.js (tenant+user-scoped offline cache purged on logout/`401`/`403`).
- **MVP Ingestion & Evals (`evals/`)**: Expanded Shadow-Mode CSV/JSON/NDJSON ingestion, pluggable `BaseConnector` interfaces (`Probe42`/`Tofler`, `GSTN`, `GeM`, `Zoho`/`HubSpot`) defaulting to local fixtures in `AIRGAPPED_MODE=true`, and seeded Synthetic Indian B2B Gold Eval Fixtures.

---

### 3. Workspace Engineering & Guardrail Architecture (Active Baseline)
- **Antigravity Lifecycle Hooks** (`.antigravity/hooks.json`): `branch-guard`, `shell-sandbox`, `lint-enforcer`, `knowledge-injector`, `goal-pr-creator`, `security-guard`.
- **Codebase Memory Substrate**: `.antigravity/graph.json`, Obsidian ADRs (`docs/adr/`, `ADR-0001`–`ADR-0017`), and `docs/architecture/`.
- **Behavioral Skills Suite** (`.agents/skills/`): 61 skills covering engineering, UI/UX, architecture, and cybersecurity (`ADR-0011`–`ADR-0014`).
- **Review Gates**: `.coderabbit.yaml`, `.github/workflows/coderabbit.yml`, `.antigravity/scripts/parse-coderabbit-review.js`.

### 3.1 Deployed Container Topology (C4 Level 2 — `deploy/docker-compose.yml`)

```mermaid
flowchart LR
    User["Sales / RevOps / DPO<br/>Browser or MCP Client"] -->|"HTTPS 80/443"| Caddy["Caddy 2.9<br/>TLS Proxy (flush_interval -1)"]
    Caddy -->|"/*"| Web["Next.js 15 (web:3000)<br/>Standalone UI + PWA"]
    Caddy -->|"/api/*, /mcp, /scim/v2/*,<br/>/health, /ready"| API["FastAPI (api:8000)<br/>REST, SSE, MCP, RBAC"]
    Caddy -->|"/realms/*, /resources/*, /js/*"| KC["Keycloak 26 (keycloak:8080)<br/>OIDC / PKCE IdP"]
    Web -->|"API_INTERNAL_URL /api/*"| API
    API -->|"psycopg 3 (ckg_app, RLS)"| PG[("PostgreSQL 17<br/>pgvector + pg_trgm + btree_gist")]
    API -->|"POST /embed (offline)"| TEI["HuggingFace TEI (tei:8080)<br/>Qwen3-Embedding-0.6B"]
    API -->|"JWKS"| KC
    Worker["Procrastinate Worker<br/>app.workers.runner"] -->|"procrastinate schema"| PG
    Worker -->|"POST /embed"| TEI
    Migrate["One-shot Migrate<br/>Alembic 0001..0009"] -->|"ckg_owner"| PG
    KC -->|"JDBC"| KCDB[("Keycloak DB<br/>PostgreSQL 17")]
```

*Legend: Solid arrows represent internal `ckg_internal` network or public HTTPS traffic. `/admin` (Keycloak) and `/metrics` (Prometheus) are intentionally omitted from `deploy/Caddyfile`.*

---

### 4. Phase 13 Architectural Updates (`ADR-0017`)
- **Zero-Cycle Explanation Module**: Shared deterministic rationale builders live in `apps/api/app/graph/explanations.py` so both `app.er.corroboration` and `app.workflows.*` consume identical plain-English formatting without introducing reverse `er -> workflows` import cycles.
- **Role-Email Domain Isolation in ER**: `EntityMatcher.score_pair` avoids extracting `corporate_domain` anchors from blocked/role email addresses when `record.domain` is unset, ensuring `shared_email_blocked` cannot be bypassed by shared corporate role mailboxes.
- **Core-Brand Conflict Guard**: `_has_conflicting_brand_tokens` prevents false merges across distinct companies sharing Indian prefixes (`Sri`), cities, or industrial descriptors in the same PIN code, while preserving minor spelling-drift tolerance (`fuzz.ratio >= 88`).
- **Dual Account Layout Mode**: `accounts/[id]/page.tsx` supports toggling between full desktop multi-tab brief and `100dvh`-fitted `MobileOneScreenBrief` reusing the shared `EvidenceDrawer` and `account-brief` TanStack Query cache.
