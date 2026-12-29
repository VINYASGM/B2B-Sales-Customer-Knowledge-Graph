---
source_file: "apps/api/app/workflows/llm_router.py"
type: "code"
community: "Community 25"
location: "L30"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_25
---

# SpendCapExceededError

## Connections
- [[.generate()]] - `calls` [EXTRACTED]
- [[Raised when a tenant LLM request would exceed its configured spend cap.]] - `rationale_for` [EXTRACTED]
- [[RuntimeError_1]] - `inherits` [EXTRACTED]
- [[llm_router.py]] - `contains` [EXTRACTED]
- [[test_llm_router_invokes_on_spend_only_after_ledger_write()]] - `indirect_call` [INFERRED]
- [[test_spend_ledger_persists_and_enforces_cap_across_router_instances()]] - `indirect_call` [INFERRED]
- [[test_step6_llm_router_india_only_airgap_tiering_cache_and_spend_cap()]] - `indirect_call` [INFERRED]
- [[workflows__init__.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_25