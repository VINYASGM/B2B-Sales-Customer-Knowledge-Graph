---
source_file: "apps/api/app/compliance/dpdp.py"
type: "code"
community: "Community 42"
location: "L117"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_42
---

# GrievanceTicket

## Connections
- [[.list_for_tenant()]] - `references` [EXTRACTED]
- [[.list_grievances()]] - `references` [EXTRACTED]
- [[.list_overdue()]] - `references` [EXTRACTED]
- [[.resolve()]] - `references` [EXTRACTED]
- [[.resolve_grievance()]] - `references` [EXTRACTED]
- [[.submit()]] - `references` [EXTRACTED]
- [[.submit_grievance()]] - `references` [EXTRACTED]
- [[CreateSuppressionRequest]] - `uses` [INFERRED]
- [[DsrLookupRequest]] - `uses` [INFERRED]
- [[ExecuteErasureRequest]] - `uses` [INFERRED]
- [[PostgresSuppressionStore]] - `uses` [INFERRED]
- [[RegisterNoticeRequest]] - `uses` [INFERRED]
- [[ScheduleErasureRequest]] - `uses` [INFERRED]
- [[SubmitGrievanceRequest]] - `uses` [INFERRED]
- [[UnifiedSuppressionStore]] - `uses` [INFERRED]
- [[UpdateSourceHealthRequest]] - `uses` [INFERRED]
- [[dpdp.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_42