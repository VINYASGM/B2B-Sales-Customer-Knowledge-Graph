---
source_file: "apps/api/tests/unit/test_stage2b_territory_auth.py"
type: "code"
community: "Community 13"
location: "L73"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_13
---

# _make_auth_client()

## Connections
- [[InMemoryGraphRepository]] - `references` [EXTRACTED]
- [[LocalOIDCDevStub]] - `references` [EXTRACTED]
- [[OIDCTokenVerifierAdapter]] - `calls` [INFERRED]
- [[Settings]] - `calls` [INFERRED]
- [[TestClient_5]] - `references` [EXTRACTED]
- [[create_app()]] - `calls` [INFERRED]
- [[test_stage2b_territory_auth.py]] - `contains` [EXTRACTED]
- [[test_unauthorized_stewardship_and_rest_territory_rejection()]] - `calls` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_13