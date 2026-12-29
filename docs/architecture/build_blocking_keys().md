---
source_file: "apps/api/app/er/blocking.py"
type: "code"
community: "Community 38"
location: "L272"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_38
---

# build_blocking_keys()

## Connections
- [[.is_hub_domain()]] - `calls` [EXTRACTED]
- [[.is_non_identifying_email()]] - `calls` [EXTRACTED]
- [[.is_shared_ip()]] - `calls` [EXTRACTED]
- [[.test_generic_webmail_and_shared_role_email_never_auto_merge()]] - `calls` [INFERRED]
- [[Compute typed deterministic & trigram blocking keys, excluding supernode hubs.]] - `rationale_for` [EXTRACTED]
- [[EntityRecord]] - `references` [EXTRACTED]
- [[SharedEmailBlacklist]] - `references` [EXTRACTED]
- [[SharedIpRegistry]] - `references` [EXTRACTED]
- [[_name_trigrams()]] - `calls` [EXTRACTED]
- [[blocking.py]] - `contains` [EXTRACTED]
- [[canonicalize_company_name()]] - `calls` [INFERRED]
- [[extract_email_domain()]] - `calls` [INFERRED]
- [[generate_candidate_pairs()]] - `calls` [EXTRACTED]
- [[normalize_address()]] - `calls` [INFERRED]
- [[normalize_email()]] - `calls` [INFERRED]
- [[normalize_indian_phone()]] - `calls` [INFERRED]
- [[normalize_indian_pin()]] - `calls` [INFERRED]
- [[normalize_ip()]] - `calls` [INFERRED]
- [[parse_cin()]] - `calls` [INFERRED]
- [[phonetic_company_key()]] - `calls` [INFERRED]
- [[test_phonetic_blocking_and_distinct_brand_false_merge_guard()]] - `calls` [INFERRED]
- [[validate_gstin()]] - `calls` [INFERRED]
- [[validate_pan()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_38