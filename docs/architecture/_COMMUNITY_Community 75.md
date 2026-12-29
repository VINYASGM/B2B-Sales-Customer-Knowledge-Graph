---
type: community
cohesion: 0.18
members: 14
---

# Community 75

**Cohesion:** 0.18 - loosely connected
**Members:** 14 nodes

## Members
- [[Phase A1 RED tests health liveness, ready dependency probe, and migrate.sh…]] - rationale - apps/api/tests/unit/test_readiness_and_migrations.py
- [[_db_fail()]] - code - apps/api/tests/unit/test_readiness_and_migrations.py
- [[_db_ok()]] - code - apps/api/tests/unit/test_readiness_and_migrations.py
- [[_fail()]] - code - apps/api/tests/unit/test_readiness_and_migrations.py
- [[_ok()]] - code - apps/api/tests/unit/test_readiness_and_migrations.py
- [[_tei_fail()]] - code - apps/api/tests/unit/test_readiness_and_migrations.py
- [[_tei_ok()]] - code - apps/api/tests/unit/test_readiness_and_migrations.py
- [[asyncio_12]] - code
- [[test_health_remains_lightweight_liveness_when_dependencies_fail()]] - code - apps/api/tests/unit/test_readiness_and_migrations.py
- [[test_migrate_script_and_compose_service_contract()]] - code - apps/api/tests/unit/test_readiness_and_migrations.py
- [[test_readiness_and_migrations.py]] - code - apps/api/tests/unit/test_readiness_and_migrations.py
- [[test_ready_returns_200_only_when_postgres_and_tei_are_healthy()]] - code - apps/api/tests/unit/test_readiness_and_migrations.py
- [[test_ready_returns_503_with_diagnostics_when_postgres_unreachable()]] - code - apps/api/tests/unit/test_readiness_and_migrations.py
- [[test_ready_returns_503_with_diagnostics_when_tei_unreachable()]] - code - apps/api/tests/unit/test_readiness_and_migrations.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_75
SORT file.name ASC
```

## Connections to other communities
- 6 edges to [[_COMMUNITY_Community 8]]
- 1 edge to [[_COMMUNITY_Community 10]]
- 1 edge to [[_COMMUNITY_Community 51]]
- 1 edge to [[_COMMUNITY_Community 55]]

## Top bridge nodes
- [[test_readiness_and_migrations.py]] - degree 11, connects to 4 communities
- [[test_ready_returns_503_with_diagnostics_when_postgres_unreachable()]] - degree 5, connects to 1 community
- [[test_ready_returns_503_with_diagnostics_when_tei_unreachable()]] - degree 5, connects to 1 community
- [[test_health_remains_lightweight_liveness_when_dependencies_fail()]] - degree 4, connects to 1 community
- [[test_ready_returns_200_only_when_postgres_and_tei_are_healthy()]] - degree 4, connects to 1 community