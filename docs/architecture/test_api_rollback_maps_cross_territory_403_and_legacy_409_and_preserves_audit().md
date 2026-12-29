---
source_file: "apps/api/tests/unit/test_stage3b1_rollback_safety.py"
type: "code"
community: "Community 36"
location: "L142"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_36
---

# test_api_rollback_maps_cross_territory_403_and_legacy_409_and_preserves_audit()

## Connections
- [[dot-__init__()_7]] - `calls` [EXTRACTED]
- [[dot-__init__()_10]] - `calls` [EXTRACTED]
- [[dot-upsert_account()_1]] - `calls` [INFERRED]
- [[dot-upsert_match()_2]] - `calls` [INFERRED]
- [[AuthContext]] - `uses` [INFERRED]
- [[InMemoryAuditLogger]] - `uses` [INFERRED]
- [[InMemoryGraphRepository]] - `uses` [INFERRED]
- [[TokenVerifier]] - `uses` [INFERRED]
- [[_admin_auth()]] - `calls` [EXTRACTED]
- [[_make_account()]] - `calls` [EXTRACTED]
- [[_make_match()]] - `calls` [EXTRACTED]
- [[create_app()]] - `calls` [EXTRACTED]
- [[test_stage3b1_rollback_safety.py]] - `contains` [EXTRACTED]
- [[verify_bearer()_2]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_36