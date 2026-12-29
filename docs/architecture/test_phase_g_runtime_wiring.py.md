---
source_file: "apps/api/tests/unit/test_phase_g_runtime_wiring.py"
type: "code"
community: "Community 3"
location: "L1"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_3
---

# test_phase_g_runtime_wiring.py

## Connections
- [[InMemoryAuditLogger]] - `imports` [EXTRACTED]
- [[InMemoryGraphRepository]] - `imports` [EXTRACTED]
- [[LlmRouter]] - `imports` [EXTRACTED]
- [[LlmRouterConfig]] - `imports` [EXTRACTED]
- [[LocalDevTokenVerifier]] - `imports` [EXTRACTED]
- [[ModelTier]] - `imports` [EXTRACTED]
- [[Phase G1 TDD tests live LlmRouter, PostgresSpendLedger, and spend metrics…]] - `rationale_for` [EXTRACTED]
- [[PostgresSpendLedger]] - `imports` [EXTRACTED]
- [[SpendCapExceededError]] - `imports` [EXTRACTED]
- [[StubLlmProvider]] - `imports` [EXTRACTED]
- [[config.py]] - `imports_from` [EXTRACTED]
- [[create_app()]] - `imports` [EXTRACTED]
- [[get_settings()]] - `imports` [EXTRACTED]
- [[llm_router.py]] - `imports_from` [EXTRACTED]
- [[main.py]] - `imports_from` [EXTRACTED]
- [[mcp__init__.py]] - `imports_from` [EXTRACTED]
- [[pytest]] - `imports` [EXTRACTED]
- [[seed.py]] - `imports_from` [EXTRACTED]
- [[test_create_app_dev_memory_stays_zero_network_and_accepts_injected_router()]] - `contains` [EXTRACTED]
- [[test_create_app_postgres_wires_spend_ledger_llm_router_and_metrics()]] - `contains` [EXTRACTED]
- [[test_llm_router_invokes_on_spend_only_after_ledger_write()]] - `contains` [EXTRACTED]
- [[unittest_mock]] - `imports_from` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_3