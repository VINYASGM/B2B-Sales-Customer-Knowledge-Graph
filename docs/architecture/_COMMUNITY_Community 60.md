---
type: community
cohesion: 0.21
members: 18
---

# Community 60

**Cohesion:** 0.21 - loosely connected
**Members:** 18 nodes

## Members
- [[dot-append()]] - code - apps/api/app/core/audit.py
- [[dot-verify_chain()]] - code - apps/api/app/core/audit.py
- [[dot-write_event()]] - code - apps/api/app/core/audit.py
- [[Any_24]] - code
- [[AsyncSession_1]] - code
- [[AuditEvent_2]] - code - apps/api/app/core/audit.py
- [[Compute SHA-256 chain hash over canonical audit row fields.]] - rationale - apps/api/app/core/audit.py
- [[Defense-in-depth redact any accidental raw PII keys from audit metadata.]] - rationale - apps/api/app/core/audit.py
- [[In-memory per-tenant hash chain for unit tests and local verification.]] - rationale - apps/api/app/core/audit.py
- [[InMemoryAuditChain]] - code - apps/api/app/core/audit.py
- [[Return a deterministic 64-char HMAC-SHA256 pseudonym so audit logs store zero…]] - rationale - apps/api/app/core/audit.py
- [[Structured JSON logging and hash-chained, pseudonymous security_audit_logs…]] - rationale - apps/api/app/core/audit.py
- [[_strip_pii_keys()]] - code - apps/api/app/core/audit.py
- [[audit.py]] - code - apps/api/app/core/audit.py
- [[compute_audit_row_hash()]] - code - apps/api/app/core/audit.py
- [[hmac]] - concept
- [[pseudonymize_identifier()]] - code - apps/api/app/core/audit.py
- [[test_audit_log_hash_chain_and_pseudonymous_ids()]] - code - apps/api/tests/unit/test_compliance_and_rls.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_60
SORT file.name ASC
```

## Connections to other communities
- 6 edges to [[_COMMUNITY_Community 17]]
- 4 edges to [[_COMMUNITY_Community 30]]
- 3 edges to [[_COMMUNITY_Community 123]]
- 3 edges to [[_COMMUNITY_Community 55]]
- 3 edges to [[_COMMUNITY_Community 42]]
- 2 edges to [[_COMMUNITY_Community 96]]
- 2 edges to [[_COMMUNITY_Community 8]]
- 1 edge to [[_COMMUNITY_Community 50]]
- 1 edge to [[_COMMUNITY_Community 72]]
- 1 edge to [[_COMMUNITY_Community 32]]
- 1 edge to [[_COMMUNITY_Community 7]]

## Top bridge nodes
- [[audit.py]] - degree 23, connects to 9 communities
- [[hmac]] - degree 6, connects to 4 communities
- [[compute_audit_row_hash()]] - degree 8, connects to 2 communities
- [[pseudonymize_identifier()]] - degree 8, connects to 2 communities
- [[dot-write_event()]] - degree 7, connects to 1 community