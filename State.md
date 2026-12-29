# Project State

## Current Phase: Documentation & Repo-User Guide Sync Complete (Post Phase 13)
**Last Updated**: 2026-12-29

### Status Overview
- **Product Definition**: Evidence-Backed, Bi-Temporal Customer Knowledge Graph and Revenue Intelligence Layer built around 4 interlocking pillars (Reversible ER & Hierarchy Resolution, Bi-Temporal Provenance Memory, 4 Workflow-Native Sales Loops, Ambient Capture & Frontline Micro-Stewardship).
- **Documents Updated**:
  - [README.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/README.md): Repo-user front door with Path A (local memory dev) & Path B (Docker Compose) quickstarts, 12-route UI guide, sample/ingestion flows, 7-tool MCP examples, config reference, test/eval commands, and documentation index.
  - [docs/user-guide.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/docs/user-guide.md): Task-oriented How-To Guide for all roles (`viewer`, `rep`, `manager`, `steward`, `admin`).
  - [docs/api-reference.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/docs/api-reference.md): Code-verified REST/SSE/MCP endpoints, connector env vars, Procrastinate tasks, and Alembic `0001`–`0009`.
  - [CHANGELOG.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/CHANGELOG.md): Keep a Changelog 2.0.0 `[Unreleased]` entry covering Phases 11–13 and docs.
  - [PRD.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/PRD.md): Added §16 implemented surface summary (`ADR-0015`–`ADR-0017`) and doc links.
  - [TRD.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/TRD.md): Added §12 Phase 11–12 contracts (`0009`, Noisy-OR, `SharedIpRegistry`, 7 MCP tools) and verified contract gaps.
  - [Architecture.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/Architecture.md): Updated §3 baseline (`ADR-0001`–`ADR-0017`, 61 skills) and added §3.1 Mermaid C4 Level-2 container diagram.
  - [docs/ia-spec.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/docs/ia-spec.md): Synced from stale 6-route list to all 12 real routes and `AppShell.tsx` labels.
  - [deploy/RUNBOOK.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/deploy/RUNBOOK.md): Updated live stack checklist to Alembic `0009`, Keycloak `thinkgraph` user provisioning, and `seed-showcase.py`.
  - [ToDo.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/ToDo.md): Added Phase 14 docs completion and doc-audit follow-up items.
  - [context.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/context.md): Fixed stale folder paths, added docs pointers, and recorded actual `explanations.py` path.
  - [docs/adr/0007-domain-architecture-invariants.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/docs/adr/0007-domain-architecture-invariants.md) through [docs/adr/0017-pre-evals-and-bonus-features.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/docs/adr/0017-pre-evals-and-bonus-features.md) (indexed in [docs/adr/README.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/docs/adr/README.md)).
- **Locked Stack & MVP Scope (`ADR-0010`)**:
  1. **Deployment & Ingress**: Self-hostable Docker Compose / K8s (`deploy/`) for private India VPC or `AIRGAPPED_MODE=true` + Caddy single-origin TLS proxy (`flush_interval -1`, SSE uncompressed).
  2. **Backend, DB & Queue**: Python 3.13 + FastAPI + SQLAlchemy 2.0 Async (`psycopg 3`) + Alembic + Procrastinate (dedicated `procrastinate` schema, zero Redis) + Self-hosted PostgreSQL 17 (`pgvector`, `pg_trgm`, `btree_gist`, native RLS `NOBYPASSRLS`/`FORCE ROW LEVEL SECURITY`, monthly-partitioned `INSERT`-only `security_audit_logs`).
  3. **Auth, ER & AI**: OIDC / OAuth 2.1 Resource Server (RFC 9728 / RFC 8707) + SCIM 2.0; DuckDB + Splink + Indian statutory normalizer + HippoRAG 2 PPR; PydanticAI (Bedrock Mumbai/Hyderabad or Vertex `asia-south1` vs. local `vLLM`/`Ollama`); HuggingFace TEI serving `Qwen/Qwen3-Embedding-0.6B` (1024 dims, `HF_HUB_OFFLINE=1`).
  4. **Frontend, Surfaces & Ingestion**: Next.js standalone (`apps/web`) + Tailwind + `shadcn/ui` + TanStack Query/Table + React Flow/Dagre (`<=25` nodes) + Serwist (static shell) + Dexie.js (purged on logout/`401`/`403`); Stateless Streamable-HTTP MCP Server in FastAPI; Expanded Shadow-Mode CSV/JSON/NDJSON + pluggable `BaseConnector` interfaces + Gold Eval fixtures (`evals/`).
- **Next Action**:
  - Wire `GET /.well-known/oauth-protected-resource` in `apps/api/app/main.py` (helper already exists in `apps/api/app/core/auth.py:44`).
  - Enable Chrome remote debugging (`chrome://inspect/#remote-debugging`) and provision a `thinkgraph` realm user (currently `0` users; only `admin` in `master`) to run the interactive browser SSO login/logout check against `https://localhost`.
  - When moving to external/pilot rollout, configure live third-party connector tokens (`Probe42`/`Tofler`/`GSTN`/`GeM`/CRM), add `CKG_WEBHOOK_SECRET` (if enabling signed webhooks; also pass it through `deploy/docker-compose.yml`), and capture pilot p50/p95 SLA telemetry.
