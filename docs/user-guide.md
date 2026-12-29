# ThinkGraph User Guide

Task-oriented how-to recipes for using the ThinkGraph B2B Sales Customer Knowledge Graph after completing setup in [README.md](../README.md).

---

## 1. Sign in and roles

ThinkGraph uses Keycloak 26 OIDC Authorization Code + PKCE in Docker Compose (or `LocalOIDCDevStub` in local `development` mode).

### Provision a Keycloak user (Docker Compose)

The imported `thinkgraph` realm starts with **zero** users. Create at least one user before logging in at `https://localhost`:

1. Access Keycloak's internal Admin Console (port `8080` is not exposed through Caddy; use `docker exec` with `kcadm.sh` or temporarily port-forward in an isolated admin session).
2. Switch to the `thinkgraph` realm and create a user with a password of at least 12 characters (`passwordPolicy: length(12)`).
3. Assign one or more realm roles:
   - `viewer` — read-only access within assigned `territories`.
   - `rep` — read access + approve outreach drafts within assigned `territories`.
   - `manager` — read access + approve outreach drafts within assigned `territories`.
   - `steward` — adjudicate/roll back matches, resolve flags, ingest data, run DPDP DSR lookups/erasure, and execute write-backs across the tenant.
   - `admin` — full tenant administration.
4. Set user attributes:
   - `tenant_id` (e.g., `tenant-default`)
   - `territories` (multi-valued, e.g., `KA-BLR`, `MH-27`, `DL-NCR`)

Verify sign-out clears cached client state: clicking logout purges local Dexie/IndexedDB brief caches and field-capture queues (`401`/`403` responses trigger the same purge automatically).

---

## 2. Import customer records safely (Shadow Mode)

Open **Import** (`/onboarding`) to bring records into the graph without modifying your source CRM.

1. **Download a sample pack** if testing:
   - `flat-csv` (`showcase_import.csv`) — tabular CRM/ERP rows with per-row provenance.
   - `bundle-json` (`showcase_bundle.json`) — rich multi-entity `ckg.bundle.v1` bundle.
   - `synthetic-bundle` (`synthetic_b2b_bundle.json`) — full synthetic commerce, session, device, signal, and prospect dataset.
2. **Run Shadow Preview (`POST /api/onboarding/preview`):** Upload or paste JSON/CSV/NDJSON to see resolved clusters, PAN/GSTIN link rate, possible matches queued, and zero-mutation preview results before committing.
3. **Commit ingestion (`POST /api/onboarding/ingest`):** Requires `steward` or `admin` role. Raw payloads are hashed and stored as immutable `RawEpisode` records. Bulk null-overwrites trigger the Ghost Erasure guard instead of silently wiping fields.
4. **Append incremental events (`POST /api/onboarding/events`):** Send `order`, `web_session`, `device`, `external_signal`, or `custom_entity` events (`1`–`100` per batch) without rebuilding the whole graph.
5. **Parse informal threads (`POST /api/onboarding/channel-message`):** Extract GSTINs, emails, phones, active-fire keywords, and BOM items from pasted WhatsApp Business, helpdesk, or RFQ text.

**Verify:** Open **Accounts** (`/`) or **Fix data** (`/stewardship`) to confirm new clusters, pending possible matches, and data-health gauges updated.

---

## 3. Prepare for a customer call

1. Open **Accounts** (`/`) or press `Cmd/Ctrl + K` to search by company name, PAN, GSTIN, or region.
2. Select an account to open its **Account Brief** (`/accounts/[id]`):
   - Check top conditional banners first:
     - **Active Operational Fire** (red) pauses commercial upsell nudges and gates outreach approval until resolved.
     - **Under Resolution Review — Unverified Rollup** (amber) warns that totals are contested while RevOps adjudicates a merge/split.
   - Scan **What to pitch** and inferred claims:
     - Each inferred fact includes a plain-English `Why:` callout explaining inputs, rules, staleness decay, or conflict discounts.
     - Thin-evidence accounts explicitly display **Unknown** (`0` orders/sessions/signals/claims or single weak source `< 45%`) rather than guessing a buying stage.
   - On phones (`375px` viewport), switch to **Phone 1-screen** mode for a `100dvh`-fitted brief with `>= 44px` tap targets (DPDP-suppressed and minor contacts are filtered out) and a 1-tap **See proof** button.
3. Click any citation badge to open the **Evidence Drawer**:
   - Inspect raw verbatim excerpt, source label, W3C PROV-O metadata, `valid_from`/`valid_until`, `ingested_at`, and side-by-side conflicts.
   - Submit an evidence review (`verify` / `dispute` / etc.) or click **Flag Issue** (`Flag-and-Log`) if a contact departed, parent is wrong, or two records look wrongly merged.
4. Use the **Hardware Design-In** tab for prototype-to-production BOM checks (`showcase_bom_parts.json` sample) and check **Snapshots**, **Notes**, **Warm Intros**, and **Readiness Coach** panels as needed.

---

## 4. Explore the full graph and travel in time

