---
type: community
cohesion: 0.14
members: 32
---

# Community 24

**Cohesion:** 0.14 - loosely connected
**Members:** 32 nodes

## Members
- [[Any_10]] - code
- [[Compute a deterministic SHA-256 hex digest over canonicalized JSON payload…]] - rationale - apps/api/app/ingestion/models.py
- [[EpisodeFormat]] - code
- [[Idempotent RawEpisode ingestion, Ghost Erasure guard, and air-gap-safe…]] - rationale - apps/api/app/ingestion/__init__.py
- [[Infer episode file format from extension.]] - rationale - apps/api/app/ingestion/shadow_parser.py
- [[IngestionValidationError]] - code - apps/api/app/ingestion/models.py
- [[Output of Shadow-Mode parsing before suppressionghost-erasure guards.]] - rationale - apps/api/app/ingestion/models.py
- [[Parse CSVJSONNDJSON text into deduplicated, immutable, SHA-256 RawEpisode…]] - rationale - apps/api/app/ingestion/shadow_parser.py
- [[ParseError]] - code - apps/api/app/ingestion/models.py
- [[ParsedBatch]] - code - apps/api/app/ingestion/models.py
- [[Path_8]] - code
- [[Raised when an incoming episode or batch violates structural or security…]] - rationale - apps/api/app/ingestion/models.py
- [[Read and parse a local Shadow-Mode CSV, JSON, or NDJSON file.]] - rationale - apps/api/app/ingestion/shadow_parser.py
- [[Reject NaNInfinity-Infinity because PostgreSQL JSONB strictly forbids them.]] - rationale - apps/api/app/ingestion/shadow_parser.py
- [[Shadow-Mode CSV  JSON  NDJSON parser emitting immutable SHA-256 RawEpisode…]] - rationale - apps/api/app/ingestion/shadow_parser.py
- [[Structured parse diagnostic for malformed CSVJSONNDJSON input rows.]] - rationale - apps/api/app/ingestion/models.py
- [[ValueError]] - code
- [[_decode_csv_records()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[_decode_json_records()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[_decode_ndjson_records()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[_extract_source_id()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[_normalize_csv_row()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[_reject_non_standard_json_constant()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[canonical_payload_hash()]] - code - apps/api/app/ingestion/models.py
- [[csv]] - concept
- [[datetime_3]] - code
- [[infer_format()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[ingestion__init__.py]] - code - apps/api/app/ingestion/__init__.py
- [[io]] - concept
- [[parse_shadow_content()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[parse_shadow_file()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[shadow_parser.py]] - code - apps/api/app/ingestion/shadow_parser.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_24
SORT file.name ASC
```

## Connections to other communities
- 11 edges to [[_COMMUNITY_Community 42]]
- 10 edges to [[_COMMUNITY_Community 21]]
- 10 edges to [[_COMMUNITY_Community 27]]
- 8 edges to [[_COMMUNITY_Community 50]]
- 7 edges to [[_COMMUNITY_Community 41]]
- 5 edges to [[_COMMUNITY_Community 96]]
- 4 edges to [[_COMMUNITY_Community 43]]
- 4 edges to [[_COMMUNITY_Community 40]]
- 3 edges to [[_COMMUNITY_Community 54]]
- 3 edges to [[_COMMUNITY_Community 7]]
- 3 edges to [[_COMMUNITY_Community 63]]
- 1 edge to [[_COMMUNITY_Community 114]]
- 1 edge to [[_COMMUNITY_Community 124]]
- 1 edge to [[_COMMUNITY_Community 55]]
- 1 edge to [[_COMMUNITY_Community 73]]
- 1 edge to [[_COMMUNITY_Community 88]]
- 1 edge to [[_COMMUNITY_Community 33]]
- 1 edge to [[_COMMUNITY_Community 51]]

## Top bridge nodes
- [[ingestion__init__.py]] - degree 43, connects to 13 communities
- [[parse_shadow_content()]] - degree 26, connects to 8 communities
- [[shadow_parser.py]] - degree 27, connects to 7 communities
- [[canonical_payload_hash()]] - degree 12, connects to 5 communities
- [[IngestionValidationError]] - degree 9, connects to 3 communities