---
trigger: model_decision
description: Detailed workflow for querying .antigravity/graph.json, aligning with Obsidian ADRs in docs/adr/, and refreshing AST topology after code modifications.
---

# Knowledge Substrate & Topology Refresh Workflow

This workspace mounts `.antigravity/graph.json` and `docs/` as persistent knowledge sources (see `GEMINI.md` for the always-on summary).

## Rules for Feature Planning & Code Modification

1. **Topological Graph First**:
   - Before proposing changes, declaring dependencies, or modifying existing modules, query `.antigravity/graph.json` to inspect ground-truth AST relationships (callers, callees, symbol exports, imports).
   - Invoke `npm run graphify` to inspect or update community clusters.
   - **Do NOT hallucinate dependency chains or invent module relationships.** If an edge does not exist in `.antigravity/graph.json`, verify against live files before assuming it exists.

2. **Obsidian Architecture Decision Records (ADRs)**:
   - Consult `docs/adr/` before deciding on new architectural patterns, schemas, or invariants:
     - **Workspace & Guardrails**:
       - [[0001-memory-substrate-graphify-obsidian|ADR-0001]] — Memory Substrate (Graphify + Obsidian)
       - [[0002-antigravity-lifecycle-hooks|ADR-0002]] — Lifecycle Safety & Quality Guardrails
       - [[0003-adr-specification-and-invariants|ADR-0003]] — ADR Standards & Invariants
       - [[0004-antigravity-knowledge-injection|ADR-0004]] — Knowledge Injection & Anti-Hallucination Policy
       - [[0005-behavioral-skills-suite|ADR-0005]] — Behavioral Skills Suite
       - [[0006-coderabbit-review-gates-remediation|ADR-0006]] — CodeRabbit Review Gates & Remediation
     - **B2B Sales Customer Knowledge Graph (Project ADRs)**:
       - [[0007-domain-architecture-invariants|ADR-0007]] — Core Domain & Trust Architecture Invariants
       - [[0008-ux-dual-surface-and-trust-calibration|ADR-0008]] — Dual-Surface UX & Trust Calibration
       - [[0009-data-sla-security-compliance-wcag|ADR-0009]] — Data SLAs, Compliance (DPDP/GDPR/EU AI Act) & WCAG 2.2 AA
       - [[0010-tech-stack-mvp-surfaces-and-connectors|ADR-0010]] — Locked Tech Stack, MVP Surfaces & Ingestion Scope
     - **Antigravity Ecosystem & Skills (Renumbered from `Setup-Antigravity`)**:
       - [[0011-ui-ux-engineering-toolkit|ADR-0011]] — UI/UX Engineering Toolkit
       - [[0012-system-design-architect-skill-bundle|ADR-0012]] — System Design Architect 24-File Bundle
       - [[0013-ecosystem-refactoring-and-context-optimization|ADR-0013]] — Ecosystem Refactoring & Context Optimization
       - [[0014-cybersecurity-skill-ecosystem|ADR-0014]] — Modular Cybersecurity Skill Ecosystem
   - Record any new major architectural commitment as a new ADR in `docs/adr/` following `docs/adr/README.md`.

3. **Incremental Graph Refresh**:
   - After completing code modifications, refresh codebase topology via `npm run graphify -- --output .antigravity/graph.json --obsidian docs/architecture` so downstream agents operate on updated AST context.
