---
type: community
cohesion: 0.23
members: 13
---

# Community 71

**Cohesion:** 0.23 - loosely connected
**Members:** 13 nodes

## Members
- [[.age_hours()]] - code - apps/api/app/ingestion/models.py
- [[.get_connector_health()]] - code - apps/api/app/ingestion/pipeline.py
- [[.health()]] - code - apps/api/app/ingestion/base.py
- [[.is_stale()]] - code - apps/api/app/ingestion/models.py
- [[.record_sync_result()]] - code - apps/api/app/ingestion/base.py
- [[Canonical data models and protocols for the idempotent RawEpisode ingestion pipe]] - rationale - apps/api/app/ingestion/models.py
- [[ConnectorHealth]] - code - apps/api/app/ingestion/models.py
- [[Return a timezone-aware UTC datetime.]] - rationale - apps/api/app/ingestion/models.py
- [[Return current connector staleness and sync health metadata.]] - rationale - apps/api/app/ingestion/base.py
- [[Visible connector freshness and operational health metadata.]] - rationale - apps/api/app/ingestion/models.py
- [[datetime_5]] - code
- [[ensure_utc()]] - code - apps/api/app/ingestion/models.py
- [[models.py]] - code - apps/api/app/ingestion/models.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_71
SORT file.name ASC
```

## Connections to other communities
- 9 edges to [[_COMMUNITY_Community 17]]
- 8 edges to [[_COMMUNITY_Community 22]]
- 5 edges to [[_COMMUNITY_Community 24]]
- 4 edges to [[_COMMUNITY_Community 31]]
- 3 edges to [[_COMMUNITY_Community 34]]
- 1 edge to [[_COMMUNITY_Community 119]]

## Top bridge nodes
- [[models.py]] - degree 17, connects to 6 communities
- [[ensure_utc()]] - degree 12, connects to 5 communities
- [[ConnectorHealth]] - degree 13, connects to 2 communities
- [[datetime_5]] - degree 5, connects to 1 community
- [[.record_sync_result()]] - degree 4, connects to 1 community