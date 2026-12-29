---
source_file: "apps/api/tests/unit/test_stage2_tenant_context.py"
type: "code"
community: "Community 13"
location: "L19"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_13
---

# _make_client()

## Connections
- [[InMemoryGraphRepository]] - `references` [EXTRACTED]
- [[LocalOIDCDevStub]] - `references` [EXTRACTED]
- [[OIDCTokenVerifierAdapter]] - `calls` [INFERRED]
- [[Settings]] - `calls` [INFERRED]
- [[TestClient_4]] - `references` [EXTRACTED]
- [[create_app()]] - `calls` [INFERRED]
- [[test_rest_mutations_propagate_authenticated_tenant_and_isolate_tenants()]] - `calls` [EXTRACTED]
- [[test_stage2_tenant_context.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_13