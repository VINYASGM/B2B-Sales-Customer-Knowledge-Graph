# Architecture Decision Records (ADR) Vault

Welcome to the **Architecture Decision Records (ADR)** repository for this project. This folder is structured as an **Obsidian Vault** to enable bi-directional wikilinking, graph visualization, and persistent memory retention for human developers and autonomous AI agents.

## Purpose & Principles
Autonomous agents consume significant context windows when reading raw codebases from scratch. This ADR vault, coupled with the Graphify AST topology in `docs/architecture/` and `.antigravity/graph.json`, forms the project's **Memory Substrate**:
1. **Decision Integrity**: Every major technical decision (state management, API invariants, schema migrations, guardrails) is codified with rationale and consequences.
2. **Token Efficiency**: Agents consult structured ADR summaries and graph relationships before opening source files.
3. **Traceability**: All ADRs are immutable once accepted unless superseded by a subsequent ADR.

---

## Index of Architecture Decision Records

| ID | Title | Status | Date |
| :--- | :--- | :--- | :--- |
| [[0001-memory-substrate-graphify-obsidian\|ADR-0001]] | Establish Memory Substrate: Graphify + Obsidian | Accepted | 2026-09-12 |
| [[0002-antigravity-lifecycle-hooks\|ADR-0002]] | Antigravity Lifecycle Safety & Quality Guardrails | Accepted | 2026-09-12 |
| [[0003-adr-specification-and-invariants\|ADR-0003]] | Architecture Decision Records Standards & Invariants | Accepted | 2026-09-12 |
| [[0004-antigravity-knowledge-injection\|ADR-0004]] | Antigravity Knowledge Injection & Anti-Hallucination Policy | Accepted | 2026-09-12 |
| [[0005-behavioral-skills-suite\|ADR-0005]] | Comprehensive Behavioral Skills Suite (partially superseded by ADR-0012/0013 for `references/` bundles) | Accepted | 2026-12-25 |
| [[0006-coderabbit-review-gates-remediation\|ADR-0006]] | CodeRabbit Review Gates, Automated PR Dispatch & Autonomous Remediation Pass | Accepted | 2026-09-12 |
| [[0007-domain-architecture-invariants\|ADR-0007]] | Core Domain & Trust Architecture Invariants for Customer Knowledge Graph | Accepted | 2026-12-01 |
| [[0008-ux-dual-surface-and-trust-calibration\|ADR-0008]] | Role-Adaptive Dual-Surface UX, Graph-Hairball Prohibition & Trust Calibration | Accepted | 2026-12-01 |
| [[0009-data-sla-security-compliance-wcag\|ADR-0009]] | Data Quality SLAs, Latency Tiers, Compliance (DPDP/GDPR/EU AI Act) & WCAG 2.2 AA | Accepted | 2026-12-01 |
| [[0010-tech-stack-mvp-surfaces-and-connectors\|ADR-0010]] | Tech Stack, Private/Air-Gapped Deployment Topology, MVP Delivery Surfaces & Ingestion Scope | Accepted | 2026-12-02 |
| [[0011-ui-ux-engineering-toolkit\|ADR-0011]] | UI/UX Engineering Toolkit Integration *(Ecosystem)* | Accepted | 2026-12-26 |
| [[0012-system-design-architect-skill-bundle\|ADR-0012]] | System Design Architect 24-File Skill Bundle & Ecosystem Wiring *(Ecosystem)* | Accepted | 2026-12-26 |
| [[0013-ecosystem-refactoring-and-context-optimization\|ADR-0013]] | Ecosystem Refactoring, Consolidation of `many/` Suite & Context-Budget Optimization *(Ecosystem)* | Accepted | 2026-12-26 |
| [[0014-cybersecurity-skill-ecosystem\|ADR-0014]] | Modular Cybersecurity Skill Ecosystem and Deterministic Safety Controls *(Ecosystem)* | Accepted | 2026-12-26 |
| [[0015-full-graph-explorer-bitemporal-bundle-and-theme\|ADR-0015]] | Full-Canvas `/graph` Explorer, Multi-Entity Bundle Format & Dark-Default Theme *(Amends ADR-0008, ADR-0010)* | Accepted | 2026-12-29 |
| [[0016-commerce-sessions-corroboration-and-dpdp-dsr\|ADR-0016]] | Commerce/Session Entities, Corroboration, Shared-IP ER Guards & DPDP DSR *(Amends ADR-0007, ADR-0009, ADR-0010)* | Accepted | 2026-12-29 |
| [[0017-pre-evals-and-bonus-features\|ADR-0017]] | Pre-Evals, Indian ER Phonetics, Resilient PIN Repair, Plain-English Explanations & Mobile Brief *(Amends ADR-0007, ADR-0008, ADR-0010)* | Accepted | 2026-12-29 |

---

## ADR Template
When proposing a new ADR, create `XXXX-short-title.md` following this structure:
```markdown
# ADR-XXXX: [Title]

- **Status**: [Proposed | Accepted | Deprecated | Superseded by ADR-YYYY]
- **Date**: YYYY-MM-DD
- **Authors**: [Names / Agent IDs]
- **Tags**: #architecture #security #memory

## Context & Problem Statement
[Describe the context, user request, and technical problem]

## Decision Drivers
- [Driver 1]
- [Driver 2]

## Considered Options
1. [Option 1]
2. [Option 2]

## Decision Outcome
Chosen Option: [Option X] because [rationale].

### Positive Consequences
- [...]

### Negative Consequences / Tradeoffs
- [...]

## Invariants & Compliance Rules
- [Rule 1 that all agents and developers must strictly follow]
```
