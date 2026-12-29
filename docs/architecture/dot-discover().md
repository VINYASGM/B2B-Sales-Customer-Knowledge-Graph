---
source_file: "apps/api/app/workflows/lead_discovery.py"
type: "code"
community: "Community 20"
location: "L276"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_20
---

# .discover()

## Connections
- [[AccountRecord_1]] - `references` [EXTRACTED]
- [[DiscoveryCandidate]] - `calls` [EXTRACTED]
- [[LeadDiscoveryResult]] - `calls` [EXTRACTED]
- [[LeadDiscoveryWorkflow]] - `method` [EXTRACTED]
- [[_handle_tool_call()]] - `calls` [INFERRED]
- [[is_contact_eligible()]] - `calls` [EXTRACTED]
- [[test_lead_discovery_enforces_hard_bounce_gate_under_2_percent()]] - `calls` [INFERRED]
- [[test_step9_lead_discovery_dpdp_suppression_minor_exclusion_and_epistemic_labels()]] - `calls` [INFERRED]

#graphify/code #graphify/EXTRACTED #community/Community_20