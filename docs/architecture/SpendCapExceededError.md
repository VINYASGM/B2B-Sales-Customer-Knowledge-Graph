---
source_file: "apps/api/app/workflows/llm_router.py"
type: "code"
community: "Community 3"
location: "L30"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_3
---

# SpendCapExceededError

## Connections
- [[dot-generate()]] - `calls` [EXTRACTED]
- [[Raised when a tenant LLM request would exceed its configured spend cap.]] - `rationale_for` [EXTRACTED]
- [[RuntimeError_1]] - `inherits` [EXTRACTED]
- [[llm_router.py]] - `contains` [EXTRACTED]
- [[test_live_llm_providers.py]] - `imports` [EXTRACTED]
- [[test_llm_router_invokes_on_spend_only_after_ledger_write()]] - `uses` [INFERRED]
- [[test_phase_g_runtime_wiring.py]] - `imports` [EXTRACTED]
- [[test_spend_ledger_persists_and_enforces_cap_across_router_instances()]] - `uses` [INFERRED]
- [[test_step6_llm_router_india_only_airgap_tiering_cache_and_spend_cap()]] - `uses` [INFERRED]
- [[test_workflows_and_mcp.py]] - `imports` [EXTRACTED]
- [[workflows__init__.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_3