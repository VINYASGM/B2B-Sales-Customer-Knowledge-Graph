---
source_file: "apps/api/tests/unit/test_phase_g_runtime_wiring.py"
type: "code"
community: "Community 25"
location: "L71"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_25
---

# test_create_app_postgres_wires_spend_ledger_llm_router_and_metrics()

## Connections
- [[InMemoryAuditLogger]] - `calls` [INFERRED]
- [[InMemoryGraphRepository]] - `calls` [INFERRED]
- [[LlmRouter]] - `indirect_call` [INFERRED]
- [[LocalDevTokenVerifier]] - `calls` [INFERRED]
- [[MonkeyPatch_7]] - `references` [EXTRACTED]
- [[PostgresSpendLedger]] - `indirect_call` [INFERRED]
- [[create_app()]] - `calls` [INFERRED]
- [[test_phase_g_runtime_wiring.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_25