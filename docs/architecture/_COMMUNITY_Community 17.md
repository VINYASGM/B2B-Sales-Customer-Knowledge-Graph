---
type: community
cohesion: 0.10
members: 38
---

# Community 17

**Cohesion:** 0.10 - loosely connected
**Members:** 38 nodes

## Members
- [[.__init__()_26]] - code - apps/api/app/ingestion/pipeline.py
- [[.__len__()]] - code - apps/api/app/ingestion/pipeline.py
- [[._is_blocked_by_tombstone()]] - code - apps/api/app/ingestion/pipeline.py
- [[._iter_identifiers()]] - code - apps/api/app/ingestion/pipeline.py
- [[.exists()]] - code - apps/api/app/ingestion/models.py
- [[.exists()_1]] - code - apps/api/app/ingestion/pipeline.py
- [[.get_latest_by_source_record()]] - code - apps/api/app/ingestion/models.py
- [[.get_latest_by_source_record()_1]] - code - apps/api/app/ingestion/pipeline.py
- [[.idempotency_key()]] - code - apps/api/app/ingestion/models.py
- [[.ingest_connector()]] - code - apps/api/app/ingestion/pipeline.py
- [[.ingest_episodes()]] - code - apps/api/app/ingestion/pipeline.py
- [[.ingest_shadow_content()]] - code - apps/api/app/ingestion/pipeline.py
- [[.insert_if_absent()]] - code - apps/api/app/ingestion/models.py
- [[.insert_if_absent()_1]] - code - apps/api/app/ingestion/pipeline.py
- [[.insert_if_absent()_2]] - code - apps/api/app/ingestion/pipeline.py
- [[.list_by_source()]] - code - apps/api/app/ingestion/models.py
- [[.list_by_source()_1]] - code - apps/api/app/ingestion/pipeline.py
- [[Any_14]] - code
- [[Async SQL repository for P1's `raw_episodes` table (uses active SQLAlchemy Async]] - rationale - apps/api/app/ingestion/pipeline.py
- [[Coordinates parsing, tombstonesuppression gating, Ghost Erasure guard, and idem]] - rationale - apps/api/app/ingestion/pipeline.py
- [[EpisodeFormat_1]] - code
- [[EpisodeStore]] - code - apps/api/app/ingestion/models.py
- [[Idempotent RawEpisode ingestion pipeline and storage adapters.]] - rationale - apps/api/app/ingestion/pipeline.py
- [[Idempotent persistence interface for immutable `RawEpisode` records.]] - rationale - apps/api/app/ingestion/models.py
- [[IdentifierType_3]] - code
- [[Immutable, content-hashed episode matching P1's `raw_episodes` table schema.]] - rationale - apps/api/app/ingestion/models.py
- [[InMemoryEpisodeStore]] - code - apps/api/app/ingestion/pipeline.py
- [[IngestionBatchResult]] - code - apps/api/app/ingestion/models.py
- [[IngestionPipeline]] - code - apps/api/app/ingestion/pipeline.py
- [[Matches UNIQUE (tenant_id, source_system, source_record_id, payload_hash) in P1.]] - rationale - apps/api/app/ingestion/models.py
- [[PostgresEpisodeRepository]] - code - apps/api/app/ingestion/pipeline.py
- [[RawEpisode]] - code - apps/api/app/ingestion/models.py
- [[Recursively extract identifiers from nested dictslists and GSTIN-embedded PANs.]] - rationale - apps/api/app/ingestion/pipeline.py
- [[Structured outcome returned by `IngestionPipeline.ingest_batch`.]] - rationale - apps/api/app/ingestion/models.py
- [[SuppressionChecker_2]] - code
- [[Thread-safe-style in-memory idempotent episode store for unit tests and shadow p]] - rationale - apps/api/app/ingestion/pipeline.py
- [[datetime_6]] - code
- [[pipeline.py]] - code - apps/api/app/ingestion/pipeline.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_17
SORT file.name ASC
```

## Connections to other communities
- 12 edges to [[_COMMUNITY_Community 34]]
- 9 edges to [[_COMMUNITY_Community 24]]
- 9 edges to [[_COMMUNITY_Community 71]]
- 8 edges to [[_COMMUNITY_Community 22]]
- 5 edges to [[_COMMUNITY_Community 31]]
- 4 edges to [[_COMMUNITY_Community 119]]
- 2 edges to [[_COMMUNITY_Community 61]]

## Top bridge nodes
- [[IngestionPipeline]] - degree 22, connects to 7 communities
- [[InMemoryEpisodeStore]] - degree 17, connects to 6 communities
- [[PostgresEpisodeRepository]] - degree 12, connects to 6 communities
- [[RawEpisode]] - degree 30, connects to 4 communities
- [[.ingest_episodes()]] - degree 14, connects to 3 communities