# ThinkGraph — B2B Sales Customer Knowledge Graph

An evidence-backed, bi-temporal customer knowledge graph and revenue intelligence layer built for B2B sales teams. It resolves fragmented internal commercial, support, and tax records against verifiable public evidence so reps, SDRs, sales leaders, RevOps stewards, and application engineers work from one auditable source of truth.

> **Operating model:** Self-hosted via Docker Compose (private India VPC or `AIRGAPPED_MODE=true`), zero Redis, PostgreSQL 17 with forced Row-Level Security (RLS), and human-in-the-loop approval for all external outreach, borderline merges, and CRM write-backs.

---

## What you can do with ThinkGraph

| Workflow / Surface | What it solves | Where to start |
| :--- | :--- | :--- |
| **Account Briefs** | Pre-call briefs (`<= 1s` pre-resolved) with 4-tier Indian hierarchy (`Group -> Legal Entity [PAN/CIN] -> Tax Unit [GSTIN/TAN] -> Site/Lab`), inline citations, active operational-fire banner, `"unknown"` thin-evidence honesty, and `Phone 1-screen` mobile prep mode. | `/` -> `/accounts/[id]` |
| **Full Knowledge Graph** | Interactive full-canvas explorer with seeded `d3-force`, `Company Tree`, and `Focus` layouts, `Graph \| Heatmap \| Split` views, keyboard-navigable table parity, and dual bi-temporal time travel (`as_of` valid time + `system_as_of` recorded time). | `/graph` |
| **Territory Queries & Simulator** | Natural-language and faceted multi-hop queries compiled into visible, editable filter chips, deterministic counts, district/PIN lookup (with 1-digit typo repair), SSE streaming, and what-if quota rebalancing. | `/territory` |
| **Lead Discovery & Sales Gaps** | Public lookalike discovery (`order_count = 0` invariant), buying-committee gap detection, suppression-gated lists (`< 2%` bounce gate), and account-by-category whitespace matrix. | `/leads`, `/whitespace` |
| **Next-Need Alerts & Field Notes** | Composite internal + external triggers paused during active P1 fires, plain-English `Why:` explanations, outcome calibration, and offline Dexie-backed field/expo note capture. | `/signals`, `/field-capture` |
| **Data Stewardship & Import** | Shadow-mode CSV/JSON/NDJSON & bundle import, reversible `possible_match` merge/split adjudication and rollback, preview-gated CRM write-backs, 1-click `Flag-and-Log`, and 5 data-health gauges. | `/onboarding`, `/stewardship` |
| **DPDP Privacy & Compliance** | 22-language notice metadata, unified suppression & hashed erasure tombstones, `POST /api/compliance/dsr/lookup` (including `ip_address` / `device_id`), 48-hour pre-erasure holds, and 90-day grievance tickets. | `/compliance` |
| **MCP & REST API** | Stateless Streamable-HTTP MCP server (`POST /mcp`, 7 read-only tools) plus OpenAPI REST and SSE endpoints gated by OIDC/OAuth 2.1 and territory-scoped RLS. | `POST /mcp`, `/api/*` |

**Explicit non-goals:** No sprawling un-scoped 3D graph hairballs for daily prep, no built-in cold-email sequencer or VoIP dialer, no autonomous hands-off outbound emailing, and no full CRM replacement.

---

## Repository layout

```text
.
├── apps/
│   ├── api/                 # Python 3.13 + FastAPI + SQLAlchemy 2.0 Async + DuckDB + Procrastinate
│   │   ├── alembic/         # Expand-and-contract migrations (0001..0009, forced RLS)
│   │   ├── app/             # compliance, core, er, graph, ingestion, mcp, packs, routers, workers, workflows
│   │   └── tests/           # 54 unit test files + 3 PostgreSQL/HTTP integration test files
│   └── web/                 # Next.js 15 App Router (standalone) + React 19 + Tailwind v4 + React Flow + Dexie
│       ├── src/app/         # 12 routes (10 primary nav views + /accounts/[id] + /auth/callback)
│       ├── src/components/  # AccountBriefSections, MobileOneScreenBrief, GlobalGraphCanvas, EvidenceDrawer, ...
│       └── tests/           # 6 Node/tsx test suites (invariants, auth, graph, heatmap, phase12, phase13)
├── deploy/                  # Docker Compose, Caddyfile, Keycloak 26 realm, Postgres init, Prometheus, RUNBOOK.md
├── evals/                   # Gold ER fixtures, 128-pair adversarial ER benchmark runner & pytest suites
├── scripts/                 # Seeder scripts, synthetic data generator, latency harness, objectives proof, graphify
└── docs/                    # Guides, API reference, IA/UX specs, security architecture, ADR vault (0001-0017)
```

