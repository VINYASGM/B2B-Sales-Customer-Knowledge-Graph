---
type: community
cohesion: 0.11
members: 50
---

# Community 11

**Cohesion:** 0.11 - loosely connected
**Members:** 50 nodes

## Members
- [[dot-__init__()_12]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-_bind_rls()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-_embed_account_claims_best_effort()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-_ensure_runtime_tables()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-_find_account_for_side_on_conn()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-_list_accounts_on_conn()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-adjudicate_match()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-approve_draft()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-close()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-create_flag()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-get_account()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-get_account_at_time()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-list_accounts()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-list_flags()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-list_matches()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-list_signals()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-query_global_graph()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-resolve_flag()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-review_evidence()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-rollback_match()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-save_source_document()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-semantic_search()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-upsert_account()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-upsert_match()]] - code - apps/api/app/graph/postgres_repo.py
- [[Any_2]] - code
- [[Ensure runtime projection tables exist alongside Alembic core tables.]] - rationale - apps/api/app/graph/postgres_repo.py
- [[EvidenceReviewAction_1]] - code
- [[Execute async DB call from synchronous GraphRepository protocol methods.]] - rationale - apps/api/app/graph/postgres_repo.py
- [[FlaggedIssue_1]] - code - apps/api/app/graph/contracts.py
- [[Populate missing assertions.embedding rows for newly ingested claims without…]] - rationale - apps/api/app/graph/postgres_repo.py
- [[PostgreSQL 17 persistence, restart-survival, and Stage 2 RLS tenant-isolation…]] - rationale - apps/api/tests/integration/test_postgres_repo.py
- [[PostgreSQL 17 persistent implementation of GraphRepository with RLS scoping.…]] - rationale - apps/api/app/graph/postgres_repo.py
- [[PostgresGraphRepository]] - code - apps/api/app/graph/postgres_repo.py
- [[Verify I core table territory RLS continues to work alongside Stage 2 runtime…]] - rationale - apps/api/tests/integration/test_postgres_repo.py
- [[_account_territories()]] - code - apps/api/app/graph/postgres_repo.py
- [[_exec()]] - code - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[_is_account_allowed()]] - code - apps/api/app/graph/postgres_repo.py
- [[_is_match_allowed()]] - code - apps/api/app/graph/postgres_repo.py
- [[_run_sync()]] - code - apps/api/app/graph/postgres_repo.py
- [[lifespan()]] - code - apps/api/app/main.py
- [[skipif]] - code
- [[sqlalchemy_exc]] - concept
- [[test_bind_rls_rejects_missing_or_empty_tenant_id()]] - code - apps/api/tests/unit/test_stage2_tenant_context.py
- [[test_ensure_runtime_tables_configures_snapshot_rls_and_grants()]] - code - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[test_postgres_persistence_across_repo_restart()]] - code - apps/api/tests/integration/test_postgres_repo.py
- [[test_postgres_repo.py]] - code - apps/api/tests/integration/test_postgres_repo.py
- [[test_postgres_rls_two_tenant_isolation_all_runtime_tables()]] - code - apps/api/tests/integration/test_postgres_repo.py
- [[test_postgres_runtime_account_and_stewardship_territory_isolation()]] - code - apps/api/tests/integration/test_postgres_repo.py
- [[test_postgres_runtime_tables_have_rls_enabled_and_forced()]] - code - apps/api/tests/integration/test_postgres_repo.py
- [[test_postgres_territory_restrictions_preserved()]] - code - apps/api/tests/integration/test_postgres_repo.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_11
SORT file.name ASC
```

## Connections to other communities
- 39 edges to [[_COMMUNITY_Community 32]]
- 18 edges to [[_COMMUNITY_Community 13]]
- 13 edges to [[_COMMUNITY_Community 39]]
- 12 edges to [[_COMMUNITY_Community 22]]
- 10 edges to [[_COMMUNITY_Community 10]]
- 7 edges to [[_COMMUNITY_Community 20]]
- 7 edges to [[_COMMUNITY_Community 17]]
- 5 edges to [[_COMMUNITY_Community 21]]
- 5 edges to [[_COMMUNITY_Community 42]]
- 5 edges to [[_COMMUNITY_Community 52]]
- 4 edges to [[_COMMUNITY_Community 3]]
- 4 edges to [[_COMMUNITY_Community 62]]
- 4 edges to [[_COMMUNITY_Community 16]]
- 3 edges to [[_COMMUNITY_Community 28]]
- 3 edges to [[_COMMUNITY_Community 30]]
- 3 edges to [[_COMMUNITY_Community 56]]
- 2 edges to [[_COMMUNITY_Community 5]]
- 1 edge to [[_COMMUNITY_Community 15]]
- 1 edge to [[_COMMUNITY_Community 25]]

## Top bridge nodes
- [[PostgresGraphRepository]] - degree 59, connects to 14 communities
- [[test_postgres_repo.py]] - degree 26, connects to 9 communities
- [[FlaggedIssue_1]] - degree 30, connects to 8 communities
- [[dot-__init__()_12]] - degree 14, connects to 6 communities
- [[_is_account_allowed()]] - degree 11, connects to 6 communities