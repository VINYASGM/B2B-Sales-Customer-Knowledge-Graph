---
source_file: "apps/api/app/routers/compliance.py"
type: "code"
community: "Community 27"
location: "L241"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_27
---

# schedule_erasure()

## Connections
- [[AuthContext]] - `references` [EXTRACTED]
- [[PostgresDPDPStore]] - `indirect_call` [INFERRED]
- [[Request_4]] - `references` [EXTRACTED]
- [[ScheduleErasureRequest]] - `references` [EXTRACTED]
- [[_erasure_dict()]] - `calls` [EXTRACTED]
- [[compliance.py]] - `contains` [EXTRACTED]
- [[get_settings()]] - `calls` [INFERRED]
- [[record_audit_event()]] - `calls` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_27