---
type: community
cohesion: 0.10
members: 21
---

# Community 53

**Cohesion:** 0.10 - loosely connected
**Members:** 21 nodes

## Members
- [[.live_endpoint_hint()_3]] - code - apps/api/app/ingestion/connectors.py
- [[.live_endpoint_hint()_2]] - code - apps/api/app/ingestion/connectors.py
- [[.live_endpoint_hint()_4]] - code - apps/api/app/ingestion/connectors.py
- [[.replay_records()_2]] - code - apps/api/app/ingestion/connectors.py
- [[.replay_records()_1]] - code - apps/api/app/ingestion/connectors.py
- [[.replay_records()_3]] - code - apps/api/app/ingestion/connectors.py
- [[.test_connector_since_filter_and_staleness_metadata()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[HubSpot CRM connector (replay + live v3 companies cursor pagination).]] - rationale - apps/api/app/ingestion/connectors.py
- [[HubSpotConnector]] - code - apps/api/app/ingestion/connectors.py
- [[Phase C3 RED tests live connector cursor persistence, 429 backoff, air-gap repl]] - rationale - apps/api/tests/unit/test_live_connectors.py
- [[Shared cursor pagination + Retry-After backoff helper for live connector sync.]] - rationale - apps/api/app/ingestion/connectors.py
- [[Tally Prime ERP  GST invoice connector (replay + live HTTP export adapter).]] - rationale - apps/api/app/ingestion/connectors.py
- [[TallyPrimeConnector]] - code - apps/api/app/ingestion/connectors.py
- [[Zoho CRM connector (replay + live Accounts API adapter).]] - rationale - apps/api/app/ingestion/connectors.py
- [[ZohoCrmConnector]] - code - apps/api/app/ingestion/connectors.py
- [[_LiveHttpMixin]] - code - apps/api/app/ingestion/connectors.py
- [[test_live_connectors.py]] - code - apps/api/tests/unit/test_live_connectors.py
- [[test_live_connectors_handle_cursor_pagination_and_429_backoff()]] - code - apps/api/tests/unit/test_live_connectors.py
- [[test_sync_connector_task_falls_back_to_replay_in_airgapped_and_persists_cursor()]] - code - apps/api/tests/unit/test_live_connectors.py
- [[test_tally_and_zoho_live_adapters_use_transport_and_block_airgapped()]] - code - apps/api/tests/unit/test_live_connectors.py
- [[test_zendesk_live_adapter_pagination_backoff_and_airgap_guard()]] - code - apps/api/tests/unit/test_live_connectors.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_53
SORT file.name ASC
```

## Connections to other communities
- 9 edges to [[_COMMUNITY_Community 52]]
- 9 edges to [[_COMMUNITY_Community 78]]
- 5 edges to [[_COMMUNITY_Community 22]]
- 4 edges to [[_COMMUNITY_Community 91]]
- 1 edge to [[_COMMUNITY_Community 24]]

## Top bridge nodes
- [[TallyPrimeConnector]] - degree 12, connects to 4 communities
- [[HubSpotConnector]] - degree 10, connects to 4 communities
- [[_LiveHttpMixin]] - degree 10, connects to 4 communities
- [[ZohoCrmConnector]] - degree 10, connects to 4 communities
- [[test_live_connectors.py]] - degree 6, connects to 1 community