1. Open **Knowledge Graph** (`/graph`) for cross-account exploration (`<= 25` node cap applies only to the mini-explorer inside `/accounts/[id]`).
2. Switch between **Graph**, **Heatmap**, and **Split** views, and choose layouts: seeded clustered `d3-force`, `Company Tree`, or `Focus`.
3. Toggle **Confidence | Role** coloring and use the synchronized keyboard-navigable HTML table for accessible inspection.
4. Use the **Bi-Temporal Control Bar** to scrub two independent clocks:
   - `as_of` (**Valid Time**) — what was true in the real world on that date.
   - `system_as_of` (**Recorded Time**) — what the system knew as of that ingestion date.

**Verify:** Changing `as_of` or `system_as_of` updates both the visual graph and table/timeline views deterministically.

---

## 5. Run territory queries, simulations, leads, and alerts

- **Regions (`/territory`):** Type a natural-language query (for example, accounts in Pune with active signals). Inspect the compiled **editable filter chips** and hop selector (`1` or `2` hops) before relying on deterministic counts. Run the **Territory Simulator** to test account reassignments, excluded industries, rep account ceilings, and quota targets.
- **Find leads (`/leads`):** Query DPDP-eligible buying-committee candidates and **public lookalike prospects** (`order_count = 0` guaranteed; existing customers matched by PAN/GSTIN/CIN/name are excluded). Filter by industry or PIN prefix.
- **Sales gaps (`/whitespace`):** Review account-by-category spend cells to locate lapsed product lines and verified whitespace across authorized accounts.
- **Alerts (`/signals`):** Review Next-Need Signals grouped by severity and owner, inspect `Why:` rationales, verify active-fire pauses, approve outreach drafts (human-in-the-loop only), and record outcomes to feed signal calibration metrics.

---

## 6. Steward data quality and approve write-backs

Open **Fix data** (`/stewardship`) — write actions require `steward` or `admin` role.

1. **Adjudicate matches:** Inspect side-by-side `possible_match` evidence, conflicts, and survivorship preview before choosing merge or keep-separate.
2. **Rollback a false merge:** Click rollback on a previously merged match to revert to the saved snapshot and invalidate downstream cached artifacts.
3. **Resolve frontline flags:** Review rep-submitted `Flag-and-Log` tickets (`contact_left`, `wrong_parent`, `split_duplicate`, `verified`).
4. **Preview-gated CRM write-backs:** Generate a hash-bound write-back plan (`preview`), review exact field diffs, `approve`, and only then `execute`. Unapproved plans never mutate external systems.
5. **Audit & health:** Inspect the 5 data-health gauges and pseudonymous hash-chained audit trail.

---

## 7. Capture offline field notes

Open **Notes** (`/field-capture`) during plant visits or trade shows.

- Enter visit notes (with optional Web Speech dictation fallback where browser-supported).
- Entries queue safely inside tenant+user-scoped Dexie IndexedDB storage while offline and sync to `POST /api/onboarding/field-capture` when reconnected.
- Logging out or receiving `401`/`403` immediately purges the local IndexedDB queue to protect shared/lost devices.

---

## 8. Handle DPDP notices, suppressions, and DSR erasure

Open **Privacy** (`/compliance`) — mutations require `steward` or `admin` role.

1. **Notices:** Record and retrieve DPDP plain-language notice metadata across Eighth Schedule languages.
2. **Suppression list:** Add global opt-out/bounce suppressions (`email`, `phone`, `pan`, `external_id`, `ip_address`, `device_id`).
3. **DSR Lookup (`POST /api/compliance/dsr/lookup`):** Search a principal's personal identifiers (including canonicalized IPv4/IPv6 and `device_id`) to see hits across contacts, stakeholders, devices, web sessions, raw episodes, and erasure jobs alongside retained anonymized commercial GSTIN/order counts.
4. **Pre-erasure & execution:** Create an erasure job (`POST /api/compliance/erasure`). In `staging` and `production`, execution strictly enforces a **48-hour pre-erasure waiting period** (`409 Conflict` if attempted early). Execution scrubs personal identifiers while preserving SHA-256 tombstones and anonymized business ledgers.
5. **Grievances:** Track and resolve complaints within the 90-day DPDP SLA.

---

## 9. Connect an MCP client

Point any Streamable-HTTP MCP client at `POST <PUBLIC_ORIGIN>/mcp` (for local dev, `http://127.0.0.1:8000/mcp`) with header `Authorization: Bearer <token>`.

1. Call `initialize` (`protocolVersion: "2025-11-25"`).
2. Call `tools/list` to discover the 7 read-only tools (`get_account_brief`, `query_territory`, `list_signals`, `discover_leads`, `lookup_account`, `discover_public_leads`, `get_next_need_inference`).
3. Call `tools/call` with the tool name and `arguments`. Every call runs under the bearer token's tenant/territory RLS scope and records a pseudonymous audit event.

> **Tip:** `GET /mcp` intentionally returns `405 Method Not Allowed` because this server is stateless HTTP `POST`. Note that `/.well-known/oauth-protected-resource` is not yet mounted in `apps/api/app/main.py`, so configure the bearer token directly on your MCP client.
