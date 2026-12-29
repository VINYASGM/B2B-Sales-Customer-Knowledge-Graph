---
source_file: "apps/api/tests/unit/test_phase_g_runtime_wiring.py"
type: "code"
community: "Community 1"
location: "L22"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_1
---

# test_llm_router_invokes_on_spend_only_after_ledger_write()

## Connections
- [[dot-__init__()_3]] - `calls` [EXTRACTED]
- [[dot-__init__()_5]] - `calls` [EXTRACTED]
- [[dot-generate()]] - `calls` [INFERRED]
- [[LlmRouter]] - `uses` [INFERRED]
- [[LlmRouterConfig]] - `calls` [EXTRACTED]
- [[ModelTier]] - `uses` [INFERRED]
- [[SpendCapExceededError]] - `uses` [INFERRED]
- [[StubLlmProvider]] - `uses` [INFERRED]
- [[_on_spend()]] - `indirect_call` [INFERRED]
- [[asyncio_1]] - `references` [EXTRACTED]
- [[pytest]] - `calls` [EXTRACTED]
- [[test_phase_g_runtime_wiring.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_1