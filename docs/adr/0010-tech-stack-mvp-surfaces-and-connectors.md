# ADR-0010: Tech Stack, Private/Air-Gapped Deployment Topology, MVP Delivery Surfaces & Ingestion Scope

- **Status**: Accepted
- **Date**: 2026-12-02
- **Authors**: User / Antigravity
- **Tags**: #tech-stack #postgres #fastapi #nextjs #procrastinate #pydantic-ai #tei #caddy #dpdp #mcp

## Context & Problem Statement
Phase 1 product and domain invariants ([[0007-domain-architecture-invariants|ADR-0007]], [[0008-ux-dual-surface-and-trust-calibration|ADR-0008]], [[0009-data-sla-security-compliance-wcag|ADR-0009]]) left the concrete runtime, database, async queue, LLM/embedding serving, frontend stack, primary MVP delivery surfaces, and initial data connectors open (`TRD.md` §9, `State.md`). The chosen stack must simultaneously satisfy:
- India DPDP Act 2023 / Rules 2025 compliance, including **private India VPC and strict air-gapped on-prem Docker/K8s deployments** with zero external SaaS control-plane PII leakage.
- `<= 1.0s` pre-resolved brief reads, `<= 0.3s` client/typeahead navigation, `1–8s` streaming NL-to-chips territory queries, and atomic transactional consistency across bi-temporal assertions, entity merges/unmerges, and DPDP erasure jobs.
- Reversible entity resolution (`Splink` Fellegi-Sunter + deterministic Indian statutory normalization) and hybrid graph + raw text + vector retrieval (`HippoRAG 2` Personalized PageRank).
- WCAG 2.2 Level AA UI parity and OAuth 2.1 delegated stateless Streamable-HTTP MCP tool calls.

## Decision Drivers
- **Single-Boundary Determinism & Compliance**: Avoid split-brain RBAC/RLS or dual-write drift between relational, vector, graph, and job-queue state.
- **Zero External SaaS Dependency in Air-Gapped Mode**: Every runtime component (DB, queue, embeddings, OIDC stub, LLM router, ingress TLS) must operate inside a self-hostable Docker Compose / K8s stack.
- **Lean Unit Economics & Portability**: Fixed open-weight embedding dimensions (`1024`) ensure `pgvector` HNSW indexes remain identical across air-gapped and VPC deployments.

## Decision Outcome

### 1. Deployment, Ingress & Monorepo Topology
- **Self-Hostable Docker Compose / K8s Stack**: Private India VPC or air-gapped on-prem deployment (`AIRGAPPED_MODE=true`), with zero external SaaS control plane.
- **Single-Origin Reverse Proxy (`Caddy`)**: Routes `/api/*`, `/mcp`, `/.well-known/*`, and `/scim/v2/*` to FastAPI and `/*` to Next.js standalone; supports ACME TLS in VPC mode and `tls internal` / customer PKI certs in `AIRGAPPED_MODE=true`; explicitly sets `flush_interval -1` and excludes `text/event-stream` from compression so MCP Streamable HTTP and SSE brief/query streams never buffer.
- **Monorepo Layout**:
  - `apps/api/`: Python 3.13 FastAPI core API, Procrastinate async workers, ER/graph engines, and MCP server (`uv`).
  - `apps/web/`: Next.js App Router (TypeScript) standalone web application.
  - `deploy/`: Docker Compose, Caddyfile, Postgres init/role scripts, bundled Keycloak realm import (`deploy/keycloak/realm-thinkgraph.json`), and K8s manifests.
  - `evals/`: Seeded Synthetic Indian B2B Gold Eval Fixtures for automated precision/recall benchmarking.

