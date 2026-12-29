---
source_file: "apps/api/app/ingestion/shadow_parser.py"
type: "code"
community: "Community 31"
location: "L193"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_31
---

# parse_shadow_content()

## Connections
- [[._load_fixture_file()]] - `calls` [INFERRED]
- [[.create()]] - `calls` [EXTRACTED]
- [[.ingest_shadow_content()]] - `calls` [INFERRED]
- [[.test_shadow_parser_csv_json_ndjson_bom_and_malformed_lines()]] - `calls` [INFERRED]
- [[Any_15]] - `references` [EXTRACTED]
- [[EpisodeFormat_2]] - `references` [EXTRACTED]
- [[IngestionValidationError]] - `calls` [INFERRED]
- [[Parse CSVJSONNDJSON text into deduplicated, immutable, SHA-256 RawEpisode obje]] - `rationale_for` [EXTRACTED]
- [[ParseError]] - `calls` [EXTRACTED]
- [[ParsedBatch]] - `references` [EXTRACTED]
- [[_decode_csv_records()]] - `calls` [EXTRACTED]
- [[_decode_json_records()]] - `calls` [EXTRACTED]
- [[_decode_ndjson_records()]] - `calls` [EXTRACTED]
- [[_extract_source_id()]] - `calls` [EXTRACTED]
- [[datetime_7]] - `references` [EXTRACTED]
- [[ensure_utc()]] - `calls` [INFERRED]
- [[ingest_customer_content()]] - `calls` [INFERRED]
- [[parse_shadow_file()]] - `calls` [EXTRACTED]
- [[shadow_parser.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_31