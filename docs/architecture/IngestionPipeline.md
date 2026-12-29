---
source_file: "apps/api/app/ingestion/pipeline.py"
type: "code"
community: "Community 17"
location: "L112"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_17
---

# IngestionPipeline

## Connections
- [[.__init__()_26]] - `method` [EXTRACTED]
- [[._is_blocked_by_tombstone()]] - `method` [EXTRACTED]
- [[._iter_identifiers()]] - `method` [EXTRACTED]
- [[.get_connector_health()]] - `method` [EXTRACTED]
- [[.ingest_connector()]] - `method` [EXTRACTED]
- [[.ingest_episodes()]] - `method` [EXTRACTED]
- [[.ingest_shadow_content()]] - `method` [EXTRACTED]
- [[.test_all_required_replay_connectors_load_with_zero_network()]] - `calls` [INFERRED]
- [[.test_ghost_erasure_batch_and_record_quarantine()]] - `calls` [INFERRED]
- [[.test_tombstone_blocks_reingestion_of_erased_contact()]] - `calls` [INFERRED]
- [[BaseConnector]] - `uses` [INFERRED]
- [[ConnectorHealth]] - `uses` [INFERRED]
- [[Coordinates parsing, tombstonesuppression gating, Ghost Erasure guard, and idem]] - `rationale_for` [EXTRACTED]
- [[EpisodeStore]] - `uses` [INFERRED]
- [[GhostErasureGuard]] - `uses` [INFERRED]
- [[IngestionBatchResult]] - `uses` [INFERRED]
- [[ParseError]] - `uses` [INFERRED]
- [[RawEpisode]] - `uses` [INFERRED]
- [[SuppressionChecker_1]] - `uses` [INFERRED]
- [[ingest_episode_batch()]] - `references` [EXTRACTED]
- [[pipeline.py]] - `contains` [EXTRACTED]
- [[sync_connector()]] - `references` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_17