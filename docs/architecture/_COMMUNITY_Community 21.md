---
type: community
cohesion: 0.10
members: 38
---

# Community 21

**Cohesion:** 0.10 - loosely connected
**Members:** 38 nodes

## Members
- [[dot-__init__()_21]] - code - apps/api/app/ingestion/base.py
- [[dot-_fetch_live()_1]] - code - apps/api/app/ingestion/base.py
- [[dot-_filter_since()]] - code - apps/api/app/ingestion/base.py
- [[dot-_load_fixture_file()]] - code - apps/api/app/ingestion/base.py
- [[dot-age_hours()]] - code - apps/api/app/ingestion/models.py
- [[dot-assert_network_allowed()]] - code - apps/api/app/ingestion/base.py
- [[dot-build_episodes()]] - code - apps/api/app/ingestion/base.py
- [[dot-fetch_raw_records()]] - code - apps/api/app/ingestion/base.py
- [[dot-get_connector_health()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-health()]] - code - apps/api/app/ingestion/base.py
- [[dot-is_stale()]] - code - apps/api/app/ingestion/models.py
- [[dot-live_endpoint_hint()_1]] - code - apps/api/app/ingestion/base.py
- [[dot-normalize_source_id()]] - code - apps/api/app/ingestion/base.py
- [[dot-record_sync_result()]] - code - apps/api/app/ingestion/base.py
- [[dot-replay_records()_1]] - code - apps/api/app/ingestion/base.py
- [[ABC]] - code
- [[Abstract BaseConnector enforcing AIRGAPPED_MODE=true and connector staleness…]] - rationale - apps/api/app/ingestion/base.py
- [[AirgappedViolationError]] - code - apps/api/app/ingestion/models.py
- [[Any_8]] - code
- [[BaseConnector]] - code - apps/api/app/ingestion/base.py
- [[ConnectorHealth]] - code - apps/api/app/ingestion/models.py
- [[ConnectorMode]] - code
- [[Convert raw connector dicts into immutable SHA-256 content-hashed RawEpisode…]] - rationale - apps/api/app/ingestion/base.py
- [[Extract the natural source record identifier using connector candidate fields.]] - rationale - apps/api/app/ingestion/base.py
- [[Fail closed before any outbound HTTP call when AIRGAPPED_MODE=true or live is…]] - rationale - apps/api/app/ingestion/base.py
- [[Fetch raw source records using local replay by default; live requires explicit…]] - rationale - apps/api/app/ingestion/base.py
- [[Path_5]] - code
- [[Raised when outbound network access is attempted while AIRGAPPED_MODE=true.]] - rationale - apps/api/app/ingestion/models.py
- [[Return a timezone-aware UTC datetime.]] - rationale - apps/api/app/ingestion/models.py
- [[Return current connector staleness and sync health metadata.]] - rationale - apps/api/app/ingestion/base.py
- [[Return deterministic local fixture records (zero outbound HTTP).]] - rationale - apps/api/app/ingestion/base.py
- [[RuntimeError]] - code
- [[Typed pluggable connector base class adhering to ADR-0010 air-gap invariants.]] - rationale - apps/api/app/ingestion/base.py
- [[Visible connector freshness and operational health metadata.]] - rationale - apps/api/app/ingestion/models.py
- [[base.py]] - code - apps/api/app/ingestion/base.py
- [[datetime_1]] - code
- [[datetime_2]] - code
- [[ensure_utc()]] - code - apps/api/app/ingestion/models.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_21
SORT file.name ASC
```

## Connections to other communities
- 13 edges to [[_COMMUNITY_Community 27]]
- 10 edges to [[_COMMUNITY_Community 24]]
- 10 edges to [[_COMMUNITY_Community 42]]
- 5 edges to [[_COMMUNITY_Community 50]]
- 3 edges to [[_COMMUNITY_Community 54]]
- 2 edges to [[_COMMUNITY_Community 88]]
- 2 edges to [[_COMMUNITY_Community 43]]
- 2 edges to [[_COMMUNITY_Community 41]]
- 2 edges to [[_COMMUNITY_Community 63]]
- 2 edges to [[_COMMUNITY_Community 51]]
- 1 edge to [[_COMMUNITY_Community 124]]
- 1 edge to [[_COMMUNITY_Community 40]]
- 1 edge to [[_COMMUNITY_Community 73]]
- 1 edge to [[_COMMUNITY_Community 17]]
- 1 edge to [[_COMMUNITY_Community 33]]

## Top bridge nodes
- [[BaseConnector]] - degree 31, connects to 9 communities
- [[base.py]] - degree 21, connects to 9 communities
- [[ensure_utc()]] - degree 16, connects to 5 communities
- [[ConnectorHealth]] - degree 14, connects to 3 communities
- [[dot-build_episodes()]] - degree 10, connects to 3 communities