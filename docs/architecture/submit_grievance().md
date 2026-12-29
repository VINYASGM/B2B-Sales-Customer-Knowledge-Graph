---
source_file: "apps/api/app/routers/compliance.py"
type: "code"
community: "Community 29"
location: "L156"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_29
---

# submit_grievance()

## Connections
- [[AuthContext]] - `uses` [INFERRED]
- [[PostgresDPDPStore]] - `uses` [INFERRED]
- [[Request_5]] - `references` [EXTRACTED]
- [[SubmitGrievanceRequest]] - `references` [EXTRACTED]
- [[_grievance_dict()]] - `calls` [EXTRACTED]
- [[compliance.py]] - `contains` [EXTRACTED]
- [[post_3]] - `references` [EXTRACTED]
- [[record_audit_event()]] - `calls` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_29