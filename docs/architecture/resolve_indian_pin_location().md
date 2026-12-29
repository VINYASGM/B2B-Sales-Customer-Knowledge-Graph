---
source_file: "apps/api/app/er/normalizer.py"
type: "code"
community: "Community 26"
location: "L723"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_26
---

# resolve_indian_pin_location()

## Connections
- [[.score_pair()]] - `calls` [INFERRED]
- [[PinLocationResult]] - `references` [EXTRACTED]
- [[Resolve an Indian 6-digit PIN to DistrictStatePostal Region with 1-digit typo]] - `rationale_for` [EXTRACTED]
- [[_account_districts()]] - `calls` [INFERRED]
- [[_build_pin_result()]] - `calls` [EXTRACTED]
- [[_city_matches_entry()]] - `calls` [EXTRACTED]
- [[_hamming_distance()]] - `calls` [EXTRACTED]
- [[_rank_accounts()]] - `calls` [INFERRED]
- [[normalizer.py]] - `contains` [EXTRACTED]
- [[test_invalid_or_multi_diff_pins_fail_closed()]] - `calls` [INFERRED]
- [[test_one_digit_typo_pin_repairs_with_penalty_and_warning()]] - `calls` [INFERRED]
- [[test_valid_indian_pins_resolve_deterministically()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_26