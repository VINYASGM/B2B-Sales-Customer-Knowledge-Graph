---
type: community
cohesion: 0.10
members: 40
---

# Community 21

**Cohesion:** 0.10 - loosely connected
**Members:** 40 nodes

## Members
- [[dot-__init__()_20]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-__init__()_21]] - code - apps/api/app/mcp/auth.py
- [[dot-list_events()]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-list_events()_1]] - code - apps/api/app/mcp/auth.py
- [[dot-record()_2]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-record()_3]] - code - apps/api/app/mcp/auth.py
- [[dot-territories_csv()]] - code - apps/api/app/core/db.py
- [[AsyncSession]] - code
- [[AuditEvent_1]] - code - apps/api/app/graph/contracts.py
- [[Bind tenant, user, and territory scope to the current Postgres transaction…]] - rationale - apps/api/app/core/db.py
- [[Bridges P3's AuditLogger protocol to P1's hash-chained security_audit_logs…]] - rationale - apps/api/app/graph/postgres_repo.py
- [[Create a mocked async_sessionmaker returning rows filtered by…]] - rationale - apps/api/tests/unit/test_stage3a_persistent_audit_read.py
- [[In-memory pseudonymous audit recorder used until P1 Postgres…]] - rationale - apps/api/app/mcp/auth.py
- [[InMemoryAuditLogger]] - code - apps/api/app/mcp/auth.py
- [[OAuth 2.1 delegated bearer verifier port and pseudonymous security_audit_logs…]] - rationale - apps/api/app/mcp/auth.py
- [[PostgresAuditLogger]] - code - apps/api/app/graph/postgres_repo.py
- [[RLSContext]] - code - apps/api/app/core/db.py
- [[Return deterministic (setting_name, value) pairs for testing or inspection.]] - rationale - apps/api/app/core/db.py
- [[Stage 2 tenant-context propagation and unsafe-default removal tests.]] - rationale - apps/api/tests/unit/test_stage2_tenant_context.py
- [[Stage 3A unit tests for persistent audit event retrieval (mocked Postgres + in-…]] - rationale - apps/api/tests/unit/test_stage3a_persistent_audit_read.py
- [[Transaction-scoped Row-Level Security parameters set via SET LOCAL.]] - rationale - apps/api/app/core/db.py
- [[Yield an AsyncSession inside a transaction with RLS variables applied.]] - rationale - apps/api/app/core/db.py
- [[_execute()]] - code - apps/api/tests/unit/test_stage3a_persistent_audit_read.py
- [[_make_fake_session_factory()]] - code - apps/api/tests/unit/test_stage3a_persistent_audit_read.py
- [[_read()]] - code - apps/api/app/graph/postgres_repo.py
- [[_write()]] - code - apps/api/app/graph/postgres_repo.py
- [[apply_rls_context()]] - code - apps/api/app/core/db.py
- [[async_sessionmaker]] - code
- [[asyncio_6]] - code
- [[build_rls_set_local_statements()]] - code - apps/api/app/core/db.py
- [[get_rls_session()]] - code - apps/api/app/core/db.py
- [[inspect]] - concept
- [[mcpauth.py]] - code - apps/api/app/mcp/auth.py
- [[test_apply_rls_context_rejects_empty_tenant_id()]] - code - apps/api/tests/unit/test_stage2_tenant_context.py
- [[test_postgres_audit_logger_tenant_isolation_and_empty_history_mocked()]] - code - apps/api/tests/unit/test_stage3a_persistent_audit_read.py
- [[test_postgres_audit_logger_write_then_read_mocked()]] - code - apps/api/tests/unit/test_stage3a_persistent_audit_read.py
- [[test_postgres_repo_methods_have_no_tenant_demo_default()]] - code - apps/api/tests/unit/test_stage2_tenant_context.py
- [[test_stage2_tenant_context.py]] - code - apps/api/tests/unit/test_stage2_tenant_context.py
- [[test_stage3a_persistent_audit_read.py]] - code - apps/api/tests/unit/test_stage3a_persistent_audit_read.py
- [[test_stewardship_audit_endpoint_pagination_and_tenant_isolation_in_memory()]] - code - apps/api/tests/unit/test_stage3a_persistent_audit_read.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_21
SORT file.name ASC
```

## Connections to other communities
- 17 edges to [[_COMMUNITY_Community 10]]
- 11 edges to [[_COMMUNITY_Community 42]]
- 10 edges to [[_COMMUNITY_Community 3]]
- 9 edges to [[_COMMUNITY_Community 26]]
- 7 edges to [[_COMMUNITY_Community 32]]
- 6 edges to [[_COMMUNITY_Community 13]]
- 6 edges to [[_COMMUNITY_Community 20]]
- 5 edges to [[_COMMUNITY_Community 11]]
- 5 edges to [[_COMMUNITY_Community 15]]
- 5 edges to [[_COMMUNITY_Community 17]]
- 4 edges to [[_COMMUNITY_Community 74]]
- 4 edges to [[_COMMUNITY_Community 36]]
- 4 edges to [[_COMMUNITY_Community 38]]
- 4 edges to [[_COMMUNITY_Community 22]]
- 2 edges to [[_COMMUNITY_Community 63]]
- 2 edges to [[_COMMUNITY_Community 1]]
- 1 edge to [[_COMMUNITY_Community 34]]
- 1 edge to [[_COMMUNITY_Community 57]]
- 1 edge to [[_COMMUNITY_Community 5]]
- 1 edge to [[_COMMUNITY_Community 64]]
- 1 edge to [[_COMMUNITY_Community 28]]
- 1 edge to [[_COMMUNITY_Community 45]]

## Top bridge nodes
- [[test_stage2_tenant_context.py]] - degree 29, connects to 11 communities
- [[AuditEvent_1]] - degree 27, connects to 10 communities
- [[test_stage3a_persistent_audit_read.py]] - degree 21, connects to 9 communities
- [[mcpauth.py]] - degree 15, connects to 7 communities
- [[RLSContext]] - degree 19, connects to 4 communities