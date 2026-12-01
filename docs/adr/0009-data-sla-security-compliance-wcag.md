# ADR-0009: Data Quality SLAs, Latency Tiers, Compliance (DPDP/GDPR/EU AI Act) & WCAG 2.2 AA

- **Status**: Accepted
- **Date**: 2026-12-01
- **Authors**: User / Antigravity
- **Tags**: #data-quality #performance #dpdp #security #wcag #compliance

## Context & Problem Statement
A Customer Knowledge Graph uniting ERP/Tally, CRM, WhatsApp Business, helpdesk, and Indian/global public evidence fails in production if it suffers silent staleness (`~2.1%/mo` decay), high-latency UI stalls, cross-tenant/privilege leaks, DPDP/GDPR/scraping violations, or inaccessible data-dense interfaces.

## Decision Drivers
- Keep hard email bounces `<2%` and preserve rep flow (`<= 1.0s` pre-resolved brief reads) with non-silent degradation.
- Enforce India DPDP Act 2023 / Rules 2025, CCPA, GDPR Art. 17, EU AI Act (Minimal/Limited Risk), and scraping ToS legality.
- Guarantee WCAG 2.2 Level AA accessibility across visual explorers, timelines, and matrices.

## Decision Outcome
1. **Nine Domains & Five Mandatory Metadata Layers**: Every attribute/edge must store W3C PROV-O lineage, bi-temporal windows, epistemic class/authority rank, quantified confidence, and privacy/access tags.
2. **Four Latency Tiers & Idempotent Reliability**: Client/cache `<=0.3s`, pre-resolved reads `<=1.0s`, streaming NL territory queries `1–8s` (deterministic table delivered even if LLM narrative fails), async enrichment `10s+` (partial source commits); strictly idempotent ingestion and offline retry queues.
3. **Pre-Retrieval Auth & Segregation of Duties**: Enforce RBAC/ABAC/ReBAC + delegated per-user OAuth before LLM/MCP retrieval; separate matching-rule authoring, merge/split approval, and CRM write-back publishing.
4. **DPDP / GDPR / EU AI Act Controls**: 22-language notice support, unified global suppression, 90-day grievance & 72-hour breach readiness, 1-year security logs, B2C minor/student partitioning, GDPR Art. 17 anonymization + hashed tombstones, zero unauthorized scraping, Art. 50 AI disclosure, and prohibition of workplace call emotion recognition or individual natural-person credit scoring.
5. **WCAG 2.2 Level AA**: Non-color redundant encoding, synchronized HTML data tables, roving-tabindex keyboard nav, no hover-only tooltips, `>=4.5:1` / `>=3:1` contrast, `>=24×24 CSS-px` targets, reduced-motion, and `200%–400%` zoom reflow.

## Invariants & Compliance Rules
- Production p50/p95 SLAs must be calibrated empirically during pilot evaluation; no module may deploy without passing pre-retrieval auth, suppression, and WCAG 2.2 AA checks.
