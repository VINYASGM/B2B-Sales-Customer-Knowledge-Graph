---
type: community
cohesion: 0.16
members: 20
---

# Community 56

**Cohesion:** 0.16 - loosely connected
**Members:** 20 nodes

## Members
- [[.territories_csv()]] - code - apps/api/app/core/db.py
- [[Any_4]] - code
- [[Async SQLAlchemy 2.0 session management, transaction-scoped RLS, and Procrastina]] - rationale - apps/api/app/core/db.py
- [[AsyncEngine]] - code
- [[AsyncSession_1]] - code
- [[Bind tenant, user, and territory scope to the current Postgres transaction using]] - rationale - apps/api/app/core/db.py
- [[Enqueue a Procrastinate job atomically inside the active SQLAlchemy AsyncSession]] - rationale - apps/api/app/core/db.py
- [[RLSContext]] - code - apps/api/app/core/db.py
- [[Return deterministic (setting_name, value) pairs for testing or inspection.]] - rationale - apps/api/app/core/db.py
- [[Transaction-scoped Row-Level Security parameters set via SET LOCAL.]] - rationale - apps/api/app/core/db.py
- [[Yield an AsyncSession inside a transaction with RLS variables applied.]] - rationale - apps/api/app/core/db.py
- [[apply_rls_context()]] - code - apps/api/app/core/db.py
- [[async_sessionmaker]] - code
- [[build_rls_set_local_statements()]] - code - apps/api/app/core/db.py
- [[build_session_factory()]] - code - apps/api/app/core/db.py
- [[db.py]] - code - apps/api/app/core/db.py
- [[defer_procrastinate_job()]] - code - apps/api/app/core/db.py
- [[get_rls_session()]] - code - apps/api/app/core/db.py
- [[test_apply_rls_context_rejects_empty_tenant_id()]] - code - apps/api/tests/unit/test_stage2_tenant_context.py
- [[test_rls_context_set_local_and_steward_bypass()]] - code - apps/api/tests/unit/test_compliance_and_rls.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_56
SORT file.name ASC
```

## Connections to other communities
- 4 edges to [[_COMMUNITY_Community 37]]
- 4 edges to [[_COMMUNITY_Community 43]]
- 2 edges to [[_COMMUNITY_Community 13]]
- 1 edge to [[_COMMUNITY_Community 84]]
- 1 edge to [[_COMMUNITY_Community 77]]
- 1 edge to [[_COMMUNITY_Community 45]]
- 1 edge to [[_COMMUNITY_Community 41]]
- 1 edge to [[_COMMUNITY_Community 129]]

## Top bridge nodes
- [[RLSContext]] - degree 17, connects to 6 communities
- [[test_rls_context_set_local_and_steward_bypass()]] - degree 4, connects to 2 communities
- [[db.py]] - degree 8, connects to 1 community
- [[build_session_factory()]] - degree 5, connects to 1 community
- [[test_apply_rls_context_rejects_empty_tenant_id()]] - degree 3, connects to 1 community