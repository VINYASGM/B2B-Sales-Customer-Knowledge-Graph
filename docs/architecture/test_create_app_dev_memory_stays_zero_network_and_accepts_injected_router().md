---
source_file: "apps/api/tests/unit/test_phase_g_runtime_wiring.py"
type: "code"
community: "Community 1"
location: "L106"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_1
---

# test_create_app_dev_memory_stays_zero_network_and_accepts_injected_router()

## Connections
- [[dot-__init__()_3]] - `calls` [EXTRACTED]
- [[dot-__init__()_5]] - `calls` [EXTRACTED]
- [[dot-generate()]] - `calls` [INFERRED]
- [[LlmRouter]] - `uses` [INFERRED]
- [[LlmRouterConfig]] - `calls` [EXTRACTED]
- [[ModelTier]] - `uses` [INFERRED]
- [[MonkeyPatch]] - `references` [EXTRACTED]
- [[StubLlmProvider]] - `uses` [INFERRED]
- [[asyncio_1]] - `references` [EXTRACTED]
- [[create_app()]] - `calls` [EXTRACTED]
- [[test_phase_g_runtime_wiring.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_1