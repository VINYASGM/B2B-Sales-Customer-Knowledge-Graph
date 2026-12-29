---
type: community
cohesion: 0.12
members: 30
---

# Community 25

**Cohesion:** 0.12 - loosely connected
**Members:** 30 nodes

## Members
- [[.__init__()_30]] - code - apps/api/app/workflows/account_brief.py
- [[.__init__()_38]] - code - apps/api/app/workflows/llm_router.py
- [[.__init__()_44]] - code - apps/api/app/workflows/territory_query.py
- [[.complete()_1]] - code - apps/api/app/workflows/llm_router.py
- [[.validate_residency_and_airgap()]] - code - apps/api/app/workflows/llm_router.py
- [[BaseModel_3]] - code
- [[Compiles NL prompts or structured filters into editable chips and ranked determi]] - rationale - apps/api/app/workflows/territory_query.py
- [[Core B2B sales workflows and India-only  air-gapped LLM router.]] - rationale - apps/api/app/workflows/__init__.py
- [[Deterministic air-gap-safe LLM provider for unit tests and offline previews.]] - rationale - apps/api/app/workflows/llm_router.py
- [[LlmResponse]] - code - apps/api/app/workflows/llm_router.py
- [[LlmRouter]] - code - apps/api/app/workflows/llm_router.py
- [[LlmRouterConfig]] - code - apps/api/app/workflows/llm_router.py
- [[MonkeyPatch_7]] - code
- [[Phase C2 RED tests AccountBriefWorkflow and TerritoryQueryWorkflow wired to Llm]] - rationale - apps/api/tests/unit/test_workflow_llm_integration.py
- [[Phase G1 TDD tests live LlmRouter, PostgresSpendLedger, and spend metrics wirin]] - rationale - apps/api/tests/unit/test_phase_g_runtime_wiring.py
- [[Raised when a tenant LLM request would exceed its configured spend cap.]] - rationale - apps/api/app/workflows/llm_router.py
- [[Routes extraction vs synthesis tiers with prompt caching and per-tenant spend ca]] - rationale - apps/api/app/workflows/llm_router.py
- [[SpendCapExceededError]] - code - apps/api/app/workflows/llm_router.py
- [[StubLlmProvider]] - code - apps/api/app/workflows/llm_router.py
- [[TerritoryQueryWorkflow]] - code - apps/api/app/workflows/territory_query.py
- [[_TimeoutProvider]] - code - apps/api/tests/unit/test_workflow_llm_integration.py
- [[test_account_brief_uses_llm_router_and_falls_back_on_spend_cap_or_timeout()]] - code - apps/api/tests/unit/test_workflow_llm_integration.py
- [[test_create_app_dev_memory_stays_zero_network_and_accepts_injected_router()]] - code - apps/api/tests/unit/test_phase_g_runtime_wiring.py
- [[test_create_app_postgres_wires_spend_ledger_llm_router_and_metrics()]] - code - apps/api/tests/unit/test_phase_g_runtime_wiring.py
- [[test_llm_router_invokes_on_spend_only_after_ledger_write()]] - code - apps/api/tests/unit/test_phase_g_runtime_wiring.py
- [[test_phase_g_runtime_wiring.py]] - code - apps/api/tests/unit/test_phase_g_runtime_wiring.py
- [[test_step6_llm_router_india_only_airgap_tiering_cache_and_spend_cap()]] - code - apps/api/tests/unit/test_workflows_and_mcp.py
- [[test_territory_query_uses_llm_router_and_preserves_deterministic_counts_on_fallback()]] - code - apps/api/tests/unit/test_workflow_llm_integration.py
- [[test_workflow_llm_integration.py]] - code - apps/api/tests/unit/test_workflow_llm_integration.py
- [[workflows__init__.py]] - code - apps/api/app/workflows/__init__.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_25
SORT file.name ASC
```

## Connections to other communities
- 13 edges to [[_COMMUNITY_Community 32]]
- 11 edges to [[_COMMUNITY_Community 74]]
- 9 edges to [[_COMMUNITY_Community 9]]
- 7 edges to [[_COMMUNITY_Community 57]]
- 5 edges to [[_COMMUNITY_Community 8]]
- 4 edges to [[_COMMUNITY_Community 19]]
- 4 edges to [[_COMMUNITY_Community 73]]
- 4 edges to [[_COMMUNITY_Community 86]]
- 3 edges to [[_COMMUNITY_Community 15]]
- 2 edges to [[_COMMUNITY_Community 16]]
- 2 edges to [[_COMMUNITY_Community 105]]
- 2 edges to [[_COMMUNITY_Community 97]]
- 2 edges to [[_COMMUNITY_Community 4]]
- 2 edges to [[_COMMUNITY_Community 99]]
- 2 edges to [[_COMMUNITY_Community 18]]
- 1 edge to [[_COMMUNITY_Community 13]]
- 1 edge to [[_COMMUNITY_Community 92]]
- 1 edge to [[_COMMUNITY_Community 117]]

## Top bridge nodes
- [[LlmRouter]] - degree 28, connects to 10 communities
- [[TerritoryQueryWorkflow]] - degree 21, connects to 10 communities
- [[_TimeoutProvider]] - degree 18, connects to 5 communities
- [[test_create_app_postgres_wires_spend_ledger_llm_router_and_metrics()]] - degree 8, connects to 4 communities
- [[workflows__init__.py]] - degree 9, connects to 3 communities