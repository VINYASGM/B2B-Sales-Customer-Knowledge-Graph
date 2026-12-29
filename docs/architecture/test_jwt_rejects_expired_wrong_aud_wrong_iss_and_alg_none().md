---
source_file: "apps/api/tests/unit/test_stage3d_oidc_security_audit.py"
type: "code"
community: "Community 10"
location: "L41"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_10
---

# test_jwt_rejects_expired_wrong_aud_wrong_iss_and_alg_none()

## Connections
- [[dot-__init__()_7]] - `calls` [EXTRACTED]
- [[dot-__init__()_2]] - `calls` [EXTRACTED]
- [[dot-__init__()_1]] - `calls` [EXTRACTED]
- [[dot-issue_token()]] - `calls` [INFERRED]
- [[InMemoryGraphRepository]] - `uses` [INFERRED]
- [[LocalOIDCDevStub]] - `uses` [INFERRED]
- [[OIDCTokenVerifierAdapter]] - `uses` [INFERRED]
- [[Settings]] - `calls` [EXTRACTED]
- [[Verify exp, aud, iss, and alg=none rejection on LocalOIDCDevStub.]] - `rationale_for` [EXTRACTED]
- [[create_app()]] - `calls` [EXTRACTED]
- [[test_stage3d_oidc_security_audit.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_10