# Antigravity Workspace Invariants & Ecosystem Architecture

This workspace hosts the **B2B Sales Customer Knowledge Graph** project alongside an automated guardrail, memory-substrate, and multi-domain skills ecosystem (upgraded from `Setup-Antigravity`).

## 1. Instruction Precedence
1. System & global user rules (including project document tracking: `PRD.md`, `TRD.md`, `Architecture.md`, `ToDo.md`, `State.md`, `context.md`).
2. Runtime lifecycle hooks (`.antigravity/hooks.json`: `branch-guard`, `shell-sandbox`, `lint-enforcer`, `knowledge-injector`, `goal-pr-creator`, `security-guard`).
3. Always-on workspace rules: this file (`GEMINI.md`) and `AGENTS.md` (17 UI/UX invariants for frontend work).
4. Scoped `.agents/rules/*.md` (`glob` / `model_decision`).
5. Active `SKILL.md` runbooks (`.agents/skills/`).
6. On-demand `.agents/references/*.md` (1-hop, loaded only when cited).

## 2. Persistent Knowledge Sources (Anti-Hallucination Policy)
- **AST Dependency Graph**: `.antigravity/graph.json` — inspect real nodes/links before declaring imports or dependencies.
- **ADR Vault**: `docs/adr/` — consult before architectural changes; record new major decisions via `docs/adr/README.md`:
  - Workspace & Guardrail ADRs: `ADR-0001`–`ADR-0006`
  - **Project Domain, UX, Compliance & Tech Stack ADRs**: `ADR-0007`–`ADR-0010` (bi-temporal provenance, reversible ER/hierarchy, dual-surface UX, DPDP/GDPR/EU AI Act/WCAG 2.2 AA, locked stack)
  - **Ecosystem & Skills ADRs**: `ADR-0011`–`ADR-0014` (UI/UX toolkit, `system-design-architect`, context optimization, cybersecurity ecosystem)
- **Architecture Visual Vault**: `docs/architecture/` (`graph.canvas` + notes). Refresh after code edits via `npm run graphify -- --output .antigravity/graph.json --obsidian docs/architecture`.
- **Security Architecture**: `docs/security/cybersecurity-architecture.md`.

## 3. Lifecycle Safety & Core Engineering Invariants
- **Protected branches** (`branch-guard`): `main`, `master`, `prod`, `production`, `release/*`, `releases/*`, `stable/*`. Direct commits, force pushes (incl. `--force-with-lease`), deletions, and staging sensitive/ignored files (`.env*`, keys, `prd.json`, temp tests) are blocked.
- **Git & Parallel Collaboration**: All branching, commits, and PRs obey `git-guardrails`. Multi-agent parallel worktrees and wave integration obey `parallel-dev-orchestrator` (disjoint write paths, frozen Wave 0 contracts landed via branch/PR—never direct commit to protected branches).
- **Shell, Security & Syntax**: `shell-sandbox` blocks destructive commands and out-of-workspace `Cwd`; `security-guard` blocks prohibited offensive/persistence commands, RoE-gates active security tools, and redacts leaked secrets on `PostToolUse`; `lint-enforcer` blocks commits/stops with syntax errors.
- **Engineering Discipline**: Inspect before editing; preserve existing contracts; minimal surgical diffs; never invent APIs/packages; never suppress errors or weaken tests to force green; stop after **3 consecutive failed repair attempts** and report exact diagnostics; protect unrelated dirty files (`git status --short`); label claims `VERIFIED` (`path:line` or command output), `INFERRED`, or `UNVERIFIED`.

## 4. Routing Pointers (Avoid Bulk-Loading Skills)
- Multi-domain / unfamiliar engineering tasks → `software-engineering-orchestrator` (consults `.agents/references/orchestration-routing.md`).
- System architecture / knowledge graph & entity resolution design → `system-design-architect` (or `principal-architect` subagent), `database-development`, `backend-and-api-development`.
- Frontend / dashboards / UI/UX work → `AGENTS.md`, UI rules, and `ui-*` skills (`ui-auditor` / `design-token-architect` subagents).
- Security, privacy (DPDP/GDPR), RBAC/ABAC/RLS & access control → `sec-orchestrator`, `security-review`, `sec-architecture-and-threat-modeling` (`security-auditor` / `security-responder` subagents).