---

## Prerequisites

- **Path A (Local dev, zero Docker):** Node.js `>= 22`, Python `3.13`, and [`uv`](https://docs.astral.sh/uv/) (or the existing `apps/api/.venv`).
- **Path B (Full self-hosted stack):** Docker Engine + Docker Compose v2, `openssl` (or Python `secrets`) for generating secrets, `bash`, and host ports `80`/`443` free for Caddy.

---

## Quick start

### Path A: Local development (no Docker, in-memory backend)

Start the FastAPI backend in air-gapped development memory mode (no PostgreSQL or TEI required).

**PowerShell (Windows):**

```powershell
# Terminal 1 — FastAPI API (http://127.0.0.1:8000)
cd apps/api
$env:ENVIRONMENT = "development"
$env:CKG_STORAGE_BACKEND = "memory"
$env:AIRGAPPED_MODE = "true"
$env:OIDC_DEV_STUB_ENABLED = "true"
uv run uvicorn app.main:app --reload --port 8000
```

**bash (Linux / macOS):**

```bash
# Terminal 1 — FastAPI API (http://127.0.0.1:8000)
cd apps/api
ENVIRONMENT=development CKG_STORAGE_BACKEND=memory AIRGAPPED_MODE=true OIDC_DEV_STUB_ENABLED=true \
  uv run uvicorn app.main:app --reload --port 8000
```

Start the Next.js web app in a second terminal. Setting `NEXT_PUBLIC_DEMO_FIXTURES=true` enables offline demo fallback accounts; omit it (or set it to `false`) to talk exclusively to the backend using an OIDC or dev-stub token.

**PowerShell:**

```powershell
# Terminal 2 — Next.js web UI (http://127.0.0.1:3000)
cd apps/web
npm ci
$env:API_INTERNAL_URL = "http://127.0.0.1:8000"
$env:NEXT_PUBLIC_DEMO_FIXTURES = "true"
$env:NEXT_PUBLIC_OIDC_DEV_STUB_ENABLED = "true"
npm run dev
```

**bash:**

```bash
# Terminal 2 — Next.js web UI (http://127.0.0.1:3000)
cd apps/web
npm ci
API_INTERNAL_URL=http://127.0.0.1:8000 NEXT_PUBLIC_DEMO_FIXTURES=true NEXT_PUBLIC_OIDC_DEV_STUB_ENABLED=true \
  npm run dev
```

Open `http://127.0.0.1:3000` in your browser, or check `http://127.0.0.1:8000/health` and interactive OpenAPI docs at `http://127.0.0.1:8000/docs`.

> **Note:** In `development` + `memory` mode, `create_app()` allows unauthenticated calls unless a token verifier is attached or `require_auth=True` is set. In `staging`/`production` or `CKG_STORAGE_BACKEND=postgres`, bearer auth is always mandatory and `OIDC_DEV_STUB_ENABLED=true` is rejected at startup.

---

### Path B: Full self-hosted Docker Compose stack

This starts all 8 runtime services behind single-origin TLS (`https://localhost`): `postgres` (PG 17 + `pgvector`), `migrate` (Alembic + Procrastinate schema), `keycloak-db`, `keycloak` (Keycloak 26), `tei` (`Qwen/Qwen3-Embedding-0.6B`), `api`, `worker`, `web`, and `caddy`.

1. **Create `deploy/.env`** from `deploy/.env.example` and replace **every** `replace_with_*` placeholder with a unique high-entropy secret (never commit `deploy/.env`):

   ```bash
   cp deploy/.env.example deploy/.env
   # Generate secrets, e.g. with: openssl rand -base64 36
   ```

   Production startup rejects placeholder `AUDIT_HMAC_SECRET` values, missing `OIDC_JWKS_URL`, and `OIDC_DEV_STUB_ENABLED=true`.

2. **Prefetch the embedding model** (required once because `tei` runs with `HF_HUB_OFFLINE=1`):

   ```bash
   bash deploy/scripts/prefetch-tei-model.sh
   ```

3. **Validate Compose and boot the stack:**

   ```bash
   bash -n deploy/scripts/*.sh deploy/postgres/01-init-roles.sh
   docker compose --env-file deploy/.env -f deploy/docker-compose.yml config --quiet
   docker compose --env-file deploy/.env -f deploy/docker-compose.yml up --build -d
   ```

4. **Confirm health and isolation:**

   ```bash
   curl -k https://localhost/ready
   # Expected: {"status":"ready","storageBackend":"postgres","components":{"postgres":{"status":"ok"},"tei":{"status":"ok"}}}
   ```

   Keycloak `/admin` and FastAPI `/metrics` are intentionally omitted from `deploy/Caddyfile` and stay internal-only.

5. **Create your first login user in Keycloak:** The imported `thinkgraph` realm starts with **zero** users (only bootstrap `admin` exists in `master`). Assign realm roles (`viewer`, `rep`, `manager`, `steward`, or `admin`) and user attributes `tenant_id` (e.g., `tenant-default`) and `territories` (e.g., `KA-BLR`, `MH-27`). See [docs/user-guide.md](docs/user-guide.md#1-sign-in-and-roles) and [deploy/RUNBOOK.md](deploy/RUNBOOK.md).

6. **Seed the Indian B2B showcase dataset** (6 conglomerates, 14 accounts, 4-tier hierarchy, 24–36 months of bi-temporal history, aligned UUIDs across Postgres 17 tables):

   ```powershell
   # PowerShell
   Get-Content -Raw scripts/seed-showcase.py | docker exec -i ckg-api /app/.venv/bin/python -
   ```

   ```bash
   # bash
   docker exec -i ckg-api /app/.venv/bin/python - < scripts/seed-showcase.py
   ```

---

## Using the platform

For step-by-step recipes across every role and workflow, read **[docs/user-guide.md](docs/user-guide.md)**. Below is the quick route map across the web UI (matching `apps/web/src/components/AppShell.tsx`):

| Route | Sidebar label | Primary user | Purpose |
| :--- | :--- | :--- | :--- |
| `/` | **Accounts** | All | Search accounts (name, PAN, GSTIN, region), filter fires/contested clusters, jump to briefs. |
| `/accounts/[id]` | **Account Brief** | AE, Pre-Sales | 3-layer brief, `Phone 1-screen` mobile toggle, `Why:` explanations, `EvidenceDrawer`, Hardware Design-In tab, snapshots, notes, warm intros, readiness coach. |
| `/graph` | **Knowledge Graph** | All | Full-canvas clustered `d3-force`, `Company Tree`, and `Focus` layouts with `Graph \| Heatmap \| Split`, table parity, and `as_of` / `system_as_of` time travel. |
| `/territory` | **Regions** | VP Sales, SDR | NL-to-chip multi-hop queries, district/PIN matching, SSE streaming, and what-if quota simulator. |
| `/leads` | **Find leads** | SDR, AE | Public lookalike discovery (`order_count = 0`) and buying-committee gap candidates gated by DPDP suppression. |
| `/whitespace` | **Sales gaps** | VP Sales, AE | Account-by-product-category whitespace matrix highlighting lapsed lines and cross-sell gaps. |
| `/signals` | **Alerts** | SDR, AE | Next-Need alert triage, active-fire pause, draft approval gate, decision logs, and calibration metrics. |
| `/stewardship` | **Fix data** | RevOps / Steward | `possible_match` adjudication & rollback, `Flag-and-Log` queue, 5 data-health gauges, audit log, and preview-gated write-backs. |
| `/onboarding` | **Import** | RevOps / Steward | Shadow-mode CSV/JSON/NDJSON/bundle preview & ingestion, downloadable sample packs, and incremental event intake. |
| `/field-capture` | **Notes** | Field AE | Offline-capable trade-show/visit note capture (Dexie queue purged on logout/`401`/`403`). |
| `/compliance` | **Privacy** | DPO / Admin | DPDP 22-language notices, suppression list, 90-day grievances, DSR lookup, and 48-hour pre-erasure jobs. |
| `/auth/callback` | *(Callback)* | System | OIDC Authorization Code + PKCE callback handler. |

---

## Importing data & running sample packs

Three sample datasets ship inside both `scripts/` and `apps/api/app/ingestion/samples/` (also served via `GET /api/onboarding/samples/{kind}` with `kind` = `bundle-json`, `synthetic-bundle`, or `flat-csv`):

- `showcase_import.csv` — flat CSV with Indian B2B rows and per-row provenance.
- `showcase_bundle.json` — rich multi-entity `ckg.bundle.v1` JSON sample.
- `synthetic_b2b_bundle.json` — full deterministic synthetic commerce/session/device/signal/prospect dataset (regenerable via `python scripts/generate_synthetic_b2b_data.py`).

Preview changes without mutating the graph (`dry_run=true`), then ingest with a `steward`/`admin` role:

```bash
curl -sS -X POST http://127.0.0.1:8000/api/onboarding/preview \
  -H "Content-Type: application/json" \
  -d '{"format":"json","sourceSystem":"shadow_upload","content":"[{\"name\":\"Demo Robotics Pvt Ltd\",\"gstin\":\"27AABCB4821K1ZQ\",\"city\":\"Pune\"}]"}'
```

Signed channel webhooks (`POST /api/onboarding/webhooks/{channel}`) require `CKG_WEBHOOK_SECRET` plus `X-CKG-Timestamp` (within ±300s) and `X-CKG-Signature` (`sha256=<hmac-sha256>` of `<timestamp>.<raw_body>`). When `CKG_WEBHOOK_SECRET` is unset, the endpoint fails closed with `503`. Note: add `CKG_WEBHOOK_SECRET` to `api.environment` in `deploy/docker-compose.yml` if enabling webhooks in Docker.

---

## Using the MCP server (`POST /mcp`)

FastAPI mounts a stateless Streamable-HTTP MCP server at `POST /mcp` (`GET /mcp` returns `405`). All 7 exposed tools are read-only and emit pseudonymous audit events:

| Tool | Purpose |
| :--- | :--- |
| `get_account_brief` | Cited, fire-circuit-breaker-aware account brief (`account_id`, optional `max_hops`: `1` or `2`). |
| `query_territory` | Compile NL territory query into filter chips and deterministic counts (`query`, optional `hops`). |
| `list_signals` | List authorized Next-Need Signals with active-fire and DPDP suppression flags. |
| `discover_leads` | Find DPDP-eligible buying-committee candidates (`icp_keywords`, `technographic_keywords`). |
| `lookup_account` | Look up accounts by name, GSTIN, PAN, CIN, email domain, or phone (`query`). |
| `discover_public_leads` | Rank never-ordered public prospects (`order_count = 0`) resembling existing customers. |
| `get_next_need_inference` | Infer buying stage, activity, and likely next product needs with evidence citations. |

Example `tools/list` call (in `development` + `memory` mode, `LocalDevTokenVerifier` accepts `Bearer dev-local-token`; in production, use a Keycloak JWT carrying `ckg:read`):

```bash
curl -sS -X POST http://127.0.0.1:8000/mcp \
  -H "Authorization: Bearer dev-local-token" \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
```

> **Known contract gap:** `apps/api/app/core/auth.py` defines `build_protected_resource_metadata()`, and `401` challenges reference `/.well-known/oauth-protected-resource`, but that route is not currently mounted in `apps/api/app/main.py`. Point MCP clients directly at `POST /mcp` with your configured bearer token until that metadata route is wired.

---

## Key configuration reference

Never store real secrets in Git. Place production secrets in `deploy/.env` (gitignored).

| Variable | Component | Default | Notes |
| :--- | :--- | :--- | :--- |
| `ENVIRONMENT` | API | `development` | `development`, `staging`, or `production`. Staging/production require `OIDC_JWKS_URL` and forbid dev stubs. |
| `AIRGAPPED_MODE` | API | `true` | Blocks external network connectors by default; enables local replay/fixture mode. |
| `CKG_STORAGE_BACKEND` | API | `memory` (dev) / `postgres` (prod) | `postgres` fails loudly if PostgreSQL is unreachable. |
| `DATABASE_URL` | API / Worker | `postgresql+psycopg://ckg_app:...@localhost:5432/ckg` | Runtime `NOBYPASSRLS` role (`ckg_app`). |
| `MIGRATION_DATABASE_URL` | Migrate / Worker | `None` | Owner role (`ckg_owner`) for Alembic and audit partition maintenance. |
| `TEI_BASE_URL` / `TEI_EMBEDDING_DIMS` | API / Worker | `http://localhost:8080` / `1024` | Dedicated HuggingFace TEI serving `Qwen/Qwen3-Embedding-0.6B` (`HF_HUB_OFFLINE=1`). |
| `LLM_PROVIDER` / `LLM_REGION` | API / Worker | `local_vllm` / `local` | When `AIRGAPPED_MODE=false`, `bedrock`/`vertex` only accept `ap-south-1`, `ap-south-2`, or `asia-south1`. |
| `LLM_TENANT_SPEND_CAP_INR` | API | `500.0` | Per-tenant LLM spend cap. |
| `OIDC_ISSUER` / `OIDC_AUDIENCE` / `OIDC_JWKS_URL` | API | Dev stub / `ckg-api` / `""` | Keycloak 26 realm issuer and JWKS URL. |
| `OIDC_DEV_STUB_ENABLED` | API | `false` | Enables `POST /api/auth/dev-token` only when non-production. |
| `AUDIT_HMAC_SECRET` | API / Worker | dev placeholder | Must be a strong non-placeholder secret in `production`. |
| `CKG_WEBHOOK_SECRET` | API | `""` | Required to enable `POST /api/onboarding/webhooks/{channel}`; fails closed (`503`) if unset. |
| `API_INTERNAL_URL` | Web | `http://127.0.0.1:8000` | Next.js `/api/*` rewrite target (`http://api:8000` in Compose). |
| `NEXT_PUBLIC_DEMO_FIXTURES` | Web | `false` | Set `"true"` only for offline demo fallback data. |
| `NEXT_PUBLIC_OIDC_*` | Web | — | Build-time OIDC config (`ISSUER`, `CLIENT_ID`, `REDIRECT_URI`, `AUDIENCE`, `SCOPE`, `DEV_STUB_ENABLED`). |

Optional live connector env vars (`TALLY_*`, `HUBSPOT_API_TOKEN`, `ZOHO_API_TOKEN`, `ZENDESK_*`, `PROBE42_*`, `TOFLER_*`, `GSTN_*`, `GEM_*`) are listed in [docs/api-reference.md](docs/api-reference.md#connector-environment-variables).

---

## Testing, evaluation & developer tools

```bash
# 1. Root workspace guardrail hook tests
npm test

# 2. Backend unit tests, lint & typecheck (from apps/api)
cd apps/api
uv run pytest tests/unit
uv run ruff check .
uv run pyright

# 3. Frontend tests, typecheck, lint & production build (from apps/web)
cd apps/web
npx tsx --test tests/*.test.ts
npm run typecheck
npm run lint
npm run build

# 4. Gold & adversarial ER benchmarks + latency baseline + objectives proof (from repo root)
apps/api/.venv/Scripts/python.exe evals/run_er_benchmark.py         # Linux/macOS: apps/api/.venv/bin/python
apps/api/.venv/Scripts/python.exe -m pytest evals/
apps/api/.venv/Scripts/python.exe scripts/benchmark_latency.py
apps/api/.venv/Scripts/python.exe scripts/verify-objectives-proof.py

# 5. Refresh AST dependency graph & Obsidian architecture notes
npm run graphify -- --output .antigravity/graph.json --obsidian docs/architecture
```

For live PostgreSQL 17 RLS integration tests, set `TEST_POSTGRES_URL` to your `ckg_app` (`NOBYPASSRLS`) database and run `uv run pytest tests/integration` inside `apps/api`.

---

## Documentation index

- **Guides & References:** [docs/user-guide.md](docs/user-guide.md) (role & workflow how-tos), [docs/api-reference.md](docs/api-reference.md) (REST, SSE, MCP, migrations, connectors, workers), [deploy/RUNBOOK.md](deploy/RUNBOOK.md) (ops, secrets, TLS, backups, 72h DPDP breach checklist), [CHANGELOG.md](CHANGELOG.md).
- **Product & Architecture Governance:** [PRD.md](PRD.md), [TRD.md](TRD.md), [Architecture.md](Architecture.md), [ToDo.md](ToDo.md), [State.md](State.md), [context.md](context.md).
- **Design & UX:** [DESIGN.md](DESIGN.md), [docs/ia-spec.md](docs/ia-spec.md), [docs/ux-research.md](docs/ux-research.md).
- **Decisions & Security:** [docs/adr/README.md](docs/adr/README.md) (`ADR-0001`–`ADR-0017`), [docs/security/cybersecurity-architecture.md](docs/security/cybersecurity-architecture.md).
