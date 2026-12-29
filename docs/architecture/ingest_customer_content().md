---
source_file: "apps/api/app/ingestion/customer_service.py"
type: "code"
community: "Community 9"
location: "L950"
tags:
  - graphify/code
  - graphify/INFERRED
  - community/Community_9
---

# ingest_customer_content()

## Connections
- [[AuthContext]] - `references` [EXTRACTED]
- [[ClaimItem]] - `calls` [INFERRED]
- [[CustomerIngestionSummary]] - `references` [EXTRACTED]
- [[EntityMatcher]] - `calls` [INFERRED]
- [[EntityRecord]] - `calls` [EXTRACTED]
- [[EpisodeFormat]] - `references` [EXTRACTED]
- [[FlaggedIssue]] - `calls` [INFERRED]
- [[GraphEdgeData_1]] - `calls` [INFERRED]
- [[GraphNodeData_1]] - `calls` [INFERRED]
- [[GraphRepository]] - `references` [EXTRACTED]
- [[NormalizedCustomerPreview]] - `calls` [EXTRACTED]
- [[Parse, validate, normalize, resolve entities, detect conflicts, and persist cust]] - `rationale_for` [EXTRACTED]
- [[PossibleMatchCase]] - `calls` [INFERRED]
- [[PossibleMatchSide]] - `calls` [INFERRED]
- [[ProvenanceConflict]] - `calls` [EXTRACTED]
- [[ProvenanceRecord_2]] - `calls` [EXTRACTED]
- [[RecordValidationError]] - `calls` [EXTRACTED]
- [[Stakeholder_1]] - `calls` [INFERRED]
- [[_account_to_entity_record()]] - `calls` [EXTRACTED]
- [[_build_account_from_normalized()]] - `calls` [EXTRACTED]
- [[_ingest_graph_bundle()]] - `calls` [EXTRACTED]
- [[_try_parse_bundle()]] - `calls` [EXTRACTED]
- [[_validate_and_normalize_row()]] - `calls` [EXTRACTED]
- [[create_account()]] - `calls` [INFERRED]
- [[customer_service.py]] - `contains` [EXTRACTED]
- [[extract_email_domain()]] - `calls` [INFERRED]
- [[ingest_onboarding()]] - `calls` [INFERRED]
- [[parse_shadow_content()]] - `calls` [INFERRED]
- [[preview_onboarding()]] - `calls` [INFERRED]
- [[resolve_survivorship()]] - `calls` [INFERRED]
- [[test_bundle_commit_persists_unique_per_item_provenance_and_source_docs()]] - `calls` [INFERRED]
- [[test_bundle_dry_run_zero_mutations_and_rich_counts()]] - `calls` [INFERRED]
- [[test_flat_csv_import_creates_distinct_provenance_per_node()]] - `calls` [INFERRED]

#graphify/code #graphify/INFERRED #community/Community_9