---
source_file: "apps/api/tests/unit/test_stage2d_prod_claims_and_draft_scope.py"
type: "code"
community: "Community 84"
location: "L52"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_84
---

# _setup_app()

## Connections
- [[AuthContext]] - `calls` [INFERRED]
- [[InMemoryGraphRepository]] - `references` [EXTRACTED]
- [[LocalOIDCDevStub]] - `references` [EXTRACTED]
- [[OIDCTokenVerifierAdapter]] - `calls` [INFERRED]
- [[Settings]] - `references` [EXTRACTED]
- [[TestClient_7]] - `references` [EXTRACTED]
- [[_make_account()_3]] - `calls` [EXTRACTED]
- [[create_app()]] - `calls` [INFERRED]
- [[test_draft_approval_requires_draft_role_and_territory()]] - `calls` [EXTRACTED]
- [[test_production_oidc_missing_empty_and_whitespace_territories_fail_closed()]] - `calls` [EXTRACTED]
- [[test_stage2d_prod_claims_and_draft_scope.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_84