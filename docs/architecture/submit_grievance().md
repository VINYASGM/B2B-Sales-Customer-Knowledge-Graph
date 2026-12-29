---
source_file: "apps/api/app/routers/compliance.py"
type: "code"
community: "Community 47"
location: "L143"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_47
---

# submit_grievance()

## Connections
- [[AuthContext]] - `uses` [INFERRED]
- [[PostgresDPDPStore]] - `uses` [INFERRED]
- [[Request_2]] - `references` [EXTRACTED]
- [[SubmitGrievanceRequest]] - `references` [EXTRACTED]
- [[_grievance_dict()]] - `calls` [EXTRACTED]
- [[compliance.py]] - `contains` [EXTRACTED]
- [[post_1]] - `references` [EXTRACTED]
- [[record_audit_event()]] - `calls` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_47