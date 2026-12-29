---
source_file: "apps/api/tests/unit/test_stage3b1_rollback_safety.py"
type: "code"
community: "Community 42"
location: "L1"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_42
---

# test_stage3b1_rollback_safety.py

## Connections
- [[AuthContext]] - `imports` [EXTRACTED]
- [[InMemoryAuditLogger]] - `imports` [EXTRACTED]
- [[InMemoryGraphRepository]] - `imports` [EXTRACTED]
- [[PostgresGraphRepository]] - `imports` [EXTRACTED]
- [[Stage 3B.1 tests for cross-territory rollback authorization, legacy snapshot…]] - `rationale_for` [EXTRACTED]
- [[TokenVerifier]] - `imports` [EXTRACTED]
- [[_FakePgStore]] - `imports` [EXTRACTED]
- [[_admin_auth()]] - `contains` [EXTRACTED]
- [[_make_account()_4]] - `imports` [EXTRACTED]
- [[_make_match()]] - `imports` [EXTRACTED]
- [[_make_mocked_pg_repo()]] - `imports` [EXTRACTED]
- [[_steward_auth()]] - `contains` [EXTRACTED]
- [[contracts.py]] - `imports_from` [EXTRACTED]
- [[create_app()]] - `imports` [EXTRACTED]
- [[fastapi_testclient]] - `imports_from` [EXTRACTED]
- [[main.py]] - `imports_from` [EXTRACTED]
- [[mcpauth.py]] - `imports_from` [EXTRACTED]
- [[postgres_repo.py]] - `imports_from` [EXTRACTED]
- [[pytest]] - `imports` [EXTRACTED]
- [[seed.py]] - `imports_from` [EXTRACTED]
- [[test_api_rollback_maps_cross_territory_403_and_legacy_409_and_preserves_audit()]] - `contains` [EXTRACTED]
- [[test_cross_territory_admin_rollback_and_tenant_isolation_mocked()]] - `contains` [EXTRACTED]
- [[test_cross_territory_merge_authorized_and_unauthorized_rollback_mocked()]] - `contains` [EXTRACTED]
- [[test_ensure_runtime_tables_configures_snapshot_rls_and_grants()]] - `contains` [EXTRACTED]
- [[test_legacy_match_without_snapshot_rejected_without_state_change_mocked()]] - `contains` [EXTRACTED]
- [[test_same_territory_merge_and_rollback_mocked()]] - `contains` [EXTRACTED]
- [[test_stage3b_reversible_rollback.py]] - `imports_from` [EXTRACTED]
- [[unittest_mock]] - `imports_from` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_42