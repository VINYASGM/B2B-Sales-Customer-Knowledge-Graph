---
source_file: "apps/api/tests/unit/test_phase6_stage1_rest_auth.py"
type: "code"
community: "Community 110"
location: "L14"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_110
---

# _make_auth_enforced_client()

## Connections
- [[InMemoryGraphRepository]] - `references` [EXTRACTED]
- [[LocalOIDCDevStub]] - `references` [EXTRACTED]
- [[OIDCTokenVerifierAdapter]] - `calls` [INFERRED]
- [[Settings]] - `calls` [INFERRED]
- [[TestClient_2]] - `references` [EXTRACTED]
- [[create_app()]] - `calls` [INFERRED]
- [[test_bearer_token_scopes_and_tenant_propagation()]] - `calls` [EXTRACTED]
- [[test_phase6_stage1_rest_auth.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_110