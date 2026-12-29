---
source_file: "apps/api/app/ingestion/models.py"
type: "code"
community: "Community 17"
location: "L237"
tags:
  - graphify/code
  - graphify/EXTRACTED
  - community/Community_17
---

# IngestionBatchResult

## Connections
- [[.ingest_connector()]] - `references` [EXTRACTED]
- [[.ingest_episodes()]] - `references` [EXTRACTED]
- [[.ingest_shadow_content()]] - `references` [EXTRACTED]
- [[InMemoryEpisodeStore]] - `uses` [INFERRED]
- [[IngestionPipeline]] - `uses` [INFERRED]
- [[PostgresEpisodeRepository]] - `uses` [INFERRED]
- [[Structured outcome returned by `IngestionPipeline.ingest_batch`.]] - `rationale_for` [EXTRACTED]
- [[models.py]] - `contains` [EXTRACTED]

#graphify/code #graphify/EXTRACTED #community/Community_17