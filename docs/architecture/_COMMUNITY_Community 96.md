---
type: community
cohesion: 0.31
members: 9
---

# Community 96

**Cohesion:** 0.31 - loosely connected
**Members:** 9 nodes

## Members
- [[dot-__init__()_53]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-__init__()_54]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-test_all_required_replay_connectors_load_with_zero_network()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_connector_since_filter_and_staleness_metadata()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_ghost_erasure_batch_and_record_quarantine()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_tombstone_blocks_reingestion_of_erased_contact()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Ingest a batch of raw source records idempotently as SHA-256 RawEpisode…]] - rationale - apps/api/app/workers/tasks.py
- [[TestIngestion]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[ingest_episode_batch()]] - code - apps/api/app/workers/tasks.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_96
SORT file.name ASC
```

## Connections to other communities
- 7 edges to [[_COMMUNITY_Community 23]]
- 6 edges to [[_COMMUNITY_Community 27]]
- 4 edges to [[_COMMUNITY_Community 34]]
- 4 edges to [[_COMMUNITY_Community 24]]
- 3 edges to [[_COMMUNITY_Community 45]]
- 3 edges to [[_COMMUNITY_Community 31]]
- 2 edges to [[_COMMUNITY_Community 6]]
- 1 edge to [[_COMMUNITY_Community 25]]
- 1 edge to [[_COMMUNITY_Community 35]]
- 1 edge to [[_COMMUNITY_Community 40]]
- 1 edge to [[_COMMUNITY_Community 105]]

## Top bridge nodes
- [[ingest_episode_batch()]] - degree 12, connects to 6 communities
- [[TestIngestion]] - degree 9, connects to 5 communities
- [[dot-test_ghost_erasure_batch_and_record_quarantine()]] - degree 7, connects to 4 communities
- [[dot-test_tombstone_blocks_reingestion_of_erased_contact()]] - degree 6, connects to 4 communities
- [[dot-__init__()_54]] - degree 10, connects to 2 communities