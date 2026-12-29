---
type: community
cohesion: 0.10
members: 38
---

# Community 27

**Cohesion:** 0.10 - loosely connected
**Members:** 38 nodes

## Members
- [[dot-_is_blocked_by_tombstone()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-_iter_identifiers()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-age_hours()]] - code - apps/api/app/ingestion/models.py
- [[dot-exists()_1]] - code - apps/api/app/ingestion/models.py
- [[dot-get_connector_health()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-get_latest_by_source_record()_1]] - code - apps/api/app/ingestion/models.py
- [[dot-ingest_episodes()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-ingest_shadow_content()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-insert_if_absent()_1]] - code - apps/api/app/ingestion/models.py
- [[dot-is_stale()]] - code - apps/api/app/ingestion/models.py
- [[dot-is_suppressed()_1]] - code - apps/api/app/ingestion/models.py
- [[dot-is_tombstoned()_1]] - code - apps/api/app/ingestion/models.py
- [[dot-list_by_source()_1]] - code - apps/api/app/ingestion/models.py
- [[dot-record_sync_result()]] - code - apps/api/app/ingestion/base.py
- [[Canonical data models and protocols for the idempotent RawEpisode ingestion…]] - rationale - apps/api/app/ingestion/models.py
- [[ConnectorHealth]] - code - apps/api/app/ingestion/models.py
- [[Coordinates parsing, tombstonesuppression gating, Ghost Erasure guard, and…]] - rationale - apps/api/app/ingestion/pipeline.py
- [[EpisodeFormat_1]] - code
- [[EpisodeStore]] - code - apps/api/app/ingestion/models.py
- [[Idempotent RawEpisode ingestion pipeline and storage adapters.]] - rationale - apps/api/app/ingestion/pipeline.py
- [[Idempotent persistence interface for immutable `RawEpisode` records.]] - rationale - apps/api/app/ingestion/models.py
- [[IdentifierType]] - code
- [[IdentifierType_1]] - code
- [[IngestionBatchResult]] - code - apps/api/app/ingestion/models.py
- [[IngestionPipeline]] - code - apps/api/app/ingestion/pipeline.py
- [[Protocol_2]] - code
- [[Protocol satisfied directly by P1's…]] - rationale - apps/api/app/ingestion/models.py
- [[Recursively extract identifiers from nested dictslists and GSTIN-embedded PANs.]] - rationale - apps/api/app/ingestion/pipeline.py
- [[Return a timezone-aware UTC datetime.]] - rationale - apps/api/app/ingestion/models.py
- [[Structured outcome returned by `IngestionPipeline.ingest_batch`.]] - rationale - apps/api/app/ingestion/models.py
- [[SuppressionChannel_1]] - code
- [[SuppressionChecker]] - code - apps/api/app/ingestion/models.py
- [[Visible connector freshness and operational health metadata.]] - rationale - apps/api/app/ingestion/models.py
- [[datetime_2]] - code
- [[datetime_3]] - code
- [[ensure_utc()]] - code - apps/api/app/ingestion/models.py
- [[models.py]] - code - apps/api/app/ingestion/models.py
- [[pipeline.py]] - code - apps/api/app/ingestion/pipeline.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_27
SORT file.name ASC
```

## Connections to other communities
- 24 edges to [[_COMMUNITY_Community 23]]
- 15 edges to [[_COMMUNITY_Community 40]]
- 12 edges to [[_COMMUNITY_Community 35]]
- 9 edges to [[_COMMUNITY_Community 34]]
- 7 edges to [[_COMMUNITY_Community 25]]
- 6 edges to [[_COMMUNITY_Community 96]]
- 4 edges to [[_COMMUNITY_Community 24]]
- 3 edges to [[_COMMUNITY_Community 19]]
- 2 edges to [[_COMMUNITY_Community 45]]
- 2 edges to [[_COMMUNITY_Community 10]]
- 1 edge to [[_COMMUNITY_Community 22]]
- 1 edge to [[_COMMUNITY_Community 29]]
- 1 edge to [[_COMMUNITY_Community 4]]
- 1 edge to [[_COMMUNITY_Community 30]]
- 1 edge to [[_COMMUNITY_Community 64]]

## Top bridge nodes
- [[models.py]] - degree 35, connects to 14 communities
- [[pipeline.py]] - degree 25, connects to 8 communities
- [[IngestionPipeline]] - degree 22, connects to 6 communities
- [[ensure_utc()]] - degree 16, connects to 5 communities
- [[dot-ingest_episodes()]] - degree 17, connects to 4 communities