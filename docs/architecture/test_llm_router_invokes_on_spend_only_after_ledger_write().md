---
source_file: "apps/api/tests/unit/test_phase_g_runtime_wiring.py"
type: "code"
community: "Community 3"
location: "L23"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_3
---

# test_llm_router_invokes_on_spend_only_after_ledger_write()

## Connections
- [[dot-__init__()_29]] - `calls` [EXTRACTED]
- [[dot-__init__()_31]] - `calls` [EXTRACTED]
- [[dot-generate()]] - `calls` [INFERRED]
- [[LlmRouter]] - `uses` [INFERRED]
- [[LlmRouterConfig]] - `calls` [EXTRACTED]
- [[ModelTier]] - `uses` [INFERRED]
- [[SpendCapExceededError]] - `uses` [INFERRED]
- [[StubLlmProvider]] - `uses` [INFERRED]
- [[_on_spend()]] - `indirect_call` [INFERRED]
- [[asyncio_7]] - `references` [EXTRACTED]
- [[pytest]] - `calls` [EXTRACTED]
- [[test_phase_g_runtime_wiring.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_3