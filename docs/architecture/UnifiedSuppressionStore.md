---
source_file: "apps/api/app/compliance/suppression.py"
type: "code"
community: "Community 29"
location: "L80"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_29
---

# UnifiedSuppressionStore

## Connections
- [[.add_tombstone()]] - `method` [EXTRACTED]
- [[.evaluate_pre_send_bounce_gate()]] - `method` [EXTRACTED]
- [[.execute_erasure()]] - `references` [EXTRACTED]
- [[.is_suppressed()]] - `method` [EXTRACTED]
- [[.is_tombstoned()]] - `method` [EXTRACTED]
- [[.list_suppressions()]] - `method` [EXTRACTED]
- [[.suppress()]] - `method` [EXTRACTED]
- [[ComplianceViolationError]] - `uses` [INFERRED]
- [[DPDPNoticeMetadata]] - `uses` [INFERRED]
- [[DPDPNoticeRegistry]] - `uses` [INFERRED]
- [[ErasureJob]] - `uses` [INFERRED]
- [[ErasureWorkflow]] - `uses` [INFERRED]
- [[GrievanceTicket]] - `uses` [INFERRED]
- [[GrievanceWorkflow]] - `uses` [INFERRED]
- [[MinorStudentPartitionGuard]] - `uses` [INFERRED]
- [[MinorStudentRecord]] - `uses` [INFERRED]
- [[PostgresDPDPStore]] - `uses` [INFERRED]
- [[Single globally synchronized opt-out & tombstone registry across all outreach ch]] - `rationale_for` [EXTRACTED]
- [[_BodyTooLargeError]] - `uses` [INFERRED]
- [[_FakeErasureEngine]] - `uses` [INFERRED]
- [[_FakeResult_2]] - `uses` [INFERRED]
- [[_FakeTxConn]] - `uses` [INFERRED]
- [[_FakeTxCtx]] - `uses` [INFERRED]
- [[_SecurityMiddleware]] - `uses` [INFERRED]
- [[create_app()]] - `calls` [INFERRED]
- [[suppression.py]] - `contains` [EXTRACTED]
- [[test_dpdp_22_languages_90d_grievance_48h_erasure_and_minor_partition()]] - `calls` [INFERRED]
- [[test_lead_discovery_enforces_hard_bounce_gate_under_2_percent()]] - `calls` [INFERRED]
- [[test_postgres_dpdp_execute_erasure_purges_contacts_and_projections_atomically()]] - `calls` [INFERRED]
- [[test_postgres_dpdp_execute_erasure_rejects_mismatched_identifier()]] - `calls` [INFERRED]
- [[test_unified_suppression_tombstone_and_bounce_gate()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_29