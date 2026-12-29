---
type: community
cohesion: 0.13
members: 27
---

# Community 40

**Cohesion:** 0.13 - loosely connected
**Members:** 27 nodes

## Members
- [[dot-__init__()_31]] - code - apps/api/app/ingestion/base.py
- [[dot-_fetch_live()]] - code - apps/api/app/ingestion/base.py
- [[dot-_filter_since()]] - code - apps/api/app/ingestion/base.py
- [[dot-_load_fixture_file()]] - code - apps/api/app/ingestion/base.py
- [[dot-assert_network_allowed()]] - code - apps/api/app/ingestion/base.py
- [[dot-build_episodes()]] - code - apps/api/app/ingestion/base.py
- [[dot-fetch_raw_records()]] - code - apps/api/app/ingestion/base.py
- [[dot-health()]] - code - apps/api/app/ingestion/base.py
- [[dot-ingest_connector()]] - code - apps/api/app/ingestion/pipeline.py
- [[dot-live_endpoint_hint()]] - code - apps/api/app/ingestion/base.py
- [[dot-normalize_source_id()]] - code - apps/api/app/ingestion/base.py
- [[dot-replay_records()]] - code - apps/api/app/ingestion/base.py
- [[AirgappedViolationError]] - code - apps/api/app/ingestion/models.py
- [[Any_18]] - code
- [[BaseConnector]] - code - apps/api/app/ingestion/base.py
- [[ConnectorMode]] - code
- [[Convert raw connector dicts into immutable SHA-256 content-hashed RawEpisode…]] - rationale - apps/api/app/ingestion/base.py
- [[Extract the natural source record identifier using connector candidate fields.]] - rationale - apps/api/app/ingestion/base.py
- [[Fail closed before any outbound HTTP call when AIRGAPPED_MODE=true or live is…]] - rationale - apps/api/app/ingestion/base.py
- [[Fetch raw source records using local replay by default; live requires explicit…]] - rationale - apps/api/app/ingestion/base.py
- [[Path_8]] - code
- [[Raised when outbound network access is attempted while AIRGAPPED_MODE=true.]] - rationale - apps/api/app/ingestion/models.py
- [[Return current connector staleness and sync health metadata.]] - rationale - apps/api/app/ingestion/base.py
- [[Return deterministic local fixture records (zero outbound HTTP).]] - rationale - apps/api/app/ingestion/base.py
- [[RuntimeError_1]] - code
- [[Typed pluggable connector base class adhering to ADR-0010 air-gap invariants.]] - rationale - apps/api/app/ingestion/base.py
- [[datetime_6]] - code

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_40
SORT file.name ASC
```

## Connections to other communities
- 15 edges to [[_COMMUNITY_Community 27]]
- 6 edges to [[_COMMUNITY_Community 25]]
- 6 edges to [[_COMMUNITY_Community 6]]
- 4 edges to [[_COMMUNITY_Community 23]]
- 3 edges to [[_COMMUNITY_Community 34]]
- 2 edges to [[_COMMUNITY_Community 45]]
- 1 edge to [[_COMMUNITY_Community 96]]
- 1 edge to [[_COMMUNITY_Community 35]]

## Top bridge nodes
- [[BaseConnector]] - degree 31, connects to 5 communities
- [[AirgappedViolationError]] - degree 8, connects to 4 communities
- [[dot-build_episodes()]] - degree 10, connects to 3 communities
- [[dot-ingest_connector()]] - degree 8, connects to 2 communities
- [[dot-_load_fixture_file()]] - degree 6, connects to 2 communities