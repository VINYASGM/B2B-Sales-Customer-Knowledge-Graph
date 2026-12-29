---
source_file: "apps/api/app/compliance/dpdp.py"
type: "code"
community: "Community 29"
location: "L47"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_29
---

# ComplianceViolationError

## Connections
- [[.admit_to_b2b_graph()]] - `calls` [EXTRACTED]
- [[.execute_erasure()]] - `calls` [EXTRACTED]
- [[.execute_erasure()_1]] - `calls` [EXTRACTED]
- [[.register_notice()]] - `calls` [EXTRACTED]
- [[.register_notice()_1]] - `calls` [EXTRACTED]
- [[.store_isolated_minor_record()]] - `calls` [EXTRACTED]
- [[CreateSuppressionRequest]] - `uses` [INFERRED]
- [[DsrLookupRequest]] - `uses` [INFERRED]
- [[Exception]] - `inherits` [EXTRACTED]
- [[ExecuteErasureRequest]] - `uses` [INFERRED]
- [[PostgresSuppressionStore]] - `uses` [INFERRED]
- [[Raised when an operation violates DPDPGDPR invariants.]] - `rationale_for` [EXTRACTED]
- [[RegisterNoticeRequest]] - `uses` [INFERRED]
- [[ScheduleErasureRequest]] - `uses` [INFERRED]
- [[SubmitGrievanceRequest]] - `uses` [INFERRED]
- [[UnifiedSuppressionStore]] - `uses` [INFERRED]
- [[UpdateSourceHealthRequest]] - `uses` [INFERRED]
- [[_FakeErasureEngine]] - `uses` [INFERRED]
- [[_FakeResult_2]] - `uses` [INFERRED]
- [[_FakeTxConn]] - `uses` [INFERRED]
- [[_FakeTxCtx]] - `uses` [INFERRED]
- [[dpdp.py]] - `contains` [EXTRACTED]
- [[test_dpdp_22_languages_90d_grievance_48h_erasure_and_minor_partition()]] - `indirect_call` [INFERRED]
- [[test_postgres_dpdp_execute_erasure_rejects_mismatched_identifier()]] - `indirect_call` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_29