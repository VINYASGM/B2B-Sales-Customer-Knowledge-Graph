---
type: community
cohesion: 0.11
members: 29
---

# Community 34

**Cohesion:** 0.11 - loosely connected
**Members:** 29 nodes

## Members
- [[dot-__post_init__()]] - code - apps/api/app/ingestion/models.py
- [[dot-create()]] - code - apps/api/app/ingestion/models.py
- [[dot-insert_if_absent()_2]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-test_postgres_episode_repository_uses_on_conflict_without_commit()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_raw_episode_is_immutable_and_hash_is_order_independent()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-to_db_params()]] - code - apps/api/app/ingestion/models.py
- [[Any_11]] - code
- [[Any_12]] - code
- [[Async SQL repository for P1's `raw_episodes` table (uses active SQLAlchemy…]] - rationale - apps/api/app/ingestion/pipeline.py
- [[ChannelKind]] - code
- [[ChannelKind_1]] - code
- [[Compute a deterministic SHA-256 hex digest over canonicalized JSON payload…]] - rationale - apps/api/app/ingestion/models.py
- [[Extract deterministic entities, BOM line items, and active-fire signals into a…]] - rationale - apps/api/app/ingestion/bom_rfq.py
- [[FR-H2 Deterministic informaloperational channel parser (BOMRFQ, WhatsApp…]] - rationale - apps/api/app/ingestion/bom_rfq.py
- [[PostgresEpisodeRepository]] - code - apps/api/app/ingestion/pipeline.py
- [[Receive signed channel webhooks (HMAC-SHA256 + replay window, fail-closed).]] - rationale - apps/api/app/routers/onboarding.py
- [[Recursively convert JSON-compatible containers into immutable read-only…]] - rationale - apps/api/app/ingestion/models.py
- [[Recursively convert frozen MappingProxyTypetuple structures back into plain…]] - rationale - apps/api/app/ingestion/models.py
- [[Return parameter dict aligned with P1's `raw_episodes` table columns.]] - rationale - apps/api/app/ingestion/models.py
- [[TDD tests for FR-H2 informaloperational channel parser (BOMRFQ, WhatsApp,…]] - rationale - apps/api/tests/unit/test_bom_rfq_parser.py
- [[bom_rfq.py]] - code - apps/api/app/ingestion/bom_rfq.py
- [[canonical_payload_hash()]] - code - apps/api/app/ingestion/models.py
- [[freeze_json()]] - code - apps/api/app/ingestion/models.py
- [[ingest_signed_webhook()]] - code - apps/api/app/routers/onboarding.py
- [[parse_channel_message()]] - code - apps/api/app/ingestion/bom_rfq.py
- [[test_bom_rfq_parser.py]] - code - apps/api/tests/unit/test_bom_rfq_parser.py
- [[test_parse_bom_rfq_message_extracts_identifiers_parts_and_fire_flag()]] - code - apps/api/tests/unit/test_bom_rfq_parser.py
- [[test_parse_channel_message_handles_routine_rfq_and_rejects_empty()]] - code - apps/api/tests/unit/test_bom_rfq_parser.py
- [[thaw_json()]] - code - apps/api/app/ingestion/models.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_34
SORT file.name ASC
```

## Connections to other communities
- 14 edges to [[_COMMUNITY_Community 23]]
- 10 edges to [[_COMMUNITY_Community 64]]
- 9 edges to [[_COMMUNITY_Community 27]]
- 4 edges to [[_COMMUNITY_Community 35]]
- 4 edges to [[_COMMUNITY_Community 96]]
- 3 edges to [[_COMMUNITY_Community 15]]
- 3 edges to [[_COMMUNITY_Community 17]]
- 3 edges to [[_COMMUNITY_Community 40]]
- 3 edges to [[_COMMUNITY_Community 25]]
- 2 edges to [[_COMMUNITY_Community 45]]
- 2 edges to [[_COMMUNITY_Community 19]]
- 2 edges to [[_COMMUNITY_Community 4]]
- 1 edge to [[_COMMUNITY_Community 20]]
- 1 edge to [[_COMMUNITY_Community 21]]
- 1 edge to [[_COMMUNITY_Community 3]]
- 1 edge to [[_COMMUNITY_Community 29]]
- 1 edge to [[_COMMUNITY_Community 5]]
- 1 edge to [[_COMMUNITY_Community 10]]

## Top bridge nodes
- [[canonical_payload_hash()]] - degree 12, connects to 7 communities
- [[test_bom_rfq_parser.py]] - degree 15, connects to 6 communities
- [[thaw_json()]] - degree 18, connects to 5 communities
- [[dot-create()]] - degree 16, connects to 5 communities
- [[ingest_signed_webhook()]] - degree 11, connects to 5 communities