---
type: community
cohesion: 0.11
members: 31
---

# Community 22

**Cohesion:** 0.11 - loosely connected
**Members:** 31 nodes

## Members
- [[.__init__()_18]] - code - apps/api/app/ingestion/base.py
- [[._fetch_live()]] - code - apps/api/app/ingestion/base.py
- [[._filter_since()]] - code - apps/api/app/ingestion/base.py
- [[._load_fixture_file()]] - code - apps/api/app/ingestion/base.py
- [[.assert_network_allowed()]] - code - apps/api/app/ingestion/base.py
- [[.build_episodes()]] - code - apps/api/app/ingestion/base.py
- [[.fetch_raw_records()]] - code - apps/api/app/ingestion/base.py
- [[.live_endpoint_hint()]] - code - apps/api/app/ingestion/base.py
- [[.normalize_source_id()]] - code - apps/api/app/ingestion/base.py
- [[.replay_records()]] - code - apps/api/app/ingestion/base.py
- [[.test_all_required_replay_connectors_load_with_zero_network()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[.test_base_connector_enforces_airgapped_mode_and_live_gate()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[ABC]] - code
- [[Abstract BaseConnector enforcing AIRGAPPED_MODE=true and connector staleness met]] - rationale - apps/api/app/ingestion/base.py
- [[AirgappedViolationError]] - code - apps/api/app/ingestion/models.py
- [[Any_9]] - code
- [[BaseConnector]] - code - apps/api/app/ingestion/base.py
- [[ConnectorMode]] - code
- [[Convert raw connector dicts into immutable SHA-256 content-hashed RawEpisode obj]] - rationale - apps/api/app/ingestion/base.py
- [[Extract the natural source record identifier using connector candidate fields.]] - rationale - apps/api/app/ingestion/base.py
- [[Fail closed before any outbound HTTP call when AIRGAPPED_MODE=true or live is di]] - rationale - apps/api/app/ingestion/base.py
- [[Fetch raw source records using local replay by default; live requires explicit o]] - rationale - apps/api/app/ingestion/base.py
- [[Path_8]] - code
- [[Raised when outbound network access is attempted while AIRGAPPED_MODE=true.]] - rationale - apps/api/app/ingestion/models.py
- [[Resolve AIRGAPPED_MODE failing closed to True when config is unavailable.]] - rationale - apps/api/app/ingestion/base.py
- [[Return deterministic local fixture records (zero outbound HTTP).]] - rationale - apps/api/app/ingestion/base.py
- [[RuntimeError]] - code
- [[Typed pluggable connector base class adhering to ADR-0010 air-gap invariants.]] - rationale - apps/api/app/ingestion/base.py
- [[base.py]] - code - apps/api/app/ingestion/base.py
- [[datetime_2]] - code
- [[resolve_airgapped_mode()]] - code - apps/api/app/ingestion/base.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_22
SORT file.name ASC
```

## Connections to other communities
- 8 edges to [[_COMMUNITY_Community 71]]
- 8 edges to [[_COMMUNITY_Community 17]]
- 7 edges to [[_COMMUNITY_Community 52]]
- 5 edges to [[_COMMUNITY_Community 53]]
- 5 edges to [[_COMMUNITY_Community 24]]
- 1 edge to [[_COMMUNITY_Community 43]]
- 1 edge to [[_COMMUNITY_Community 124]]
- 1 edge to [[_COMMUNITY_Community 50]]
- 1 edge to [[_COMMUNITY_Community 78]]
- 1 edge to [[_COMMUNITY_Community 31]]

## Top bridge nodes
- [[BaseConnector]] - degree 37, connects to 7 communities
- [[.build_episodes()]] - degree 9, connects to 3 communities
- [[.test_all_required_replay_connectors_load_with_zero_network()]] - degree 4, connects to 3 communities
- [[._load_fixture_file()]] - degree 6, connects to 2 communities
- [[.test_base_connector_enforces_airgapped_mode_and_live_gate()]] - degree 4, connects to 2 communities