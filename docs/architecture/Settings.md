---
source_file: "apps/api/app/core/config.py"
type: "code"
community: "Community 43"
location: "L28"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_43
---

# Settings

## Connections
- [[.__init__()_4]] - `references` [EXTRACTED]
- [[.__init__()_5]] - `references` [EXTRACTED]
- [[.__init__()_15]] - `references` [EXTRACTED]
- [[.__init__()_14]] - `references` [EXTRACTED]
- [[.__init__()_13]] - `references` [EXTRACTED]
- [[.validate_data_residency_and_security()]] - `references` [EXTRACTED]
- [[Application settings loaded from environment variables.]] - `rationale_for` [EXTRACTED]
- [[AuthenticatedPrincipal]] - `uses` [INFERRED]
- [[BaseSettings]] - `inherits` [EXTRACTED]
- [[LocalOIDCDevStub]] - `uses` [INFERRED]
- [[OIDCResourceServer]] - `uses` [INFERRED]
- [[OIDCTokenVerifierAdapter]] - `uses` [INFERRED]
- [[PolicyEvaluator]] - `uses` [INFERRED]
- [[PostgresAuditLogger]] - `uses` [INFERRED]
- [[PostgresGraphRepository]] - `uses` [INFERRED]
- [[RLSContext]] - `uses` [INFERRED]
- [[_auth_test_settings()]] - `references` [EXTRACTED]
- [[_make_auth_client()]] - `calls` [INFERRED]
- [[_make_auth_client()_1]] - `calls` [INFERRED]
- [[_make_auth_enforced_client()]] - `calls` [INFERRED]
- [[_make_auth_headers()]] - `calls` [INFERRED]
- [[_make_client()]] - `calls` [INFERRED]
- [[_setup()]] - `references` [EXTRACTED]
- [[_setup_app()]] - `references` [EXTRACTED]
- [[build_async_engine()]] - `references` [EXTRACTED]
- [[build_protected_resource_metadata()]] - `references` [EXTRACTED]
- [[config.py]] - `contains` [EXTRACTED]
- [[get_current_principal()]] - `references` [EXTRACTED]
- [[get_settings()]] - `references` [EXTRACTED]
- [[test_build_llm_router_from_settings_never_uses_stub_in_production()]] - `calls` [INFERRED]
- [[test_channel_message_endpoint_auth_validation_and_extraction()]] - `calls` [INFERRED]
- [[test_dev_stub_defaults_off()]] - `calls` [INFERRED]
- [[test_dpdp_production_blocks_notice_sent_at_override()]] - `calls` [INFERRED]
- [[test_env_example_is_production_keycloak_template_not_dev_stub_template()]] - `calls` [INFERRED]
- [[test_jwks_mode_rejects_hs256_algorithm_confusion()]] - `calls` [INFERRED]
- [[test_jwt_rejects_expired_wrong_aud_wrong_iss_and_alg_none()]] - `calls` [INFERRED]
- [[test_non_development_environments_reject_dev_stub()]] - `calls` [INFERRED]
- [[test_oidc_resource_server_allows_explicit_development_stub()]] - `calls` [INFERRED]
- [[test_oidc_resource_server_initializes_jwk_client_in_airgapped_mode_for_keycloak()]] - `calls` [INFERRED]
- [[test_oidc_resource_server_refuses_missing_verifier_when_stub_disabled()]] - `calls` [INFERRED]
- [[test_oidc_resource_server_rfc9728_rfc8707_and_sod()]] - `calls` [INFERRED]
- [[test_postgres_repo_default_init_skips_privileged_ddl()]] - `calls` [INFERRED]
- [[test_postgres_repo_explicit_ensure_schema_runs_ddl()]] - `calls` [INFERRED]
- [[test_production_accepts_valid_jwks_and_overridden_secrets()]] - `calls` [INFERRED]
- [[test_production_rejects_dev_stub_and_missing_jwks()]] - `calls` [INFERRED]
- [[test_production_rejects_placeholder_audit_hmac_secret()]] - `calls` [INFERRED]
- [[test_production_requires_jwks_even_when_airgapped()]] - `calls` [INFERRED]
- [[test_signals_analytics_endpoint_requires_auth_and_returns_camel_json()]] - `calls` [INFERRED]
- [[test_whitespace_endpoint_respects_auth_and_territory_scope()]] - `calls` [INFERRED]
- [[test_worker_runner_builds_procrastinate_app()]] - `calls` [INFERRED]
- [[test_writeback_endpoints_enforce_roles_tenant_and_preview_hash()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_43