---
type: community
cohesion: 0.13
members: 27
---

# Community 38

**Cohesion:** 0.13 - loosely connected
**Members:** 27 nodes

## Members
- [[dot-__init__()_29]] - code - apps/api/app/core/audit.py
- [[dot-append()]] - code - apps/api/app/core/audit.py
- [[dot-verify_chain()]] - code - apps/api/app/core/audit.py
- [[dot-write_event()]] - code - apps/api/app/core/audit.py
- [[Any_14]] - code
- [[AsyncSession_1]] - code
- [[AuditEvent_2]] - code - apps/api/app/core/audit.py
- [[AuditLogger_1]] - code - apps/api/app/core/audit.py
- [[Compute SHA-256 chain hash over canonical audit row fields.]] - rationale - apps/api/app/core/audit.py
- [[Configure structlog to emit single-line JSON to stdout for SIEM forwarding.]] - rationale - apps/api/app/core/audit.py
- [[Defense-in-depth redact any accidental raw PII keys from audit metadata.]] - rationale - apps/api/app/core/audit.py
- [[In-memory per-tenant hash chain for unit tests and local verification.]] - rationale - apps/api/app/core/audit.py
- [[InMemoryAuditChain]] - code - apps/api/app/core/audit.py
- [[Return a deterministic 64-char HMAC-SHA256 pseudonym so audit logs store zero…]] - rationale - apps/api/app/core/audit.py
- [[Structured JSON logging and hash-chained, pseudonymous security_audit_logs…]] - rationale - apps/api/app/core/audit.py
- [[Unit tests for RLS context, Alembic isolation, OIDCSCIM auth, audit chain, and…]] - rationale - apps/api/tests/unit/test_compliance_and_rls.py
- [[Writes structured logs to stdout and INSERT-only hash-chained rows to…]] - rationale - apps/api/app/core/audit.py
- [[_strip_pii_keys()]] - code - apps/api/app/core/audit.py
- [[audit.py]] - code - apps/api/app/core/audit.py
- [[compute_audit_row_hash()]] - code - apps/api/app/core/audit.py
- [[configure_structlog()]] - code - apps/api/app/core/audit.py
- [[include_object()_1]] - code - apps/api/tests/unit/test_compliance_and_rls.py
- [[pseudonymize_identifier()]] - code - apps/api/app/core/audit.py
- [[structlog]] - concept
- [[test_alembic_excludes_procrastinate_schema()]] - code - apps/api/tests/unit/test_compliance_and_rls.py
- [[test_audit_log_hash_chain_and_pseudonymous_ids()]] - code - apps/api/tests/unit/test_compliance_and_rls.py
- [[test_compliance_and_rls.py]] - code - apps/api/tests/unit/test_compliance_and_rls.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_38
SORT file.name ASC
```

## Connections to other communities
- 10 edges to [[_COMMUNITY_Community 10]]
- 6 edges to [[_COMMUNITY_Community 29]]
- 6 edges to [[_COMMUNITY_Community 50]]
- 5 edges to [[_COMMUNITY_Community 36]]
- 4 edges to [[_COMMUNITY_Community 17]]
- 4 edges to [[_COMMUNITY_Community 21]]
- 4 edges to [[_COMMUNITY_Community 41]]
- 4 edges to [[_COMMUNITY_Community 3]]
- 3 edges to [[_COMMUNITY_Community 74]]
- 2 edges to [[_COMMUNITY_Community 4]]
- 2 edges to [[_COMMUNITY_Community 5]]
- 1 edge to [[_COMMUNITY_Community 15]]
- 1 edge to [[_COMMUNITY_Community 53]]
- 1 edge to [[_COMMUNITY_Community 51]]
- 1 edge to [[_COMMUNITY_Community 30]]
- 1 edge to [[_COMMUNITY_Community 19]]
- 1 edge to [[_COMMUNITY_Community 63]]
- 1 edge to [[_COMMUNITY_Community 45]]

## Top bridge nodes
- [[test_compliance_and_rls.py]] - degree 40, connects to 13 communities
- [[audit.py]] - degree 23, connects to 8 communities
- [[compute_audit_row_hash()]] - degree 8, connects to 2 communities
- [[pseudonymize_identifier()]] - degree 8, connects to 2 communities
- [[AuditLogger_1]] - degree 6, connects to 2 communities