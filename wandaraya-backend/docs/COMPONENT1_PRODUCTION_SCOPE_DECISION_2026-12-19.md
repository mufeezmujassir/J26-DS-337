# Component 1 Production-Scope Decision

Decision date: 2026-12-19

## Approved for the current release

- PostgreSQL/PostGIS attraction knowledge base.
- BAAI/bge-large-en-v1.5 semantic retrieval and content-based recommendation baseline.
- Time-of-day context APIs.
- Holiday/Poya context APIs.
- Weather APIs with controlled unavailable-data responses.
- Climate and seasonality services in shadow/research mode.
- Airflow orchestration and operational infrastructure.

## Research-only or deferred

- Graph/GAT ranking: disabled; semantic baseline performed better.
- Production seasonality reranking: disabled; combined evaluation did not improve the district baseline.
- Unified five-layer reranker: disabled pending held-out improvement.
- Neural collaborative filtering: requires real user-interaction data.
- Genetic itinerary optimization: deferred until the ranking and constraint data are stable.
- Group emotion context: requires approved evidence and privacy design.

This decision should be revisited only after new held-out validation data demonstrates a measurable,
reproducible improvement without opening the sealed test split.
