---
source_file: "apps/api/app/graph/contracts.py"
type: "code"
community: "Community 13"
location: "L736"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_13
---

# FlaggedIssue

## Connections
- [[.create_flag()]] - `references` [EXTRACTED]
- [[.list_flags()]] - `references` [EXTRACTED]
- [[.resolve_flag()]] - `references` [EXTRACTED]
- [[AdjudicateRequest]] - `uses` [INFERRED]
- [[CamelModel]] - `inherits` [EXTRACTED]
- [[CreateFlagRequest]] - `uses` [INFERRED]
- [[CustomerIngestionSummary]] - `uses` [INFERRED]
- [[InMemoryGraphRepository]] - `uses` [INFERRED]
- [[NormalizedCustomerPreview]] - `uses` [INFERRED]
- [[OIDCTokenVerifierAdapter]] - `uses` [INFERRED]
- [[PostgresAuditLogger]] - `uses` [INFERRED]
- [[PostgresGraphRepository]] - `uses` [INFERRED]
- [[RecordValidationError]] - `uses` [INFERRED]
- [[WriteBackApproveRequest]] - `uses` [INFERRED]
- [[WriteBackExecuteRequest]] - `uses` [INFERRED]
- [[WriteBackPreviewRequest]] - `uses` [INFERRED]
- [[contracts.py]] - `contains` [EXTRACTED]
- [[create_flag()]] - `calls` [INFERRED]
- [[graph__init__.py]] - `imports` [EXTRACTED]
- [[ingest_customer_content()]] - `calls` [INFERRED]
- [[seed.py]] - `imports` [EXTRACTED]
- [[test_postgres_persistence_across_repo_restart()]] - `calls` [INFERRED]
- [[test_postgres_rls_two_tenant_isolation_all_runtime_tables()]] - `calls` [INFERRED]
- [[test_postgres_runtime_account_and_stewardship_territory_isolation()]] - `calls` [INFERRED]
- [[test_step1_contracts_camel_case_serialization_and_validation()]] - `calls` [INFERRED]
- [[test_unauthorized_stewardship_and_rest_territory_rejection()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_13