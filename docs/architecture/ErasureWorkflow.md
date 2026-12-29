---
source_file: "apps/api/app/compliance/dpdp.py"
type: "code"
community: "Community 41"
location: "L398"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_41
---

# ErasureWorkflow

## Connections
- [[.execute_erasure()]] - `method` [EXTRACTED]
- [[.list_for_tenant()_1]] - `method` [EXTRACTED]
- [[.schedule_erasure()]] - `method` [EXTRACTED]
- [[Enforces 48-hour pre-erasure notice and writes hashed suppression tombstones on]] - `rationale_for` [EXTRACTED]
- [[PostgresSuppressionStore]] - `uses` [INFERRED]
- [[UnifiedSuppressionStore]] - `uses` [INFERRED]
- [[_BodyTooLargeError]] - `uses` [INFERRED]
- [[_SecurityMiddleware]] - `uses` [INFERRED]
- [[create_app()]] - `calls` [INFERRED]
- [[dpdp.py]] - `contains` [EXTRACTED]
- [[test_dpdp_22_languages_90d_grievance_48h_erasure_and_minor_partition()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_41