### 2. Primary Backend, Database, Queue & Auth
- **Core Backend Runtime**: Python 3.13 + **FastAPI** + **Pydantic v2** (single source of truth for deterministic rules, Indian statutory validation, RBAC/ABAC/ReBAC, territory query compilation, ER, graph retrieval, and MCP). Tooling: `uv`, `ruff`, `pyright`, `pytest`, `structlog` (JSON stdout ready for customer SIEM forwarding).
- **Unified Storage Engine (`PostgreSQL 17`)**: Self-hosted in Docker with `pgvector` (HNSW), `pg_trgm` (sub-second fuzzy search), `btree_gist` (bi-temporal non-overlapping exclusion constraints), adjacency/bi-temporal tables, and **native Row-Level Security (RLS)** (`NOBYPASSRLS` application role + `FORCE ROW LEVEL SECURITY` + transaction-scoped `SET LOCAL` session variables).
- **ORM & Migrations**: **SQLAlchemy 2.0 Async + `psycopg 3`** (shared driver with Procrastinate) + **Alembic** executed under a dedicated schema-owner role with explicit SQL steps for RLS policies, `FORCE ROW LEVEL SECURITY`, `btree_gist` constraints, and `pgvector` HNSW indexes.
- **Transactional Async Queue (`Procrastinate`, No Redis)**: Installed into a dedicated `procrastinate` Postgres schema (excluded via Alembic `include_object` hook). Because `PsycopgConnector` expects to own an `AsyncConnectionPool`, transactional job deferrals inside an open SQLAlchemy `AsyncSession` (ingestion, entity merges, PPR refreshes, DPDP erasures) invoke Procrastinate's underlying SQL defer function directly on the active session—or pass through a thin non-committing connection adapter—so neither side commits or closes the transaction early.
- **Identity, SCIM & Pre-Retrieval Auth**:
  - FastAPI acts purely as an **OIDC / OAuth 2.1 Resource Server** (JWKS verification, **RFC 9728** Protected Resource Metadata, **RFC 8707** `aud`/scope enforcement for delegated per-user MCP tool calls), integrating with the self-hosted **Keycloak 26** service bundled in Compose (or an enterprise Okta/Entra ID/Keycloak IdP). The bundled realm import provisions a public PKCE-S256 browser client with only `openid profile email ckg:read` scopes, realm roles for privileged stewardship/draft actions, and admin-managed `tenant_id`/`territories` user-profile claims. Production fails closed without a JWKS URL and rejects the local OIDC dev stub; privileged stops and UI writes enforce server-side roles rather than browser-requestable scopes.
  - Minimal **SCIM 2.0** receiver endpoints sync users, groups, and territory assignments into Postgres.
  - Strict pre-retrieval enforcement in Postgres RLS prior to `pgvector` queries and prior to loading tenant/user-authorized subgraphs into Python/DuckDB; deterministic Python policy layer handles field-level masking (PII/pricing) and high-impact action authorization (merge/unmerge/DPDP erasure).
- **1-Year DPDP Security & Access Audit Logs**: Monthly-partitioned `security_audit_logs` table in Postgres 17 (`REVOKE UPDATE, DELETE, TRUNCATE` from the app role + blocking trigger + per-tenant hash chain) storing pseudonymous IDs/metadata only (no raw PII) so GDPR/DPDP erasure never conflicts with 1-year log retention, paired with a scheduled Procrastinate maintenance job that pre-creates upcoming monthly partitions and detaches/archives partitions past 12 months.

### 3. Entity Resolution, Graph Retrieval & AI Model Stack
- **Entity Resolution & Pruned Graph Walk**: In-process **Python + DuckDB** for **Splink** (Fellegi-Sunter probabilistic linkage) + `rapidfuzz`, preceded by a deterministic Indian statutory normalizer (GSTIN checksum validation, active state codes `01–38` incl. `26`/`38` plus `97` Other Territory and `99` Centre Jurisdiction, accept-with-warning legacy codes `25` pre-merger Daman & Diu and `28` pre-bifurcation Andhra Pradesh for older Tally exports, embedded 10-char PAN extraction linking multi-state branches, `+91` E.164 phone normalization, and Indian legal-suffix canonicalization) + `HippoRAG 2` Personalized PageRank over authorized subgraphs.
- **LLM Routing & Structured Outputs (`PydanticAI`)**: Used directly for schema-bound structured outputs and provider routing (no separate LiteLLM proxy container). Routes between strict India-only regional endpoints (**Bedrock Mumbai/Hyderabad** or **Vertex `asia-south1`**—never APAC/global cross-region profiles) in VPC mode, and OpenAI-compatible local **vLLM / Ollama** in `AIRGAPPED_MODE=true`. Explicit model tiering routes bulk episode extraction to the fast/lightweight tier and cited account synthesis to the high-reasoning tier.
- **Dedicated Embedding Container (`HuggingFace TEI`)**: Runs `text-embeddings-inference` (`cpu` image default in Compose, `gpu` image override in prod/K8s) serving **`Qwen/Qwen3-Embedding-0.6B`** at fixed **1024 dimensions** over `/v1/embeddings` completely decoupled from the LLM container. Guardrails: `HF_HUB_OFFLINE=1` with pinned read-only weights for air-gapped startup, last-token pooling + L2 normalization + `--auto-truncate` with bounded `MAX_BATCH_TOKENS`, and asymmetric English task instruction prefix (`Instruct: ...\nQuery: ...`) applied strictly on retrieval queries while indexed documents/assertions are embedded raw.

