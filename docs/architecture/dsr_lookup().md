---
source_file: "apps/api/app/routers/compliance.py"
type: "code"
community: "Community 27"
location: "L331"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_27
---

# dsr_lookup()

## Connections
- [[AuthContext]] - `references` [EXTRACTED]
- [[DsrLookupRequest]] - `references` [EXTRACTED]
- [[PostgresDPDPStore]] - `indirect_call` [INFERRED]
- [[Request_4]] - `references` [EXTRACTED]
- [[compliance.py]] - `contains` [EXTRACTED]
- [[hash_identifier()]] - `calls` [INFERRED]
- [[record_audit_event()]] - `calls` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_27