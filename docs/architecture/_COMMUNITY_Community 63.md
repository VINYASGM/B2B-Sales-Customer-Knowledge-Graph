---
type: community
cohesion: 0.15
members: 17
---

# Community 63

**Cohesion:** 0.15 - loosely connected
**Members:** 17 nodes

## Members
- [[dot-__init__()_40]] - code - apps/api/app/ingestion/ghost_erasure.py
- [[dot-__init__()_41]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-__init__()_42]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-is_suppressed()_4]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-is_tombstoned()_3]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_all_required_replay_connectors_load_with_zero_network()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_base_connector_enforces_airgapped_mode_and_live_gate()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_connector_since_filter_and_staleness_metadata()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_ghost_erasure_batch_and_record_quarantine()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_ghost_erasure_blocks_slow_baseline_poisoning_and_small_all_null_batch()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_shadow_parser_csv_json_ndjson_bom_and_malformed_lines()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[dot-test_tombstone_blocks_reingestion_of_erased_contact()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Resolve AIRGAPPED_MODE failing closed to True when config is unavailable.…]] - rationale - apps/api/app/ingestion/base.py
- [[Test double matching P1's UnifiedSuppressionStore protocol.]] - rationale - apps/api/tests/unit/test_ingestion_and_er.py
- [[TestIngestion]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[_StubSuppressionChecker]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[resolve_airgapped_mode()]] - code - apps/api/app/ingestion/base.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_63
SORT file.name ASC
```

## Connections to other communities
- 7 edges to [[_COMMUNITY_Community 27]]
- 4 edges to [[_COMMUNITY_Community 41]]
- 4 edges to [[_COMMUNITY_Community 50]]
- 3 edges to [[_COMMUNITY_Community 43]]
- 3 edges to [[_COMMUNITY_Community 24]]
- 3 edges to [[_COMMUNITY_Community 19]]
- 3 edges to [[_COMMUNITY_Community 73]]
- 2 edges to [[_COMMUNITY_Community 21]]
- 1 edge to [[_COMMUNITY_Community 114]]
- 1 edge to [[_COMMUNITY_Community 17]]
- 1 edge to [[_COMMUNITY_Community 14]]
- 1 edge to [[_COMMUNITY_Community 51]]

## Top bridge nodes
- [[resolve_airgapped_mode()]] - degree 8, connects to 5 communities
- [[dot-__init__()_41]] - degree 10, connects to 4 communities
- [[dot-test_ghost_erasure_batch_and_record_quarantine()]] - degree 7, connects to 3 communities
- [[dot-test_ghost_erasure_blocks_slow_baseline_poisoning_and_small_all_null_batch()]] - degree 6, connects to 3 communities
- [[dot-test_tombstone_blocks_reingestion_of_erased_contact()]] - degree 6, connects to 3 communities