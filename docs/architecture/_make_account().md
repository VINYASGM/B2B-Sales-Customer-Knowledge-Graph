---
source_file: "apps/api/tests/unit/test_stage3b_reversible_rollback.py"
type: "code"
community: "Community 36"
location: "L32"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_36
---

# _make_account()

## Connections
- [[AccountRecord_1]] - `calls` [EXTRACTED]
- [[ActiveFireInfo]] - `calls` [EXTRACTED]
- [[ContestedClusterInfo]] - `calls` [EXTRACTED]
- [[DraftOutreach]] - `calls` [EXTRACTED]
- [[GraphNodeData_1]] - `calls` [EXTRACTED]
- [[HierarchyInfo]] - `calls` [EXTRACTED]
- [[HierarchyTier_1]] - `uses` [INFERRED]
- [[test_api_rollback_maps_cross_territory_403_and_legacy_409_and_preserves_audit()]] - `calls` [EXTRACTED]
- [[test_cross_territory_admin_rollback_and_tenant_isolation_mocked()]] - `calls` [EXTRACTED]
- [[test_cross_territory_merge_authorized_and_unauthorized_rollback_mocked()]] - `calls` [EXTRACTED]
- [[test_legacy_match_without_snapshot_rejected_without_state_change_mocked()]] - `calls` [EXTRACTED]
- [[test_postgres_cross_tenant_and_territory_rollback_rejected_mocked()]] - `calls` [EXTRACTED]
- [[test_postgres_merge_and_complete_rollback_restores_all_records_mocked()]] - `calls` [EXTRACTED]
- [[test_postgres_repeated_rollback_is_idempotent_mocked()]] - `calls` [EXTRACTED]
- [[test_postgres_rollback_transaction_atomicity_on_failure_mocked()]] - `calls` [EXTRACTED]
- [[test_same_territory_merge_and_rollback_mocked()]] - `calls` [EXTRACTED]
- [[test_stage3b1_rollback_safety.py]] - `imports` [EXTRACTED]
- [[test_stage3b_reversible_rollback.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_36