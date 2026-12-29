---
source_file: "apps/api/app/compliance/dpdp.py"
type: "code"
community: "Community 42"
location: "L129"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_42
---

# GrievanceWorkflow

## Connections
- [[.list_for_tenant()]] - `method` [EXTRACTED]
- [[.list_overdue()]] - `method` [EXTRACTED]
- [[.resolve()]] - `method` [EXTRACTED]
- [[.submit()]] - `method` [EXTRACTED]
- [[Enforces DPDP 90-day maximum grievance redressal SLA.]] - `rationale_for` [EXTRACTED]
- [[PostgresSuppressionStore]] - `uses` [INFERRED]
- [[UnifiedSuppressionStore]] - `uses` [INFERRED]
- [[_BodyTooLargeError]] - `uses` [INFERRED]
- [[_SecurityMiddleware]] - `uses` [INFERRED]
- [[create_app()]] - `calls` [INFERRED]
- [[dpdp.py]] - `contains` [EXTRACTED]
- [[test_dpdp_22_languages_90d_grievance_48h_erasure_and_minor_partition()]] - `calls` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_42