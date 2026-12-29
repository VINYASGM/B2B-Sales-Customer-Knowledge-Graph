---
type: community
cohesion: 0.23
members: 26
---

# Community 42

**Cohesion:** 0.23 - loosely connected
**Members:** 26 nodes

## Members
- [[In-memory transactional simulator for PostgresGraphRepository unit tests.]] - rationale - apps/api/tests/unit/test_stage3b_reversible_rollback.py
- [[Stage 3B tests for complete reversible entity resolution rollback (mocked…]] - rationale - apps/api/tests/unit/test_stage3b_reversible_rollback.py
- [[Stage 3B.1 tests for cross-territory rollback authorization, legacy snapshot…]] - rationale - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[TokenVerifier]] - code - apps/api/app/graph/contracts.py
- [[_FakePgStore]] - code - apps/api/tests/unit/test_stage3b_reversible_rollback.py
- [[_admin_auth()]] - code - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[_make_account()_4]] - code - apps/api/tests/unit/test_stage3b_reversible_rollback.py
- [[_make_match()]] - code - apps/api/tests/unit/test_stage3b_reversible_rollback.py
- [[_make_mocked_pg_repo()]] - code - apps/api/tests/unit/test_stage3b_reversible_rollback.py
- [[_steward_auth()]] - code - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[parametrize_2]] - code
- [[test_api_rollback_maps_cross_territory_403_and_legacy_409_and_preserves_audit()]] - code - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[test_cross_territory_admin_rollback_and_tenant_isolation_mocked()]] - code - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[test_cross_territory_merge_authorized_and_unauthorized_rollback_mocked()]] - code - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[test_legacy_match_without_snapshot_rejected_without_state_change_mocked()]] - code - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[test_postgres_cross_tenant_and_territory_rollback_rejected_mocked()]] - code - apps/api/tests/unit/test_stage3b_reversible_rollback.py
- [[test_postgres_merge_and_complete_rollback_restores_all_records_mocked()]] - code - apps/api/tests/unit/test_stage3b_reversible_rollback.py
- [[test_postgres_repeated_rollback_is_idempotent_mocked()]] - code - apps/api/tests/unit/test_stage3b_reversible_rollback.py
- [[test_postgres_rollback_transaction_atomicity_on_failure_mocked()]] - code - apps/api/tests/unit/test_stage3b_reversible_rollback.py
- [[test_same_territory_merge_and_rollback_mocked()]] - code - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[test_stage3b1_rollback_safety.py]] - code - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[test_stage3b_reversible_rollback.py]] - code - apps/api/tests/unit/test_stage3b_reversible_rollback.py
- [[test_unauthorized_rollback_and_audit_preservation_in_memory()]] - code - apps/api/tests/unit/test_stage3b_reversible_rollback.py
- [[unittest_mock]] - concept
- [[verify_bearer()_1]] - code - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[verify_bearer()_2]] - code - apps/api/tests/unit/test_stage3b_reversible_rollback.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_42
SORT file.name ASC
```

## Connections to other communities
- 15 edges to [[_COMMUNITY_Community 13]]
- 15 edges to [[_COMMUNITY_Community 32]]
- 11 edges to [[_COMMUNITY_Community 21]]
- 8 edges to [[_COMMUNITY_Community 3]]
- 7 edges to [[_COMMUNITY_Community 20]]
- 5 edges to [[_COMMUNITY_Community 11]]
- 5 edges to [[_COMMUNITY_Community 26]]
- 5 edges to [[_COMMUNITY_Community 17]]
- 4 edges to [[_COMMUNITY_Community 10]]
- 3 edges to [[_COMMUNITY_Community 39]]
- 3 edges to [[_COMMUNITY_Community 63]]
- 3 edges to [[_COMMUNITY_Community 22]]
- 2 edges to [[_COMMUNITY_Community 56]]
- 2 edges to [[_COMMUNITY_Community 15]]
- 1 edge to [[_COMMUNITY_Community 28]]
- 1 edge to [[_COMMUNITY_Community 103]]
- 1 edge to [[_COMMUNITY_Community 1]]
- 1 edge to [[_COMMUNITY_Community 16]]
- 1 edge to [[_COMMUNITY_Community 29]]
- 1 edge to [[_COMMUNITY_Community 4]]
- 1 edge to [[_COMMUNITY_Community 19]]
- 1 edge to [[_COMMUNITY_Community 45]]

## Top bridge nodes
- [[test_stage3b_reversible_rollback.py]] - degree 38, connects to 15 communities
- [[test_stage3b1_rollback_safety.py]] - degree 28, connects to 10 communities
- [[TokenVerifier]] - degree 16, connects to 8 communities
- [[unittest_mock]] - degree 9, connects to 6 communities
- [[test_unauthorized_rollback_and_audit_preservation_in_memory()]] - degree 10, connects to 5 communities