---
source_file: "apps/api/app/compliance/suppression.py"
type: "code"
community: "Community 44"
location: "L225"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_44
---

# PostgresSuppressionStore

## Connections
- [[.__init__()_2]] - `method` [EXTRACTED]
- [[._bind_tenant()_1]] - `method` [EXTRACTED]
- [[.add_tombstone()_1]] - `method` [EXTRACTED]
- [[.evaluate_pre_send_bounce_gate()_1]] - `method` [EXTRACTED]
- [[.execute_erasure()_1]] - `indirect_call` [INFERRED]
- [[.is_suppressed()_1]] - `method` [EXTRACTED]
- [[.is_tombstoned()_1]] - `method` [EXTRACTED]
- [[.list_suppressions()_1]] - `method` [EXTRACTED]
- [[.suppress()_1]] - `method` [EXTRACTED]
- [[ComplianceViolationError]] - `uses` [INFERRED]
- [[DPDPNoticeMetadata]] - `uses` [INFERRED]
- [[DPDPNoticeRegistry]] - `uses` [INFERRED]
- [[ErasureJob]] - `uses` [INFERRED]
- [[ErasureWorkflow]] - `uses` [INFERRED]
- [[GrievanceTicket]] - `uses` [INFERRED]
- [[GrievanceWorkflow]] - `uses` [INFERRED]
- [[MinorStudentPartitionGuard]] - `uses` [INFERRED]
- [[MinorStudentRecord]] - `uses` [INFERRED]
- [[PostgreSQL 17 RLS-scoped suppression and tombstone registry (00010006 schema).]] - `rationale_for` [EXTRACTED]
- [[PostgresDPDPStore]] - `uses` [INFERRED]
- [[_BodyTooLargeError]] - `uses` [INFERRED]
- [[_SecurityMiddleware]] - `uses` [INFERRED]
- [[create_app()]] - `calls` [INFERRED]
- [[suppression.py]] - `contains` [EXTRACTED]
- [[test_postgres_suppression_store_binds_rls_and_persists_entries()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_44