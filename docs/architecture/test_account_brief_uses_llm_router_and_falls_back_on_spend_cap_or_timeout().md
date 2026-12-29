---
source_file: "apps/api/tests/unit/test_workflow_llm_integration.py"
type: "code"
community: "Community 1"
location: "L71"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_1
---

# test_account_brief_uses_llm_router_and_falls_back_on_spend_cap_or_timeout()

## Connections
- [[dot-__init__()_3]] - `calls` [EXTRACTED]
- [[dot-__init__()]] - `calls` [EXTRACTED]
- [[dot-__init__()_5]] - `calls` [EXTRACTED]
- [[dot-build_brief()]] - `calls` [INFERRED]
- [[AccountBriefWorkflow]] - `uses` [INFERRED]
- [[AuthContext]] - `calls` [EXTRACTED]
- [[LlmRouter]] - `uses` [INFERRED]
- [[LlmRouterConfig]] - `calls` [EXTRACTED]
- [[StubLlmProvider]] - `uses` [INFERRED]
- [[_TimeoutProvider]] - `calls` [EXTRACTED]
- [[_account()]] - `calls` [EXTRACTED]
- [[asyncio_2]] - `references` [EXTRACTED]
- [[test_workflow_llm_integration.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_1