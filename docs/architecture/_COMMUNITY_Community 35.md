---
type: community
cohesion: 0.15
members: 29
---

# Community 35

**Cohesion:** 0.15 - loosely connected
**Members:** 29 nodes

## Members
- [[dot-test_shadow_parser_csv_json_ndjson_bom_and_malformed_lines()]] - code - apps/api/tests/unit/test_ingestion_and_er.py
- [[Any_13]] - code
- [[EpisodeFormat_2]] - code
- [[Infer episode file format from extension.]] - rationale - apps/api/app/ingestion/shadow_parser.py
- [[IngestionValidationError]] - code - apps/api/app/ingestion/models.py
- [[Output of Shadow-Mode parsing before suppressionghost-erasure guards.]] - rationale - apps/api/app/ingestion/models.py
- [[Parse CSVJSONNDJSON text into deduplicated, immutable, SHA-256 RawEpisode…]] - rationale - apps/api/app/ingestion/shadow_parser.py
- [[ParseError]] - code - apps/api/app/ingestion/models.py
- [[ParsedBatch]] - code - apps/api/app/ingestion/models.py
- [[Path_3]] - code
- [[Raised when an incoming episode or batch violates structural or security…]] - rationale - apps/api/app/ingestion/models.py
- [[Read and parse a local Shadow-Mode CSV, JSON, or NDJSON file.]] - rationale - apps/api/app/ingestion/shadow_parser.py
- [[Reject NaNInfinity-Infinity because PostgreSQL JSONB strictly forbids them.]] - rationale - apps/api/app/ingestion/shadow_parser.py
- [[Shadow-Mode CSV  JSON  NDJSON parser emitting immutable SHA-256 RawEpisode…]] - rationale - apps/api/app/ingestion/shadow_parser.py
- [[Structured parse diagnostic for malformed CSVJSONNDJSON input rows.]] - rationale - apps/api/app/ingestion/models.py
- [[ValueError_1]] - code
- [[_decode_csv_records()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[_decode_json_records()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[_decode_ndjson_records()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[_extract_source_id()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[_normalize_csv_row()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[_reject_non_standard_json_constant()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[csv]] - concept
- [[datetime_5]] - code
- [[infer_format()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[io]] - concept
- [[parse_shadow_content()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[parse_shadow_file()]] - code - apps/api/app/ingestion/shadow_parser.py
- [[shadow_parser.py]] - code - apps/api/app/ingestion/shadow_parser.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_35
SORT file.name ASC
```

## Connections to other communities
- 12 edges to [[_COMMUNITY_Community 27]]
- 9 edges to [[_COMMUNITY_Community 23]]
- 4 edges to [[_COMMUNITY_Community 34]]
- 4 edges to [[_COMMUNITY_Community 4]]
- 3 edges to [[_COMMUNITY_Community 45]]
- 3 edges to [[_COMMUNITY_Community 22]]
- 3 edges to [[_COMMUNITY_Community 25]]
- 1 edge to [[_COMMUNITY_Community 96]]
- 1 edge to [[_COMMUNITY_Community 40]]
- 1 edge to [[_COMMUNITY_Community 10]]

## Top bridge nodes
- [[parse_shadow_content()]] - degree 26, connects to 8 communities
- [[shadow_parser.py]] - degree 27, connects to 7 communities
- [[IngestionValidationError]] - degree 9, connects to 4 communities
- [[parse_shadow_file()]] - degree 12, connects to 2 communities
- [[ParseError]] - degree 11, connects to 2 communities