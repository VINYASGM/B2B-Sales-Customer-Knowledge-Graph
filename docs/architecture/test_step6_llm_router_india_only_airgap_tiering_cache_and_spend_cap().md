---
source_file: "apps/api/tests/unit/test_workflows_and_mcp.py"
type: "code"
community: "Community 3"
location: "L586"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_3
---

# test_step6_llm_router_india_only_airgap_tiering_cache_and_spend_cap()

## Connections
- [[dot-__init__()_31]] - `calls` [EXTRACTED]
- [[dot-__init__()_29]] - `calls` [EXTRACTED]
- [[dot-generate()]] - `calls` [INFERRED]
- [[dot-tenant_spend_inr()]] - `calls` [INFERRED]
- [[LlmRouter]] - `uses` [INFERRED]
- [[LlmRouterConfig]] - `calls` [EXTRACTED]
- [[ModelTier]] - `uses` [INFERRED]
- [[SpendCapExceededError]] - `uses` [INFERRED]
- [[StubLlmProvider]] - `uses` [INFERRED]
- [[asyncio_11]] - `references` [EXTRACTED]
- [[pytest]] - `calls` [EXTRACTED]
- [[test_workflows_and_mcp.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_3