---
source_file: "apps/api/app/ingestion/ghost_erasure.py"
type: "code"
community: "Community 34"
location: "L70"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_34
---

# GhostErasureGuard

## Connections
- [[.__init__()_25]] - `method` [EXTRACTED]
- [[.__init__()_26]] - `references` [EXTRACTED]
- [[._detect_batch_anomalies()]] - `method` [EXTRACTED]
- [[._detect_record_wipe()]] - `method` [EXTRACTED]
- [[.evaluate_batch()]] - `method` [EXTRACTED]
- [[.get_baseline()]] - `method` [EXTRACTED]
- [[.seed_baseline()]] - `method` [EXTRACTED]
- [[.test_ghost_erasure_batch_and_record_quarantine()]] - `calls` [INFERRED]
- [[.test_ghost_erasure_blocks_slow_baseline_poisoning_and_small_all_null_batch()]] - `calls` [INFERRED]
- [[FieldAnomaly]] - `uses` [INFERRED]
- [[InMemoryEpisodeStore]] - `uses` [INFERRED]
- [[IngestionPipeline]] - `uses` [INFERRED]
- [[PostgresEpisodeRepository]] - `uses` [INFERRED]
- [[QuarantineRecord]] - `uses` [INFERRED]
- [[Quarantines unexpected bulk null-overwrites while preserving valid baseline upda]] - `rationale_for` [EXTRACTED]
- [[RawEpisode]] - `uses` [INFERRED]
- [[ghost_erasure.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_34