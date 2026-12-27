# WANDARAYA Component 1 Progress Checklist

Last updated: 2026-12-26

This is the release tracker for Component 1. Evidence is recorded in the linked reports and in `docs/ncf/NCF_IMPLEMENTATION_CHECKLIST.md` for the Phase 4 NCF work.

## Foundation and infrastructure

- [x] PostgreSQL/PostGIS, Redis, MinIO, Qdrant, Airflow metadata and FastAPI cutover are configured.
- [x] FastAPI health returned `200 OK` with database, Redis and Qdrant healthy.
- [x] Airflow 3 `/api/v2/monitor/health` returned `200 OK` with metadata, scheduler, triggerer and DAG processor healthy.
- [x] Recovery drill recorded in `data/reports/component1_recovery_drill_2026-12-19.md`.
- [ ] Complete credential rotation and close the security review.

## Knowledge base and recommendation baseline

- [x] PostgreSQL attraction knowledge base and BGE semantic embedding pipeline verified.
- [x] Qdrant semantic collection rebuilt and audited.
- [x] Attraction, detail, semantic-search and content-based recommendation APIs implemented.
- [x] Semantic baseline selected as the production ranking baseline.
- [x] Component 1 regression gate passed: 467 tests across time, holiday, climate and recommendation suites.
- [x] Public API smoke report recorded in `data/reports/component1_public_api_smoke_2026-12-17.md`.

## Context layers

- [x] Time-of-day context implemented and verified.
- [x] Holiday/Poya context implemented and verified.
- [x] Seasonality research evaluation completed with production reranking disabled.
- [x] Unified context contracts and experimental reranker implemented with production routing disabled.
- [x] Graph/GAT evaluation completed; semantic baseline retained and graph production weight remains 0.0.
- [ ] Improve context-layer validation only on newly approved validation data.

## Phase 4 — deferred modules

- [ ] Neural collaborative filtering: Stage 13.0 planning and repository preparation started. Tracker: `docs/ncf/NCF_IMPLEMENTATION_CHECKLIST.md`.
- [ ] Genetic itinerary optimization.
- [ ] Group emotion context with approved evidence and privacy design.
- [ ] Production graph ranking only if future held-out data materially improves results.

## Phase 5 — release and final integration

- [x] Public API smoke, recovery and load/latency reports recorded.
- [ ] Run the complete regression suite from a reproducible image.
- [ ] Finish credential rotation and security review.
- [ ] Reconcile the release documents with this checklist after the final regression run.
- [x] Final demonstration and production-scope documents exist.

## Current gate

- [x] NCF branch created and standalone NCF plan created.
- [x] Generated Python conflict removed without touching unrelated frontend work.
- [x] Compose configuration syntax verified.
- [ ] Docker runtime baseline and container regression run, pending Docker Desktop availability.
- [ ] NCF Stage 13.0 branch comparison and baseline evidence capture.

