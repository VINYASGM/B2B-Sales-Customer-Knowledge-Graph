---
source_file: "apps/api/app/routers/compliance.py"
type: "code"
community: "Community 47"
location: "L92"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_47
---

# register_notice()

## Connections
- [[AuthContext]] - `uses` [INFERRED]
- [[ComplianceViolationError]] - `uses` [INFERRED]
- [[PostgresDPDPStore]] - `uses` [INFERRED]
- [[RegisterNoticeRequest]] - `references` [EXTRACTED]
- [[Request_2]] - `references` [EXTRACTED]
- [[_notice_dict()]] - `calls` [EXTRACTED]
- [[compliance.py]] - `contains` [EXTRACTED]
- [[post_1]] - `references` [EXTRACTED]
- [[record_audit_event()]] - `calls` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_47