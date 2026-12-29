# ADR-0016: Commerce/Session Entities, Independence-Weighted Corroboration, Shared-IP ER Guards & DPDP DSR

- **Status**: Accepted
- **Date**: 2026-12-29
- **Reversibility**: Type 2 (Two-Way Door — expand-only migration `0009`, additive optional contract fields, backward-compatible endpoints)
- **Authors**: Engineering / Antigravity
- **Tags**: #domain #er #corroboration #dpdp #rls #adr-amendment

## Context & Problem Statement
Amends [[0007-domain-architecture-invariants|ADR-0007]], [[0009-data-sla-security-compliance-wcag|ADR-0009]], and [[0010-tech-stack-mvp-surfaces-and-connectors|ADR-0010]] to close gaps between Phase 11 and all nine core B2B Sales Customer Knowledge Graph objectives:
1. First-class commercial, behavioral, device, external-signal, never-ordered public-prospect, and extensible custom-entity records are needed without rigid schema migrations per new attribute.
2. Entity Resolution must handle multiple shipping addresses, Indian 6-digit PIN codes, multi-tenant industrial estates, and shared ISP/NAT IP addresses without false auto-merges.
3. Conflicting, duplicated (mirror-family), stale (`>90d`), single-weak, and unreachable-source claims require deterministic, auditable confidence scoring without LLM hallucination.
4. DPDP Act 2023 find-and-delete (DSR) workflows must discover and erase personal identifiers including `ip_address` and `device_id` while strictly retaining anonymized commercial business records (GSTIN invoices/orders).

## Decision Drivers
- Strict separation between business anchors (`gstin`, `pan`, `cin`, registered offices, import records, tenders) and DPDP personal data (`contact_name`, `email`, `phone`, `ip_address`, `device_id`, `user_agent`).
- Zero breaking changes to existing Phase 1–11 APIs, unit tests, and PostgreSQL 17 RLS invariants (`ENABLE` + `FORCE ROW LEVEL SECURITY` with `ckg_app`).
- Deterministic, zero-LLM mathematical formulas for ER linkage, corroboration, territory ranking, lookalike discovery, and next-need inference.
- Air-gapped operation (`AIRGAPPED_MODE=true`) with zero outbound network calls during proof execution.

## Considered Options
1. Store orders/sessions/prospects only inside flat claim strings (rejected: loses HSN/SKU/address/device structure and breaks clean DPDP PII scrubbing).
2. Add normalized tables for every dynamic custom entity type via runtime DDL (rejected: violates no-runtime-DDL and least-privilege `ckg_app` invariants).
3. Add expand-only RLS-protected registry/entity/prospect/health tables (`0009_commerce_er_prospects_dpdp`), optional additive commerce/session/device/signal fields on `AccountRecord`, widened `identifier_type` CHECK constraints (`ip_address`, `device_id`), and deterministic ER/corroboration modules.

## Decision Outcome
Chosen Option: **Option 3**.

### 1. Extensible Schema & Entity Contracts
- Introduce `PostalAddress`, `ProductItem`, `OrderLineItem`, `OrderRecord`, `CartEvent`, `WebSessionRecord`, `DeviceRecord`, `ExternalSignalRecord` (`import_record`, `tender`, `hiring`, `registry_filing`), `PublicProspectRecord` (`order_count = 0` invariant enforced in SQL CHECK and discovery filter), `EntityTypeDefinition`, `CustomEntityRecord`, `CorroborationSummary`, and `SourceHealthEntry`.
- Persist dynamic schema definitions in `ckg_entity_types`, instances in `ckg_custom_entities`, public-only prospects in `ckg_public_prospects`, and source reachability penalties in `ckg_source_health` — all tenant-isolated with `ENABLE` + `FORCE ROW LEVEL SECURITY`.
- Add `purpose`, `lawful_basis`, and `retention_until` columns on `raw_episodes`.

### 2. Business vs. Personal Data Separation & DPDP DSR
- `IdentifierType` expands to `('email', 'phone', 'pan', 'external_id', 'ip_address', 'device_id')`.
- `normalize_identifier` canonicalizes IPv4/IPv6 (including IPv4-mapped IPv6) via stdlib `ipaddress.ip_address` and strips/lowercases `device_id`.
- `POST /api/compliance/dsr/lookup` returns categorized personal hits across `contacts`, `stakeholders`, `devices`, `web_sessions`, `raw_episodes`, and compliance jobs while explicitly reporting retained commercial GSTIN/order counts.
- Erasure scrubs PII in `contacts`, `stakeholders`, `devices` (preserving `typed_company_name`/`gstin`), and `web_sessions` (decoupling `ip_address`, `device_id`, `anonymous_id`) while writing SHA-256 tombstones.
- Production/staging strictly enforces the 48-hour pre-erasure waiting period (`409 Conflict` if executed early). Immediate override via explicit `notice_sent_at` is restricted to `development` (never allowed in `staging`/`production`).

### 3. Shared-IP / Multi-Tenant Industrial-Estate ER Guard
- `SharedIpRegistry` isolates IPs observed across `>= 3` distinct legal names/PANs (or tagged NAT/gateway/ISP pool) as supernode hubs with `status="blocked"` and `log_odds_weight=0.0`.
- Unshared IP or `device_id` matches alone carry weak weight (`weak_signal_only=True`) and cap decisions at `<= POSSIBLE_MATCH` unless corroborated by PAN/GSTIN/CIN, corporate domain, or exact email+name.
- PIN-only matches carry weak corroborating weight and never auto-merge alone (protects MIDC/GIDC industrial estates); exact normalized street + PIN adds stronger positive evidence.

### 4. Noisy-OR Independence-Weighted Corroboration
- Observations are grouped by normalized value after deduplicating non-independent mirror families (e.g., `probe42` and `mca_mirror` share family `mca`).
- Effective weights multiply by staleness decay (`0.70` when `>90d`) and unreachable-source penalty (`0.65`, or active `ckg_source_health` penalty).
- Per-value confidence uses Noisy-OR: `p(v) = 1 - prod(1 - w_i)` across independent source families.
- Conflicting independent values discount the leader: `effective = p(leader) * (1 - 0.55 * p(runner_up))` and set `uncertainty_label = "disputed"`.

## Invariants & Compliance Rules
- Public lookalike lead discovery MUST strictly exclude any company matching an existing customer's `pan`/`gstin`/`cin`/canonical name or having `order_count > 0`.
- All four new PostgreSQL tables (`ckg_entity_types`, `ckg_custom_entities`, `ckg_public_prospects`, `ckg_source_health`) MUST enforce `ENABLE` + `FORCE ROW LEVEL SECURITY` scoped to `app.current_tenant_id` and grant least-privilege CRUD to `ckg_app`.
- Shared/NAT IPs and generic/role emails MUST NEVER produce `AUTO_MERGE` decisions alone.
- Staging and production MUST enforce the 48-hour DPDP pre-erasure notice hold with zero bypass.

## Validation Criteria
- Alembic single head `0009_commerce_er_prospects_dpdp` (`<= 32` chars) with clean `downgrade()`.
- Unit tests cover contracts, synthetic data determinism, ER address/PIN/IP guards, Gold ER eval precision/recall, corroboration math, all 4 workflows, and DPDP DSR including `ip_address` / `device_id`.
- PostgreSQL 17 integration tests verify `ckg_app` (`rolbypassrls = f`) cross-tenant isolation across all new tables and widened CHECK constraints.
- Live proof script `scripts/verify-objectives-proof.py` runs end-to-end under `AIRGAPPED_MODE=true`.
