---
source_file: "apps/api/app/routers/compliance.py"
type: "code"
community: "Community 29"
location: "L105"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_29
---

# register_notice()

## Connections
- [[AuthContext]] - `uses` [INFERRED]
- [[ComplianceViolationError]] - `uses` [INFERRED]
- [[PostgresDPDPStore]] - `uses` [INFERRED]
- [[RegisterNoticeRequest]] - `references` [EXTRACTED]
- [[Request_5]] - `references` [EXTRACTED]
- [[_notice_dict()]] - `calls` [EXTRACTED]
- [[compliance.py]] - `contains` [EXTRACTED]
- [[post_3]] - `references` [EXTRACTED]
- [[record_audit_event()]] - `calls` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_29