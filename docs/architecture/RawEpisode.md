---
source_file: "apps/api/app/ingestion/models.py"
type: "code"
community: "Community 17"
location: "L71"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_17
---

# RawEpisode

## Connections
- [[.__post_init__()]] - `method` [EXTRACTED]
- [[._detect_batch_anomalies()]] - `references` [EXTRACTED]
- [[._detect_record_wipe()]] - `references` [EXTRACTED]
- [[._is_blocked_by_tombstone()]] - `references` [EXTRACTED]
- [[.build_episodes()]] - `references` [EXTRACTED]
- [[.create()]] - `references` [EXTRACTED]
- [[.evaluate_batch()]] - `references` [EXTRACTED]
- [[.get_latest_by_source_record()]] - `references` [EXTRACTED]
- [[.get_latest_by_source_record()_1]] - `references` [EXTRACTED]
- [[.idempotency_key()]] - `method` [EXTRACTED]
- [[.ingest_episodes()]] - `references` [EXTRACTED]
- [[.insert_if_absent()]] - `references` [EXTRACTED]
- [[.insert_if_absent()_1]] - `references` [EXTRACTED]
- [[.insert_if_absent()_2]] - `references` [EXTRACTED]
- [[.list_by_source()]] - `references` [EXTRACTED]
- [[.list_by_source()_1]] - `references` [EXTRACTED]
- [[.seed_baseline()]] - `references` [EXTRACTED]
- [[.to_db_params()]] - `method` [EXTRACTED]
- [[.update()]] - `references` [EXTRACTED]
- [[BaseConnector]] - `uses` [INFERRED]
- [[FieldBaseline]] - `uses` [INFERRED]
- [[GhostErasureGuard]] - `uses` [INFERRED]
- [[GhostErasureResult]] - `uses` [INFERRED]
- [[Immutable, content-hashed episode matching P1's `raw_episodes` table schema.]] - `rationale_for` [EXTRACTED]
- [[InMemoryEpisodeStore]] - `uses` [INFERRED]
- [[IngestionPipeline]] - `uses` [INFERRED]
- [[PostgresEpisodeRepository]] - `uses` [INFERRED]
- [[models.py]] - `contains` [EXTRACTED]
- [[parse_channel_message()]] - `references` [EXTRACTED]
- [[test_parse_bom_rfq_message_extracts_identifiers_parts_and_fire_flag()]] - `indirect_call` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_17