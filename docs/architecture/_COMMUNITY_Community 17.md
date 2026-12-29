---
type: community
cohesion: 0.07
members: 49
---

# Community 17

**Cohesion:** 0.07 - loosely connected
**Members:** 49 nodes

## Members
- [[dot-territories_csv()]] - code - apps/api/app/core/db.py
- [[dot-to_rls_context()]] - code - apps/api/app/core/auth.py
- [[dot-validate_data_residency_and_security()]] - code - apps/api/app/core/config.py
- [[Any_5]] - code
- [[Async SQLAlchemy 2.0 session management, transaction-scoped RLS, and…]] - rationale - apps/api/app/core/db.py
- [[AsyncEngine]] - code
- [[AsyncSession]] - code
- [[Bind tenant, user, and territory scope to the current Postgres transaction…]] - rationale - apps/api/app/core/db.py
- [[Connection]] - code
- [[Core application configuration and environment invariants.]] - rationale - apps/api/app/core/config.py
- [[Exclude Procrastinate's dedicated schema from Alembic autogenerate (ADR-0010).]] - rationale - apps/api/alembic/env.py
- [[PostgreSQL 17 runtime implementations of GraphRepository, AuditLogger, and…]] - rationale - apps/api/app/graph/postgres_repo.py
- [[RLSContext]] - code - apps/api/app/core/db.py
- [[Return cached Settings instance.]] - rationale - apps/api/app/core/config.py
- [[Return deterministic (setting_name, value) pairs for testing or inspection.]] - rationale - apps/api/app/core/db.py
- [[Transaction-scoped Row-Level Security parameters set via SET LOCAL.]] - rationale - apps/api/app/core/db.py
- [[Yield an AsyncSession inside a transaction with RLS variables applied.]] - rationale - apps/api/app/core/db.py
- [[_account_territories()]] - code - apps/api/app/graph/postgres_repo.py
- [[_get_migration_url()]] - code - apps/api/alembic/env.py
- [[_looks_like_placeholder_secret()]] - code - apps/api/app/core/config.py
- [[_read()]] - code - apps/api/app/graph/postgres_repo.py
- [[_write()]] - code - apps/api/app/graph/postgres_repo.py
- [[apply_rls_context()]] - code - apps/api/app/core/db.py
- [[async_sessionmaker]] - code
- [[asyncio_5]] - code
- [[asyncio_16]] - concept
- [[build_async_engine()]] - code - apps/api/app/core/db.py
- [[build_rls_set_local_statements()]] - code - apps/api/app/core/db.py
- [[build_session_factory()]] - code - apps/api/app/core/db.py
- [[config.py]] - code - apps/api/app/core/config.py
- [[db.py]] - code - apps/api/app/core/db.py
- [[do_run_migrations()]] - code - apps/api/alembic/env.py
- [[env.py]] - code - apps/api/alembic/env.py
- [[functools]] - concept
- [[get_rls_session()]] - code - apps/api/app/core/db.py
- [[get_settings()]] - code - apps/api/app/core/config.py
- [[include_object()]] - code - apps/api/alembic/env.py
- [[logging_config]] - concept
- [[model_validator]] - code
- [[postgres_repo.py]] - code - apps/api/app/graph/postgres_repo.py
- [[pydantic_settings]] - concept
- [[run_async_migrations()]] - code - apps/api/alembic/env.py
- [[run_migrations_offline()]] - code - apps/api/alembic/env.py
- [[run_migrations_online()]] - code - apps/api/alembic/env.py
- [[sqlalchemy]] - concept
- [[sqlalchemy_engine]] - concept
- [[sqlalchemy_ext_asyncio]] - concept
- [[test_apply_rls_context_rejects_empty_tenant_id()]] - code - apps/api/tests/unit/test_stage2_tenant_context.py
- [[test_rls_context_set_local_and_steward_bypass()]] - code - apps/api/tests/unit/test_compliance_and_rls.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_17
SORT file.name ASC
```

## Connections to other communities
- 20 edges to [[_COMMUNITY_Community 10]]
- 17 edges to [[_COMMUNITY_Community 18]]
- 14 edges to [[_COMMUNITY_Community 1]]
- 14 edges to [[_COMMUNITY_Community 13]]
- 14 edges to [[_COMMUNITY_Community 8]]
- 12 edges to [[_COMMUNITY_Community 11]]
- 8 edges to [[_COMMUNITY_Community 42]]
- 7 edges to [[_COMMUNITY_Community 30]]
- 7 edges to [[_COMMUNITY_Community 74]]
- 6 edges to [[_COMMUNITY_Community 6]]
- 6 edges to [[_COMMUNITY_Community 60]]
- 6 edges to [[_COMMUNITY_Community 3]]
- 5 edges to [[_COMMUNITY_Community 7]]
- 4 edges to [[_COMMUNITY_Community 47]]
- 3 edges to [[_COMMUNITY_Community 101]]
- 3 edges to [[_COMMUNITY_Community 29]]
- 2 edges to [[_COMMUNITY_Community 25]]
- 2 edges to [[_COMMUNITY_Community 32]]
- 2 edges to [[_COMMUNITY_Community 51]]
- 2 edges to [[_COMMUNITY_Community 43]]
- 2 edges to [[_COMMUNITY_Community 117]]
- 2 edges to [[_COMMUNITY_Community 95]]
- 2 edges to [[_COMMUNITY_Community 96]]
- 2 edges to [[_COMMUNITY_Community 33]]
- 2 edges to [[_COMMUNITY_Community 36]]
- 1 edge to [[_COMMUNITY_Community 123]]
- 1 edge to [[_COMMUNITY_Community 39]]
- 1 edge to [[_COMMUNITY_Community 63]]
- 1 edge to [[_COMMUNITY_Community 102]]
- 1 edge to [[_COMMUNITY_Community 45]]
- 1 edge to [[_COMMUNITY_Community 21]]
- 1 edge to [[_COMMUNITY_Community 88]]
- 1 edge to [[_COMMUNITY_Community 82]]
- 1 edge to [[_COMMUNITY_Community 72]]
- 1 edge to [[_COMMUNITY_Community 4]]

## Top bridge nodes
- [[postgres_repo.py]] - degree 76, connects to 24 communities
- [[get_settings()]] - degree 42, connects to 19 communities
- [[config.py]] - degree 37, connects to 15 communities
- [[db.py]] - degree 22, connects to 9 communities
- [[sqlalchemy]] - degree 8, connects to 5 communities