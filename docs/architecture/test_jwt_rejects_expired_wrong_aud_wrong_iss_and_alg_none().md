---
source_file: "apps/api/tests/unit/test_stage3d_oidc_security_audit.py"
type: "code"
community: "Community 115"
location: "L41"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_115
---

# test_jwt_rejects_expired_wrong_aud_wrong_iss_and_alg_none()

## Connections
- [[InMemoryGraphRepository]] - `calls` [INFERRED]
- [[LocalOIDCDevStub]] - `calls` [INFERRED]
- [[OIDCTokenVerifierAdapter]] - `calls` [INFERRED]
- [[Settings]] - `calls` [INFERRED]
- [[Verify exp, aud, iss, and alg=none rejection on LocalOIDCDevStub.]] - `rationale_for` [EXTRACTED]
- [[create_app()]] - `calls` [INFERRED]
- [[test_stage3d_oidc_security_audit.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_115