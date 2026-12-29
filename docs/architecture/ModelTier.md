---
source_file: "apps/api/app/workflows/llm_router.py"
type: "code"
community: "Community 3"
location: "L25"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_3
---

# ModelTier

## Connections
- [[dot-complete()]] - `references` [EXTRACTED]
- [[dot-complete()_1]] - `references` [EXTRACTED]
- [[dot-complete()_2]] - `references` [EXTRACTED]
- [[dot-complete()_3]] - `references` [EXTRACTED]
- [[dot-complete()_4]] - `references` [EXTRACTED]
- [[dot-complete()_5]] - `references` [EXTRACTED]
- [[dot-generate()]] - `references` [EXTRACTED]
- [[dot-record_spend()]] - `references` [EXTRACTED]
- [[dot-record_spend()_1]] - `references` [EXTRACTED]
- [[dot-record_spend()_2]] - `references` [EXTRACTED]
- [[dot-select_model()]] - `references` [EXTRACTED]
- [[AccountBriefWorkflow]] - `uses` [INFERRED]
- [[StrEnum]] - `inherits` [EXTRACTED]
- [[TerritoryQueryWorkflow]] - `uses` [INFERRED]
- [[_TimeoutProvider]] - `uses` [INFERRED]
- [[account_brief.py]] - `imports` [EXTRACTED]
- [[llm_router.py]] - `contains` [EXTRACTED]
- [[territory_query.py]] - `imports` [EXTRACTED]
- [[test_create_app_dev_memory_stays_zero_network_and_accepts_injected_router()]] - `uses` [INFERRED]
- [[test_live_llm_providers.py]] - `imports` [EXTRACTED]
- [[test_llm_router_invokes_on_spend_only_after_ledger_write()]] - `uses` [INFERRED]
- [[test_ollama_provider_posts_generate_and_retries_transient_503()]] - `uses` [INFERRED]
- [[test_phase_g_runtime_wiring.py]] - `imports` [EXTRACTED]
- [[test_spend_ledger_persists_and_enforces_cap_across_router_instances()]] - `uses` [INFERRED]
- [[test_step6_llm_router_india_only_airgap_tiering_cache_and_spend_cap()]] - `uses` [INFERRED]
- [[test_vllm_provider_openai_compat_and_airgap_blocks_external_host()]] - `uses` [INFERRED]
- [[test_workflow_llm_integration.py]] - `imports` [EXTRACTED]
- [[test_workflows_and_mcp.py]] - `imports` [EXTRACTED]
- [[workflows__init__.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_3