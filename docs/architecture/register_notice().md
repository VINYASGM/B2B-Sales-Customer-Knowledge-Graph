---
source_file: "apps/api/app/routers/compliance.py"
type: "code"
community: "Community 27"
location: "L105"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_27
---

# register_notice()

## Connections
- [[AuthContext]] - `references` [EXTRACTED]
- [[PostgresDPDPStore]] - `indirect_call` [INFERRED]
- [[RegisterNoticeRequest]] - `references` [EXTRACTED]
- [[Request_4]] - `references` [EXTRACTED]
- [[_notice_dict()]] - `calls` [EXTRACTED]
- [[compliance.py]] - `contains` [EXTRACTED]
- [[record_audit_event()]] - `calls` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_27