---
type: community
cohesion: 0.11
members: 31
---

# Community 27

**Cohesion:** 0.11 - loosely connected
**Members:** 31 nodes

## Members
- [[dot-__len__()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-_is_blocked_by_tombstone()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-_iter_identifiers()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-exists()]] - code - apps/api/app/ingestion/models.py
- [[dot-exists()_1]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-get_latest_by_source_record()]] - code - apps/api/app/ingestion/models.py
- [[dot-get_latest_by_source_record()_1]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-idempotency_key()]] - code - apps/api/app/ingestion/models.py
- [[dot-ingest_connector()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-ingest_episodes()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-ingest_shadow_content()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-insert_if_absent()]] - code - apps/api/app/ingestion/models.py
- [[dot-insert_if_absent()_1]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-list_by_source()]] - code - apps/api/app/ingestion/models.py
- [[dot-list_by_source()_1]] - code - apps/api/app/ingestion/pipeline.py
- [[Any_12]] - code
- [[Coordinates parsing, tombstonesuppression gating, Ghost Erasure guard, and…]] - rationale - apps/api/app/ingestion/pipeline.py
- [[EpisodeFormat_1]] - code
- [[EpisodeStore]] - code - apps/api/app/ingestion/models.py
- [[Idempotent persistence interface for immutable `RawEpisode` records.]] - rationale - apps/api/app/ingestion/models.py
- [[IdentifierType_2]] - code
- [[Immutable, content-hashed episode matching P1's `raw_episodes` table schema.]] - rationale - apps/api/app/ingestion/models.py
- [[InMemoryEpisodeStore]] - code - apps/api/app/ingestion/pipeline.py
- [[IngestionBatchResult]] - code - apps/api/app/ingestion/models.py
- [[IngestionPipeline]] - code - apps/api/app/ingestion/pipeline.py
- [[Matches UNIQUE (tenant_id, source_system, source_record_id, payload_hash) in P1.]] - rationale - apps/api/app/ingestion/models.py
- [[RawEpisode]] - code - apps/api/app/ingestion/models.py
- [[Recursively extract identifiers from nested dictslists and GSTIN-embedded PANs.]] - rationale - apps/api/app/ingestion/pipeline.py
- [[Structured outcome returned by `IngestionPipeline.ingest_batch`.]] - rationale - apps/api/app/ingestion/models.py
- [[Thread-safe-style in-memory idempotent episode store for unit tests and shadow…]] - rationale - apps/api/app/ingestion/pipeline.py
- [[datetime_5]] - code

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_27
SORT file.name ASC
```

## Connections to other communities
- 13 edges to [[_COMMUNITY_Community 21]]
- 10 edges to [[_COMMUNITY_Community 24]]
- 10 edges to [[_COMMUNITY_Community 42]]
- 10 edges to [[_COMMUNITY_Community 41]]
- 8 edges to [[_COMMUNITY_Community 50]]
- 7 edges to [[_COMMUNITY_Community 63]]
- 5 edges to [[_COMMUNITY_Community 14]]
- 3 edges to [[_COMMUNITY_Community 43]]
- 2 edges to [[_COMMUNITY_Community 114]]
- 1 edge to [[_COMMUNITY_Community 10]]

## Top bridge nodes
- [[RawEpisode]] - degree 41, connects to 8 communities
- [[IngestionPipeline]] - degree 22, connects to 8 communities
- [[InMemoryEpisodeStore]] - degree 12, connects to 4 communities
- [[EpisodeStore]] - degree 11, connects to 4 communities
- [[dot-ingest_episodes()]] - degree 17, connects to 3 communities