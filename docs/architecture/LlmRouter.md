---
source_file: "apps/api/app/workflows/llm_router.py"
type: "code"
community: "Community 25"
location: "L376"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_25
---

# LlmRouter

## Connections
- [[.__init__()_30]] - `references` [EXTRACTED]
- [[.__init__()_42]] - `method` [EXTRACTED]
- [[.__init__()_44]] - `references` [EXTRACTED]
- [[.generate()]] - `method` [EXTRACTED]
- [[.select_model()]] - `method` [EXTRACTED]
- [[.tenant_spend_inr()]] - `method` [EXTRACTED]
- [[AccountBriefPayload]] - `uses` [INFERRED]
- [[AccountBriefWorkflow]] - `uses` [INFERRED]
- [[AccountLookupHit]] - `uses` [INFERRED]
- [[Routes extraction vs synthesis tiers with prompt caching and per-tenant spend ca]] - `rationale_for` [EXTRACTED]
- [[TerritoryQueryResult]] - `uses` [INFERRED]
- [[TerritoryQueryWorkflow]] - `uses` [INFERRED]
- [[TerritoryRankedRow]] - `uses` [INFERRED]
- [[TerritoryStructuredFilters]] - `uses` [INFERRED]
- [[_BodyTooLargeError]] - `uses` [INFERRED]
- [[_SecurityMiddleware]] - `uses` [INFERRED]
- [[_TimeoutProvider]] - `uses` [INFERRED]
- [[build_llm_router_from_settings()]] - `references` [EXTRACTED]
- [[create_app()]] - `references` [EXTRACTED]
- [[llm_router.py]] - `contains` [EXTRACTED]
- [[test_account_brief_uses_llm_router_and_falls_back_on_spend_cap_or_timeout()]] - `calls` [INFERRED]
- [[test_create_app_dev_memory_stays_zero_network_and_accepts_injected_router()]] - `calls` [INFERRED]
- [[test_create_app_postgres_wires_spend_ledger_llm_router_and_metrics()]] - `indirect_call` [INFERRED]
- [[test_llm_router_invokes_on_spend_only_after_ledger_write()]] - `calls` [INFERRED]
- [[test_spend_ledger_persists_and_enforces_cap_across_router_instances()]] - `calls` [INFERRED]
- [[test_step6_llm_router_india_only_airgap_tiering_cache_and_spend_cap()]] - `calls` [INFERRED]
- [[test_territory_query_uses_llm_router_and_preserves_deterministic_counts_on_fallback()]] - `calls` [INFERRED]
- [[workflows__init__.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_25