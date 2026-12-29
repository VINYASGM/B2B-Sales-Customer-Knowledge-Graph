---
source_file: "apps/api/app/workflows/llm_router.py"
type: "code"
community: "Community 3"
location: "L376"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_3
---

# LlmRouter

## Connections
- [[dot-__init__()_26]] - `references` [EXTRACTED]
- [[dot-__init__()_33]] - `references` [EXTRACTED]
- [[dot-__init__()_29]] - `method` [EXTRACTED]
- [[dot-generate()]] - `method` [EXTRACTED]
- [[dot-select_model()]] - `method` [EXTRACTED]
- [[dot-tenant_spend_inr()]] - `method` [EXTRACTED]
- [[AccountBriefWorkflow]] - `uses` [INFERRED]
- [[Routes extraction vs synthesis tiers with prompt caching and per-tenant spend…]] - `rationale_for` [EXTRACTED]
- [[TerritoryQueryWorkflow]] - `uses` [INFERRED]
- [[account_brief.py]] - `imports` [EXTRACTED]
- [[build_llm_router_from_settings()]] - `references` [EXTRACTED]
- [[create_app()]] - `uses` [INFERRED]
- [[llm_router.py]] - `contains` [EXTRACTED]
- [[main.py]] - `imports` [EXTRACTED]
- [[territory_query.py]] - `imports` [EXTRACTED]
- [[test_account_brief_uses_llm_router_and_falls_back_on_spend_cap_or_timeout()]] - `uses` [INFERRED]
- [[test_create_app_dev_memory_stays_zero_network_and_accepts_injected_router()]] - `uses` [INFERRED]
- [[test_create_app_postgres_wires_spend_ledger_llm_router_and_metrics()]] - `uses` [INFERRED]
- [[test_live_llm_providers.py]] - `imports` [EXTRACTED]
- [[test_llm_router_invokes_on_spend_only_after_ledger_write()]] - `uses` [INFERRED]
- [[test_phase_g_runtime_wiring.py]] - `imports` [EXTRACTED]
- [[test_spend_ledger_persists_and_enforces_cap_across_router_instances()]] - `uses` [INFERRED]
- [[test_step6_llm_router_india_only_airgap_tiering_cache_and_spend_cap()]] - `uses` [INFERRED]
- [[test_territory_query_uses_llm_router_and_preserves_deterministic_counts_on_fallback()]] - `uses` [INFERRED]
- [[test_workflow_llm_integration.py]] - `imports` [EXTRACTED]
- [[test_workflows_and_mcp.py]] - `imports` [EXTRACTED]
- [[workflows__init__.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_3