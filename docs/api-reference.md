# API, MCP & Backend Reference

Code-verified reference derived directly from `apps/api/app/main.py`, `apps/api/app/routers/*.py`, `apps/api/app/mcp/server.py`, `apps/api/app/ingestion/connectors.py`, `apps/api/app/workers/tasks.py`, and `apps/api/alembic/versions/`.

> **Interactive OpenAPI schema:** When FastAPI runs directly (`http://127.0.0.1:8000`), live schemas are served at `/docs`, `/redoc`, and `/openapi.json`. Through Caddy, `/api/*`, `/mcp`, `/mcp/*`, `/.well-known/*`, `/scim/v2/*`, `/health`, and `/ready` route to `api:8000`; `/metrics` stays internal-only.

---

## Authentication & security defaults

- **Production / staging / Postgres backend:** Bearer JWT validated against `OIDC_JWKS_URL` (`OIDC_ISSUER`, `OIDC_AUDIENCE`). `OIDC_DEV_STUB_ENABLED=true` is rejected on startup.
- **Development + memory backend:** `LocalDevTokenVerifier` accepts `Bearer dev-local-token`; unauthenticated calls are permitted only when `ENVIRONMENT=development` and `CKG_STORAGE_BACKEND=memory` (unless `require_auth=True` or a verifier is passed).
- **Role groups:** `ckg:read` (authenticated users), `DRAFT_APPROVER_ROLES` (`rep`, `manager`, `steward`, `admin`), `STEWARD_ROLES` (`steward`, `admin`).
- **HTTP guards (`_SecurityMiddleware`):** Security headers (`nosniff`, `DENY`, HSTS, Referrer-Policy, Permissions-Policy), `X-Request-ID`, max body `25 MB` (`413`), and per-client sliding-window rate limit `300 req/min` (`429`, exempt: `/health`, `/ready`, `/metrics`).
- **Known gap:** `build_protected_resource_metadata()` exists in `apps/api/app/core/auth.py` and `401` challenges reference `/.well-known/oauth-protected-resource`, but that route is not currently mounted in `apps/api/app/main.py`.

---

## Health, metrics & dev auth

| Method | Path | Auth | Notes |
| :--- | :--- | :--- | :--- |
| `GET` | `/health` | Public | Liveness check returning `status` and `storageBackend`. |
| `GET` | `/ready` | Public | Checks `postgres` + `tei` (`200` ready / `503` not_ready). |
| `GET` | `/metrics` | Internal-only | Prometheus exposition text (omitted from `deploy/Caddyfile`). |
| `POST` | `/api/auth/dev-token` | Dev-only | Returns HS256 dev token when `OIDC_DEV_STUB_ENABLED=true` and `ENVIRONMENT!=production`; else `404`. |

---

## REST endpoints

### Accounts (`/api/accounts`) — `apps/api/app/routers/accounts.py`

