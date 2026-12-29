---
source_file: "apps/api/app/ingestion/shadow_parser.py"
type: "rationale"
community: "Community 35"
location: "L77"
tags:
  - graphify/rationale
  - graphify/EXTRACTED
  - community/Community_35
---

# Reject NaN/Infinity/-Infinity because PostgreSQL JSONB strictly forbids them.

## Connections
- [[_reject_non_standard_json_constant()]] - `rationale_for` [EXTRACTED]

#graphify/rationale #graphify/EXTRACTED #community/Community_35