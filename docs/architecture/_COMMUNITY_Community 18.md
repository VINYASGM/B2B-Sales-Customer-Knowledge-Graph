---
type: community
cohesion: 0.08
members: 37
---

# Community 18

**Cohesion:** 0.08 - loosely connected
**Members:** 37 nodes

## Members
- [[.__init__()_12]] - code - apps/api/app/graph/bitemporal.py
- [[.__init__()_43]] - code - apps/api/app/workflows/next_need_signals.py
- [[.apply_override()]] - code - apps/api/app/graph/bitemporal.py
- [[.bump_resolution_version()]] - code - apps/api/app/graph/bitemporal.py
- [[.consolidate_pending()]] - code - apps/api/app/graph/bitemporal.py
- [[.enqueue_for_consolidation()]] - code - apps/api/app/graph/bitemporal.py
- [[.get_resolution_version()]] - code - apps/api/app/graph/bitemporal.py
- [[.is_artifact_stale()]] - code - apps/api/app/graph/bitemporal.py
- [[.pending_consolidation_count()]] - code - apps/api/app/graph/bitemporal.py
- [[.query()]] - code - apps/api/app/graph/bitemporal.py
- [[Apply a human override immediately visible via read-your-writes without mutating]] - rationale - apps/api/app/graph/bitemporal.py
- [[Bi-temporal assertion store, read-your-writes override overlay, epistemic & stal]] - rationale - apps/api/app/graph/bitemporal.py
- [[BiTemporalAssertion]] - code - apps/api/app/graph/contracts.py
- [[BiTemporalGraphStore]] - code - apps/api/app/graph/bitemporal.py
- [[Check whether an assertion is active in both valid time and transaction time.]] - rationale - apps/api/app/graph/bitemporal.py
- [[ContradictionGroup]] - code - apps/api/app/graph/bitemporal.py
- [[Deduplicates, gates, and budgets signals per owner.]] - rationale - apps/api/app/workflows/next_need_signals.py
- [[Flag conflicting active values for the same (subject_id, predicate) pair.]] - rationale - apps/api/app/graph/bitemporal.py
- [[In-memory bi-temporal assertion store with async consolidation and read-your-wri]] - rationale - apps/api/app/graph/bitemporal.py
- [[NextNeedSignalWorkflow]] - code - apps/api/app/workflows/next_need_signals.py
- [[Return active assertions for subject_id, preferring active human overrides per p]] - rationale - apps/api/app/graph/bitemporal.py
- [[Stakeholder]] - code
- [[Strictly separate OBSERVED_FACT assertions from AI_INFERENCE assertions.]] - rationale - apps/api/app/graph/bitemporal.py
- [[Tag contacts unverified for strictly more than stale_after_days (90d) as stale.]] - rationale - apps/api/app/graph/bitemporal.py
- [[bitemporal.py]] - code - apps/api/app/graph/bitemporal.py
- [[date]] - code
- [[detect_contradictions()]] - code - apps/api/app/graph/bitemporal.py
- [[is_active_at()]] - code - apps/api/app/graph/bitemporal.py
- [[partition_by_epistemic_tier()]] - code - apps/api/app/graph/bitemporal.py
- [[tag_contact_staleness()]] - code - apps/api/app/graph/bitemporal.py
- [[test_step10_next_need_signals_dedupe_burn_budget_and_suppression()]] - code - apps/api/tests/unit/test_workflows_and_mcp.py
- [[test_step11_fastapi_rest_and_sse_endpoints_match_frontend_contract()]] - code - apps/api/tests/unit/test_workflows_and_mcp.py
- [[test_step12_stateless_mcp_oauth_rls_readonly_tools_and_pseudonymous_audit()]] - code - apps/api/tests/unit/test_workflows_and_mcp.py
- [[test_step3_bitemporal_as_of_and_read_your_writes_override()]] - code - apps/api/tests/unit/test_workflows_and_mcp.py
- [[test_step4_epistemic_partition_contradictions_and_90d_staleness()]] - code - apps/api/tests/unit/test_workflows_and_mcp.py
- [[test_step8_territory_query_nl_to_chips_deterministic_counts_and_unmodeled_rejection()]] - code - apps/api/tests/unit/test_workflows_and_mcp.py
- [[test_workflows_and_mcp.py]] - code - apps/api/tests/unit/test_workflows_and_mcp.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_18
SORT file.name ASC
```

## Connections to other communities
- 11 edges to [[_COMMUNITY_Community 9]]
- 7 edges to [[_COMMUNITY_Community 15]]
- 6 edges to [[_COMMUNITY_Community 12]]
- 5 edges to [[_COMMUNITY_Community 8]]
- 3 edges to [[_COMMUNITY_Community 3]]
- 2 edges to [[_COMMUNITY_Community 19]]
- 2 edges to [[_COMMUNITY_Community 25]]
- 1 edge to [[_COMMUNITY_Community 13]]
- 1 edge to [[_COMMUNITY_Community 49]]

## Top bridge nodes
- [[bitemporal.py]] - degree 14, connects to 4 communities
- [[test_workflows_and_mcp.py]] - degree 12, connects to 4 communities
- [[NextNeedSignalWorkflow]] - degree 10, connects to 4 communities
- [[BiTemporalGraphStore]] - degree 16, connects to 3 communities
- [[ContradictionGroup]] - degree 6, connects to 3 communities