| Method | Path | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/accounts` | `ckg:read` | List authorized accounts. |
| `POST` | `/api/accounts` | `steward`/`admin` | Create/upsert an account (`201`). |
| `POST` | `/api/accounts/semantic-search` | `ckg:read` | Semantic account search (TEI embeddings + lexical fallback). |
| `GET` | `/api/accounts/lookup` | `ckg:read` | Exact/fuzzy lookup by name, GSTIN, PAN, CIN, domain, or phone. |
| `GET` | `/api/accounts/whitespace` | `ckg:read` | Whitespace & cross-sell landscape matrix. |
| `GET` | `/api/accounts/{account_id}` | `ckg:read` | Account detail (supports dual `as_of` + `system_as_of`). |
| `GET` | `/api/accounts/{account_id}/evidence` | `ckg:read` | Per-account provenance & source-document evidence bundle. |
| `POST` | `/api/accounts/{account_id}/evidence/{provenance_id}/review` | `ckg:read` | Record a human evidence review (`201`, audited, RLS-backed). |
| `GET` | `/api/accounts/{account_id}/brief` | `ckg:read` | Account brief with `what_to_pitch`, active-fire breaker, `explanation`, and `"unknown"` state. |
| `GET` | `/api/accounts/{account_id}/next-needs` | `ckg:read` | Deterministic next-need & stage/industry inference with explanations. |
| `GET` | `/api/accounts/{account_id}/stream` | `ckg:read` | Server-Sent Events (`text/event-stream`) brief stream. |
| `GET` | `/api/accounts/{account_id}/hardware-design-in` | `ckg:read` | Prototype-to-production Hardware Design-In report. |
| `POST` | `/api/accounts/{account_id}/hardware-design-in/bom-check` | `ckg:read` | Cross-check uploaded BOM parts for NRND/EOL alerts. |
| `GET` / `POST` | `/api/accounts/{account_id}/snapshots` | `ckg:read` / auth | List or save collaborative live brief snapshots (`201` on `POST`). |
| `GET` / `POST` | `/api/accounts/{account_id}/notes` | `ckg:read` / auth | List or append internal handoff notes (`201` on `POST`). |
| `GET` | `/api/accounts/{account_id}/warm-intros` | `ckg:read` | Champion movement & multi-hop warm-intro paths (DPDP/minor excluded). |
| `GET` | `/api/accounts/{account_id}/readiness-coach` | `ckg:read` | Pre-call objection & readiness coach (`AI_INFERENCE`, EU AI Act Art. 50 disclosure). |

### Graph & Extensible Schema (`/api/graph`) — `apps/api/app/routers/graph.py`

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/graph` | Full authorized graph snapshot (supports dual bi-temporal filtering). |
| `GET` / `POST` | `/api/graph/schema/types` | List or register extensible `EntityTypeDefinition` records (zero runtime DDL, `201`). |
| `GET` / `POST` | `/api/graph/entities` | List or attach `CustomEntityRecord` instances (`201`). |

### Territory (`/api/territory`) — `apps/api/app/routers/territory.py`

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `POST` | `/api/territory/query` | NL/chip/structured multi-hop query (`hops`: `1 \| 2`) returning deterministic counts. |
| `POST` | `/api/territory/query/stream` | SSE stream emitting filter chips -> deterministic matches -> summary. |
| `POST` | `/api/territory/simulate` | What-if territory reassignment, exclusions, rep ceiling, and quota simulator. |

### Leads (`/api/leads`) — `apps/api/app/routers/leads.py`

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/leads/discover` | Buying-committee gaps & public lookalike discovery (`order_count = 0` invariant, suppression gated). |

### Signals & Decisions (`/api`) — `apps/api/app/routers/signals.py`

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/signals` | List authorized Next-Need Signals. |
| `GET` | `/api/signals/inferred` | Inferred next-need signals across authorized accounts. |
| `GET` | `/api/signals/analytics` | Signal-to-meeting and actionability telemetry. |
| `POST` | `/api/drafts/{draft_id}/approve` | Human-in-the-loop outreach draft approval (`rep`/`manager`/`steward`/`admin`). |
| `GET` / `POST` | `/api/signals/decisions` | List or record outcome-linked decision log entries (`201`). |
| `GET` | `/api/signals/calibration` | Aggregate signal-bucket calibration (non-individual scoring). |

### Stewardship & Write-Backs (`/api/stewardship`) — `apps/api/app/routers/stewardship.py`

