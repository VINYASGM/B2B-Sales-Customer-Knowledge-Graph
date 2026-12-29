---
source_file: "apps/api/app/graph/postgres_repo.py"
type: "code"
community: "Community 13"
location: "L1416"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_13
---

# OIDCTokenVerifierAdapter

## Connections
- [[.__init__()_15]] - `method` [EXTRACTED]
- [[.verify_bearer()_2]] - `method` [EXTRACTED]
- [[AccountRecord_1]] - `uses` [INFERRED]
- [[AuditEvent_1]] - `uses` [INFERRED]
- [[AuditLogger]] - `uses` [INFERRED]
- [[AuthContext]] - `uses` [INFERRED]
- [[Bridges P3's TokenVerifier protocol to P1's OIDCResourceServer (JWKS  RFC 8707)]] - `rationale_for` [EXTRACTED]
- [[CustomEntityRecord]] - `uses` [INFERRED]
- [[EntityTypeDefinition]] - `uses` [INFERRED]
- [[EpistemicKind_1]] - `uses` [INFERRED]
- [[EvidenceInspectorBundle_1]] - `uses` [INFERRED]
- [[EvidenceReviewRecord_1]] - `uses` [INFERRED]
- [[FlaggedIssue]] - `uses` [INFERRED]
- [[GlobalGraphResponse_1]] - `uses` [INFERRED]
- [[OIDCResourceServer]] - `uses` [INFERRED]
- [[PossibleMatchCase]] - `uses` [INFERRED]
- [[PossibleMatchSide]] - `uses` [INFERRED]
- [[PublicProspectRecord]] - `uses` [INFERRED]
- [[RLSContext]] - `uses` [INFERRED]
- [[SemanticSearchHit]] - `uses` [INFERRED]
- [[Settings]] - `uses` [INFERRED]
- [[SignalItem]] - `uses` [INFERRED]
- [[SourceDocumentRecord_1]] - `uses` [INFERRED]
- [[SourceHealthEntry]] - `uses` [INFERRED]
- [[TeiEmbeddingClient]] - `uses` [INFERRED]
- [[_BodyTooLargeError]] - `uses` [INFERRED]
- [[_SecurityMiddleware]] - `uses` [INFERRED]
- [[_make_auth_client()]] - `calls` [INFERRED]
- [[_make_auth_client()_1]] - `calls` [INFERRED]
- [[_make_auth_enforced_client()]] - `calls` [INFERRED]
- [[_make_auth_headers()]] - `calls` [INFERRED]
- [[_make_client()]] - `calls` [INFERRED]
- [[_setup()]] - `calls` [INFERRED]
- [[_setup_app()]] - `calls` [INFERRED]
- [[create_app()]] - `calls` [INFERRED]
- [[postgres_repo.py]] - `contains` [EXTRACTED]
- [[test_channel_message_endpoint_auth_validation_and_extraction()]] - `calls` [INFERRED]
- [[test_create_app_auth_configuration_matrix()]] - `indirect_call` [INFERRED]
- [[test_jwt_rejects_expired_wrong_aud_wrong_iss_and_alg_none()]] - `calls` [INFERRED]
- [[test_semantic_search_endpoint_auth_validation_audit_and_tei_errors()]] - `calls` [INFERRED]
- [[test_signals_analytics_endpoint_requires_auth_and_returns_camel_json()]] - `calls` [INFERRED]
- [[test_staging_memory_requires_oidc_verifier_and_disables_dev_tokens()]] - `indirect_call` [INFERRED]
- [[test_steward_role_is_sufficient_without_privileged_scope_and_roles_propagate()]] - `calls` [INFERRED]
- [[test_whitespace_endpoint_respects_auth_and_territory_scope()]] - `calls` [INFERRED]
- [[test_writeback_endpoints_enforce_roles_tenant_and_preview_hash()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_13