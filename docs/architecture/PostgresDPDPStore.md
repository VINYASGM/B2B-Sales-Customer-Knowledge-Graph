---
source_file: "apps/api/app/compliance/dpdp.py"
type: "code"
community: "Community 42"
location: "L529"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_42
---

# PostgresDPDPStore

## Connections
- [[.__init__()_1]] - `method` [EXTRACTED]
- [[._bind_tenant()]] - `method` [EXTRACTED]
- [[.execute_erasure()_1]] - `method` [EXTRACTED]
- [[.find_personal_data_for_principal()]] - `method` [EXTRACTED]
- [[.list_erasures()]] - `method` [EXTRACTED]
- [[.list_grievances()]] - `method` [EXTRACTED]
- [[.list_notices()_1]] - `method` [EXTRACTED]
- [[.register_notice()_1]] - `method` [EXTRACTED]
- [[.resolve_grievance()]] - `method` [EXTRACTED]
- [[.schedule_erasure()_1]] - `method` [EXTRACTED]
- [[.submit_grievance()]] - `method` [EXTRACTED]
- [[CreateSuppressionRequest]] - `uses` [INFERRED]
- [[DsrLookupRequest]] - `uses` [INFERRED]
- [[ExecuteErasureRequest]] - `uses` [INFERRED]
- [[PostgreSQL 17 RLS-scoped store for DPDP notices, grievances, and erasure jobs.]] - `rationale_for` [EXTRACTED]
- [[PostgresSuppressionStore]] - `uses` [INFERRED]
- [[RegisterNoticeRequest]] - `uses` [INFERRED]
- [[ScheduleErasureRequest]] - `uses` [INFERRED]
- [[SubmitGrievanceRequest]] - `uses` [INFERRED]
- [[UnifiedSuppressionStore]] - `uses` [INFERRED]
- [[UpdateSourceHealthRequest]] - `uses` [INFERRED]
- [[_BodyTooLargeError]] - `uses` [INFERRED]
- [[_FakeErasureEngine]] - `uses` [INFERRED]
- [[_FakeResult_2]] - `uses` [INFERRED]
- [[_FakeTxConn]] - `uses` [INFERRED]
- [[_FakeTxCtx]] - `uses` [INFERRED]
- [[_SecurityMiddleware]] - `uses` [INFERRED]
- [[create_app()]] - `calls` [INFERRED]
- [[dpdp.py]] - `contains` [EXTRACTED]
- [[dsr_lookup()]] - `indirect_call` [INFERRED]
- [[execute_erasure()]] - `indirect_call` [INFERRED]
- [[list_erasures()]] - `indirect_call` [INFERRED]
- [[list_grievances()]] - `indirect_call` [INFERRED]
- [[list_notices()]] - `indirect_call` [INFERRED]
- [[register_notice()]] - `indirect_call` [INFERRED]
- [[resolve_grievance()]] - `indirect_call` [INFERRED]
- [[schedule_erasure()]] - `indirect_call` [INFERRED]
- [[submit_grievance()]] - `indirect_call` [INFERRED]
- [[test_postgres_dpdp_execute_erasure_purges_contacts_and_projections_atomically()]] - `calls` [INFERRED]
- [[test_postgres_dpdp_execute_erasure_rejects_mismatched_identifier()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_42