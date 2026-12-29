---
source_file: "apps/api/app/graph/postgres_repo.py"
type: "code"
community: "Community 15"
location: "L1146"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_15
---

# OIDCTokenVerifierAdapter

## Connections
- [[dot-__init__()_14]] - `method` [EXTRACTED]
- [[dot-verify_bearer()]] - `method` [EXTRACTED]
- [[AuthContext]] - `uses` [INFERRED]
- [[Bridges P3's TokenVerifier protocol to P1's OIDCResourceServer (JWKS  RFC…]] - `rationale_for` [EXTRACTED]
- [[OIDCResourceServer]] - `uses` [INFERRED]
- [[Settings]] - `uses` [INFERRED]
- [[_make_auth_client()]] - `uses` [INFERRED]
- [[_make_auth_client()_1]] - `uses` [INFERRED]
- [[_make_auth_enforced_client()]] - `uses` [INFERRED]
- [[_make_auth_headers()]] - `uses` [INFERRED]
- [[_make_client()]] - `uses` [INFERRED]
- [[_setup()]] - `uses` [INFERRED]
- [[_setup_app()]] - `uses` [INFERRED]
- [[create_app()]] - `uses` [INFERRED]
- [[main.py]] - `imports` [EXTRACTED]
- [[postgres_repo.py]] - `contains` [EXTRACTED]
- [[test_bom_rfq_parser.py]] - `imports` [EXTRACTED]
- [[test_channel_message_endpoint_auth_validation_and_extraction()]] - `uses` [INFERRED]
- [[test_create_app_auth_configuration_matrix()]] - `uses` [INFERRED]
- [[test_jwt_rejects_expired_wrong_aud_wrong_iss_and_alg_none()]] - `uses` [INFERRED]
- [[test_phase11_bitemporal_and_graph_api.py]] - `imports` [EXTRACTED]
- [[test_phase6_stage1_rest_auth.py]] - `imports` [EXTRACTED]
- [[test_phase7c_semantic_search.py]] - `imports` [EXTRACTED]
- [[test_phase9_role_scope_boundary.py]] - `imports` [EXTRACTED]
- [[test_semantic_search_endpoint_auth_validation_audit_and_tei_errors()]] - `uses` [INFERRED]
- [[test_signal_analytics.py]] - `imports` [EXTRACTED]
- [[test_signals_analytics_endpoint_requires_auth_and_returns_camel_json()]] - `uses` [INFERRED]
- [[test_stage2_tenant_context.py]] - `imports` [EXTRACTED]
- [[test_stage2b_territory_auth.py]] - `imports` [EXTRACTED]
- [[test_stage2c_final_auth.py]] - `imports` [EXTRACTED]
- [[test_stage2d_prod_claims_and_draft_scope.py]] - `imports` [EXTRACTED]
- [[test_stage3d_oidc_security_audit.py]] - `imports` [EXTRACTED]
- [[test_staging_memory_requires_oidc_verifier_and_disables_dev_tokens()]] - `uses` [INFERRED]
- [[test_steward_role_is_sufficient_without_privileged_scope_and_roles_propagate()]] - `uses` [INFERRED]
- [[test_whitespace_endpoint_respects_auth_and_territory_scope()]] - `uses` [INFERRED]
- [[test_whitespace_matrix.py]] - `imports` [EXTRACTED]
- [[test_writeback_endpoints_enforce_roles_tenant_and_preview_hash()]] - `uses` [INFERRED]
- [[test_writeback_gate.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/INFERRED #community/Community_15