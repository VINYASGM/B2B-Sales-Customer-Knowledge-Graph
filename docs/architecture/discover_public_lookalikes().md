---
source_file: "apps/api/app/workflows/lead_discovery.py"
type: "code"
community: "Community 8"
location: "L133"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_8
---

# discover_public_lookalikes()

## Connections
- [[AccountRecord_10]] - `references` [EXTRACTED]
- [[LookalikeEvidenceItem]] - `calls` [EXTRACTED]
- [[LookalikeLeadCandidate]] - `calls` [EXTRACTED]
- [[PublicLeadDiscoveryResult]] - `references` [EXTRACTED]
- [[PublicProspectRecord]] - `references` [EXTRACTED]
- [[Rank never-ordered public-record companies resembling existing customers.]] - `rationale_for` [EXTRACTED]
- [[_account_categories()]] - `calls` [EXTRACTED]
- [[_account_hsn_prefixes()]] - `calls` [EXTRACTED]
- [[_handle_tool_call()]] - `calls` [INFERRED]
- [[_jaccard()]] - `calls` [EXTRACTED]
- [[_tokens()]] - `calls` [EXTRACTED]
- [[canonicalize_company_name()]] - `calls` [INFERRED]
- [[discover_public_leads()]] - `calls` [INFERRED]
- [[explain_lookalike()]] - `calls` [INFERRED]
- [[lead_discovery.py]] - `contains` [EXTRACTED]
- [[test_ai_inference_claims_lookalikes_and_coach_expose_plain_english_explanations()]] - `calls` [INFERRED]
- [[test_public_lead_discovery_excludes_existing_and_ordered()]] - `calls` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_8