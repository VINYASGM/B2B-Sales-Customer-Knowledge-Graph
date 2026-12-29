---
source_file: "apps/api/app/workflows/llm_router.py"
type: "code"
community: "Community 3"
location: "L401"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_3
---

# .generate()

## Connections
- [[dot-build_brief()]] - `calls` [INFERRED]
- [[dot-complete()_1]] - `calls` [INFERRED]
- [[dot-execute()]] - `calls` [INFERRED]
- [[dot-get_total_spend_inr()_2]] - `calls` [INFERRED]
- [[dot-record_spend()_2]] - `calls` [INFERRED]
- [[dot-select_model()]] - `calls` [EXTRACTED]
- [[LlmResponse]] - `calls` [EXTRACTED]
- [[LlmRouter]] - `method` [EXTRACTED]
- [[ModelTier]] - `references` [EXTRACTED]
- [[SpendCapExceededError]] - `calls` [EXTRACTED]
- [[test_create_app_dev_memory_stays_zero_network_and_accepts_injected_router()]] - `calls` [INFERRED]
- [[test_llm_router_invokes_on_spend_only_after_ledger_write()]] - `calls` [INFERRED]
- [[test_spend_ledger_persists_and_enforces_cap_across_router_instances()]] - `calls` [INFERRED]
- [[test_step6_llm_router_india_only_airgap_tiering_cache_and_spend_cap()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_3