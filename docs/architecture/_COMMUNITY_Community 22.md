---
type: community
cohesion: 0.14
members: 39
---

# Community 22

**Cohesion:** 0.14 - loosely connected
**Members:** 39 nodes

## Members
- [[dot-get_evidence_bundle()_1]] - code - apps/api/app/graph/postgres_repo.py
- [[dot-save_source_document()_1]] - code - apps/api/app/graph/contracts.py
- [[dot-upsert_account()_2]] - code - apps/api/app/graph/contracts.py
- [[Any_5]] - code
- [[BomItemRecord_1]] - code - apps/api/app/graph/contracts.py
- [[CommunicationRecord_1]] - code - apps/api/app/graph/contracts.py
- [[ContractRecord_1]] - code - apps/api/app/graph/contracts.py
- [[CustomerIngestionSummary_1]] - code - apps/api/app/ingestion/customer_service.py
- [[DealRecord_1]] - code - apps/api/app/graph/contracts.py
- [[End-to-end customer ingestion, normalization, ER matching, conflict detection,…]] - rationale - apps/api/app/ingestion/customer_service.py
- [[EpisodeFormat]] - code
- [[EvidenceInspectorBundle_1]] - code - apps/api/app/graph/contracts.py
- [[EvidenceReviewRecord_1]] - code - apps/api/app/graph/contracts.py
- [[InvoiceRecord_1]] - code - apps/api/app/graph/contracts.py
- [[NormalizedCustomerPreview_1]] - code - apps/api/app/ingestion/customer_service.py
- [[Parse, validate, normalize, resolve entities, detect conflicts, and persist…]] - rationale - apps/api/app/ingestion/customer_service.py
- [[ProvenanceConflict]] - code - apps/api/app/graph/contracts.py
- [[RecordValidationError_1]] - code - apps/api/app/ingestion/customer_service.py
- [[Resolve direct vs inherited claims, conflicts, source doc preview & review log…]] - rationale - apps/api/app/graph/bitemporal_query.py
- [[Shared Pydantic v2 domain contracts and injected P1P2 Protocol ports.]] - rationale - apps/api/app/graph/contracts.py
- [[SourceDocumentRecord_1]] - code - apps/api/app/graph/contracts.py
- [[SupportTicketRecord_1]] - code - apps/api/app/graph/contracts.py
- [[Tag contacts unverified for strictly more than stale_after_days (90d) as stale.]] - rationale - apps/api/app/graph/bitemporal.py
- [[TenderRecord_1]] - code - apps/api/app/graph/contracts.py
- [[_account_to_entity_record()]] - code - apps/api/app/ingestion/customer_service.py
- [[_build_account_from_normalized()]] - code - apps/api/app/ingestion/customer_service.py
- [[_build_rich_account()]] - code - scripts/seed-showcase.py
- [[_ingest_graph_bundle()]] - code - apps/api/app/ingestion/customer_service.py
- [[_item_prov()]] - code - apps/api/app/ingestion/customer_service.py
- [[_make_prov()]] - code - apps/api/app/ingestion/customer_service.py
- [[_reg()]] - code - apps/api/app/ingestion/customer_service.py
- [[_slugify()]] - code - apps/api/app/ingestion/customer_service.py
- [[_try_parse_bundle()]] - code - apps/api/app/ingestion/customer_service.py
- [[build_evidence_bundle()]] - code - apps/api/app/graph/bitemporal_query.py
- [[contracts.py]] - code - apps/api/app/graph/contracts.py
- [[customer_service.py]] - code - apps/api/app/ingestion/customer_service.py
- [[ingest_customer_content()]] - code - apps/api/app/ingestion/customer_service.py
- [[tag_contact_staleness()]] - code - apps/api/app/graph/bitemporal.py
- [[test_account_record_rich_collections_and_bundle_models()]] - code - apps/api/tests/unit/test_phase11_contracts_and_migration.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_22
SORT file.name ASC
```

## Connections to other communities
- 80 edges to [[_COMMUNITY_Community 13]]
- 29 edges to [[_COMMUNITY_Community 28]]
- 21 edges to [[_COMMUNITY_Community 32]]
- 19 edges to [[_COMMUNITY_Community 19]]
- 15 edges to [[_COMMUNITY_Community 39]]
- 15 edges to [[_COMMUNITY_Community 56]]
- 12 edges to [[_COMMUNITY_Community 11]]
- 12 edges to [[_COMMUNITY_Community 20]]
- 12 edges to [[_COMMUNITY_Community 62]]
- 11 edges to [[_COMMUNITY_Community 30]]
- 7 edges to [[_COMMUNITY_Community 10]]
- 6 edges to [[_COMMUNITY_Community 18]]
- 6 edges to [[_COMMUNITY_Community 31]]
- 5 edges to [[_COMMUNITY_Community 46]]
- 5 edges to [[_COMMUNITY_Community 64]]
- 5 edges to [[_COMMUNITY_Community 8]]
- 5 edges to [[_COMMUNITY_Community 15]]
- 4 edges to [[_COMMUNITY_Community 21]]
- 4 edges to [[_COMMUNITY_Community 29]]
- 4 edges to [[_COMMUNITY_Community 36]]
- 3 edges to [[_COMMUNITY_Community 26]]
- 3 edges to [[_COMMUNITY_Community 42]]
- 3 edges to [[_COMMUNITY_Community 54]]
- 3 edges to [[_COMMUNITY_Community 35]]
- 3 edges to [[_COMMUNITY_Community 4]]
- 3 edges to [[_COMMUNITY_Community 5]]
- 2 edges to [[_COMMUNITY_Community 52]]
- 2 edges to [[_COMMUNITY_Community 69]]
- 2 edges to [[_COMMUNITY_Community 73]]
- 2 edges to [[_COMMUNITY_Community 63]]
- 2 edges to [[_COMMUNITY_Community 58]]
- 1 edge to [[_COMMUNITY_Community 1]]
- 1 edge to [[_COMMUNITY_Community 3]]
- 1 edge to [[_COMMUNITY_Community 47]]
- 1 edge to [[_COMMUNITY_Community 57]]
- 1 edge to [[_COMMUNITY_Community 65]]
- 1 edge to [[_COMMUNITY_Community 27]]
- 1 edge to [[_COMMUNITY_Community 25]]

## Top bridge nodes
- [[contracts.py]] - degree 103, connects to 30 communities
- [[customer_service.py]] - degree 73, connects to 22 communities
- [[ingest_customer_content()]] - degree 45, connects to 14 communities
- [[_ingest_graph_bundle()]] - degree 42, connects to 8 communities
- [[SourceDocumentRecord_1]] - degree 17, connects to 8 communities