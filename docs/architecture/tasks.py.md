---
source_file: "apps/api/app/workers/tasks.py"
type: "code"
community: "Community 24"
location: "L1"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_24
---

# tasks.py

## Connections
- [[EntityMatcher]] - `imports` [EXTRACTED]
- [[EntityRecord]] - `imports` [EXTRACTED]
- [[IngestionPipeline]] - `imports` [EXTRACTED]
- [[InvalidationEvent]] - `imports` [EXTRACTED]
- [[Procrastinate transactional task definitions for ingestion, ER, and unmerge…]] - `rationale_for` [EXTRACTED]
- [[RawEpisode]] - `imports` [EXTRACTED]
- [[ResolutionRegistry]] - `imports` [EXTRACTED]
- [[SharedEmailBlacklist]] - `imports` [EXTRACTED]
- [[_extract_record_timestamp()]] - `contains` [EXTRACTED]
- [[_parse_cursor_timestamp()]] - `contains` [EXTRACTED]
- [[_validate_audit_partition_name()]] - `contains` [EXTRACTED]
- [[blocking.py]] - `imports_from` [EXTRACTED]
- [[build_default_replay_connectors()]] - `imports` [EXTRACTED]
- [[build_postgres_audit_partition_callbacks()]] - `contains` [EXTRACTED]
- [[build_procrastinate_app()]] - `contains` [EXTRACTED]
- [[cascade_unmerge_invalidation()]] - `indirect_call` [INFERRED]
- [[collections_abc]] - `imports_from` [EXTRACTED]
- [[datetime_1]] - `imports_from` [EXTRACTED]
- [[enqueue.py]] - `imports_from` [EXTRACTED]
- [[gzip]] - `imports` [EXTRACTED]
- [[ingest_episode_batch()]] - `indirect_call` [INFERRED]
- [[json]] - `imports` [EXTRACTED]
- [[maintain_audit_partitions()]] - `indirect_call` [INFERRED]
- [[matcher.py]] - `imports_from` [EXTRACTED]
- [[models.py]] - `imports_from` [EXTRACTED]
- [[os_1]] - `imports` [EXTRACTED]
- [[pathlib]] - `imports_from` [EXTRACTED]
- [[pipeline.py]] - `imports_from` [EXTRACTED]
- [[re]] - `imports` [EXTRACTED]
- [[resolution.py]] - `imports_from` [EXTRACTED]
- [[run_entity_resolution()]] - `indirect_call` [INFERRED]
- [[runner.py]] - `imports_from` [EXTRACTED]
- [[sync_connector()]] - `indirect_call` [INFERRED]
- [[test_audit_partition_worker.py]] - `imports_from` [EXTRACTED]
- [[test_live_connectors.py]] - `imports_from` [EXTRACTED]
- [[test_phase_g_audit_partition_db.py]] - `imports_from` [EXTRACTED]
- [[test_phase_g_cursor_store.py]] - `imports_from` [EXTRACTED]
- [[typing]] - `imports_from` [EXTRACTED]
- [[workers__init__.py]] - `re_exports` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_24