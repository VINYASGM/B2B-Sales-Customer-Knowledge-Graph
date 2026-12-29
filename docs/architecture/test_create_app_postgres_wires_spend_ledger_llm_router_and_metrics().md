---
source_file: "apps/api/tests/unit/test_phase_g_runtime_wiring.py"
type: "code"
community: "Community 1"
location: "L70"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_1
---

# test_create_app_postgres_wires_spend_ledger_llm_router_and_metrics()

## Connections
- [[dot-__init__()_19]] - `calls` [EXTRACTED]
- [[dot-__init__()_21]] - `calls` [EXTRACTED]
- [[InMemoryGraphRepository]] - `uses` [INFERRED]
- [[LlmRouter]] - `uses` [INFERRED]
- [[LocalDevTokenVerifier]] - `calls` [EXTRACTED]
- [[MonkeyPatch]] - `references` [EXTRACTED]
- [[PostgresSpendLedger]] - `uses` [INFERRED]
- [[asyncio_1]] - `references` [EXTRACTED]
- [[create_app()]] - `calls` [EXTRACTED]
- [[test_phase_g_runtime_wiring.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_1