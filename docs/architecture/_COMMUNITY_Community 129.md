---
type: community
cohesion: 0.40
members: 5
---

# Community 129

**Cohesion:** 0.40 - moderately connected
**Members:** 5 nodes

## Members
- [[Stage 2 tenant-context propagation and unsafe-default removal tests.]] - rationale - apps/api/tests/unit/test_stage2_tenant_context.py
- [[test_bind_rls_rejects_missing_or_empty_tenant_id()]] - code - apps/api/tests/unit/test_stage2_tenant_context.py
- [[test_postgres_repo_methods_have_no_tenant_demo_default()]] - code - apps/api/tests/unit/test_stage2_tenant_context.py
- [[test_stage2_tenant_context.py]] - code - apps/api/tests/unit/test_stage2_tenant_context.py
- [[test_territory_restrictions_preserved_for_non_admin_rep()]] - code - apps/api/tests/unit/test_stage2_tenant_context.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_129
SORT file.name ASC
```

## Connections to other communities
- 3 edges to [[_COMMUNITY_Community 13]]
- 2 edges to [[_COMMUNITY_Community 16]]
- 2 edges to [[_COMMUNITY_Community 45]]
- 1 edge to [[_COMMUNITY_Community 92]]
- 1 edge to [[_COMMUNITY_Community 56]]

## Top bridge nodes
- [[test_stage2_tenant_context.py]] - degree 8, connects to 3 communities
- [[test_bind_rls_rejects_missing_or_empty_tenant_id()]] - degree 3, connects to 2 communities
- [[test_territory_restrictions_preserved_for_non_admin_rep()]] - degree 3, connects to 2 communities
- [[test_postgres_repo_methods_have_no_tenant_demo_default()]] - degree 2, connects to 1 community