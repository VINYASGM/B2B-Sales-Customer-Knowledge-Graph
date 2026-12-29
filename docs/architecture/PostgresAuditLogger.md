---
source_file: "apps/api/app/graph/postgres_repo.py"
type: "code"
community: "Community 13"
location: "L1330"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_13
---

# PostgresAuditLogger

## Connections
- [[.__init__()_14]] - `method` [EXTRACTED]
- [[.list_events()_1]] - `method` [EXTRACTED]
- [[.record()_1]] - `method` [EXTRACTED]
- [[AccountRecord_1]] - `uses` [INFERRED]
- [[AuditEvent_1]] - `uses` [INFERRED]
- [[AuditLogger]] - `uses` [INFERRED]
- [[AuthContext]] - `uses` [INFERRED]
- [[Bridges P3's AuditLogger protocol to P1's hash-chained security_audit_logs write]] - `rationale_for` [EXTRACTED]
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
- [[_TenantTokenVerifier]] - `uses` [INFERRED]
- [[create_app()]] - `calls` [INFERRED]
- [[postgres_repo.py]] - `contains` [EXTRACTED]
- [[test_postgres_audit_logger_tenant_isolation_and_empty_history_mocked()]] - `calls` [INFERRED]
- [[test_postgres_audit_logger_write_then_read_mocked()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_13