### 4. Frontend, Visualization & DPDP-Safe Offline PWA Stack
- **Web App (`apps/web`)**: **Next.js App Router (TypeScript)** configured for **`output: "standalone"`** Docker builds + **Tailwind CSS** + **shadcn/ui** (Radix UI primitives) + **TanStack Query** + **TanStack Table**.
- **Scoped Relationship & Hierarchy Explorer**: **React Flow (`@xyflow/react`)** + deterministic **`@dagrejs/dagre`** layout strictly capped at `1–2` hops (`<= 25` focal nodes), sharing unified selection/filter state with a semantic **TanStack Table** `<table>` for full WCAG 2.2 AA parity.
- **DPDP-Safe Offline PWA**: **Serwist** aligned with Next.js standalone builds (`@serwist/turbopack` or explicit `--webpack` build flag) caches static app-shell assets only (never authenticated `/api/*` JSON), while **Dexie.js** (IndexedDB) stores tenant+user-scoped offline briefs and queued field captures with short TTLs and mandatory instant purge on logout or `401`/`403` (SCIM offboarding).

### 5. MVP Delivery Surfaces & Ingestion Connectors
- **Primary MVP Surfaces (Phase 2–4)**:
  1. Next.js Web Portal (`Account Hub`, `Territory Query Studio`, `Stewardship Merge/Split Workbench`, `Evidence Drawer`, `Bi-Temporal Timeline`).
  2. Stateless Streamable-HTTP **MCP Server** hosted in FastAPI with OAuth 2.1 per-user delegation (read-only tools default, audited).
  3. OpenAPI/REST endpoints.
  *(Slack/Teams digests, CRM sidebars, and WhatsApp interactive bots deferred to v1.1 Phase 5.)*
- **Initial Ingestion & Connectors (Phase 2–4)**:
  1. Expanded **Shadow-Mode Ingestion** (CSV/JSON/NDJSON) covering CRM, ERP/Tally, Helpdesk, BOMs, anonymous web/quote-intent logs, and unstructured email/call notes -> immutable, SHA-256 content-hashed `RawEpisode` rows.
  2. Pluggable typed `BaseConnector` interfaces (`Probe42`/`Tofler`, `GSTN`, `GeM`, `Zoho`/`HubSpot`) defaulting to local fixture/replay mode with zero outbound HTTP when `AIRGAPPED_MODE=true`; live API calls gated behind explicit environment flags.
  3. Seeded **Synthetic Indian B2B Gold Eval Fixtures** (`evals/`) containing ground-truth entity clusters, multi-branch GSTINs, personal-email-to-org hops, and deliberate bi-temporal contradictions for automated `pytest` precision/recall benchmarking.

## Positive Consequences
- Atomic DB + queue transactions via `Procrastinate` eliminate dual-write race conditions on unmerges, PPR refreshes, and DPDP erasures without operating Redis.
- Identical `pgvector` HNSW indexes and `Qwen3-Embedding-0.6B` (1024d) weights across VPC and air-gapped deployments prevent embedding drift.
- Single-origin Caddy routing cleanly supports SSE streaming, MCP Streamable HTTP, and OAuth 2.1 `/.well-known/*` discovery.

## Negative Consequences / Tradeoffs
- Running HuggingFace TEI + Postgres 17 + FastAPI + Procrastinate + Next.js + Caddy + bundled Keycloak 26 and its dedicated Postgres database requires careful Docker Compose memory budgeting on modest dev machines (CPU TEI mitigates most of the baseline RAM footprint).
- Keeping `pgvector` + adjacency CTEs + Python/DuckDB PPR instead of Neo4j places the burden of deep multi-hop query optimization on well-indexed Postgres recursive queries and bounded subgraph extraction.

## Invariants & Compliance Rules
1. Never configure cross-region/global LLM inference profiles in VPC mode; restrict endpoints to India-only regions (`ap-south-1`/`ap-south-2` or `asia-south1`) or local `vLLM`/`Ollama` in `AIRGAPPED_MODE=true`.
2. Never store unhashed PII in `security_audit_logs` or cache authenticated `/api/*` JSON payloads inside Serwist service worker caches.
3. Never autogenerate Procrastinate schema objects in Alembic; keep `procrastinate` isolated via `include_object` and always enqueue transactional jobs via Procrastinate's SQL defer function on the active SQLAlchemy `AsyncSession` (or a non-committing connection adapter—never a pool-owning connector that commits/closes early).
4. All outbound external connector HTTP calls must respect `AIRGAPPED_MODE=true` (zero outbound network calls; replay local fixtures only).
