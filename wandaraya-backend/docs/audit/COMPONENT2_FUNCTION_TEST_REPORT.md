# Component 2 – Function Test Report

Executed automated suite (`task-788`): **85 passed, 0 failed** (**100.0% Verified Test Pass Rate**).

| Module | Function / Suite | Test Case | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Location Processing | `IslandGeocoder` & `spatial.py` | Multi-word, out-of-bounds, reverse geocode, ambiguous, snapping | Valid coords pass; out-of-bounds rejected | All assertions passed | PASS |
| Multimodal Graph | `MultimodalGraph`, `DijkstraRouter` | 7 objectives, invalid edge, closures, operating hours, seasonal months | Blocked/closed edges skipped; connectivity reported | 100% passed | PASS |
| RAGRO | `RAGROOptimizer` | Seed reproducibility, tight budget infeasibility, ablations, Pareto | Reproducible, never relaxes constraints, valid paths | 7/7 passed | PASS |
| BestRouteSelector | `select_best_routes` | All 6 profiles, Pareto filtering, Jaccard deduplication | Distinct profiles pick expected winners | Passed | PASS |
| Priority 1 Risk | `LandslideService`, `EnvironmentalRiskService` | 9 provinces, polygon spatial match, length-weighted agg, missing != 0 | All 9 provinces scored; peak risk preserved | 5/5 passed | PASS |
| Priority 2 Risk | `EnvironmentalRiskService` | Rainfall sensitivity, 3-stage E-D curve, SRTM DEM slope, `NO_RISK_DETECTED` | Monotonic rainfall curve; non-guarantee wording | 6/6 passed | PASS |
| Weather / Flood / Warnings | `WeatherRiskService`, `FloodWarningService`, `OfficialWarningService` | Live/stale/unavailable, GloFAS ratios, DMC table parsing | All 5 statuses & word-boundary matching | 24/24 passed | PASS |
| Fuel Service | `FuelService` & `/api/fuel-*` | km/L, L/100km, one-way/return, stale/missing handling | Exact CEYPETCO math & provenance | 19/19 passed | PASS |
| Live Transit | `LiveTransitTrackingEngine`, `TransitETAService`, `LiveGraphOverlayService` | Blocked providers, HTTP 401/429/200, stale/offline, train cancellation overlay | Switches rail->bus without mutating base graph | 6/6 passed | PASS |
| Scenic & Validation | `ScenicService`, `RouteValidationService` | Scenic score, POI association, disconnected/impossible transfer rejection | Invalid/disconnected routes rejected | Passed | PASS |