- **Git & Verification Status**:
  - Active branch: **`feat/phase13-compact`** (preserving unrelated dirty files in `deploy/` and `__pycache__`).
  - Phase 13 ADR: **`docs/adr/0017-pre-evals-and-bonus-features.md`** (`ADR-0016` already occupied by commerce/DPDP DSR; minor typo on line 58 cites `workflows/explanations.py` instead of actual `apps/api/app/graph/explanations.py`).
  - Pre-Eval ER Benchmark (`evals/fixtures/hard_messy_er_benchmark.json`, 128 pairs / 8 categories — re-verified 2026-12-29): **Match Rate `98.44%`**, **False-Merge Rate `0.00%`**, **Precision `100.00%`**, **Recall `100.00%`**, **Possible-Match Rate `16.41%`**, **Supernode FP `0`**, **PIN-Only FP `0`**.
  - Pre-Eval Latency Baseline (`scripts/benchmark_latency.py`, in-process, zero network):
    - `account_lookup`: p50 `0.050 ms` / p95 `0.057 ms`
    - `account_brief`: p50 `15.438 ms` / p95 `17.642 ms`
    - `territory_query`: p50 `15.551 ms` / p95 `27.941 ms`
    - `er_matching` (256 records): p50 `2620.103 ms` / p95 `3507.628 ms` (baseline candidate for per-record memoization if ER batch latency becomes a target)
  - Verified checks:
    - Root guardrail hooks (`npm test`): **`103/103` passed** (re-verified 2026-12-29)
    - `evals/run_er_benchmark.py`: exited `0` (**`98.44%`** match rate, **`0.00%`** FMR, re-verified 2026-12-29)
    - `evals/`: **`7/7` passed** (Phase 13 run)
    - API unit tests: **`282/282` non-docker passed** + **`5/5` `test_phase10_deploy_auth_contract.py` passed** (**`287/287`** total, Phase 13 run)
    - Web tests: **`34/34` passed**; `npm run typecheck`, `npm run lint` (`0` errors, `3` pre-existing warnings), and `npm run build` (`14/14` static pages, `13` routes) exited `0` (Phase 13 run)
    - Graphify refreshed: `.antigravity/graph.json` (**`2860` AST nodes, `7055` edges, `168` communities**), `docs/architecture/` (`3021` notes + `graph.canvas`)
  - Note on Windows pytest exit: running all unit tests in one process hit Python 3.13 ProactorEventLoop `0xc0000008` during `anyio` `TestClient` socket GC on two runs; clean isolated run via `subprocess` passed `282/282` exit `0`, and `test_writeback_gate.py` / `test_phase5_webhook_and_writeback_exec.py` passed `3/3` and `6/6` standalone.
  - Live browser smoke test (desktop `1280×800` + mobile `375×812`, FastAPI memory/air-gapped `:8000` + Next.js dev `:3005`):
    - **PASS**: `/accounts/bajaj-precision-robotics` `AccountBriefSections` (all 5 regions + 5 `Why:` explanations + active-fire pause), `EvidenceDrawer` open + `Escape` close, `Phone 1-screen`/`Full brief` toggle, dark/light contrast, zero horizontal overflow (`1265/1280` desktop, `375/375` mobile), all 4 mobile touch targets exact `44px` height (`44×44` Call/Email, `151×44` See proof/Full brief).
    - **Fixed live**: duplicate hero `<header>` hidden in `Phone 1-screen` mode in [accounts/[id]/page.tsx](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/apps/web/src/app/accounts/[id]/page.tsx) (`MobileOneScreenBrief.top`: `735.85px` → **`187.63px`**; `scrollHeight`: `1484px` → `935px`; `typecheck`/`lint` `0` errors, `34/34` web tests passed).
    - **Open minor notes**: `NEXT_PUBLIC_DEMO_FIXTURES=true` serves static 3-account demo fallback (`bajaj`, `aether-ev`, `iitm`) for `listAccounts`/`getAccount` while `getAccountBrief` hits real FastAPI (`[bajaj, kavach]`); `favicon.ico` 404; bottom `See proof`/`Full brief` row ~120px behind fixed `"Phone menu"` at `375×812`; `h1` absent in `Phone 1-screen` mode (`<h2>` used); pre-existing `AppShell.tsx` `"ThinkGra..."` truncation & `"Knowledge Graph"` wrap at `375px`; full non-demo OIDC browser QA still requires provisioned `thinkgraph` realm user.
    - Both local dev servers stopped cleanly after smoke test.
  - Historical Phase 11 live stack status preserved: Alembic `0008_evidence_reviews_docs`, `33` RLS-forced tables (plus `0009_commerce_er_prospects_dpdp` per `ADR-0016`).
