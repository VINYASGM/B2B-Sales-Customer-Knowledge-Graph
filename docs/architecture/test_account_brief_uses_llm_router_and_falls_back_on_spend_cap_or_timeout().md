---
source_file: "apps/api/tests/unit/test_workflow_llm_integration.py"
type: "code"
community: "Community 3"
location: "L72"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_3
---

# test_account_brief_uses_llm_router_and_falls_back_on_spend_cap_or_timeout()

## Connections
- [[dot-__init__()_29]] - `calls` [EXTRACTED]
- [[dot-__init__()_31]] - `calls` [EXTRACTED]
- [[dot-__init__()_26]] - `calls` [EXTRACTED]
- [[dot-build_brief()]] - `calls` [INFERRED]
- [[AccountBriefWorkflow]] - `uses` [INFERRED]
- [[AuthContext]] - `calls` [EXTRACTED]
- [[LlmRouter]] - `uses` [INFERRED]
- [[LlmRouterConfig]] - `calls` [EXTRACTED]
- [[StubLlmProvider]] - `uses` [INFERRED]
- [[_TimeoutProvider]] - `calls` [EXTRACTED]
- [[_account()]] - `calls` [EXTRACTED]
- [[asyncio_8]] - `references` [EXTRACTED]
- [[test_workflow_llm_integration.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_3