---
source_file: "apps/api/tests/unit/test_phase_g_runtime_wiring.py"
type: "code"
community: "Community 13"
location: "L71"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_13
---

# test_create_app_postgres_wires_spend_ledger_llm_router_and_metrics()

## Connections
- [[dot-__init__()_7]] - `calls` [EXTRACTED]
- [[dot-__init__()_10]] - `calls` [EXTRACTED]
- [[InMemoryGraphRepository]] - `uses` [INFERRED]
- [[LlmRouter]] - `uses` [INFERRED]
- [[LocalDevTokenVerifier]] - `calls` [EXTRACTED]
- [[MonkeyPatch_3]] - `references` [EXTRACTED]
- [[PostgresSpendLedger]] - `uses` [INFERRED]
- [[asyncio_7]] - `references` [EXTRACTED]
- [[create_app()]] - `calls` [EXTRACTED]
- [[test_phase_g_runtime_wiring.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_13