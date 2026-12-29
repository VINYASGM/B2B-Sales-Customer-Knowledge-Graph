---
source_file: "apps/api/app/ingestion/models.py"
type: "code"
community: "Community 23"
location: "L71"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_23
---

# RawEpisode

## Connections
- [[dot-__post_init__()]] - `method` [EXTRACTED]
- [[dot-_detect_batch_anomalies()]] - `references` [EXTRACTED]
- [[dot-_detect_record_wipe()]] - `references` [EXTRACTED]
- [[dot-_is_blocked_by_tombstone()]] - `references` [EXTRACTED]
- [[dot-build_episodes()]] - `references` [EXTRACTED]
- [[dot-create()]] - `method` [EXTRACTED]
- [[dot-evaluate_batch()]] - `references` [EXTRACTED]
- [[dot-get_latest_by_source_record()_1]] - `references` [EXTRACTED]
- [[dot-get_latest_by_source_record()]] - `references` [EXTRACTED]
- [[dot-idempotency_key()]] - `method` [EXTRACTED]
- [[dot-ingest_episodes()]] - `references` [EXTRACTED]
- [[dot-insert_if_absent()_1]] - `references` [EXTRACTED]
- [[dot-insert_if_absent()]] - `references` [EXTRACTED]
- [[dot-insert_if_absent()_2]] - `references` [EXTRACTED]
- [[dot-list_by_source()_1]] - `references` [EXTRACTED]
- [[dot-list_by_source()]] - `references` [EXTRACTED]
- [[dot-seed_baseline()]] - `references` [EXTRACTED]
- [[dot-to_db_params()]] - `method` [EXTRACTED]
- [[dot-update()]] - `references` [EXTRACTED]
- [[BaseConnector]] - `uses` [INFERRED]
- [[FieldBaseline]] - `uses` [INFERRED]
- [[GhostErasureGuard]] - `uses` [INFERRED]
- [[GhostErasureResult]] - `uses` [INFERRED]
- [[Immutable, content-hashed episode matching P1's `raw_episodes` table schema.]] - `rationale_for` [EXTRACTED]
- [[InMemoryEpisodeStore]] - `uses` [INFERRED]
- [[IngestionPipeline]] - `uses` [INFERRED]
- [[PostgresEpisodeRepository]] - `uses` [INFERRED]
- [[base.py]] - `imports` [EXTRACTED]
- [[bom_rfq.py]] - `imports` [EXTRACTED]
- [[ghost_erasure.py]] - `imports` [EXTRACTED]
- [[ingest_episode_batch()]] - `uses` [INFERRED]
- [[ingestion__init__.py]] - `imports` [EXTRACTED]
- [[models.py]] - `contains` [EXTRACTED]
- [[parse_channel_message()]] - `uses` [INFERRED]
- [[parse_shadow_content()]] - `uses` [INFERRED]
- [[pipeline.py]] - `imports` [EXTRACTED]
- [[shadow_parser.py]] - `imports` [EXTRACTED]
- [[tasks.py]] - `imports` [EXTRACTED]
- [[test_bom_rfq_parser.py]] - `imports` [EXTRACTED]
- [[test_ingestion_and_er.py]] - `imports` [EXTRACTED]
- [[test_parse_bom_rfq_message_extracts_identifiers_parts_and_fire_flag()]] - `uses` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_23