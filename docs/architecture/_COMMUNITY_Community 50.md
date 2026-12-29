---
type: community
cohesion: 0.13
members: 22
---

# Community 50

**Cohesion:** 0.13 - loosely connected
**Members:** 22 nodes

## Members
- [[dot-__post_init__()]] - code - apps/api/app/ingestion/models.py
- [[dot-create()]] - code - apps/api/app/ingestion/models.py
- [[dot-insert_if_absent()_2]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-test_postgres_episode_repository_uses_on_conflict_without_commit()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_raw_episode_is_immutable_and_hash_is_order_independent()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-to_db_params()]] - code - apps/api/app/ingestion/models.py
- [[Any_20]] - code
- [[Async SQL repository for P1's `raw_episodes` table (uses active SQLAlchemy…]] - rationale - apps/api/app/ingestion/pipeline.py
- [[ChannelKind]] - code
- [[ChannelKind_1]] - code
- [[Extract deterministic entities, BOM line items, and active-fire signals into a…]] - rationale - apps/api/app/ingestion/bom_rfq.py
- [[PostgresEpisodeRepository]] - code - apps/api/app/ingestion/pipeline.py
- [[Receive signed channel webhooks (HMAC-SHA256 + replay window, fail-closed).]] - rationale - apps/api/app/routers/onboarding.py
- [[Recursively convert JSON-compatible containers into immutable read-only…]] - rationale - apps/api/app/ingestion/models.py
- [[Recursively convert frozen MappingProxyTypetuple structures back into plain…]] - rationale - apps/api/app/ingestion/models.py
- [[Return parameter dict aligned with P1's `raw_episodes` table columns.]] - rationale - apps/api/app/ingestion/models.py
- [[_verify_webhook_hmac()]] - code - apps/api/app/routers/onboarding.py
- [[freeze_json()]] - code - apps/api/app/ingestion/models.py
- [[ingest_signed_webhook()]] - code - apps/api/app/routers/onboarding.py
- [[parse_channel_message()]] - code - apps/api/app/ingestion/bom_rfq.py
- [[test_parse_bom_rfq_message_extracts_identifiers_parts_and_fire_flag()]] - code - apps/api/tests/unit/test_bom_rfq_parser.py
- [[thaw_json()]] - code - apps/api/app/ingestion/models.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_50
SORT file.name ASC
```

## Connections to other communities
- 10 edges to [[_COMMUNITY_Community 7]]
- 8 edges to [[_COMMUNITY_Community 24]]
- 8 edges to [[_COMMUNITY_Community 27]]
- 6 edges to [[_COMMUNITY_Community 10]]
- 5 edges to [[_COMMUNITY_Community 21]]
- 4 edges to [[_COMMUNITY_Community 42]]
- 4 edges to [[_COMMUNITY_Community 63]]
- 2 edges to [[_COMMUNITY_Community 43]]
- 1 edge to [[_COMMUNITY_Community 13]]
- 1 edge to [[_COMMUNITY_Community 12]]
- 1 edge to [[_COMMUNITY_Community 14]]
- 1 edge to [[_COMMUNITY_Community 51]]
- 1 edge to [[_COMMUNITY_Community 96]]
- 1 edge to [[_COMMUNITY_Community 60]]

## Top bridge nodes
- [[thaw_json()]] - degree 18, connects to 5 communities
- [[dot-create()]] - degree 16, connects to 5 communities
- [[parse_channel_message()]] - degree 13, connects to 5 communities
- [[ingest_signed_webhook()]] - degree 11, connects to 4 communities
- [[PostgresEpisodeRepository]] - degree 7, connects to 4 communities