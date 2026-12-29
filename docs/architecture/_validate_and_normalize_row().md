---
source_file: "apps/api/app/ingestion/customer_service.py"
type: "code"
community: "Community 48"
location: "L138"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_48
---

# _validate_and_normalize_row()

## Connections
- [[Any_11]] - `references` [EXTRACTED]
- [[RecordValidationError]] - `references` [EXTRACTED]
- [[_ingest_graph_bundle()]] - `calls` [EXTRACTED]
- [[_slugify()]] - `calls` [EXTRACTED]
- [[canonicalize_company_name()]] - `calls` [INFERRED]
- [[customer_service.py]] - `contains` [EXTRACTED]
- [[ingest_customer_content()]] - `calls` [EXTRACTED]
- [[normalize_email()]] - `calls` [INFERRED]
- [[normalize_indian_phone()]] - `calls` [INFERRED]
- [[parse_cin()]] - `calls` [INFERRED]
- [[validate_gstin()]] - `calls` [INFERRED]
- [[validate_pan()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_48