---
source_file: "apps/api/app/ingestion/customer_service.py"
type: "code"
community: "Community 22"
location: "L947"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_22
---

# ingest_customer_content()

## Connections
- [[dot-__init__()_27]] - `calls` [EXTRACTED]
- [[dot-create_flag()_2]] - `calls` [INFERRED]
- [[dot-list_accounts()_2]] - `calls` [INFERRED]
- [[dot-score_pair()]] - `calls` [INFERRED]
- [[dot-upsert_account()_2]] - `calls` [INFERRED]
- [[dot-upsert_match()_1]] - `calls` [INFERRED]
- [[AccountRecord_1]] - `uses` [INFERRED]
- [[AuthContext]] - `uses` [INFERRED]
- [[ClaimItem_1]] - `calls` [EXTRACTED]
- [[CustomerIngestionSummary_1]] - `calls` [EXTRACTED]
- [[EntityMatcher]] - `uses` [INFERRED]
- [[EntityRecord]] - `calls` [EXTRACTED]
- [[EpisodeFormat]] - `references` [EXTRACTED]
- [[EpistemicKind_1]] - `uses` [INFERRED]
- [[FlaggedIssue_1]] - `calls` [EXTRACTED]
- [[GraphEdgeData_1]] - `calls` [EXTRACTED]
- [[GraphNodeData_1]] - `calls` [EXTRACTED]
- [[GraphRepository]] - `uses` [INFERRED]
- [[HierarchyTier_1]] - `uses` [INFERRED]
- [[NormalizedCustomerPreview_1]] - `calls` [EXTRACTED]
- [[Parse, validate, normalize, resolve entities, detect conflicts, and persist…]] - `rationale_for` [EXTRACTED]
- [[PossibleMatchCase_1]] - `calls` [EXTRACTED]
- [[PossibleMatchSide]] - `calls` [EXTRACTED]
- [[ProvenanceConflict]] - `calls` [EXTRACTED]
- [[ProvenanceRecord_1]] - `calls` [EXTRACTED]
- [[RecordValidationError_1]] - `calls` [EXTRACTED]
- [[Stakeholder_1]] - `calls` [EXTRACTED]
- [[_account_to_entity_record()]] - `calls` [EXTRACTED]
- [[_build_account_from_normalized()]] - `calls` [EXTRACTED]
- [[_ingest_graph_bundle()]] - `calls` [EXTRACTED]
- [[_try_parse_bundle()]] - `calls` [EXTRACTED]
- [[_validate_and_normalize_row()]] - `calls` [EXTRACTED]
- [[accounts.py]] - `imports` [EXTRACTED]
- [[create_account()]] - `calls` [EXTRACTED]
- [[customer_service.py]] - `contains` [EXTRACTED]
- [[extract_email_domain()]] - `calls` [EXTRACTED]
- [[ingest_onboarding()]] - `calls` [EXTRACTED]
- [[onboarding.py]] - `imports` [EXTRACTED]
- [[parse_shadow_content()]] - `calls` [EXTRACTED]
- [[preview_onboarding()]] - `calls` [EXTRACTED]
- [[resolve_survivorship()]] - `calls` [EXTRACTED]
- [[test_bundle_commit_persists_unique_per_item_provenance_and_source_docs()]] - `calls` [EXTRACTED]
- [[test_bundle_dry_run_zero_mutations_and_rich_counts()]] - `calls` [EXTRACTED]
- [[test_flat_csv_import_creates_distinct_provenance_per_node()]] - `calls` [EXTRACTED]
- [[test_phase11_bundle_ingestion.py]] - `imports` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_22