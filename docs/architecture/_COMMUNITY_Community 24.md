---
type: community
cohesion: 0.09
members: 30
---

# Community 24

**Cohesion:** 0.09 - loosely connected
**Members:** 30 nodes

## Members
- [[.__post_init__()]] - code - apps/api/app/ingestion/models.py
- [[.create()]] - code - apps/api/app/ingestion/models.py
- [[.test_ghost_erasure_batch_and_record_quarantine()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[.test_ghost_erasure_blocks_slow_baseline_poisoning_and_small_all_null_batch()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[.test_postgres_episode_repository_uses_on_conflict_without_commit()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[.test_raw_episode_is_immutable_and_hash_is_order_independent()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[.test_tombstone_blocks_reingestion_of_erased_contact()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[.to_db_params()]] - code - apps/api/app/ingestion/models.py
- [[Any_13]] - code
- [[ChannelKind]] - code
- [[ChannelKind_1]] - code
- [[Compute a deterministic SHA-256 hex digest over canonicalized JSON payload bytes]] - rationale - apps/api/app/ingestion/models.py
- [[Extract deterministic entities, BOM line items, and active-fire signals into a R]] - rationale - apps/api/app/ingestion/bom_rfq.py
- [[FR-H2 Deterministic informaloperational channel parser (BOMRFQ, WhatsApp Busi]] - rationale - apps/api/app/ingestion/bom_rfq.py
- [[Receive signed channel webhooks (HMAC-SHA256 + replay window, fail-closed).]] - rationale - apps/api/app/routers/onboarding.py
- [[Recursively convert JSON-compatible containers into immutable read-only structur]] - rationale - apps/api/app/ingestion/models.py
- [[Recursively convert frozen MappingProxyTypetuple structures back into plain dic]] - rationale - apps/api/app/ingestion/models.py
- [[Return parameter dict aligned with P1's `raw_episodes` table columns.]] - rationale - apps/api/app/ingestion/models.py
- [[TDD tests for FR-H2 informaloperational channel parser (BOMRFQ, WhatsApp, emai]] - rationale - apps/api/tests/unit/test_bom_rfq_parser.py
- [[TestIngestion]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[_verify_webhook_hmac()]] - code - apps/api/app/routers/onboarding.py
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
TABLE source_file, type FROM #community/Community_24
SORT file.name ASC
```

## Connections to other communities
- 9 edges to [[_COMMUNITY_Community 17]]
- 5 edges to [[_COMMUNITY_Community 22]]
- 5 edges to [[_COMMUNITY_Community 40]]
- 5 edges to [[_COMMUNITY_Community 71]]
- 4 edges to [[_COMMUNITY_Community 31]]
- 4 edges to [[_COMMUNITY_Community 87]]
- 2 edges to [[_COMMUNITY_Community 34]]
- 2 edges to [[_COMMUNITY_Community 15]]
- 1 edge to [[_COMMUNITY_Community 61]]
- 1 edge to [[_COMMUNITY_Community 13]]
- 1 edge to [[_COMMUNITY_Community 126]]
- 1 edge to [[_COMMUNITY_Community 53]]
- 1 edge to [[_COMMUNITY_Community 65]]

## Top bridge nodes
- [[.create()]] - degree 16, connects to 5 communities
- [[TestIngestion]] - degree 9, connects to 4 communities
- [[thaw_json()]] - degree 12, connects to 3 communities
- [[canonical_payload_hash()]] - degree 7, connects to 3 communities
- [[.test_ghost_erasure_batch_and_record_quarantine()]] - degree 6, connects to 3 communities