| Method | Path | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/stewardship/matches` | `ckg:read` | List `possible_match` queue. |
| `POST` | `/api/stewardship/matches/{match_id}/adjudicate` | `steward`/`admin` | Accept/reject duplicate candidate merge. |
| `POST` | `/api/stewardship/matches/{match_id}/rollback` | `steward`/`admin` | Revert merged match to saved snapshot (`409` on invalid state). |
| `GET` | `/api/stewardship/health` | `ckg:read` | 5 continuous data-health gauges. |
| `GET` | `/api/stewardship/audit` | `ckg:read` | Read pseudonymous `security_audit_logs` events. |
| `GET` / `POST` | `/api/stewardship/flags` | `ckg:read` / auth | List or submit 1-click `Flag-and-Log` tickets (`201`). |
| `POST` | `/api/stewardship/flags/{flag_id}/resolve` | `steward`/`admin` | Close a frontline flag. |
| `GET` | `/api/stewardship/writebacks` | `ckg:read` | List preview-gated CRM write-back plans. |
| `POST` | `/api/stewardship/writebacks/preview` | `steward`/`admin` | Create hash-bound write-back diff plan (`201`). |
| `POST` | `/api/stewardship/writebacks/{plan_id}/approve` | `steward`/`admin` | Approve write-back plan hash. |
| `POST` | `/api/stewardship/writebacks/{plan_id}/execute` | `steward`/`admin` | Execute approved plan (replay or live adapter). |

### Onboarding & Ingestion (`/api/onboarding`) — `apps/api/app/routers/onboarding.py`

| Method | Path | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/onboarding/samples/{kind}` | `ckg:read` | Download `bundle-json`, `synthetic-bundle`, or `flat-csv`. |
| `POST` | `/api/onboarding/preview` | `ckg:read` | Zero-mutation Shadow-Mode preview (`json`, `csv`, `ndjson`). |
| `POST` | `/api/onboarding/ingest` | `steward`/`admin` | Commit customer ingestion into immutable `RawEpisode` + graph. |
| `POST` | `/api/onboarding/events` | `steward`/`admin` | Incremental append (`1`–`100` items: `order`, `web_session`, `device`, `external_signal`, `custom_entity`). |
| `POST` | `/api/onboarding/channel-message` | `steward`/`admin` | Parse WhatsApp/helpdesk/RFQ text (`201`). |
| `POST` | `/api/onboarding/field-capture` | Draft approver+ | Persist offline mobile/expo capture (`201`). |
| `POST` | `/api/onboarding/webhooks/{channel}` | HMAC-SHA256 | Signed webhook (`X-CKG-Timestamp` ±300s, `X-CKG-Signature: sha256=...`). Returns `503` if `CKG_WEBHOOK_SECRET` unset; note `deploy/docker-compose.yml` does not yet forward `CKG_WEBHOOK_SECRET`. |

