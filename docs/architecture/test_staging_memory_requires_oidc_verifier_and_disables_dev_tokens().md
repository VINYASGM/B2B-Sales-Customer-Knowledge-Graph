---
source_file: "apps/api/tests/unit/test_stage3d_oidc_security_audit.py"
type: "code"
community: "Community 13"
location: "L17"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_13
---

# test_staging_memory_requires_oidc_verifier_and_disables_dev_tokens()

## Connections
- [[InMemoryGraphRepository]] - `calls` [INFERRED]
- [[MonkeyPatch_8]] - `references` [EXTRACTED]
- [[OIDCTokenVerifierAdapter]] - `indirect_call` [INFERRED]
- [[Staging with memory backend must use OIDC and expose no dev token endpoint.]] - `rationale_for` [EXTRACTED]
- [[create_app()]] - `calls` [INFERRED]
- [[test_stage3d_oidc_security_audit.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_13