# ADR-0015: Full-Canvas `/graph` Explorer, Multi-Entity Bundle Format & Dark-Default Theme

- **Status**: Accepted
- **Date**: 2026-12-29
- **Reversibility**: Type 2 (Two-Way Door — expand-only migration, backward-compatible optional fields, isolated `/graph` route)
- **Authors**: User / Antigravity
- **Tags**: #ux #graph #bitemporal #ingestion #theme #adr-amendment

## Context & Problem Statement
[[0008-ux-dual-surface-and-trust-calibration|ADR-0008]] prohibited un-scoped `>25`-node graph views by default, and [[0010-tech-stack-mvp-surfaces-and-connectors|ADR-0010]] locked the visualization stack to `@xyflow/react` + `@dagrejs/dagre` with flat CSV/JSON/NDJSON ingestion. During live showcase testing and product review, four concrete gaps surfaced:
1. Sales leadership and analysts need a dedicated full-canvas topology route (`/graph`) showing all 6 multi-tier conglomerates together with buying-committee contacts (~120–150 nodes) in force-directed layout, while keeping individual Account Brief mini-graphs focused (`<= 25` nodes).
2. Flat single-row CSV imports and coarse shared `provenance_id` keys caused multiple distinct nodes (e.g., `Sahyadri Defence Group` and `Ambad Nashik Foundry`) to render identical source excerpts and hashes.
3. Dual bi-temporal queries (`as_of` valid time + `system_as_of` recorded time) must operate end-to-end against PostgreSQL 17 `assertions`, `graph_edges`, and `raw_episodes` rather than only client-side timeline state.
4. `DESIGN.md` had drifted from the implemented dark violet/cyan/mint theme, and the theme toggle lacked a matching WCAG 2.2 AA light token set.

## Decision Drivers
- Preserve fast, focused Account Brief scans (`<= 25` mini-graph nodes per account) while giving power users an interactive global topology explorer (`/graph`).
- Guarantee unique, verifiable, per-item provenance (direct vs. inherited claims, conflicts, source documents, and persisted review actions).
- Keep runtime footprint light on 4 GB RAM budget devices (bounded synchronous `d3-force` ticks, zero heavy WebGL/3D graph engines).
- Preserve backward compatibility with existing flat CSV imports and existing API/frontend tests.

## Considered Options
1. Keep `/graph` absent and cap all graph views at `<= 25` nodes with flat CSV only.
2. Add a heavy 3D/WebGL graph library (rejected: bundle bloat and weak WCAG 2.2 AA keyboard parity).
3. Add a dedicated `/graph` route using `d3-force` inside `@xyflow/react` (with keyboard-navigable TanStack Table parity), retain the `<= 25` cap on per-account mini-graphs, introduce `ckg.bundle.v1` JSON/NDJSON alongside flat CSV, and codify dark-default violet/cyan/mint + matching light tokens.

## Decision Outcome
Chosen Option: **Option 3** — Amends [[0008-ux-dual-surface-and-trust-calibration|ADR-0008]] and [[0010-tech-stack-mvp-surfaces-and-connectors|ADR-0010]] as follows:
1. **Scoped Split Between `/graph` and Account Brief Mini-Graph**:
   - The dedicated `/graph` route renders ~120–150 nodes (4-tier company tree + `entityKind: "person"` buying committee) immediately in seeded `d3-force` layout, with switcher (`Force` | `Company Tree` | `Focus N-hop`), filter pills, edge click provenance, and synchronized keyboard-navigable TanStack Table.
   - Account Brief mini-graphs (`acc.graphNodes` in `ScopedGraphExplorer`) remain strictly capped at `<= 25` nodes.
2. **Minimal Frontend Dependency**:
   - Add `d3-force` (~5 KB gzipped runtime) and dev-only `@types/d3-force` to `apps/web/package.json` (`package-lock.json` via `npm`, not `pnpm`).
