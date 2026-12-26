# WANDARAYA Component 1 Progress Checklist

Last updated: 2026-12-17

## How to use this checklist

- Mark an item complete only when the listed evidence exists.
- Keep research-only and production-enabled work separate.
- Record command output or report paths beside each completed item.
- Do not commit `.env`, credentials, tokens, or temporary container installs.

## Phase 1 — Foundation and infrastructure

- [x] PostgreSQL/PostGIS service restored and reachable.
- [x] Redis service running.
- [x] MinIO service running.
- [x] Airflow metadata service configured.
- [x] Airflow 3 health verified: `/api/v2/monitor/health` returned `200 OK`; metadata, scheduler, triggerer, and DAG processor healthy.
- [x] Qdrant service running.
- [x] Docker Compose configuration starts the cutover API stack.
- [x] Backup and restore procedures documented.
- [x] Fresh backup/restore drill completed and recorded: `data/reports/component1_recovery_drill_2026-12-19.md`.
- [ ] Security review completed: secret rotation, restricted CORS, scoped auth, rate limits.
- [x] Restart and recovery checks completed for PostgreSQL, Redis, Qdrant replacement, MinIO, and Airflow.

## Phase 2 — Knowledge base and semantic recommendation

- [x] PostgreSQL attraction knowledge base available.
- [x] BAAI/bge-large-en-v1.5 embedding pipeline verified.
- [x] Qdrant semantic collection rebuilt and audited.
- [x] Frozen graph contains 1,111 nodes and 4,249 edges.
- [x] Semantic vectors cover all 1,111 graph nodes at 1,024 dimensions.
- [x] Knowledge-base status endpoint returns database/Qdrant counts.
- [x] Attraction list, detail, nearby, category, district, quality, and semantic-search APIs smoke-tested.
- [x] Content-based recommendation baseline implemented.
- [x] Semantic baseline selected as the production ranking baseline.
- [x] Language-detection dependency contract verified: 4 tests passed.
- [x] Language-cache expiry behavior verified: 14 tests passed.
- [x] Full public API smoke-test report committed: `data/reports/component1_public_api_smoke_2026-12-17.md`.

## Phase 3 — Context-aware ranking

### Stage 12.2 — Time-of-day context

- [x] Opening-hours parser and evaluator implemented.
- [x] Sri Lanka timezone handling implemented.
- [x] Unknown hours remain `UNKNOWN` and are not treated as closed.
- [x] Strict open-now filtering tested.
- [x] Timezone validation tested.
- [x] Time-context suite passed: 209 tests.
- [x] Governance reconciliation uses an injectable test clock.
- [x] Time-aware API smoke tests passed.
- [x] Commit Stage 12.2 changes.
- [ ] Run a shadow-quality evaluation against the semantic baseline.
- [ ] Add/confirm a production feature flag before any ranking rollout.

### Stage 12.3 — Poya and holiday context

- [x] Holiday and Poya calendar APIs implemented.
- [x] Holiday/Poya feature extraction implemented.
- [x] Evidence-aware event matching implemented.
- [x] Experimental holiday/Poya scoring implemented.
- [x] Run `pytest tests/holiday_event -q` — 32 passed.
- [x] Holiday feature and score endpoints returned `200` for the 2026-01-03 Poya date.
- [x] Fix and retest the dedicated `/api/v1/calendar/poya-days` route — `200 OK`.
- [x] Full time-context and holiday suite passed: 241 tests.
- [x] Smoke-test holiday, Poya, feature, and score endpoints.
- [x] Verify missing evidence remains unknown and does not change ranking.
- [ ] Run shadow evaluation against semantic ranking.
- [x] Commit Stage 12.3 verification.

### Stage 12.4 — Seasonality context

- [x] Seasonality services and experimental reports exist.
- [x] Climate provenance and limitations documented.
- [x] Restored six pilot climate mappings; remaining climate failure was a stale 129-row forecast baseline.
- [x] Climate suite passed: 72 tests after restoring mappings and reconciling preservation baselines.
- [x] Rebuilt Stage 12.4D attraction-activity mappings: 1,100 eligible pairs.
- [x] Rebuilt Stage 12.4D seasonality profiles: 13,200 active monthly profiles.
- [x] Generated blinded Stage 12.4G prospective package: 72 queries / 864 month items.
- [x] Run the corrected Stage 12.4G verification harness: 98/98 checks passed.
- [x] Complete v1 prospective validation: 1,728 judgments, 19 adjudications.
- [x] Complete v2 prospective validation: 576 judgments, 12 adjudications.
- [x] Complete combined v1+v2 evaluation: 72 complete queries and 25 independent climate clusters.
- [x] Record final decision: activity-aware seasonality did not improve the district baseline; production approval remains disabled.
- [ ] Verify geographic and activity sensitivity.
- [ ] Run seasonality API and regression tests after the climate data baseline is reconciled.
- [x] Run seasonality shadow pilot with production reranking disabled.
- [ ] Improve mapping evidence and activity-specific calibration before any future re-evaluation.

### Stage 12.5 — Unified five-layer reranker

