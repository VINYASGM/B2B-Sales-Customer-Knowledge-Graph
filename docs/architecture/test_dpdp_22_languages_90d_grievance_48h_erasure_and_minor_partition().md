---
source_file: "apps/api/tests/unit/test_compliance_and_rls.py"
type: "code"
community: "Community 30"
location: "L214"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_30
---

# test_dpdp_22_languages_90d_grievance_48h_erasure_and_minor_partition()

## Connections
- [[dot-__init__()_34]] - `calls` [EXTRACTED]
- [[dot-admit_to_b2b_graph()]] - `calls` [INFERRED]
- [[dot-execute_erasure()_1]] - `calls` [INFERRED]
- [[dot-is_tombstoned()_2]] - `calls` [INFERRED]
- [[dot-list_overdue()]] - `calls` [INFERRED]
- [[dot-register_notice()_1]] - `calls` [INFERRED]
- [[dot-schedule_erasure()_1]] - `calls` [INFERRED]
- [[dot-store_isolated_minor_record()]] - `calls` [INFERRED]
- [[dot-submit()]] - `calls` [INFERRED]
- [[ComplianceViolationError]] - `uses` [INFERRED]
- [[DPDPNoticeRegistry]] - `calls` [EXTRACTED]
- [[ErasureWorkflow]] - `calls` [EXTRACTED]
- [[GrievanceWorkflow]] - `calls` [EXTRACTED]
- [[MinorStudentPartitionGuard]] - `uses` [INFERRED]
- [[UnifiedSuppressionStore]] - `calls` [EXTRACTED]
- [[classify_dpdp_basis()]] - `calls` [EXTRACTED]
- [[hash_identifier()]] - `calls` [EXTRACTED]
- [[pytest]] - `calls` [EXTRACTED]
- [[test_compliance_and_rls.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_30