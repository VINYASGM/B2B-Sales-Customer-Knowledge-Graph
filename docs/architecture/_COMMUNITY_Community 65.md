---
type: community
cohesion: 0.22
members: 15
---

# Community 65

**Cohesion:** 0.22 - loosely connected
**Members:** 15 nodes

## Members
- [[.test_build_procrastinate_app_fails_loudly_without_procrastinate()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[.test_enqueue_delegates_to_p1_defer_procrastinate_job_when_available()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[.test_enqueue_uses_sql_defer_without_commit_or_close()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Any_20]] - code
- [[Defer a Procrastinate job strictly inside the active SQLAlchemy AsyncSession.]] - rationale - apps/api/app/workers/enqueue.py
- [[Enqueue `ckg.cascade_unmerge_invalidation` atomically on the active AsyncSession]] - rationale - apps/api/app/workers/enqueue.py
- [[Enqueue `ckg.ingest_episode_batch` atomically on the active AsyncSession.]] - rationale - apps/api/app/workers/enqueue.py
- [[Enqueue `ckg.run_entity_resolution` atomically on the active AsyncSession.]] - rationale - apps/api/app/workers/enqueue.py
- [[TestWorkersAndTransactionalEnqueue]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Transactional Procrastinate job enqueue helpers over an active SQLAlchemy AsyncS]] - rationale - apps/api/app/workers/enqueue.py
- [[defer_job_in_session()]] - code - apps/api/app/workers/enqueue.py
- [[enqueue.py]] - code - apps/api/app/workers/enqueue.py
- [[enqueue_cascade_unmerge_invalidation()]] - code - apps/api/app/workers/enqueue.py
- [[enqueue_entity_resolution()]] - code - apps/api/app/workers/enqueue.py
- [[enqueue_ingest_episode_batch()]] - code - apps/api/app/workers/enqueue.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_65
SORT file.name ASC
```

## Connections to other communities
- 2 edges to [[_COMMUNITY_Community 21]]
- 2 edges to [[_COMMUNITY_Community 87]]
- 1 edge to [[_COMMUNITY_Community 125]]
- 1 edge to [[_COMMUNITY_Community 24]]
- 1 edge to [[_COMMUNITY_Community 61]]

## Top bridge nodes
- [[TestWorkersAndTransactionalEnqueue]] - degree 6, connects to 3 communities
- [[.test_enqueue_uses_sql_defer_without_commit_or_close()]] - degree 6, connects to 2 communities
- [[enqueue_cascade_unmerge_invalidation()]] - degree 6, connects to 1 community
- [[.test_build_procrastinate_app_fails_loudly_without_procrastinate()]] - degree 2, connects to 1 community