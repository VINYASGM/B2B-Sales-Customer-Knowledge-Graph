---
type: community
cohesion: 0.07
members: 67
---

# Community 5

**Cohesion:** 0.07 - loosely connected
**Members:** 67 nodes

## Members
- [[dot-__init__()_33]] - code - apps/api/app/ingestion/writeback.py
- [[dot-_bind_tenant()_4]] - code - apps/api/app/ingestion/writeback.py
- [[dot-get()]] - code - apps/api/app/ingestion/writeback.py
- [[dot-list_events()_2]] - code - apps/api/app/graph/contracts.py
- [[dot-list_for_tenant()]] - code - apps/api/app/ingestion/writeback.py
- [[dot-save()]] - code - apps/api/app/ingestion/writeback.py
- [[AdjudicateRequest]] - code - apps/api/app/routers/stewardship.py
- [[Any_21]] - code
- [[BaseTransport]] - code
- [[Bind human steward approval to exact preview hash and resolution_version.]] - rationale - apps/api/app/ingestion/writeback.py
- [[Build a fail-closed preview plan before any external CRMERP write-back.]] - rationale - apps/api/app/ingestion/writeback.py
- [[Compute the 5 continuous Data-Health gauges dynamically from repository state.]] - rationale - apps/api/app/routers/stewardship.py
- [[CreateFlagRequest]] - code - apps/api/app/routers/stewardship.py
- [[Execute an approved, hash-bound write-back plan in replay (dry-run) or live…]] - rationale - apps/api/app/ingestion/writeback.py
- [[FR-H4 Preview-gated, hash-bound connector write-back planner & approval gate.]] - rationale - apps/api/app/ingestion/writeback.py
- [[MonkeyPatch_6]] - code
- [[PostgreSQL 17 RLS-scoped persistence store for ckg_writeback_plans.]] - rationale - apps/api/app/ingestion/writeback.py
- [[PostgresWriteBackStore]] - code - apps/api/app/ingestion/writeback.py
- [[RED tests for Phase 5 completion FR-H2 signed webhook, FR-H4 write-back…]] - rationale - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[Request_3]] - code
- [[Stewardship possible-match adjudication, rollback, health gauges, audit, and…]] - rationale - apps/api/app/routers/stewardship.py
- [[WriteBackApproveRequest]] - code - apps/api/app/routers/stewardship.py
- [[WriteBackExecuteRequest]] - code - apps/api/app/routers/stewardship.py
- [[WriteBackFieldDiff_1]] - code - apps/api/app/ingestion/writeback.py
- [[WriteBackMode]] - code
- [[WriteBackPlan_1]] - code - apps/api/app/ingestion/writeback.py
- [[WriteBackPreviewRequest]] - code - apps/api/app/routers/stewardship.py
- [[WriteBackTarget_1]] - code
- [[_all_auth()]] - code - apps/api/tests/unit/test_writeback_gate.py
- [[_compute_plan_sha256()]] - code - apps/api/app/ingestion/writeback.py
- [[_get_writeback_store()]] - code - apps/api/app/routers/stewardship.py
- [[_sign()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[_verify_webhook_hmac()]] - code - apps/api/app/routers/onboarding.py
- [[_wb_get()]] - code - apps/api/app/routers/stewardship.py
- [[_wb_list()]] - code - apps/api/app/routers/stewardship.py
- [[_wb_save()]] - code - apps/api/app/routers/stewardship.py
- [[adjudicate_match()]] - code - apps/api/app/routers/stewardship.py
- [[approve_writeback()]] - code - apps/api/app/routers/stewardship.py
- [[approve_writeback_plan()]] - code - apps/api/app/ingestion/writeback.py
- [[build_writeback_plan()]] - code - apps/api/app/ingestion/writeback.py
- [[create_flag()]] - code - apps/api/app/routers/stewardship.py
- [[execute_writeback()]] - code - apps/api/app/routers/stewardship.py
- [[execute_writeback_plan()]] - code - apps/api/app/ingestion/writeback.py
- [[get_2]] - code
- [[get_stewardship_health()]] - code - apps/api/app/routers/stewardship.py
- [[handler()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[hmac]] - concept
- [[list_audit_events()]] - code - apps/api/app/routers/stewardship.py
- [[list_flags()]] - code - apps/api/app/routers/stewardship.py
- [[list_matches()]] - code - apps/api/app/routers/stewardship.py
- [[list_writeback_plans()]] - code - apps/api/app/routers/stewardship.py
- [[post_2]] - code
- [[preview_writeback()]] - code - apps/api/app/routers/stewardship.py
- [[resolve_flag()]] - code - apps/api/app/routers/stewardship.py
- [[rollback_match()]] - code - apps/api/app/routers/stewardship.py
- [[stewardship.py]] - code - apps/api/app/routers/stewardship.py
- [[test_execute_writeback_plan_replay_and_live_http()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_migration_0007_declares_rls_and_single_head()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_phase5_webhook_and_writeback_exec.py]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_stewardship_writeback_execute_endpoint()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_webhook_accepts_valid_hmac_and_parses_bom_fire()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_webhook_fails_closed_when_secret_unset()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_webhook_rejects_bad_signature_and_stale_timestamp()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_writeback_plan_approves_clean_diff_and_rejects_stale_hash_or_version()]] - code - apps/api/tests/unit/test_writeback_gate.py
- [[test_writeback_plan_blocks_fire_contested_ghost_erasure_and_suppressed_email()]] - code - apps/api/tests/unit/test_writeback_gate.py
- [[time]] - concept
- [[writeback.py]] - code - apps/api/app/ingestion/writeback.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_5
SORT file.name ASC
```

## Connections to other communities
- 14 edges to [[_COMMUNITY_Community 32]]
- 11 edges to [[_COMMUNITY_Community 28]]
- 9 edges to [[_COMMUNITY_Community 15]]
- 8 edges to [[_COMMUNITY_Community 3]]
- 8 edges to [[_COMMUNITY_Community 57]]
- 6 edges to [[_COMMUNITY_Community 13]]
- 6 edges to [[_COMMUNITY_Community 20]]
- 5 edges to [[_COMMUNITY_Community 19]]
- 5 edges to [[_COMMUNITY_Community 36]]
- 4 edges to [[_COMMUNITY_Community 39]]
- 4 edges to [[_COMMUNITY_Community 30]]
- 4 edges to [[_COMMUNITY_Community 1]]
- 4 edges to [[_COMMUNITY_Community 4]]
- 4 edges to [[_COMMUNITY_Community 17]]
- 3 edges to [[_COMMUNITY_Community 29]]
- 3 edges to [[_COMMUNITY_Community 64]]
- 3 edges to [[_COMMUNITY_Community 63]]
- 3 edges to [[_COMMUNITY_Community 22]]
- 3 edges to [[_COMMUNITY_Community 25]]
- 2 edges to [[_COMMUNITY_Community 11]]
- 2 edges to [[_COMMUNITY_Community 38]]
- 2 edges to [[_COMMUNITY_Community 52]]
- 2 edges to [[_COMMUNITY_Community 10]]
- 1 edge to [[_COMMUNITY_Community 21]]
- 1 edge to [[_COMMUNITY_Community 26]]
- 1 edge to [[_COMMUNITY_Community 34]]

## Top bridge nodes
- [[stewardship.py]] - degree 45, connects to 11 communities
- [[writeback.py]] - degree 22, connects to 11 communities
- [[test_phase5_webhook_and_writeback_exec.py]] - degree 30, connects to 10 communities
- [[time]] - degree 11, connects to 5 communities
- [[WriteBackFieldDiff_1]] - degree 12, connects to 3 communities