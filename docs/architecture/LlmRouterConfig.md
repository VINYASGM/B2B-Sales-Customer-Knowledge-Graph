---
source_file: "apps/api/app/workflows/llm_router.py"
type: "code"
community: "Community 25"
location: "L205"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_25
---

# LlmRouterConfig

## Connections
- [[.__init__()_42]] - `references` [EXTRACTED]
- [[.validate_residency_and_airgap()]] - `references` [EXTRACTED]
- [[BaseModel_3]] - `inherits` [EXTRACTED]
- [[_TimeoutProvider]] - `uses` [INFERRED]
- [[build_llm_router_from_settings()]] - `calls` [EXTRACTED]
- [[llm_router.py]] - `contains` [EXTRACTED]
- [[test_account_brief_uses_llm_router_and_falls_back_on_spend_cap_or_timeout()]] - `calls` [INFERRED]
- [[test_create_app_dev_memory_stays_zero_network_and_accepts_injected_router()]] - `calls` [INFERRED]
- [[test_llm_router_invokes_on_spend_only_after_ledger_write()]] - `calls` [INFERRED]
- [[test_spend_ledger_persists_and_enforces_cap_across_router_instances()]] - `calls` [INFERRED]
- [[test_step6_llm_router_india_only_airgap_tiering_cache_and_spend_cap()]] - `calls` [INFERRED]
- [[test_territory_query_uses_llm_router_and_preserves_deterministic_counts_on_fallback()]] - `calls` [INFERRED]
- [[workflows__init__.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_25