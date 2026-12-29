# Context & Workspace Environment

## Project Identity
- **Name**: Customer Knowledge Graph for B2B Sales (`customer-knowledge-graph-b2b-sales`)
- **Product Summary**: Evidence-Backed, Bi-Temporal Customer Knowledge Graph and Revenue Intelligence Layer resolving fragmented internal commercial/operational reality against verified public evidence for four B2B sales workflows.
- **Four Interlocking Pillars**:
  1. Reversible, Transparent Entity & 4-Tier Hierarchy Resolution (`Commercial Group → Legal Entity [PAN/CIN] → Tax Unit [GSTIN/TAN] → Site / Academic Lab`)
  2. Bi-Temporal, Provenance-Enforced Memory (valid time + ingestion time, W3C PROV-O, click-to-evidence)
  3. Workflow-Native Execution across 4 Loops: **Account Briefs**, **Territory Queries**, **Lead Discovery**, **Next-Need Signals**
  4. Ambient Capture (ERP/Tally, Storefront, WhatsApp Business, Helpdesk, Email) & 1-Click Frontline Micro-Stewardship
- **Explicit Non-Goals (Core Scope Boundary)**:
  - No sprawling 3D/force-directed node-link canvas
  - No native cold-email sequencer or VoIP dialer
  - No autonomous hands-off AI outbound emailing
  - No full CRM system-of-record replacement
- **Critical Domain Constraints**:
  - Active Operational Fire pre-outreach circuit breaker
  - Sync-wiped field ("Ghost Erasure") protection
  - Hashed suppression tombstones, DPDP Section 3(c)(ii) tags, consent receipts & 1-year retention logs
  - Resolution-versioned downstream artifact invalidation on unmerge/split & RevOps segregation of duties on parent splits
  - Epistemic separation (`OBSERVED_FACT` vs. `SUBJECTIVE_ASSERTION`)
  - Pruned graph retrieval (`HippoRAG 2` / `LazyGraphRAG` / `TERAG` patterns) + Zep/Graphiti-style bi-temporal memory for `<= 1.0s` pre-resolved read latency
  - Graceful degradation (never block brief on external API outages) & explicit `"Insufficient Evidence"` disclosures
  - Modular vertical pack architecture (e.g., Hardware Prototype-to-Production Design-In pack)
- **UX & Trust Calibration Principles (ADR-0008)**:
  - Role-Adaptive Dual-Surface Experience Model (Ambient/Action-Queue frontline loop + Web Account Hub / Territory Studio / Stewardship Workbench)
  - Never expose raw graph hairballs or Cypher/SPARQL; default to Knowledge Cards + Chronological Timelines; scoped 1–2 hop visual explorer (`<= 15–25` nodes) paired with WCAG 2.2 tree/table view
  - Shadow-Mode Instant Proof onboarding (read-only → Graph Health Preview → flagship familiar account) + 3-layer hierarchy (5s scan / 30s cards / on-demand Evidence Drawer)
  - CHI/CSCW trust calibration: primary raw evidence over AI prose, non-anthropomorphic draft/suggestion framing, side-by-side conflicts, `>90d` staleness tags, Observed vs. Inference separation, `"Not Checked"` vs. `"Checked — None Found"`, and mandatory human approval for 100% of external outreach
- **Named Personas & Execution Boundary**:
  - Personas: `Rohan` (Technical AE/KAM), `Ananya` (Outbound SDR), `Vikram` (VP Sales), `Meera` (RevOps/Data Steward), `Karthik` (Application/Pre-Sales Engineer)
  - Execution Separation: `100% Deterministic` (IDs, rollups, RBAC, suppression) vs. `Hybrid Graph/Statistical` (blocking, Fellegi-Sunter, pruned walks) vs. `Constrained Grounded LLM` (unstructured extraction, NL-to-chips, cited narration) vs. `Human-in-the-Loop` (borderline merges, external outreach)
  - Contested-cluster safety: `"Under Resolution Review — Unverified Rollup"` banner + non-identifying shared-email blacklisting on unmerge
- **Technical Benchmarks, Cost & Ethical Bounds**:
  - Hybrid graph + raw text + vector retrieval (never bare triplets alone); pruned retrieval (`HippoRAG 2` / `TERAG` / `LazyGraphRAG`)
  - Smart blocking for ER ($O(n^2)$ avoidance), async bi-temporal consolidation + read-your-writes human override visibility, human-curated gold eval sets (not LLM-as-a-judge-only)
  - Model tiering, prompt caching, enrichment spend caps, zero credentialed scraping, delegated per-user OAuth for agents/MCP, mobile PWA offline linear cards, and B2C minor/student data segregation
