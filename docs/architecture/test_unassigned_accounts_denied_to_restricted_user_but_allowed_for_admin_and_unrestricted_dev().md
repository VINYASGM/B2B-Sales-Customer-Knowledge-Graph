---
source_file: "apps/api/tests/unit/test_stage2c_final_auth.py"
type: "code"
community: "Community 20"
location: "L109"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_20
---

# test_unassigned_accounts_denied_to_restricted_user_but_allowed_for_admin_and_unrestricted_dev()

## Connections
- [[dot-__init__()_19]] - `calls` [EXTRACTED]
- [[dot-get_account()_1]] - `calls` [INFERRED]
- [[dot-list_accounts()_1]] - `calls` [INFERRED]
- [[dot-upsert_account()_1]] - `calls` [INFERRED]
- [[AuthContext]] - `calls` [EXTRACTED]
- [[InMemoryGraphRepository]] - `uses` [INFERRED]
- [[_is_account_allowed()]] - `calls` [EXTRACTED]
- [[_make_account()_2]] - `calls` [EXTRACTED]
- [[test_stage2c_final_auth.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_20