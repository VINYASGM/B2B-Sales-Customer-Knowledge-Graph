---
source_file: "apps/api/app/ingestion/connectors.py"
type: "code"
community: "Community 50"
location: "L602"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_50
---

# PostgresCursorStore

## Connections
- [[.__init__()_24]] - `method` [EXTRACTED]
- [[._bind_tenant()_3]] - `method` [EXTRACTED]
- [[.get_cursor()_1]] - `method` [EXTRACTED]
- [[.list_cursors()]] - `method` [EXTRACTED]
- [[.save_cursor()_1]] - `method` [EXTRACTED]
- [[BaseConnector]] - `uses` [INFERRED]
- [[CreateSuppressionRequest]] - `uses` [INFERRED]
- [[DsrLookupRequest]] - `uses` [INFERRED]
- [[ExecuteErasureRequest]] - `uses` [INFERRED]
- [[PostgreSQL 17 RLS-scoped cursor store backed by connector_sync_cursors (migratio]] - `rationale_for` [EXTRACTED]
- [[RegisterNoticeRequest]] - `uses` [INFERRED]
- [[ScheduleErasureRequest]] - `uses` [INFERRED]
- [[SubmitGrievanceRequest]] - `uses` [INFERRED]
- [[UpdateSourceHealthRequest]] - `uses` [INFERRED]
- [[_FakeEngine]] - `uses` [INFERRED]
- [[_FakeResult_1]] - `uses` [INFERRED]
- [[connectors.py]] - `contains` [EXTRACTED]
- [[create_worker_app()]] - `calls` [INFERRED]
- [[list_connectors()]] - `calls` [INFERRED]
- [[test_postgres_cursor_store_binds_tenant_and_persists()]] - `calls` [INFERRED]
- [[test_sync_connector_uses_cursor_store_and_skips_already_synced_records()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_50