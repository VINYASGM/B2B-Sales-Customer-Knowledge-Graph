# ADR-0007: Core Domain & Trust Architecture Invariants for Customer Knowledge Graph

- **Status**: Accepted
- **Date**: 2026-12-01
- **Authors**: User / Antigravity
- **Tags**: #architecture #knowledge-graph #entity-resolution #bitemporal #compliance

## Context & Problem Statement
B2B sales teams suffer from fragmented internal commercial/operational records (CRM, ERP/Tally, storefront, WhatsApp Business, helpdesk) disconnected from verifiable public evidence (MCA/CIN/GSTN, tenders, websites, news). Naive entity resolution, flat company tables, timeless overwrites, or ungrounded LLM summaries cause false merges, broken GST invoicing, stale contradictions, DPDP erasure violations, and tone-deaf outreach during active support disputes.

## Decision Drivers
- Eliminate duplicate-account blind spots without corrupting legal/tax billing identities or causing irreversible false merges.
- Guarantee verifiable provenance, contradiction transparency, and zero hallucination across all 4 B2B sales workflows.
- Support Indian commercial/institutional realities (PAN/CIN/GSTIN/TAN, state codes `26`/`38`, academic labs under shared domains, webmail/catch-all domains) and DPDP Act compliance.
- Prevent commercial upsell automation from colliding with unresolved operational/support fires.

## Considered Options
1. Flat CRM-mirror schema with in-place overwrites and vector-only RAG.
2. Evidence-backed, bi-temporal, 4-tier hierarchical graph with immutable raw episodes, reversible resolution versioning, epistemic separation, hashed suppression tombstones, and an active-fire circuit breaker.

## Decision Outcome
Chosen Option: **Option 2** — Enforce the following non-negotiable domain invariants across all future implementation modules:

1. **Immutable Raw Episodes + Bi-Temporal Provenance**: Raw source snapshots are never mutated; assertions track both `valid_time` and `ingested_at` with W3C PROV-O-aligned `evidence_ids[]`.
2. **4-Tier Organizational Hierarchy**: Separate `CommercialGroup` → `LegalEntity (PAN/CIN)` → `TaxUnit (GSTIN/TAN)` → `OperationalSite / AcademicLab`.
3. **Reversible Resolution + Version-Bound Invalidation**: Borderline matches go to `possible_match`; merges/splits preserve `xref` lineage and increment `resolution_version` to automatically invalidate downstream briefs/rollups/signals.
4. **Sync-Wiped Field Protection**: Reject or quarantine unexpected bulk null-overwrites ("Ghost Erasure") from external syncs.
5. **Hashed Suppression Tombstones**: On DPDP/GDPR erasure, purge/pseudonymize active PII while retaining a minimal cryptographic identifier hash to block re-ingestion.
6. **Epistemic Separation**: Keep `OBSERVED_FACT` (invoices, shipments, statutory filings, verbatim tickets) strictly distinct from `SUBJECTIVE_ASSERTION` (rep stages, manual loss codes, AI scores).
7. **Active Operational Fire Circuit Breaker**: Pin open critical tickets/refunds/credit holds to Account Briefs and suppress commercial expansion nudges until resolved.
8. **Graceful Degradation & Explicit Nulls**: Never block briefs on external API outages; emit `"Insufficient Evidence"` instead of fabricated filler, and scope permissions pre-retrieval.

### Positive Consequences
- Preserves rep trust, financial/tax correctness, legal defensibility under DPDP/GDPR, and deterministic auditability.

### Negative Consequences / Tradeoffs
- Higher storage and schema complexity than a flat overwrite CRM table; requires async conflict resolution, stewardship queues, and explicit semantic-layer query governance.

## Invariants & Compliance Rules
- All future PRDs/TRDs, data schemas, and workflow handlers must preserve these 8 invariants; no implementation may bypass pre-retrieval permission checks, unified suppression checks, or evidence citation validation.
