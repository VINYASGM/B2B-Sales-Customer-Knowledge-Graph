---
type: community
cohesion: 0.15
members: 22
---

# Community 47

**Cohesion:** 0.15 - loosely connected
**Members:** 22 nodes

## Members
- [[.__init__()_3]] - code - apps/api/app/core/audit.py
- [[.append()]] - code - apps/api/app/core/audit.py
- [[.verify_chain()]] - code - apps/api/app/core/audit.py
- [[.write_event()]] - code - apps/api/app/core/audit.py
- [[Any_2]] - code
- [[AsyncSession]] - code
- [[AuditEvent]] - code - apps/api/app/core/audit.py
- [[AuditLogger]] - code - apps/api/app/core/audit.py
- [[Compute SHA-256 chain hash over canonical audit row fields.]] - rationale - apps/api/app/core/audit.py
- [[Configure structlog to emit single-line JSON to stdout for SIEM forwarding.]] - rationale - apps/api/app/core/audit.py
- [[Defense-in-depth redact any accidental raw PII keys from audit metadata.]] - rationale - apps/api/app/core/audit.py
- [[In-memory per-tenant hash chain for unit tests and local verification.]] - rationale - apps/api/app/core/audit.py
- [[InMemoryAuditChain]] - code - apps/api/app/core/audit.py
- [[Return a deterministic 64-char HMAC-SHA256 pseudonym so audit logs store zero ra]] - rationale - apps/api/app/core/audit.py
- [[Structured JSON logging and hash-chained, pseudonymous security_audit_logs write]] - rationale - apps/api/app/core/audit.py
- [[Writes structured logs to stdout and INSERT-only hash-chained rows to security_a]] - rationale - apps/api/app/core/audit.py
- [[_strip_pii_keys()]] - code - apps/api/app/core/audit.py
- [[audit.py]] - code - apps/api/app/core/audit.py
- [[compute_audit_row_hash()]] - code - apps/api/app/core/audit.py
- [[configure_structlog()]] - code - apps/api/app/core/audit.py
- [[pseudonymize_identifier()]] - code - apps/api/app/core/audit.py
- [[test_audit_log_hash_chain_and_pseudonymous_ids()]] - code - apps/api/tests/unit/test_compliance_and_rls.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_47
SORT file.name ASC
```

## Connections to other communities
- 2 edges to [[_COMMUNITY_Community 13]]
- 1 edge to [[_COMMUNITY_Community 43]]
- 1 edge to [[_COMMUNITY_Community 45]]
- 1 edge to [[_COMMUNITY_Community 41]]

## Top bridge nodes
- [[AuditLogger]] - degree 7, connects to 2 communities
- [[pseudonymize_identifier()]] - degree 6, connects to 1 community
- [[test_audit_log_hash_chain_and_pseudonymous_ids()]] - degree 3, connects to 1 community