### Compliance & DPDP (`/api/compliance`) — `apps/api/app/routers/compliance.py`

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` / `POST` | `/api/compliance/notices` | List or register DPDP notice metadata (22 Eighth Schedule languages, `201`). |
| `GET` / `POST` | `/api/compliance/grievances` | List or submit 90-day DPDP grievance tickets (`201`). |
| `POST` | `/api/compliance/grievances/{grievance_id}/resolve` | Resolve grievance ticket. |
| `GET` / `POST` | `/api/compliance/erasure` | List or schedule DPDP erasure jobs (`201`). |
| `POST` | `/api/compliance/erasure/{job_id}/execute` | Execute erasure (strict 48h wait enforced in `staging`/`production` with `409 Conflict` if early). |
| `POST` | `/api/compliance/dsr/lookup` | Search personal hits (`email`, `phone`, `pan`, `external_id`, `ip_address`, `device_id`) + retained business counts (`steward`/`admin`). |
| `GET` / `PUT` | `/api/compliance/source-health` & `/{source_system}` | Inspect or update source reachability health penalties. |
| `GET` / `POST` | `/api/compliance/suppressions` | List or add global opt-out/suppression tombstones (`201`). |
| `GET` | `/api/compliance/connectors` | List configured connector statuses (replay vs. live). |

### SCIM 2.0 (`/scim/v2`) — `apps/api/app/routers/scim.py`

| Method | Path | Purpose |
| :--- | :--- | :--- |
| `GET` / `POST` | `/scim/v2/Users` | List or provision SCIM users (`201`). |
| `PUT` / `DELETE` | `/scim/v2/Users/{external_id}` | Update or deprovision SCIM user. |
| `GET` / `POST` | `/scim/v2/Groups` | List or provision SCIM groups (`201`). |
| `PUT` / `DELETE` | `/scim/v2/Groups/{external_id}` | Update or delete SCIM group. |

---

## MCP server (`POST /mcp`)

- **Source:** `apps/api/app/mcp/server.py` (`GET /mcp` returns `405`, `Allow: POST`).
- **Protocol:** JSON-RPC 2.0, `protocolVersion: "2025-11-25"`.
- **Methods:** `initialize`, `tools/list`, `tools/call`.
- **Required scope:** `ckg:read`.
- **Tools (all `readOnlyHint: true`, `destructiveHint: false`):**
  1. `get_account_brief` (`account_id`, optional `max_hops`: `1 | 2`)
  2. `query_territory` (`query`, optional `hops`: `1 | 2`)
  3. `list_signals` (no arguments)
  4. `discover_leads` (optional `icp_keywords`, `technographic_keywords`)
  5. `lookup_account` (`query`)
  6. `discover_public_leads` (optional `top_k`, `industry`, `pin_prefix`)
  7. `get_next_need_inference` (`account_id`)

---

## Connector environment variables

Defined in `apps/api/app/ingestion/connectors.py`. In `AIRGAPPED_MODE=true` (or without credentials), connectors default to local fixture/replay records.

| Connector | Token env var | Endpoint env var | Default stale threshold |
| :--- | :--- | :--- | :--- |
| `TallyPrimeConnector` | `TALLY_API_TOKEN` | `TALLY_ENDPOINT_URL` | — |
| `HubSpotConnector` | `HUBSPOT_API_TOKEN` | *(built-in)* | — |
| `ZohoCrmConnector` | `ZOHO_API_TOKEN` | *(built-in)* | — |
| `ZendeskConnector` | `ZENDESK_API_TOKEN` | `ZENDESK_ENDPOINT_URL` | — |
| `Probe42Connector` | `PROBE42_API_TOKEN` | `PROBE42_ENDPOINT_URL` | `168h` |
| `ToflerConnector` | `TOFLER_API_TOKEN` | `TOFLER_ENDPOINT_URL` | `168h` |
| `GstnConnector` | `GSTN_API_TOKEN` | `GSTN_ENDPOINT_URL` | `72h` |
| `GemConnector` | `GEM_API_TOKEN` | `GEM_ENDPOINT_URL` | `4h` |

---

## Background worker tasks (Procrastinate)

Defined in `apps/api/app/workers/tasks.py` and executed by `python -m app.workers.runner` against the isolated `procrastinate` schema (no Redis):

- `TASK_INGEST_EPISODE_BATCH`
- `TASK_RUN_ENTITY_RESOLUTION`
- `TASK_CASCADE_UNMERGE_INVALIDATION`
- `TASK_MAINTAIN_AUDIT_PARTITIONS` — periodic cron `0 2 1 * *` (archives partitions older than 365 days to `AUDIT_ARCHIVE_DIR` before dropping).
- `TASK_SYNC_CONNECTOR` — periodic cron (`sync_cron`).

---

## Database migrations (`apps/api/alembic/versions/`)

Run automatically by `deploy/scripts/migrate.sh` (`uv run alembic upgrade head` + Procrastinate schema apply):

1. `0001_initial_schema_and_rls.py`
2. `0002_audit_partition_helper.py` + `0002_runtime_projection_rls.py`
3. `0003_runtime_territory_rls.py`
4. `0004_merge_heads.py`
5. `0005_match_snapshots.py`
6. `0006_compliance_and_scim_tables.py`
7. `0007_writebacks_and_phase6_rls.py`
8. `0008_evidence_reviews_and_source_docs.py` (`ckg_evidence_reviews`, `ckg_source_documents`)
9. `0009_commerce_er_prospects_dpdp.py` (`ckg_entity_types`, `ckg_custom_entities`, `ckg_public_prospects`, `ckg_source_health`, widened `identifier_type` CHECKs for `ip_address` / `device_id`)
