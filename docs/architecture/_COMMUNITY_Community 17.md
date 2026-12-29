---
type: community
cohesion: 0.10
members: 42
---

# Community 17

**Cohesion:** 0.10 - loosely connected
**Members:** 42 nodes

## Members
- [[dot-__init__()_18]] - code - apps/api/app/core/auth.py
- [[dot-validate_data_residency_and_security()]] - code - apps/api/app/core/config.py
- [[dot-verify_bearer()_5]] - code - apps/api/app/core/auth.py
- [[Application settings loaded from environment variables.]] - rationale - apps/api/app/core/config.py
- [[BaseSettings]] - code
- [[HTTPAuthorizationCredentials]] - code
- [[MonkeyPatch_3]] - code
- [[OIDC  OAuth 2.1 Resource Server with JWKS verification and RFC 8707 audience…]] - rationale - apps/api/app/core/auth.py
- [[OIDCResourceServer]] - code - apps/api/app/core/auth.py
- [[Request]] - code
- [[Settings]] - code - apps/api/app/core/config.py
- [[Stage 3D OIDC Identity and Security Audit regression tests.]] - rationale - apps/api/tests/unit/test_stage3d_oidc_security_audit.py
- [[Staging with memory backend must use OIDC and expose no dev token endpoint.]] - rationale - apps/api/tests/unit/test_stage3d_oidc_security_audit.py
- [[Unit tests for Phase 8 Stage 2A production authentication fail-closed…]] - rationale - apps/api/tests/unit/test_phase8_prod_auth_config.py
- [[Unit tests for Phase 8 Stage 2D Stage 2B trusted JWKS URL validation.]] - rationale - apps/api/tests/unit/test_phase8_jwks_url.py
- [[Validate OIDC JWKS URL local-only in airgapped mode; HTTPS, localhost, or…]] - rationale - apps/api/app/core/auth.py
- [[When JWKS is configured (non-airgapped), HS256 tokens must be rejected (no…]] - rationale - apps/api/tests/unit/test_stage3d_oidc_security_audit.py
- [[_looks_like_placeholder_secret()]] - code - apps/api/app/core/config.py
- [[get_current_principal()]] - code - apps/api/app/core/auth.py
- [[model_validator_1]] - code
- [[parametrize]] - code
- [[parametrize_1]] - code
- [[pytest]] - concept
- [[test_dev_stub_defaults_off()]] - code - apps/api/tests/unit/test_phase8_prod_auth_config.py
- [[test_env_example_is_production_keycloak_template_not_dev_stub_template()]] - code - apps/api/tests/unit/test_phase10_deploy_auth_contract.py
- [[test_jwks_mode_rejects_hs256_algorithm_confusion()]] - code - apps/api/tests/unit/test_stage3d_oidc_security_audit.py
- [[test_non_development_environments_reject_dev_stub()]] - code - apps/api/tests/unit/test_phase8_prod_auth_config.py
- [[test_oidc_resource_server_allows_explicit_development_stub()]] - code - apps/api/tests/unit/test_phase8_jwks_url.py
- [[test_oidc_resource_server_initializes_jwk_client_in_airgapped_mode_for_keycloak()]] - code - apps/api/tests/unit/test_phase8_jwks_url.py
- [[test_oidc_resource_server_refuses_missing_verifier_when_stub_disabled()]] - code - apps/api/tests/unit/test_phase8_jwks_url.py
- [[test_oidc_resource_server_rfc9728_rfc8707_and_sod()]] - code - apps/api/tests/unit/test_compliance_and_rls.py
- [[test_phase8_jwks_url.py]] - code - apps/api/tests/unit/test_phase8_jwks_url.py
- [[test_phase8_prod_auth_config.py]] - code - apps/api/tests/unit/test_phase8_prod_auth_config.py
- [[test_production_accepts_valid_jwks_and_overridden_secrets()]] - code - apps/api/tests/unit/test_phase8_prod_auth_config.py
- [[test_production_rejects_dev_stub_and_missing_jwks()]] - code - apps/api/tests/unit/test_phase8_prod_auth_config.py
- [[test_production_rejects_placeholder_audit_hmac_secret()]] - code - apps/api/tests/unit/test_phase8_prod_auth_config.py
- [[test_production_requires_jwks_even_when_airgapped()]] - code - apps/api/tests/unit/test_phase8_prod_auth_config.py
- [[test_stage3d_oidc_security_audit.py]] - code - apps/api/tests/unit/test_stage3d_oidc_security_audit.py
- [[test_staging_memory_requires_oidc_verifier_and_disables_dev_tokens()]] - code - apps/api/tests/unit/test_stage3d_oidc_security_audit.py
- [[test_validate_jwks_url_accepts_trusted_urls()]] - code - apps/api/tests/unit/test_phase8_jwks_url.py
- [[test_validate_jwks_url_rejects_untrusted_or_malformed_urls()]] - code - apps/api/tests/unit/test_phase8_jwks_url.py
- [[validate_jwks_url()]] - code - apps/api/app/core/auth.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_17
SORT file.name ASC
```

## Connections to other communities
- 34 edges to [[_COMMUNITY_Community 15]]
- 18 edges to [[_COMMUNITY_Community 10]]
- 16 edges to [[_COMMUNITY_Community 36]]
- 9 edges to [[_COMMUNITY_Community 3]]
- 7 edges to [[_COMMUNITY_Community 11]]
- 7 edges to [[_COMMUNITY_Community 74]]
- 6 edges to [[_COMMUNITY_Community 1]]
- 6 edges to [[_COMMUNITY_Community 13]]
- 5 edges to [[_COMMUNITY_Community 52]]
- 5 edges to [[_COMMUNITY_Community 4]]
- 5 edges to [[_COMMUNITY_Community 21]]
- 5 edges to [[_COMMUNITY_Community 20]]
- 5 edges to [[_COMMUNITY_Community 42]]
- 4 edges to [[_COMMUNITY_Community 38]]
- 4 edges to [[_COMMUNITY_Community 5]]
- 3 edges to [[_COMMUNITY_Community 16]]
- 3 edges to [[_COMMUNITY_Community 34]]
- 2 edges to [[_COMMUNITY_Community 24]]
- 2 edges to [[_COMMUNITY_Community 51]]
- 1 edge to [[_COMMUNITY_Community 50]]
- 1 edge to [[_COMMUNITY_Community 56]]
- 1 edge to [[_COMMUNITY_Community 26]]
- 1 edge to [[_COMMUNITY_Community 6]]
- 1 edge to [[_COMMUNITY_Community 73]]

## Top bridge nodes
- [[pytest]] - degree 66, connects to 23 communities
- [[Settings]] - degree 70, connects to 12 communities
- [[test_stage3d_oidc_security_audit.py]] - degree 20, connects to 6 communities
- [[OIDCResourceServer]] - degree 15, connects to 4 communities
- [[test_oidc_resource_server_rfc9728_rfc8707_and_sod()]] - degree 14, connects to 4 communities