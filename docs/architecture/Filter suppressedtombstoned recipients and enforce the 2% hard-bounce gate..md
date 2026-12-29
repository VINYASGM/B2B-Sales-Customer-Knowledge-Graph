---
source_file: "apps/api/app/compliance/suppression.py"
type: "rationale"
community: "Community 29"
location: "L173"
tags:
  - graphify/rationale
  - graphify/EXTRACTED
  - community/Community_29
---

# Filter suppressed/tombstoned recipients and enforce the <2% hard-bounce gate.

## Connections
- [[.evaluate_pre_send_bounce_gate()]] - `rationale_for` [EXTRACTED]

#graphify/rationale #graphify/EXTRACTED #community/Community_29