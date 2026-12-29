---
type: community
cohesion: 0.11
members: 41
---

# Community 20

**Cohesion:** 0.11 - loosely connected
**Members:** 41 nodes

## Members
- [[dot-__init__()_19]] - code - apps/api/app/graph/seed.py
- [[dot-_allowed()]] - code - apps/api/app/graph/seed.py
- [[dot-approve_draft()_1]] - code - apps/api/app/graph/seed.py
- [[dot-create_flag()_1]] - code - apps/api/app/graph/seed.py
- [[dot-get_account()_1]] - code - apps/api/app/graph/seed.py
- [[dot-get_account_at_time()_1]] - code - apps/api/app/graph/seed.py
- [[dot-get_evidence_bundle()]] - code - apps/api/app/graph/seed.py
- [[dot-list_accounts()_1]] - code - apps/api/app/graph/seed.py
- [[dot-list_flags()_1]] - code - apps/api/app/graph/seed.py
- [[dot-list_signals()_1]] - code - apps/api/app/graph/seed.py
- [[dot-query_global_graph()_1]] - code - apps/api/app/graph/seed.py
- [[dot-resolve_flag()_1]] - code - apps/api/app/graph/seed.py
- [[dot-review_evidence()_1]] - code - apps/api/app/graph/seed.py
- [[dot-semantic_search()_1]] - code - apps/api/app/graph/seed.py
- [[dot-upsert_account()_1]] - code - apps/api/app/graph/seed.py
- [[dot-verify_bearer()_1]] - code - apps/api/app/mcp/auth.py
- [[EvidenceReviewAction_2]] - code
- [[Fail-closed default stub verifier until P1 wires production JWKS  OIDC…]] - rationale - apps/api/app/mcp/auth.py
- [[InMemoryGraphRepository]] - code - apps/api/app/graph/seed.py
- [[LocalDevTokenVerifier]] - code - apps/api/app/mcp/auth.py
- [[MonkeyPatch_4]] - code
- [[Phase 11 TDD ckg.bundle.v1 Graph Bundle ingestion, per-item CSV provenance &…]] - rationale - apps/api/tests/unit/test_phase11_bundle_ingestion.py
- [[Thread-safe in-memory repository used standalone prior to P1 DB adapter wiring.]] - rationale - apps/api/app/graph/seed.py
- [[_sample_bundle_dict()]] - code - apps/api/tests/unit/test_phase11_bundle_ingestion.py
- [[test_bearer_token_scopes_and_tenant_propagation()]] - code - apps/api/tests/unit/test_phase6_stage1_rest_auth.py
- [[test_bundle_commit_persists_unique_per_item_provenance_and_source_docs()]] - code - apps/api/tests/unit/test_phase11_bundle_ingestion.py
- [[test_bundle_dry_run_zero_mutations_and_rich_counts()]] - code - apps/api/tests/unit/test_phase11_bundle_ingestion.py
- [[test_compute_signal_analytics_empty_and_populated()]] - code - apps/api/tests/unit/test_signal_analytics.py
- [[test_create_app_auth_configuration_matrix()]] - code - apps/api/tests/unit/test_phase6_stage1_rest_auth.py
- [[test_draft_approval_enforces_territory_via_account_and_signal_resolution()]] - code - apps/api/tests/unit/test_stage2c_final_auth.py
- [[test_flat_csv_import_creates_distinct_provenance_per_node()]] - code - apps/api/tests/unit/test_phase11_bundle_ingestion.py
- [[test_in_memory_semantic_search_deterministic_and_scoped()]] - code - apps/api/tests/unit/test_phase7c_semantic_search.py
- [[test_local_dev_verifier_preserves_unrestricted_behavior()]] - code - apps/api/tests/unit/test_stage2d_prod_claims_and_draft_scope.py
- [[test_onboarding_sample_download_endpoints()]] - code - apps/api/tests/unit/test_phase11_bundle_ingestion.py
- [[test_phase11_bundle_ingestion.py]] - code - apps/api/tests/unit/test_phase11_bundle_ingestion.py
- [[test_production_environment_rejects_missing_or_invalid_tokens_and_allows_health()]] - code - apps/api/tests/unit/test_phase6_stage1_rest_auth.py
- [[test_territory_isolation_single_both_multi_and_cross_tenant()]] - code - apps/api/tests/unit/test_stage2b_territory_auth.py
- [[test_territory_restrictions_preserved_for_non_admin_rep()]] - code - apps/api/tests/unit/test_stage2_tenant_context.py
- [[test_unassigned_accounts_denied_to_restricted_user_but_allowed_for_admin_and_unrestricted_dev()]] - code - apps/api/tests/unit/test_stage2c_final_auth.py
- [[test_unauthorized_stewardship_and_rest_territory_rejection()]] - code - apps/api/tests/unit/test_stage2b_territory_auth.py
- [[test_whitespace_matrix_computes_gaps_siblings_and_fire_gates()]] - code - apps/api/tests/unit/test_whitespace_matrix.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_20
SORT file.name ASC
```

## Connections to other communities
- 42 edges to [[_COMMUNITY_Community 32]]
- 38 edges to [[_COMMUNITY_Community 15]]
- 14 edges to [[_COMMUNITY_Community 13]]
- 12 edges to [[_COMMUNITY_Community 22]]
- 11 edges to [[_COMMUNITY_Community 39]]
- 9 edges to [[_COMMUNITY_Community 36]]
- 8 edges to [[_COMMUNITY_Community 3]]
- 7 edges to [[_COMMUNITY_Community 11]]
- 7 edges to [[_COMMUNITY_Community 42]]
- 6 edges to [[_COMMUNITY_Community 4]]
- 6 edges to [[_COMMUNITY_Community 52]]
- 6 edges to [[_COMMUNITY_Community 21]]
- 6 edges to [[_COMMUNITY_Community 5]]
- 5 edges to [[_COMMUNITY_Community 1]]
- 5 edges to [[_COMMUNITY_Community 17]]
- 4 edges to [[_COMMUNITY_Community 62]]
- 3 edges to [[_COMMUNITY_Community 28]]
- 2 edges to [[_COMMUNITY_Community 26]]
- 1 edge to [[_COMMUNITY_Community 34]]
- 1 edge to [[_COMMUNITY_Community 58]]

## Top bridge nodes
- [[InMemoryGraphRepository]] - degree 94, connects to 18 communities
- [[dot-__init__()_19]] - degree 42, connects to 14 communities
- [[LocalDevTokenVerifier]] - degree 13, connects to 7 communities
- [[test_phase11_bundle_ingestion.py]] - degree 15, connects to 6 communities
- [[test_whitespace_matrix_computes_gaps_siblings_and_fire_gates()]] - degree 8, connects to 5 communities