---
source_file: "apps/api/app/workflows/lead_discovery.py"
type: "code"
community: "Community 20"
location: "L131"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_20
---

# discover_public_lookalikes()

## Connections
- [[AccountRecord_1]] - `uses` [INFERRED]
- [[LookalikeEvidenceItem_1]] - `calls` [EXTRACTED]
- [[LookalikeLeadCandidate_1]] - `calls` [EXTRACTED]
- [[PublicLeadDiscoveryResult_1]] - `calls` [EXTRACTED]
- [[PublicProspectRecord]] - `uses` [INFERRED]
- [[Rank never-ordered public-record companies resembling existing customers.]] - `rationale_for` [EXTRACTED]
- [[_account_categories()]] - `calls` [EXTRACTED]
- [[_account_hsn_prefixes()]] - `calls` [EXTRACTED]
- [[_handle_tool_call()]] - `calls` [EXTRACTED]
- [[_jaccard()]] - `calls` [EXTRACTED]
- [[_tokens()]] - `calls` [EXTRACTED]
- [[canonicalize_company_name()]] - `calls` [EXTRACTED]
- [[discover_public_leads()]] - `calls` [EXTRACTED]
- [[lead_discovery.py]] - `contains` [EXTRACTED]
- [[leads.py]] - `imports` [EXTRACTED]
- [[server.py]] - `imports` [EXTRACTED]
- [[test_phase12_workflows.py]] - `imports` [EXTRACTED]
- [[test_public_lead_discovery_excludes_existing_and_ordered()]] - `calls` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_20