---
source_file: "apps/api/app/ingestion/pipeline.py"
type: "code"
community: "Community 17"
location: "L46"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_17
---

# InMemoryEpisodeStore

## Connections
- [[.__init__()_26]] - `calls` [EXTRACTED]
- [[.__len__()]] - `method` [EXTRACTED]
- [[.exists()_1]] - `method` [EXTRACTED]
- [[.get_latest_by_source_record()_1]] - `method` [EXTRACTED]
- [[.insert_if_absent()_1]] - `method` [EXTRACTED]
- [[.list_by_source()_1]] - `method` [EXTRACTED]
- [[.test_ghost_erasure_batch_and_record_quarantine()]] - `calls` [INFERRED]
- [[BaseConnector]] - `uses` [INFERRED]
- [[ConnectorHealth]] - `uses` [INFERRED]
- [[EpisodeStore]] - `uses` [INFERRED]
- [[GhostErasureGuard]] - `uses` [INFERRED]
- [[IngestionBatchResult]] - `uses` [INFERRED]
- [[ParseError]] - `uses` [INFERRED]
- [[RawEpisode]] - `uses` [INFERRED]
- [[SuppressionChecker_1]] - `uses` [INFERRED]
- [[Thread-safe-style in-memory idempotent episode store for unit tests and shadow p]] - `rationale_for` [EXTRACTED]
- [[pipeline.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_17