3. **Multi-Entity Bundle Ingestion (`ckg.bundle.v1`)**:
   - `/onboarding` and ingestion APIs accept both `ckg.bundle.v1` JSON/NDJSON (preserving hierarchy, buying committee, invoices, contracts, deals, tickets, BOMs, tenders, communications, edges, per-item provenance, and source documents) and backward-compatible flat CSV/JSON rows.
   - Every node, edge, claim, stakeholder, commercial record, and timeline event must carry its own distinct `provenance_id`.
4. **Dual Bi-Temporal Runtime & Persisted Evidence Reviews**:
   - Expand-only Alembic migration `0008_evidence_reviews_docs` adds RLS-protected `ckg_evidence_reviews` and `ckg_source_documents`.
   - `as_of` (Valid Time) and `system_as_of` (Recorded Time) drive `/api/graph`, `/api/accounts/{id}`, mini-graph, KPIs, stakeholders, claims, timeline, and `diffState` (`unchanged` | `added` | `modified` | `superseded` | `disputed`).
5. **Theme & Plain-English Copy Standard**:
   - Dark violet/cyan/mint theme is the SSR default (`class="dark"`), paired with a matching WCAG 2.2 AA light token set under `:root` / `.light`.
   - UI headings and actions use plain-English copy while retaining technical IDs (`GSTIN`, `PAN`, `SHA-256`, `PROV-O`, `as_of`, `system_as_of`) in subtle metadata rows.

### Positive Consequences
- Solves global cross-conglomerate exploration and eliminates shared-provenance collisions while keeping Account Brief scans uncluttered.
- True PostgreSQL 17 bi-temporal time-travel and persisted review actions build verifiable buyer trust.
- Zero regression for existing CSV imports and `<= 25`-node mini-graph invariants.

### Negative Consequences / Tradeoffs
- Adds `d3-force` (~5 KB gzipped) to `apps/web` and two new RLS-protected tables to Postgres 17.
- Seed generation and graph layout code must remain deterministic and bounded so 150-node force simulation stays fast on modest devices.

## Invariants & Compliance Rules
- Per-account `graphNodes` rendered inside Account Brief mini-graphs MUST remain `<= 25` nodes.
- No two distinct `graph_nodes` inside the same account may share a `provenance_id`.
- Every `graph_edges.src_id` and `dst_id` inserted into Postgres 17 MUST match a real UUID from `commercial_groups`, `legal_entities`, `tax_units`, `sites_or_labs`, or `contacts`, and every `evidence_id` MUST reference a real `raw_episodes.episode_id`.
- `ckg_evidence_reviews` and `ckg_source_documents` MUST enforce `ENABLE` + `FORCE ROW LEVEL SECURITY` scoped to `app.current_tenant_id`, with zero privileged DDL added to `PostgresGraphRepository.__init__`.
- Both dark and light theme token blocks MUST maintain WCAG 2.2 AA contrast (`>= 4.5:1` text, `>= 3:1` UI/graphics).

## Rejection Criteria
- Any WebGL/3D graph dependency exceeding budget or dropping keyboard-accessible table parity.
- Any migration modifying or dropping existing tables instead of expand-only additive DDL.

## Failure Modes & Mitigations
- **Force layout frame drops on 4 GB RAM devices**: run synchronous seeded `d3-force` ticks with a bounded budget (<= 220 ticks) and memoize positions across filter toggles.
- **Cross-tenant leak on evidence reviews / source documents**: enforce `ENABLE` + `FORCE ROW LEVEL SECURITY` scoped to `app.current_tenant_id` and fail closed on missing context.
- **Bi-temporal SQL mismatch**: reuse exact UUID map between hierarchy/contact tables, `assertions`, `graph_edges`, and `raw_episodes`.

## Validation Criteria
- Alembic single head `0008_evidence_reviews_docs` with reversible `downgrade()`.
- Backend unit + Postgres integration tests verify RLS isolation, unique per-item provenance, bundle ingestion, and dual `as_of` / `system_as_of` queries.
- Live browser verification of `/graph`, `/accounts/[id]`, `/onboarding`, dark/light contrast, keyboard table sync, and mobile `360px` overflow.
