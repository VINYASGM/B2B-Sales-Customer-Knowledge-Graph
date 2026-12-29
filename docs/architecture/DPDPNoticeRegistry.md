---
source_file: "apps/api/app/compliance/dpdp.py"
type: "code"
community: "Community 105"
location: "L76"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_105
---

# DPDPNoticeRegistry

## Connections
- [[.get_notice()]] - `method` [EXTRACTED]
- [[.list_notices()]] - `method` [EXTRACTED]
- [[.register_notice()]] - `method` [EXTRACTED]
- [[Manages versioned DPDP notices across English + all 22 scheduled Indian language]] - `rationale_for` [EXTRACTED]
- [[PostgresSuppressionStore]] - `uses` [INFERRED]
- [[UnifiedSuppressionStore]] - `uses` [INFERRED]
- [[_BodyTooLargeError]] - `uses` [INFERRED]
- [[_SecurityMiddleware]] - `uses` [INFERRED]
- [[create_app()]] - `calls` [INFERRED]
- [[dpdp.py]] - `contains` [EXTRACTED]
- [[test_dpdp_22_languages_90d_grievance_48h_erasure_and_minor_partition()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_105