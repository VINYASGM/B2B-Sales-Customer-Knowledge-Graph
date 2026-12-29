---
type: community
cohesion: 0.20
members: 18
---

# Community 61

**Cohesion:** 0.20 - loosely connected
**Members:** 18 nodes

## Members
- [[.test_task_handlers_execute_end_to_end()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Any_21]] - code
- [[Ensure current + next month security_audit_logs partitions and archivedrop expi]] - rationale - apps/api/app/workers/tasks.py
- [[Execute smart blocking, hybrid scoring, auto-merge, and possible_match queueing.]] - rationale - apps/api/app/workers/tasks.py
- [[Ingest a batch of raw source records idempotently as SHA-256 RawEpisode payloads]] - rationale - apps/api/app/workers/tasks.py
- [[Invalidate version-bound downstream artifacts after a merge or unmergesplit (FR]] - rationale - apps/api/app/workers/tasks.py
- [[Procrastinate transactional task definitions for ingestion, ER, and unmerge casc]] - rationale - apps/api/app/workers/tasks.py
- [[Run incremental connector sync with replay fallback in air-gapped mode and stale]] - rationale - apps/api/app/workers/tasks.py
- [[_extract_record_timestamp()]] - code - apps/api/app/workers/tasks.py
- [[_parse_cursor_timestamp()]] - code - apps/api/app/workers/tasks.py
- [[_validate_audit_partition_name()]] - code - apps/api/app/workers/tasks.py
- [[cascade_unmerge_invalidation()]] - code - apps/api/app/workers/tasks.py
- [[datetime_8]] - code
- [[ingest_episode_batch()]] - code - apps/api/app/workers/tasks.py
- [[maintain_audit_partitions()]] - code - apps/api/app/workers/tasks.py
- [[run_entity_resolution()]] - code - apps/api/app/workers/tasks.py
- [[sync_connector()]] - code - apps/api/app/workers/tasks.py
- [[tasks.py]] - code - apps/api/app/workers/tasks.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_61
SORT file.name ASC
```

## Connections to other communities
- 4 edges to [[_COMMUNITY_Community 125]]
- 2 edges to [[_COMMUNITY_Community 63]]
- 2 edges to [[_COMMUNITY_Community 21]]
- 2 edges to [[_COMMUNITY_Community 17]]
- 1 edge to [[_COMMUNITY_Community 48]]
- 1 edge to [[_COMMUNITY_Community 52]]
- 1 edge to [[_COMMUNITY_Community 24]]
- 1 edge to [[_COMMUNITY_Community 54]]
- 1 edge to [[_COMMUNITY_Community 50]]
- 1 edge to [[_COMMUNITY_Community 87]]
- 1 edge to [[_COMMUNITY_Community 65]]

## Top bridge nodes
- [[sync_connector()]] - degree 9, connects to 3 communities
- [[run_entity_resolution()]] - degree 8, connects to 3 communities
- [[.test_task_handlers_execute_end_to_end()]] - degree 6, connects to 3 communities
- [[ingest_episode_batch()]] - degree 7, connects to 2 communities
- [[tasks.py]] - degree 12, connects to 1 community