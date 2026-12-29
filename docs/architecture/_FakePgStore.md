---
source_file: "apps/api/tests/unit/test_stage3b_reversible_rollback.py"
type: "code"
community: "Community 4"
location: "L98"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_4
---

# _FakePgStore

## Connections
- [[.make_engine()]] - `method` [EXTRACTED]
- [[AccountRecord_1]] - `uses` [INFERRED]
- [[ActiveFireInfo]] - `uses` [INFERRED]
- [[AuthContext]] - `uses` [INFERRED]
- [[ContestedClusterInfo]] - `uses` [INFERRED]
- [[DraftOutreach]] - `uses` [INFERRED]
- [[GraphNodeData_1]] - `uses` [INFERRED]
- [[HierarchyInfo]] - `uses` [INFERRED]
- [[HierarchyTier]] - `uses` [INFERRED]
- [[In-memory transactional simulator for PostgresGraphRepository unit tests.]] - `rationale_for` [EXTRACTED]
- [[InMemoryGraphRepository]] - `uses` [INFERRED]
- [[PossibleMatchCase]] - `uses` [INFERRED]
- [[PossibleMatchSide]] - `uses` [INFERRED]
- [[PostgresGraphRepository]] - `uses` [INFERRED]
- [[TokenVerifier]] - `uses` [INFERRED]
- [[_make_mocked_pg_repo()]] - `references` [EXTRACTED]
- [[test_cross_territory_admin_rollback_and_tenant_isolation_mocked()]] - `calls` [INFERRED]
- [[test_cross_territory_merge_authorized_and_unauthorized_rollback_mocked()]] - `calls` [INFERRED]
- [[test_legacy_match_without_snapshot_rejected_without_state_change_mocked()]] - `calls` [INFERRED]
- [[test_postgres_cross_tenant_and_territory_rollback_rejected_mocked()]] - `calls` [EXTRACTED]
- [[test_postgres_merge_and_complete_rollback_restores_all_records_mocked()]] - `calls` [EXTRACTED]
- [[test_postgres_repeated_rollback_is_idempotent_mocked()]] - `calls` [EXTRACTED]
- [[test_postgres_rollback_transaction_atomicity_on_failure_mocked()]] - `calls` [EXTRACTED]
- [[test_same_territory_merge_and_rollback_mocked()]] - `calls` [INFERRED]
- [[test_stage3b_reversible_rollback.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_4