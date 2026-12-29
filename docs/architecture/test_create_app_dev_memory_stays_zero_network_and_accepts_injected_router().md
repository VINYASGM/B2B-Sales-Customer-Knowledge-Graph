---
source_file: "apps/api/tests/unit/test_phase_g_runtime_wiring.py"
type: "code"
community: "Community 3"
location: "L107"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_3
---

# test_create_app_dev_memory_stays_zero_network_and_accepts_injected_router()

## Connections
- [[dot-__init__()_29]] - `calls` [EXTRACTED]
- [[dot-__init__()_31]] - `calls` [EXTRACTED]
- [[dot-generate()]] - `calls` [INFERRED]
- [[LlmRouter]] - `uses` [INFERRED]
- [[LlmRouterConfig]] - `calls` [EXTRACTED]
- [[ModelTier]] - `uses` [INFERRED]
- [[MonkeyPatch_3]] - `references` [EXTRACTED]
- [[StubLlmProvider]] - `uses` [INFERRED]
- [[asyncio_7]] - `references` [EXTRACTED]
- [[create_app()]] - `calls` [EXTRACTED]
- [[test_phase_g_runtime_wiring.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_3