- [x] Unified context contracts and experimental reranker exist.
- [x] Semantic, weather, time, holiday, and seasonality adapters exist.
- [x] Missing evidence is represented explicitly.
- [x] Adapter and reranker tests passed: 90 tests.
- [x] Component 1 regression gate passed: 467 tests across time, holiday, climate, and recommendation suites.
- [ ] Compare reranker against semantic baseline on held-out data.
- [ ] Calibrate weights without opening the sealed evaluation set.
- [ ] Keep production routing disabled until the reranker improves validation metrics.

### Stage 12.6 — LangGraph orchestration

- [x] Research LangGraph workflow exists.
- [x] Research authentication and owner/session isolation exist.
- [x] Production routing is disabled by policy.
- [ ] Replace process-local checkpoints with durable storage.
- [ ] Run timeout, cancellation, ownership, and retry tests.
- [ ] Complete shadow-pilot evaluation.
- [ ] Obtain an explicit production-routing approval decision.

## Graph recommendation research

- [x] v6 human review completed.
- [x] 15,107 judgments and 39,414 preference pairs exported.
- [x] Independent GAT trained.
- [x] Hybrid GAT trained.
- [x] Validation evaluation completed.
- [x] Test evaluation completed.
- [x] Fusion calibration completed.
- [x] Semantic baseline outperformed graph/GAT models.
- [x] Graph production weight selected as 0.0.
- [x] Graph ranking kept disabled in production.
- [ ] Commit the final test report if it is intentionally part of the release.
- [ ] Keep the opened test split frozen; do not tune against it.

## Weather layer

- [x] Weather APIs return controlled responses.
- [x] Weather registry audit: 46 model runs, 168 forecast records, 46 integrity checks passed.
- [x] Three production-approved model runs exist for district 78.
- [x] 58 candidate model jobs trained without execution failures.
- [x] Weather test suite passed: 214 tests.
- [x] NASA daily Prophet source accepted by suitability scoring.
- [ ] Add `pytest` and `pytest-asyncio` to the rebuilt image verification record.
- [ ] Review model freshness warnings: observation lag, latest month missing, forecast horizon.
- [ ] Decide which additional districts/targets are eligible for formal approval.
- [ ] Do not approve candidates automatically.

## Future modules — Phase 4

- [ ] Neural collaborative filtering after real user-interaction data is collected.
- [ ] Genetic itinerary optimization.
- [ ] Group emotion context, only with an approved evidence and privacy design.
- [ ] Production graph ranking, only if future data materially improves results.

## Phase 5 — Evaluation and final integration

- [ ] Run the complete regression suite with a reproducible image.
- [x] Run all public API smoke tests: evidence in `data/reports/component1_public_api_smoke_2026-12-17.md`.
- [x] Run database, Qdrant, Redis, MinIO, and Airflow recovery drills: evidence in `data/reports/component1_recovery_drill_2026-12-19.md`.
- [x] Run load and latency checks: 20/20 recommendation requests returned `200 OK`; evidence in `data/reports/component1_load_latency_2026-12-19.md`.
- [ ] Complete credential rotation and close the security review. Scan evidence is recorded in `docs/COMPONENT1_SECURITY_REVIEW_2026-12-19.md`.
- [x] Reconcile release evidence with this checklist and record the production-scope decision.
- [x] Prepare final Component 1 demonstration report: `docs/COMPONENT1_FINAL_DEMONSTRATION_REPORT_2026-12-19.md`.
- [x] Make the production-scope decision for deferred modules: `docs/COMPONENT1_PRODUCTION_SCOPE_DECISION_2026-12-19.md`.

### Current release-gate notes

- [x] Post-restart recovery checks passed for FastAPI, Airflow, PostgreSQL, Redis, Qdrant, and MinIO.
- [x] Git security scan confirmed `.env` is not tracked and no literal provider credentials were found in `HEAD`.
- [x] Production unified-context flags verified disabled.
- [x] Recommendation load/latency test completed: 20/20 valid requests returned `200 OK`; evidence in `data/reports/component1_load_latency_2026-12-19.md`.

## Immediate next actions

1. Diagnose and resolve the content-based recommendation request that is currently hanging during
   the load/latency test.

2. Rerun the load/latency test only after receiving repeated `200 OK` responses.

   ```cmd
   docker compose exec -T fastapi-cutover python scripts/run_stage12_4g_tests.py
   ```

3. Record the latency evidence in the final Component 1 report.
4. Complete credential rotation and document the security review.
5. Prepare the final Component 1 demonstration report.
6. Keep seasonality, graph ranking, and unified reranking production routing disabled unless a new
   held-out validation evaluation demonstrates improvement.

Previously completed verification commands:

```cmd
docker compose exec -T fastapi-cutover python -m pytest tests/time_context tests/holiday_event tests/climate tests/recommendation -q
```

Expected evidence: `467 passed`.

```cmd
docker compose exec -T fastapi-cutover python -m pytest scripts/test_language_detection.py::TestCache -q
```

Expected evidence: `14 passed`.

8. Run the holiday/Poya test suite if calendar code changes:

   ```cmd
   docker compose exec -T fastapi-cutover python -m pytest tests/holiday_event -q
   ```

9. Smoke-test `/api/v1/calendar/holidays`, `/api/v1/calendar/poya-days`,
   `/api/v1/context/holiday-events/evaluate`, and
   `/api/v1/context/holiday-events/score`.
10. Do not reopen the completed 12.4G reviewer packet unless a new sampling protocol is approved.

