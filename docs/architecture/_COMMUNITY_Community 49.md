---
type: community
cohesion: 0.13
members: 22
---

# Community 49

**Cohesion:** 0.13 - loosely connected
**Members:** 22 nodes

## Members
- [[.__init__()_13]] - code - apps/api/app/graph/postgres_repo.py
- [[.__init__()_17]] - code - apps/api/app/graph/tei.py
- [[._ensure_runtime_tables()]] - code - apps/api/app/graph/postgres_repo.py
- [[._post_embeddings()]] - code - apps/api/app/graph/tei.py
- [[.embed_documents()]] - code - apps/api/app/graph/tei.py
- [[.embed_query()]] - code - apps/api/app/graph/tei.py
- [[AirgapViolationError]] - code - apps/api/app/graph/tei.py
- [[Async client for HuggingFace Text Embeddings Inference (v1embeddings).]] - rationale - apps/api/app/graph/tei.py
- [[AsyncBaseTransport]] - code
- [[Embed a retrieval query with asymmetric English instruction prefix (ADR-0010).]] - rationale - apps/api/app/graph/tei.py
- [[Embed raw documentsassertions at index time without instruction prefix.]] - rationale - apps/api/app/graph/tei.py
- [[Ensure runtime projection tables exist alongside Alembic core tables.]] - rationale - apps/api/app/graph/postgres_repo.py
- [[HuggingFace TEI embedding client for QwenQwen3-Embedding-0.6B (1024 dims).]] - rationale - apps/api/app/graph/tei.py
- [[Raised when an external host is configured while AIRGAPPED_MODE=true.]] - rationale - apps/api/app/graph/tei.py
- [[TeiEmbeddingClient]] - code - apps/api/app/graph/tei.py
- [[ValueError]] - code
- [[_l2_normalize()]] - code - apps/api/app/graph/tei.py
- [[_validate_host()]] - code - apps/api/app/graph/tei.py
- [[tei.py]] - code - apps/api/app/graph/tei.py
- [[test_ensure_runtime_tables_configures_snapshot_rls_and_grants()]] - code - apps/api/tests/unit/test_stage3b1_rollback_safety.py
- [[test_step2_tei_raw_documents_asymmetric_query_and_airgap_guard()]] - code - apps/api/tests/unit/test_workflows_and_mcp.py
- [[test_tei_client_validates_1024_dim_and_rejects_bad_dim()]] - code - apps/api/tests/unit/test_phase7c_semantic_search.py

## Live Query (requires Dataview plugin)

```dataview
TABLE source_file, type FROM #community/Community_49
SORT file.name ASC
```

## Connections to other communities
- 5 edges to [[_COMMUNITY_Community 20]]
- 3 edges to [[_COMMUNITY_Community 45]]
- 2 edges to [[_COMMUNITY_Community 43]]
- 2 edges to [[_COMMUNITY_Community 13]]
- 1 edge to [[_COMMUNITY_Community 96]]
- 1 edge to [[_COMMUNITY_Community 114]]
- 1 edge to [[_COMMUNITY_Community 4]]
- 1 edge to [[_COMMUNITY_Community 18]]

## Top bridge nodes
- [[TeiEmbeddingClient]] - degree 12, connects to 2 communities
- [[._ensure_runtime_tables()]] - degree 5, connects to 2 communities
- [[.__init__()_13]] - degree 5, connects to 2 communities
- [[test_step2_tei_raw_documents_asymmetric_query_and_airgap_guard()]] - degree 4, connects to 2 communities
- [[test_tei_client_validates_1024_dim_and_rejects_bad_dim()]] - degree 3, connects to 2 communities