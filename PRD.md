# Product Requirements Document (PRD)

## Project: Customer Knowledge Graph for B2B Sales

### 1. Overview & Objective
This repository implements **Customer Knowledge Graph for B2B Sales**, bootstrapped with the Antigravity Workspace setup (`VINYASGM/antigravity-setup`) for automated lifecycle guardrails, persistent AST/ADR memory substrate, behavioral skills, and CodeRabbit PR review gates.

> **Status**: Workspace initialized. Product requirements for the Customer Knowledge Graph domain are ready to be defined.

---

### 2. Workspace Infrastructure Baseline (Inherited from `antigravity-setup`)
- **Lifecycle Safety Guardrails**: `.antigravity/hooks.json` (`branch-guard`, `shell-sandbox`, `lint-enforcer`, `knowledge-injector`, `goal-pr-creator`).
- **Memory Substrate**: Graphify AST topology (`.antigravity/graph.json`), Obsidian ADRs (`docs/adr/`), and Obsidian architecture notes (`docs/architecture/`).
- **Behavioral Skills Suite**: 9 skills in `.agents/skills/` (`to-prd`, `design-an-interface`, `tdd`, `git-guardrails`, `think-first`, `simplify`, `surgical-edits`, `goal-driven-dev`, `coderabbit-remediate`).
- **Review Gates**: `.coderabbit.yaml` and `.github/workflows/coderabbit.yml`.

---

### 3. Product Requirements (Customer Knowledge Graph for B2B Sales)
*To be populated via feature planning / `to-prd` once domain scope, data sources, entity schema, and query workflows are specified.*

#### 3.1 Target Personas
- *TBD (e.g., Account Executives, Sales Engineers, RevOps)*

#### 3.2 Functional Requirements
- *TBD*

#### 3.3 Non-Functional Requirements
- *TBD*

---

### 4. Baseline Verification Criteria
- [x] Antigravity hooks, skills, and settings configured in `.antigravity/` and `.agents/`.
- [x] Hook test suite (`npm test`) passing.
- [x] Codebase topology refreshed in `.antigravity/graph.json` and `docs/architecture/`.
