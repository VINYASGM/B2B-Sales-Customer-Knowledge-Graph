---
source_file: "apps/api/app/routers/compliance.py"
type: "code"
community: "Community 27"
location: "L156"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_27
---

# submit_grievance()

## Connections
- [[AuthContext]] - `references` [EXTRACTED]
- [[PostgresDPDPStore]] - `indirect_call` [INFERRED]
- [[Request_4]] - `references` [EXTRACTED]
- [[SubmitGrievanceRequest]] - `references` [EXTRACTED]
- [[_grievance_dict()]] - `calls` [EXTRACTED]
- [[compliance.py]] - `contains` [EXTRACTED]
- [[record_audit_event()]] - `calls` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_27