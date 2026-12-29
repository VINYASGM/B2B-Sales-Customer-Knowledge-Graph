---
source_file: "apps/api/app/ingestion/base.py"
type: "code"
community: "Community 22"
location: "L38"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_22
---

# BaseConnector

## Connections
- [[.__init__()_18]] - `method` [EXTRACTED]
- [[._fetch_live()]] - `method` [EXTRACTED]
- [[._filter_since()]] - `method` [EXTRACTED]
- [[._load_fixture_file()]] - `method` [EXTRACTED]
- [[.assert_network_allowed()]] - `method` [EXTRACTED]
- [[.build_episodes()]] - `method` [EXTRACTED]
- [[.fetch_raw_records()]] - `method` [EXTRACTED]
- [[.health()]] - `method` [EXTRACTED]
- [[.ingest_connector()]] - `references` [EXTRACTED]
- [[.ingest_episodes()]] - `references` [EXTRACTED]
- [[.live_endpoint_hint()]] - `method` [EXTRACTED]
- [[.normalize_source_id()]] - `method` [EXTRACTED]
- [[.record_sync_result()]] - `method` [EXTRACTED]
- [[.replay_records()]] - `method` [EXTRACTED]
- [[.test_all_required_replay_connectors_load_with_zero_network()]] - `indirect_call` [INFERRED]
- [[ABC]] - `inherits` [EXTRACTED]
- [[AirgappedViolationError]] - `uses` [INFERRED]
- [[ConnectorHealth]] - `uses` [INFERRED]
- [[CursorStore]] - `uses` [INFERRED]
- [[GemConnector]] - `uses` [INFERRED]
- [[GstnConnector]] - `uses` [INFERRED]
- [[HubSpotConnector]] - `uses` [INFERRED]
- [[InMemoryEpisodeStore]] - `uses` [INFERRED]
- [[IngestionPipeline]] - `uses` [INFERRED]
- [[PostgresCursorStore]] - `uses` [INFERRED]
- [[PostgresEpisodeRepository]] - `uses` [INFERRED]
- [[Probe42Connector]] - `uses` [INFERRED]
- [[RawEpisode]] - `uses` [INFERRED]
- [[TallyPrimeConnector]] - `uses` [INFERRED]
- [[ToflerConnector]] - `uses` [INFERRED]
- [[Typed pluggable connector base class adhering to ADR-0010 air-gap invariants.]] - `rationale_for` [EXTRACTED]
- [[ZendeskConnector]] - `uses` [INFERRED]
- [[ZohoCrmConnector]] - `uses` [INFERRED]
- [[_CursorLiveConnector]] - `uses` [INFERRED]
- [[_LiveHttpMixin]] - `uses` [INFERRED]
- [[base.py]] - `contains` [EXTRACTED]
- [[build_default_replay_connectors()]] - `references` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_22