---
type: community
cohesion: 0.09
members: 56
---

# Community 7

**Cohesion:** 0.09 - loosely connected
**Members:** 56 nodes

## Members
- [[.__init__()_27]] - code - apps/api/app/ingestion/writeback.py
- [[._bind_tenant()_4]] - code - apps/api/app/ingestion/writeback.py
- [[.get()]] - code - apps/api/app/ingestion/writeback.py
- [[.list_for_tenant()_2]] - code - apps/api/app/ingestion/writeback.py
- [[.save()]] - code - apps/api/app/ingestion/writeback.py
- [[AccountRecord_5]] - code
- [[AdjudicateRequest]] - code - apps/api/app/routers/stewardship.py
- [[Any_16]] - code
- [[BaseTransport_1]] - code
- [[Bind human steward approval to exact preview hash and resolution_version.]] - rationale - apps/api/app/ingestion/writeback.py
- [[Build a fail-closed preview plan before any external CRMERP write-back.]] - rationale - apps/api/app/ingestion/writeback.py
- [[Compute the 5 continuous Data-Health gauges dynamically from repository state.]] - rationale - apps/api/app/routers/stewardship.py
- [[CreateFlagRequest]] - code - apps/api/app/routers/stewardship.py
- [[DataHealthGauge]] - code - apps/api/app/graph/contracts.py
- [[Execute an approved, hash-bound write-back plan in replay (dry-run) or live HTTP]] - rationale - apps/api/app/ingestion/writeback.py
- [[FR-H4 Preview-gated, hash-bound connector write-back planner & approval gate.]] - rationale - apps/api/app/ingestion/writeback.py
- [[PostgreSQL 17 RLS-scoped persistence store for ckg_writeback_plans.]] - rationale - apps/api/app/ingestion/writeback.py
- [[PostgresWriteBackStore]] - code - apps/api/app/ingestion/writeback.py
- [[Request_10]] - code
- [[Stewardship possible-match adjudication, rollback, health gauges, audit, and Fla]] - rationale - apps/api/app/routers/stewardship.py
- [[TDD tests for FR-H4 preview-gated connector write-back planner & approval gate.]] - rationale - apps/api/tests/unit/test_writeback_gate.py
- [[WriteBackApproveRequest]] - code - apps/api/app/routers/stewardship.py
- [[WriteBackExecuteRequest]] - code - apps/api/app/routers/stewardship.py
- [[WriteBackFieldDiff]] - code - apps/api/app/ingestion/writeback.py
- [[WriteBackMode]] - code
- [[WriteBackPlan]] - code - apps/api/app/ingestion/writeback.py
- [[WriteBackPlan_1]] - code
- [[WriteBackPreviewRequest]] - code - apps/api/app/routers/stewardship.py
- [[_all_auth()]] - code - apps/api/tests/unit/test_writeback_gate.py
- [[_compute_plan_sha256()]] - code - apps/api/app/ingestion/writeback.py
- [[_get_writeback_store()]] - code - apps/api/app/routers/stewardship.py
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
- [[get_stewardship_health()]] - code - apps/api/app/routers/stewardship.py
- [[list_audit_events()]] - code - apps/api/app/routers/stewardship.py
- [[list_flags()]] - code - apps/api/app/routers/stewardship.py
- [[list_matches()]] - code - apps/api/app/routers/stewardship.py
- [[list_writeback_plans()]] - code - apps/api/app/routers/stewardship.py
- [[preview_writeback()]] - code - apps/api/app/routers/stewardship.py
- [[resolve_flag()]] - code - apps/api/app/routers/stewardship.py
- [[rollback_match()]] - code - apps/api/app/routers/stewardship.py
- [[stewardship.py]] - code - apps/api/app/routers/stewardship.py
- [[test_execute_writeback_plan_replay_and_live_http()]] - code - apps/api/tests/unit/test_phase5_webhook_and_writeback_exec.py
- [[test_writeback_endpoints_enforce_roles_tenant_and_preview_hash()]] - code - apps/api/tests/unit/test_writeback_gate.py
- [[test_writeback_gate.py]] - code - apps/api/tests/unit/test_writeback_gate.py
- [[test_writeback_plan_approves_clean_diff_and_rejects_stale_hash_or_version()]] - code - apps/api/tests/unit/test_writeback_gate.py
- [[test_writeback_plan_blocks_fire_contested_ghost_erasure_and_suppressed_email()]] - code - apps/api/tests/unit/test_writeback_gate.py
- [[writeback.py]] - code - apps/api/app/ingestion/writeback.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_7
SORT file.name ASC
```

## Connections to other communities
- 18 edges to [[_COMMUNITY_Community 16]]
- 10 edges to [[_COMMUNITY_Community 15]]
- 10 edges to [[_COMMUNITY_Community 13]]
- 7 edges to [[_COMMUNITY_Community 40]]
- 3 edges to [[_COMMUNITY_Community 8]]
- 2 edges to [[_COMMUNITY_Community 23]]
- 2 edges to [[_COMMUNITY_Community 92]]
- 1 edge to [[_COMMUNITY_Community 84]]
- 1 edge to [[_COMMUNITY_Community 43]]
- 1 edge to [[_COMMUNITY_Community 39]]
- 1 edge to [[_COMMUNITY_Community 85]]
- 1 edge to [[_COMMUNITY_Community 19]]
- 1 edge to [[_COMMUNITY_Community 102]]
- 1 edge to [[_COMMUNITY_Community 9]]

## Top bridge nodes
- [[test_writeback_endpoints_enforce_roles_tenant_and_preview_hash()]] - degree 7, connects to 4 communities
- [[WriteBackPlan]] - degree 15, connects to 3 communities
- [[WriteBackFieldDiff]] - degree 14, connects to 3 communities
- [[AdjudicateRequest]] - degree 9, connects to 3 communities
- [[CreateFlagRequest]] - degree 9, connects to 3 communities