- **Data, Latency, Scale & Compliance Floor (ADR-0009)**:
  - 7 source categories, 9 conceptual domains, 5 mandatory edge metadata layers (W3C PROV-O, bi-temporal, epistemic rank, confidence, privacy/access)
  - `<2%` pre-send hard-bounce ceiling; 5 continuous data-health gauges; idempotent ingestion & offline durable retry queues
  - 4 latency tiers (`<=0.3s` client, `<=1.0s` pre-resolved brief, `1–8s` streaming NL query, `10s+` async jobs); Stage 1–3 scale protections (supernode isolation, cross-tenant isolation)
  - DPDP Act 2023/Rules 2025 (22-language notices, global suppression, 90d grievance, 48h pre-erasure, 1y logs, 72h breach readiness, B2C minor partitioning), CCPA/GDPR Art. 17 tombstones, EU AI Act (no call emotion recognition/individual credit scoring, Art. 50 disclosure), WCAG 2.2 Level AA
- **Locked Tech Stack & MVP Scope (ADR-0010)**:
  - **Monorepo & Infra**: `apps/api/` (Python 3.13 + FastAPI + `uv`), `apps/web/` (Next.js standalone), `deploy/` (Docker Compose / K8s + Caddy single-origin ingress), `evals/` (Synthetic Indian B2B Gold Eval Fixtures); supports private India VPC and `AIRGAPPED_MODE=true`.
  - **Storage & Queue**: Self-hosted PostgreSQL 17 (`pgvector`, `pg_trgm`, `btree_gist`, native RLS `NOBYPASSRLS`/`FORCE ROW LEVEL SECURITY` + `SET LOCAL`, monthly-partitioned `INSERT`-only hash-chained `security_audit_logs`) + SQLAlchemy 2.0 Async (`psycopg 3`) + Alembic + Procrastinate (dedicated `procrastinate` schema, no Redis; atomic deferrals use Procrastinate's SQL defer function on the active `AsyncSession` or a non-committing adapter).
  - **ER, Graph & AI**: In-process DuckDB + Splink + Indian statutory normalizer (GSTIN `01–38`, `97`/`99`, accept-with-warning legacy `25`/`28`) + HippoRAG 2 PPR; PydanticAI (strict India-only Bedrock Mumbai/Hyderabad or Vertex `asia-south1`, or local `vLLM`/`Ollama`); HuggingFace TEI (`Qwen/Qwen3-Embedding-0.6B`, 1024 dims, `HF_HUB_OFFLINE=1`).
  - **Auth, Frontend & Surfaces**: OIDC/OAuth 2.1 Resource Server (RFC 9728, RFC 8707) + SCIM 2.0; Next.js + Tailwind + `shadcn/ui` + TanStack Query/Table + React Flow/Dagre (`<=25` nodes synced to `<table>`) + Serwist (static shell) + Dexie.js (purged on logout/`401`/`403`); MVP surfaces = Web Portal + Stateless Streamable-HTTP MCP Server + OpenAPI/REST.

## Environment Specifications
- **Operating System**: Windows 11 (AMD64)
- **Shell**: PowerShell / cmd.exe (Hooks dispatched via `cmd /c` on Windows)
- **Project Root**: `c:\Users\Vinyas G M\OneDrive\Desktop\B2B-Sales-Customer-Knowledge-Graph`
- **Antigravity Customization Root**: `.antigravity/` (and `.agents/`)
- **Node.js**: v22.20.0
- **Python**: 3.13.7
- **Git**: 2.52.0.windows.1

## Active Workspace Infrastructure
- **User Documentation**: [README.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/README.md), [docs/user-guide.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/docs/user-guide.md), [docs/api-reference.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/docs/api-reference.md), [deploy/RUNBOOK.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/deploy/RUNBOOK.md), [CHANGELOG.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/CHANGELOG.md)
- **Skills**: [.agents/skills/](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/.agents/skills/) (61 active skills)
- **Hooks & Settings**: [.antigravity/hooks.json](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/.antigravity/hooks.json), [.antigravity/settings.json](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/.antigravity/settings.json)
- **Memory Substrate**: [.antigravity/graph.json](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/.antigravity/graph.json), [docs/adr/](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/docs/adr/) (`ADR-0001`–`ADR-0017`), [docs/architecture/](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/docs/architecture/)
- **Phase 13 Pre-Evals & Bonus Features (`ADR-0017`)**: Indian transliteration/abbreviation ER + core-brand conflict guard + role-email domain exclusion, resilient PIN-to-district 1-digit typo repair, 128-pair adversarial ER benchmark (`evals/run_er_benchmark.py`), p50/p95 latency harness (`scripts/benchmark_latency.py`), centralized plain-English explanations (`apps/api/app/graph/explanations.py`) + explicit `"unknown"` state, and `100dvh` `MobileOneScreenBrief.tsx` (`>=44px` tap targets).
- **Review Gates**: [.coderabbit.yaml](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/.coderabbit.yaml), [.github/workflows/coderabbit.yml](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/B2B-Sales-Customer-Knowledge-Graph/.github/workflows/coderabbit.yml)
