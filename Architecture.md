# Architecture Document

## Project: Customer Knowledge Graph for B2B Sales

### 1. Application Architecture
*To be designed as domain requirements for the Customer Knowledge Graph for B2B Sales are finalized (data ingestion, entity resolution, graph schema, retrieval/query layer, and UI/API).*

---

### 2. Workspace Engineering & Guardrail Architecture (Baseline)
This workspace uses the Antigravity closed-loop engineering substrate:
1. **Antigravity Lifecycle Hooks** (`.antigravity/hooks.json` & `.antigravity/scripts/`): Branch locking, shell sandboxing, syntax/lint enforcement, knowledge injection, and goal-exhaustion PR dispatch.
2. **Memory Substrate**: Graphify AST topology (`.antigravity/graph.json`) and Obsidian ADRs (`docs/adr/`, ADR-0001 to ADR-0006) + visual architecture vault (`docs/architecture/`).
3. **Project Settings & Knowledge Injection** (`.antigravity/settings.json` & `.agents/settings.json`): Mounts `.antigravity/graph.json`, `docs/adr/`, and `docs/architecture/` with `requireGraphTopologyQuery: true`.
4. **Behavioral Skills Suite** (`.agents/skills/`): 9 modular skills covering delivery workflow, cognitive discipline, and CodeRabbit remediation.
5. **Automated Review Gates**: `.coderabbit.yaml`, `.github/workflows/coderabbit.yml`, and `.antigravity/scripts/parse-coderabbit-review.js`.
