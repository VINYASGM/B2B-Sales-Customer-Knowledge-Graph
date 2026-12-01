# Technical Requirements Document (TRD)

## Project: Customer Knowledge Graph for B2B Sales

### 1. Domain Technical Requirements
*To be defined once the Customer Knowledge Graph stack, graph storage/query engine, ingestion pipelines, and APIs are specified.*

---

### 2. Workspace Runtime & Guardrail Contracts (Inherited from `antigravity-setup`)
Antigravity executes hook handlers synchronously as subprocesses via `cmd /c` on Windows.
- **Input**: JSON payload streamed via `process.stdin`.
- **Output**: JSON payload emitted to `process.stdout`.
- **Execution Working Directory**: Directory containing `hooks.json` (`.antigravity/`).

#### Hook Execution Matrix

| Hook Name | Event | Matcher | Handler Command | Timeout |
| :--- | :--- | :--- | :--- | :--- |
| `lint-enforcer` | `PostToolUse` | `write_to_file\|replace_file_content\|multi_replace_file_content\|write_file\|edit_file` | `node ./scripts/lint-enforcer.js post-tool` | 20s |
| `lint-enforcer` | `PreToolUse` | `run_command` | `node ./scripts/lint-enforcer.js pre-tool` | 20s |
| `lint-enforcer` | `Stop` | N/A (flat) | `node ./scripts/lint-enforcer.js stop` | 30s |
| `branch-guard` | `PreToolUse` | `run_command` | `node ./scripts/branch-guard.js` | 15s |
| `shell-sandbox` | `PreToolUse` | `run_command` | `node ./scripts/shell-sandbox.js` | 15s |
| `knowledge-injector` | `PreInvocation` | N/A (flat) | `node ./scripts/knowledge-injector.js` | 10s |
| `goal-pr-creator` | `Stop` | N/A (flat) | `node ./scripts/open-pr-on-goal.js` | 30s |

#### Tooling Scripts
- `npm test` -> `node ./tests/test-hooks.js`
- `npm run graphify` -> `node ./scripts/graphify-cli.js`
