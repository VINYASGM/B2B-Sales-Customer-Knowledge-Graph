# Project State

## Current Phase: Phase 2 — Contracts, Compliance & Ingestion Substrate (Stack Locked via ADR-0010)
**Last Updated**: 2026-12-02

### Status Overview
- **Product Definition**: Evidence-Backed, Bi-Temporal Customer Knowledge Graph and Revenue Intelligence Layer built around 4 interlocking pillars (Reversible ER & Hierarchy Resolution, Bi-Temporal Provenance Memory, 4 Workflow-Native Sales Loops, Ambient Capture & Frontline Micro-Stewardship).
- **Documents Updated**:
  - [PRD.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/PRD.md): Full scope boundary, 5 named personas (`Rohan`, `Ananya`, `Vikram`, `Meera`, `Karthik`), 8 end-to-end user journeys, 12 Must-Have, 8 Should-Have, 7 Optional/Advanced, 9 Edge-Case requirements, Innovation Audit & Matrix, UI/UX & Trust Calibration specs, 14 capability domains, and Freshness/Latency/Compliance/WCAG baselines.
  - [TRD.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/TRD.md): Subsystem architecture, canonical 4-tier hierarchy & bi-temporal schemas, 7-category source taxonomy, 9 domains & 5 mandatory edge metadata layers, `<2%` bounce & 5 data-health gauges, 4 latency tiers & 3 growth horizons, DPDP/CCPA/GDPR/EU AI Act/WCAG 2.2 AA controls, empirical retrieval benchmarks, and locked technical stack (`ADR-0010`).
  - [Architecture.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/Architecture.md): End-to-end architecture diagram, pruned GraphRAG/Zep-style bi-temporal principles, Dual-Surface UX architecture, 3-mode execution boundary, idempotent ingestion, supernode protection, compliance/WCAG by construction, modular vertical pack pattern, and concrete infrastructure/runtime topology.
  - [ToDo.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/ToDo.md): Phased execution roadmap (Phase 1 completed; Phase 2 Contracts, Compliance & Ingestion Substrate active).
  - [context.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/context.md): Active project context and stack invariants.
  - [docs/adr/0007-domain-architecture-invariants.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/docs/adr/0007-domain-architecture-invariants.md) through [docs/adr/0010-tech-stack-mvp-surfaces-and-connectors.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/docs/adr/0010-tech-stack-mvp-surfaces-and-connectors.md): Domain, UX, Data/SLA/Compliance/WCAG, and Tech Stack/MVP Surface ADRs (indexed in [docs/adr/README.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/docs/adr/README.md)).
- **Locked Stack & MVP Scope (`ADR-0010`)**:
  1. **Deployment & Ingress**: Self-hostable Docker Compose / K8s (`deploy/`) for private India VPC or `AIRGAPPED_MODE=true` + Caddy single-origin TLS proxy (`flush_interval -1`, SSE uncompressed).
  2. **Backend, DB & Queue**: Python 3.13 + FastAPI + SQLAlchemy 2.0 Async (`psycopg 3`) + Alembic + Procrastinate (dedicated `procrastinate` schema, zero Redis) + Self-hosted PostgreSQL 17 (`pgvector`, `pg_trgm`, `btree_gist`, native RLS `NOBYPASSRLS`/`FORCE ROW LEVEL SECURITY`, monthly-partitioned `INSERT`-only `security_audit_logs`).
  3. **Auth, ER & AI**: OIDC / OAuth 2.1 Resource Server (RFC 9728 / RFC 8707) + SCIM 2.0; DuckDB + Splink + Indian statutory normalizer + HippoRAG 2 PPR; PydanticAI (Bedrock Mumbai/Hyderabad or Vertex `asia-south1` vs. local `vLLM`/`Ollama`); HuggingFace TEI serving `Qwen/Qwen3-Embedding-0.6B` (1024 dims, `HF_HUB_OFFLINE=1`).
  4. **Frontend, Surfaces & Ingestion**: Next.js standalone (`apps/web`) + Tailwind + `shadcn/ui` + TanStack Query/Table + React Flow/Dagre (`<=25` nodes) + Serwist (static shell) + Dexie.js (purged on logout/`401`/`403`); Stateless Streamable-HTTP MCP Server in FastAPI; Expanded Shadow-Mode CSV/JSON/NDJSON + pluggable `BaseConnector` interfaces + Gold Eval fixtures (`evals/`).
- **Next Action**:
  - Create feature branch (never commit directly to `main` per `branch-guard`) and execute Phase 2 scaffold (`deploy/`, `apps/api/`, `apps/web/`, `evals/`) + interface contracts (`design-an-interface` skill).
- **Git & Verification Status**:
  - Baseline commit `84144c6` on `main` (`52 / 52` guardrail hook tests passing).
  - Phase 1 specifications and `ADR-0007`–`ADR-0010` harmonized; ready for Phase 2 branching and implementation.
