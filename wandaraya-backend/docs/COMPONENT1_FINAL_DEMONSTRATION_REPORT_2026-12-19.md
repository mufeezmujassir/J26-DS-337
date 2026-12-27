# WANDARAYA Component 1 Final Demonstration Report

Date: 2026-12-19

## Demonstrated capabilities

- PostgreSQL/PostGIS knowledge base with attraction details and semantic retrieval.
- Qdrant BGE-large-en-v1.5 vector collection and content-based recommendations.
- Time-of-day context and Sri Lanka timezone handling.
- Holiday and Poya context APIs with evidence-aware uncertainty.
- Climate/seasonality services and shadow evaluation.
- Weather API responses and model-health reporting.
- FastAPI cutover service, Redis, MinIO, Qdrant, PostgreSQL, and Airflow operation.

## Evidence

- Component 1 regression suites: 467 tests passed.
- Public API smoke report: `data/reports/component1_public_api_smoke_2026-12-17.md`.
- Recovery drill: `data/reports/component1_recovery_drill_2026-12-19.md`.
- Load/latency report: `data/reports/component1_load_latency_2026-12-19.md`.
- Recommendation load test: 20/20 requests returned `200 OK`; mean approximately 106 ms.
- Airflow 3 health endpoint: `/api/v2/monitor/health` returned `200 OK`.

## Demonstration scope

The production ranking path uses the semantic content-based baseline. Graph ranking, seasonality
reranking, and unified experimental reranking remain disabled because their held-out evaluations did
not establish an improvement over the semantic baseline.
