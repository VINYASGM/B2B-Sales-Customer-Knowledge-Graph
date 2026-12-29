---
type: community
cohesion: 0.11
members: 39
---

# Community 23

**Cohesion:** 0.11 - loosely connected
**Members:** 39 nodes

## Members
- [[dot-__len__()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-_detect_batch_anomalies()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-_detect_record_wipe()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-evaluate_batch()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-exists()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-get_baseline()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-get_latest_by_source_record()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-idempotency_key()]] - code - apps/api/app/ingestion/models.py
- [[dot-insert_if_absent()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-list_by_source()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-non_null_rate()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-reference_rate()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-seed_baseline()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-test_ghost_erasure_blocks_slow_baseline_poisoning_and_small_all_null_batch()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-update()]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[Any_6]] - code
- [[Details of a single field exhibiting sudden nullification.]] - rationale - apps/api/app/ingestion/models.py
- [[FieldAnomaly]] - code - apps/api/app/ingestion/models.py
- [[FieldBaseline]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[Ghost Erasure bulk-null anomaly guard (EC-3). Detects sudden bulk nullification…]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[GhostErasureGuard]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[GhostErasureResult]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[Historical non-null fill statistics (rolling + high-water peak) for a…]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[Idempotent RawEpisode ingestion, Ghost Erasure guard, and air-gap-safe…]] - rationale - apps/api/app/ingestion/__init__.py
- [[Immutable, content-hashed episode matching P1's `raw_episodes` table schema.]] - rationale - apps/api/app/ingestion/models.py
- [[InMemoryEpisodeStore]] - code - apps/api/app/ingestion/pipeline.py
- [[Matches UNIQUE (tenant_id, source_system, source_record_id, payload_hash) in P1.]] - rationale - apps/api/app/ingestion/models.py
- [[Output of Ghost Erasure evaluation for an incoming episode batch.]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[QuarantineRecord]] - code - apps/api/app/ingestion/models.py
- [[Quarantined record or batch blocked by the Ghost Erasure guard (EC-3).]] - rationale - apps/api/app/ingestion/models.py
- [[Quarantines unexpected bulk null-overwrites while preserving valid baseline…]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[RawEpisode]] - code - apps/api/app/ingestion/models.py
- [[Return max of current rolling rate and high-water peak to defeat slow baseline…]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[Thread-safe-style in-memory idempotent episode store for unit tests and shadow…]] - rationale - apps/api/app/ingestion/pipeline.py
- [[Treat None, whitespace-only strings, empty containers, and null placeholders as…]] - rationale - apps/api/app/ingestion/ghost_erasure.py
- [[datetime]] - code
- [[ghost_erasure.py]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[ingestion__init__.py]] - code - apps/api/app/ingestion/__init__.py
- [[is_effectively_null()]] - code - apps/api/app/ingestion/ghost_erasure.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_23
SORT file.name ASC
```

## Connections to other communities
- 24 edges to [[_COMMUNITY_Community 27]]
- 14 edges to [[_COMMUNITY_Community 34]]
- 9 edges to [[_COMMUNITY_Community 35]]
- 9 edges to [[_COMMUNITY_Community 6]]
- 7 edges to [[_COMMUNITY_Community 96]]
- 5 edges to [[_COMMUNITY_Community 25]]
- 4 edges to [[_COMMUNITY_Community 45]]
- 4 edges to [[_COMMUNITY_Community 40]]
- 1 edge to [[_COMMUNITY_Community 24]]
- 1 edge to [[_COMMUNITY_Community 31]]
- 1 edge to [[_COMMUNITY_Community 10]]
- 1 edge to [[_COMMUNITY_Community 30]]
- 1 edge to [[_COMMUNITY_Community 19]]

## Top bridge nodes
- [[RawEpisode]] - degree 41, connects to 8 communities
- [[ingestion__init__.py]] - degree 43, connects to 7 communities
- [[ghost_erasure.py]] - degree 17, connects to 5 communities
- [[GhostErasureGuard]] - degree 16, connects to 3 communities
- [[InMemoryEpisodeStore]] - degree 12, connects to 3 communities