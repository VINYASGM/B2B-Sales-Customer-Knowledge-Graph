---
source_file: "apps/api/tests/unit/test_stage3d_oidc_security_audit.py"
type: "code"
community: "Community 17"
location: "L128"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_17
---

# test_jwks_mode_rejects_hs256_algorithm_confusion()

## Connections
- [[dot-__init__()_18]] - `calls` [EXTRACTED]
- [[dot-verify_bearer()_5]] - `calls` [INFERRED]
- [[MonkeyPatch_3]] - `references` [EXTRACTED]
- [[OIDCResourceServer]] - `uses` [INFERRED]
- [[Settings]] - `calls` [EXTRACTED]
- [[When JWKS is configured (non-airgapped), HS256 tokens must be rejected (no…]] - `rationale_for` [EXTRACTED]
- [[test_stage3d_oidc_security_audit.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_17