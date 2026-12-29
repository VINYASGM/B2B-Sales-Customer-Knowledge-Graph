---
source_file: "apps/api/app/workflows/llm_router.py"
type: "code"
community: "Community 25"
location: "L236"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_25
---

# StubLlmProvider

## Connections
- [[.__init__()_42]] - `calls` [EXTRACTED]
- [[.__init__()_38]] - `method` [EXTRACTED]
- [[.complete()_1]] - `method` [EXTRACTED]
- [[Deterministic air-gap-safe LLM provider for unit tests and offline previews.]] - `rationale_for` [EXTRACTED]
- [[_TimeoutProvider]] - `uses` [INFERRED]
- [[llm_router.py]] - `contains` [EXTRACTED]
- [[test_account_brief_uses_llm_router_and_falls_back_on_spend_cap_or_timeout()]] - `calls` [INFERRED]
- [[test_build_llm_router_from_settings_never_uses_stub_in_production()]] - `indirect_call` [INFERRED]
- [[test_create_app_dev_memory_stays_zero_network_and_accepts_injected_router()]] - `calls` [INFERRED]
- [[test_llm_router_invokes_on_spend_only_after_ledger_write()]] - `calls` [INFERRED]
- [[test_step6_llm_router_india_only_airgap_tiering_cache_and_spend_cap()]] - `calls` [INFERRED]
- [[test_territory_query_uses_llm_router_and_preserves_deterministic_counts_on_fallback()]] - `calls` [INFERRED]
- [[workflows__init__.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_25