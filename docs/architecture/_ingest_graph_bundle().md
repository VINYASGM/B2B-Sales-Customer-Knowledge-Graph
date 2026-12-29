---
source_file: "apps/api/app/ingestion/customer_service.py"
type: "code"
community: "Community 22"
location: "L551"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_22
---

# _ingest_graph_bundle()

## Connections
- [[dot-save_source_document()_1]] - `calls` [INFERRED]
- [[dot-upsert_account()_2]] - `calls` [INFERRED]
- [[AccountRecord_1]] - `calls` [EXTRACTED]
- [[ActiveFireInfo]] - `calls` [EXTRACTED]
- [[Any_5]] - `references` [EXTRACTED]
- [[AuthContext]] - `uses` [INFERRED]
- [[BomItemRecord_1]] - `calls` [EXTRACTED]
- [[CheckCoverageState]] - `uses` [INFERRED]
- [[ClaimItem_1]] - `calls` [EXTRACTED]
- [[CommunicationRecord_1]] - `calls` [EXTRACTED]
- [[ContestedClusterInfo]] - `calls` [EXTRACTED]
- [[ContractRecord_1]] - `calls` [EXTRACTED]
- [[CoverageCheck]] - `calls` [EXTRACTED]
- [[CustomerIngestionSummary_1]] - `calls` [EXTRACTED]
- [[DealRecord_1]] - `calls` [EXTRACTED]
- [[DraftOutreach]] - `calls` [EXTRACTED]
- [[EpistemicKind_1]] - `calls` [EXTRACTED]
- [[GraphEdgeData_1]] - `calls` [EXTRACTED]
- [[GraphNodeData_1]] - `calls` [EXTRACTED]
- [[GraphRepository]] - `uses` [INFERRED]
- [[HierarchyInfo]] - `calls` [EXTRACTED]
- [[HierarchyTier_1]] - `calls` [EXTRACTED]
- [[InvoiceRecord_1]] - `calls` [EXTRACTED]
- [[NormalizedCustomerPreview_1]] - `calls` [EXTRACTED]
- [[ProvenanceConflict]] - `calls` [EXTRACTED]
- [[ProvenanceRecord_1]] - `uses` [INFERRED]
- [[RecordValidationError_1]] - `calls` [EXTRACTED]
- [[SourceDocumentRecord_1]] - `calls` [EXTRACTED]
- [[Stakeholder_1]] - `calls` [EXTRACTED]
- [[SupportTicketRecord_1]] - `calls` [EXTRACTED]
- [[TenderRecord_1]] - `calls` [EXTRACTED]
- [[TimelineEvent_1]] - `calls` [EXTRACTED]
- [[_build_account_from_normalized()]] - `calls` [EXTRACTED]
- [[_make_prov()]] - `contains` [EXTRACTED]
- [[_slugify()]] - `calls` [EXTRACTED]
- [[_validate_and_normalize_row()]] - `calls` [EXTRACTED]
- [[customer_service.py]] - `contains` [EXTRACTED]
- [[hashlib]] - `calls` [EXTRACTED]
- [[ingest_customer_content()]] - `calls` [EXTRACTED]
- [[json]] - `calls` [EXTRACTED]
- [[normalize_email()]] - `calls` [EXTRACTED]
- [[tag_contact_staleness()]] - `calls` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_22