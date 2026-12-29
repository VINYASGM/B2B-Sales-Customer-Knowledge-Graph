---
source_file: "apps/api/app/graph/postgres_repo.py"
type: "code"
community: "Community 11"
location: "L105"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_11
---

# PostgresGraphRepository

## Connections
- [[dot-__init__()_12]] - `method` [EXTRACTED]
- [[dot-_bind_rls()]] - `method` [EXTRACTED]
- [[dot-_embed_account_claims_best_effort()]] - `method` [EXTRACTED]
- [[dot-_ensure_runtime_tables()]] - `method` [EXTRACTED]
- [[dot-_find_account_for_side_on_conn()]] - `method` [EXTRACTED]
- [[dot-_list_accounts_on_conn()]] - `method` [EXTRACTED]
- [[dot-adjudicate_match()]] - `method` [EXTRACTED]
- [[dot-approve_draft()]] - `method` [EXTRACTED]
- [[dot-close()]] - `method` [EXTRACTED]
- [[dot-create_flag()]] - `method` [EXTRACTED]
- [[dot-get_account()]] - `method` [EXTRACTED]
- [[dot-get_account_at_time()]] - `method` [EXTRACTED]
- [[dot-get_evidence_bundle()_1]] - `method` [EXTRACTED]
- [[dot-list_accounts()]] - `method` [EXTRACTED]
- [[dot-list_flags()]] - `method` [EXTRACTED]
- [[dot-list_matches()]] - `method` [EXTRACTED]
- [[dot-list_signals()]] - `method` [EXTRACTED]
- [[dot-query_global_graph()]] - `method` [EXTRACTED]
- [[dot-resolve_flag()]] - `method` [EXTRACTED]
- [[dot-review_evidence()]] - `method` [EXTRACTED]
- [[dot-rollback_match()]] - `method` [EXTRACTED]
- [[dot-save_source_document()]] - `method` [EXTRACTED]
- [[dot-semantic_search()]] - `method` [EXTRACTED]
- [[dot-upsert_account()]] - `method` [EXTRACTED]
- [[dot-upsert_match()]] - `method` [EXTRACTED]
- [[AccountRecord_1]] - `uses` [INFERRED]
- [[AuthContext]] - `uses` [INFERRED]
- [[EpistemicKind_1]] - `uses` [INFERRED]
- [[EvidenceInspectorBundle_1]] - `uses` [INFERRED]
- [[EvidenceReviewRecord_1]] - `uses` [INFERRED]
- [[FlaggedIssue_1]] - `uses` [INFERRED]
- [[GlobalGraphResponse_1]] - `uses` [INFERRED]
- [[PossibleMatchCase_1]] - `uses` [INFERRED]
- [[PossibleMatchSide]] - `uses` [INFERRED]
- [[PostgreSQL 17 persistent implementation of GraphRepository with RLS scoping.…]] - `rationale_for` [EXTRACTED]
- [[SemanticSearchHit_1]] - `uses` [INFERRED]
- [[Settings]] - `uses` [INFERRED]
- [[SignalItem_1]] - `uses` [INFERRED]
- [[SourceDocumentRecord_1]] - `uses` [INFERRED]
- [[TeiEmbeddingClient]] - `uses` [INFERRED]
- [[_make_mocked_pg_repo()]] - `uses` [INFERRED]
- [[create_app()]] - `uses` [INFERRED]
- [[main()_1]] - `uses` [INFERRED]
- [[main.py]] - `imports` [EXTRACTED]
- [[postgres_repo.py]] - `contains` [EXTRACTED]
- [[test_bind_rls_rejects_missing_or_empty_tenant_id()]] - `uses` [INFERRED]
- [[test_ensure_runtime_tables_configures_snapshot_rls_and_grants()]] - `uses` [INFERRED]
- [[test_phase7a_migrations_and_runtime_ddl.py]] - `imports` [EXTRACTED]
- [[test_postgres_persistence_across_repo_restart()]] - `uses` [INFERRED]
- [[test_postgres_repo.py]] - `imports` [EXTRACTED]
- [[test_postgres_repo_default_init_skips_privileged_ddl()]] - `uses` [INFERRED]
- [[test_postgres_repo_explicit_ensure_schema_runs_ddl()]] - `uses` [INFERRED]
- [[test_postgres_repo_methods_have_no_tenant_demo_default()]] - `uses` [INFERRED]
- [[test_postgres_rls_two_tenant_isolation_all_runtime_tables()]] - `uses` [INFERRED]
- [[test_postgres_runtime_account_and_stewardship_territory_isolation()]] - `uses` [INFERRED]
- [[test_postgres_runtime_tables_have_rls_enabled_and_forced()]] - `uses` [INFERRED]
- [[test_stage2_tenant_context.py]] - `imports` [EXTRACTED]
- [[test_stage3b1_rollback_safety.py]] - `imports` [EXTRACTED]
- [[test_stage3b_reversible_rollback.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_11