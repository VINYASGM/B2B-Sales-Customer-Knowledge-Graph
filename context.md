# Context & Workspace Environment

## Environment Specifications
- **Operating System**: Windows 11 (AMD64)
- **Shell**: PowerShell / cmd.exe (Hooks dispatched via `cmd /c` on Windows)
- **Project Root**: `c:\Users\Vinyas G M\OneDrive\Desktop\Customer Knowledge Graph for B2B Sales`
- **Antigravity Customization Root**: `.antigravity/` (and `.agents/`)
- **Node.js**: v22.20.0
- **Python**: 3.13.7
- **Git**: 2.52.0.windows.1

## Key Components & Subsystems

### 1. Behavioral Skills Suite (9 Skills)
Located in [.agents/skills/](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.agents/skills/) and registered in [.agents/skills.json](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.agents/skills.json):
- **Delivery Workflow**: `to-prd`, `design-an-interface`, `tdd`, `git-guardrails`
- **Cognitive Discipline**: `think-first`, `simplify`, `surgical-edits`, `goal-driven-dev`
- **Review Gate & Remediation**: `coderabbit-remediate`

### 2. Antigravity 2.0 Project Settings & Knowledge Mounting
- **Settings**: [.antigravity/settings.json](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.antigravity/settings.json) & [.agents/settings.json](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.agents/settings.json) (`name: customer-knowledge-graph-b2b-sales`)
- **PreInvocation Hook**: [.antigravity/scripts/knowledge-injector.js](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.antigravity/scripts/knowledge-injector.js)
- **Always-on Rules**: [.agents/rules/knowledge-substrate.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.agents/rules/knowledge-substrate.md) and [GEMINI.md](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/GEMINI.md)

### 3. CodeRabbit Integration & Review Gates
- **Audit Config**: [.coderabbit.yaml](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.coderabbit.yaml)
- **Workflow**: [.github/workflows/coderabbit.yml](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.github/workflows/coderabbit.yml)
- **Auto-PR Dispatch**: [.antigravity/scripts/open-pr-on-goal.js](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.antigravity/scripts/open-pr-on-goal.js)
- **Review Parser**: [.antigravity/scripts/parse-coderabbit-review.js](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.antigravity/scripts/parse-coderabbit-review.js)

### 4. Memory Substrate
- **Obsidian ADR Vault**: [docs/adr/](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/docs/adr/)
- **Codebase Graph Topology**: [.antigravity/graph.json](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.antigravity/graph.json)
- **Obsidian Architecture Notes**: [docs/architecture/](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/docs/architecture/)
- **CLI Bridge**: [scripts/graphify-cli.js](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/scripts/graphify-cli.js) and [package.json](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/package.json)

### 5. Lifecycle Safety Guardrails
- **Config**: [.antigravity/hooks.json](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.antigravity/hooks.json) & [.agents/hooks.json](file:///c:/Users/Vinyas%20G%20M/OneDrive/Desktop/Customer%20Knowledge%20Graph%20for%20B2B%20Sales/.agents/hooks.json)
- **Scripts**: `branch-guard.js`, `shell-sandbox.js`, `lint-enforcer.js`, `open-pr-on-goal.js`
