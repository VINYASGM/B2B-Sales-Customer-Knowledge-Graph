---
source_file: "apps/api/tests/unit/test_workflows_and_mcp.py"
type: "code"
community: "Community 1"
location: "L585"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_1
---

# test_step6_llm_router_india_only_airgap_tiering_cache_and_spend_cap()

## Connections
- [[dot-__init__()_5]] - `calls` [EXTRACTED]
- [[dot-__init__()_3]] - `calls` [EXTRACTED]
- [[dot-generate()]] - `calls` [INFERRED]
- [[dot-tenant_spend_inr()]] - `calls` [INFERRED]
- [[LlmRouter]] - `uses` [INFERRED]
- [[LlmRouterConfig]] - `calls` [EXTRACTED]
- [[ModelTier]] - `uses` [INFERRED]
- [[SpendCapExceededError]] - `uses` [INFERRED]
- [[StubLlmProvider]] - `uses` [INFERRED]
- [[asyncio_4]] - `references` [EXTRACTED]
- [[pytest]] - `calls` [EXTRACTED]
- [[test_workflows_and_mcp.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_1