# WANDARAYA Component 2 — SLIIT Panel Evaluation Response, Architecture & Validation Dossier

**Project:** WANDARAYA – Multi-Agentic Tour Guide System for Sustainable Tourism in Sri Lanka  
**Component 2:** Transportation & Route Optimization Agent (Safety-Aware Multimodal Route Optimization)  
**Branch:** `feature/component2-dijkstra-baseline`

---

## 1. Panel Feedback-to-Solution Mapping

### Feedback 1 — Geographical Fairness & "16 Historical Landslide Data"
- **Original feedback:** *"To get the safest path told that he use live weather and 16 historical landslide data. Considering about some specific areas it isn't fair."*
- **Identified weakness:**
  1. Panelists understood *"16"* as only 16 data rows rather than **16 calendar years** of records, and flagged regional unfairness where districts outside NBRO slope monitoring (e.g., Northern/Eastern/coastal lowlands) could look falsely risk-free (`0/100`) or be evaluated on an NBRO-only scale.
  2. Earlier corridor fallback distances used a flat `1.18x` Haversine ratio, causing winding hill-country transit routes (e.g., `BUS 47` Kandy→Nuwara Eliya) to fail the `130%` detour constraint.
- **Proposed solution:**
  1. Verified empirically in `All_Sri_Lanka_Master.csv` (`20,438` raw rows / `20,364` valid unique Sri Lankan coordinates across **16 primary years 2011–2026**, spanning `2008–2026` total across `13` slope districts), plus `194,016` 1:50,000 NBRO LHZM centroids, `3,347` Dithawa HR1/HR2/HR3 inspections (`8` districts), and `1,967` footprint polygons (`get_dataset_inventory_metadata()`).
  2. Replaced town-specific logic with coordinate-based, length-weighted segment evaluation $R_i = f(H_i, E_i, W_i, Q_i)$ using dual calibration: `GEOTECHNICAL_AND_WEATHER` (inside NBRO LHZM) vs `HYDRO_METEOROLOGICAL_PLAIN` (full `0–100` road-weather scale outside NBRO coverage), withholding `SafetyScore` and `safest_eligible` when coverage `< 50%` and never treating missing data as zero risk.
  3. Added terrain-aware road curvature fallback (`1.65x` highland vs `1.22x` lowland) and NTC `BUS 43` intermediate stop (`Anuradhapura <-> Dambulla`).
- **Actual files changed:** [landslide_service.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/landslide_service.py), [environmental_risk_service.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/environmental_risk_service.py), [bus_graph_loader.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/bus_graph_loader.py), [run_swagger.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/scripts/run_swagger.py).
- **Testing & evidence:** `47` unit/integration tests passed (`tests/test_best_route_selector.py` + 5 core suites), `Peradeniya -> Kandy (rail)` consistency test verified (`32.85 == 32.85`), coastal storm test verified `HYDRO_METEOROLOGICAL_PLAIN` full-scale scoring, and `Kandy -> Nuwara Eliya` + `Anuradhapura -> Dambulla` now yield multimodal Pareto alternatives.
- **Remaining limitations:** NBRO datasets remain geographically scoped to 13 landslide-monitored slope districts; riverine flood-inundation (DMC) is not integrated (`NOT_INTEGRATED`).

### Feedback 2 — Clear Overall System Architecture
- **Original feedback:** *"Need to have clear overall system architecture."*
- **Identified weakness:** Prior documentation described Component 2 in isolation without showing how Flutter, FastAPI routers, PostgreSQL/PostGIS, Qdrant, weather forecasting, replanning, and placeholder multi-agent orchestration files relate in the actual repository.
- **Proposed solution:** Audited all repository modules (`app/main.py`, `app/routers/*`, `app/services/*`, `app/knowledge_base/*`, `app/onboarding/*`, `app/replanning/*`, `app/weather_model/*`, and empty stubs `app/agents/graph.py`, `app/routers/recommend.py`, `app/schedular/trip_scheduler.py`), implemented clean nested-JSON orchestrator contract normalization (`BestRouteSelectionRequest`), and created Diagram A (verified system architecture) and Diagram B (13-stage Component 2 pipeline with I/O contracts).
- **Actual files changed:** [route.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/schemas/route.py), [routes.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/routers/routes.py), [run_swagger.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/scripts/run_swagger.py), [PANEL_EVALUATION_RESPONSE_AND_ARCHITECTURE.md](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/docs/PANEL_EVALUATION_RESPONSE_AND_ARCHITECTURE.md).
- **Testing & evidence:** Live HTTP `POST /api/routes/best-select` passed Section 6 nested orchestrator contract (`Weligama -> Nuwara Eliya`, `transport_modes`, `maximum_budget`, `safest`) + all 7 optimization profiles + `/routes/best-select` & `/routes/dijkstra`.
- **Remaining limitations:** `app/agents/graph.py`, `app/routers/recommend.py`, and `app/schedular/trip_scheduler.py` are still empty placeholder files (`0` bytes), so inter-agent cross-routing awaits Component 1/3 integration.

### Feedback 3 — Scope & Relevant Assumptions
- **Original feedback:** *"Consider the scope of route optimizations and make relevant assumptions."*
- **Identified weakness:** Travel times, public fares vs car fuel costs, missing telemetry, and out-of-scope real-time GPS/traffic assumptions were implicit rather than machine-readable and explicitly documented.
- **Proposed solution:** Added `EnvironmentalRiskService.get_scope_and_assumptions()` + `LandslideService.get_dataset_inventory_metadata()` returned directly inside `/api/routes/best-select` responses, explicitly separating measured/verified, scheduled, estimated, and unavailable fields, plus data quality tags (`VERIFIED`, `SCHEDULED`, `ESTIMATED`, `LIVE`, `STALE`, `UNKNOWN`) surfaced in both Web UI and Flutter UI.
- **Actual files changed:** [environmental_risk_service.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/environmental_risk_service.py), [landslide_service.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/landslide_service.py), [best_route_selector.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/best_route_selector.py), [index.html](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/static/index.html), [route_optimizer_screen.dart](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-frontend/lib/screens/route_optimizer_screen.dart).
- **Testing & evidence:** Verified API output contains structured `scope_and_assumptions`, `data_quality` per route/segment, and `NO_FEASIBLE_ROUTE` diagnostics; `47` core pytest tests + `14` fuel unit tests + live HTTP checks passed.
- **Remaining limitations:** Live traffic congestion, island-wide live bus/train GPS, and DMC flood APIs are not available locally; Flutter app compilation could not run locally without Flutter SDK.

---

## 2. Architecture Diagrams

### Diagram A — Overall WANDARAYA System Architecture (Verified Existing Modules vs Placeholders)

```mermaid
flowchart TB
    subgraph Clients["Presentation Layer"]
        FL["Flutter App (wandaraya-frontend/lib)"]
        WEB["Web Optimizer UI (static/index.html)"]
        NL["Text / Chat Route Query"]
    end

    subgraph API["FastAPI Layer (app/main.py & scripts/run_swagger.py)"]
        R_C2["Component 2 Routers: /api/routes/best-select, /api/routes/multimodal-plan, /routes/dijkstra, /api/fuel-cost/estimate, /api/route/validate"]
        R_WX["Weather Routers: /weather_context, /weather_forecasts"]
        STUB_ORCH["Planned Stubs (0-byte placeholders): app/agents/graph.py, app/routers/recommend.py, app/schedular/trip_scheduler.py"]
    end

    subgraph Agents["Implemented Domain Modules"]
        NLP_ONB["Onboarding Language Detection (app/onboarding/language_detection) + Route Chat Intent (route_chat_service.py)"]
        C2["Component 2 Agent: Dijkstra + RAGRO + BestRouteSelector + Segment Geo Risk + Ceypetco Fuel + SLR/NTC Fares"]
        KB["Knowledge Base & Semantic Retrieval (app/knowledge_base/retrieval/semantic_retriever.py + Qdrant + Airflow DAGs)"]
        WX_MOD["Weather Context & Prophet Forecasting (app/weather_model/)"]
        REPL["Disruption Detection (app/replanning/disruption_detection/detector.py)"]
    end

    subgraph Data["Persistence & External Sources"]
        PG["PostgreSQL + PostGIS (with local CSV/cKDTree fallback)"]
        QD["Qdrant Vector Index"]
        CSV["Local Datasets: NBRO (194k LHZM, 20.4k Incidents, 3.3k Inspections, 1.9k Polygons), SLR Rail, NTC Bus, Ceypetco Fuel, 6,234 Gazetteer"]
        EXT["External APIs: OpenWeatherMap, OpenRouteService, Groq Fare Audit"]
    end

    FL -->|HTTPS JSON| R_C2
    WEB -->|HTTP JSON| R_C2
    NL --> NLP_ONB
    NLP_ONB -.->|"Orchestrator contract supported by BestRouteSelectionRequest"| R_C2
    R_C2 --> C2
    R_WX --> WX_MOD
    STUB_ORCH -.->|"Placeholder (not yet wired)"| KB
    STUB_ORCH -.->|"Placeholder (not yet wired)"| C2
    STUB_ORCH -.->|"Placeholder (not yet wired)"| REPL
    C2 --> PG
    C2 --> CSV
    C2 --> EXT
    C2 --> WX_MOD
    KB --> QD
    KB --> PG
    WX_MOD --> PG
    R_C2 -->|"RankedRouteResponse + Explanations + Scope"| Clients
```

### Diagram B — Component 2 Detailed 13-Stage Optimization Pipeline

```mermaid
flowchart LR
    S1["1. Traveller Input (Flat or Nested Orchestrator JSON)"] --> S2["2. Schema Normalization, Validation & Gazetteer/Coords Geocoding"]
    S2 --> S3["3. Multimodal Graph (207+ nodes: Rail, Bus, Car+Ceypetco, Bike, Walk, Transfers)"]
    S3 --> S4["4. Dijkstra Baselines (shortest, fastest, cheapest, safety, scenic, slower, min_transfer, rail_only, bus_only)"]
    S4 --> S5["5. RAGRO Candidate Generation (pop=16, p_m<=0.60, detour<=130%, Jaccard deduplication)"]
    S5 --> S6["6. Hard Feasibility Gate (connectivity, modes, budget, duration, walk, transfers, detour, hazard flags)"]
    S6 --> S7["7. Coordinate Segment Risk R_i = f(H_i, E_i, W_i, Q_i) & Length-Weighted RouteRisk"]
    S7 --> S8["8. Min-Max Objective Normalization (missing penalty = 0.75, zero-range = 0.0)"]
    S8 --> S9["9. 5-Objective Pareto Dominance Filtering"]
    S9 --> S10["10. Preference-Based Ranking (6 Profiles + Normalized Custom Weights)"]
    S10 --> S11["11. Best Route & 6 Category Selection"]
    S11 --> S12["12. Dynamic Evidence Explanation & Data Quality Tags"]
    S12 --> S13["13. Web Comparison Map & Flutter UI (Segments, Alternatives, Hazard Layers)"]
```

**Stage I/O Contracts:**
- **Stage 1 → 2:** `BestRouteSelectionRequest` (`origin`, `destination`, `transport_modes`/`allowed_modes`, `maximum_budget`/`max_budget_lkr`, constraints, safety flags) → validated WGS-84 coordinates `(start_lat, start_lon)`, `(end_lat, end_lon)` and allowed mode set.
- **Stage 2 → 3:** Origin/destination coords + mode flags + terrain-calibrated driving benchmark (`RouteValidationService` / `car_graph_cost_lkr`) → `MultimodalGraph` with virtual `origin_point`/`destination_point` connectors.
- **Stage 3 → 4 → 5:** Graph + edge risk tags → `DijkstraPathResult` baseline seeds → `RAGROOptimizer.optimize()` (`distinct_alternatives` + `recommended_lowest_risk_route`).
- **Stage 5 → 6 → 7:** Raw candidates → `evaluate_candidate_route()` (`segments`, `RouteRisk`, `SafetyScore`, coverage `%`, confidence) → `check_feasibility()` (`eligible` list or `NO_FEASIBLE_ROUTE` diagnostics).
- **Stage 7 → 8 → 9 → 10:** Eligible routes → `normalize_objectives_minmax()` → `compute_pareto_front_flags()` → profile-weighted $S_i = \sum w_m \tilde{x}_{i,m}$ ranking.
- **Stage 10 → 13:** Ranked candidates + `recommendation_categories` + `scope_and_assumptions` + `explanation` → JSON response consumed by Web & Flutter UIs.

---

## 3. Research Scope, Assumptions & Data Truthfulness Policy

### In Scope
- Island-wide multimodal graph routing (`rail`, `bus`, `car`, `bike`, `walking`, walking transfers).
- Exact-weight Dijkstra baselines (`7` objectives + modal baselines) and RAGRO evolutionary optimization.
- Coordinate-based, length-weighted segment geographical risk (`NBRO LHZM`, 16-year incidents `2011–2026`, `Dithawa` inspections, hazard polygons, live/forecast rainfall & weather context).
- Regulated SLR rail tariffs (`1st/2nd/3rd` class), NTC bus stage fares, and Ceypetco private-vehicle fuel cost estimation (`414 LKR/L` Petrol 92 Octane baseline).
- Hard feasibility constraint enforcement, min-max normalization, Pareto non-dominance flagging, 6 preference profiles + custom weights, transparent explanations, Web & Flutter map comparison views.

### Outside Initial Verified Scope
- Complete island-wide live micro-traffic speed / probe congestion prediction.
- Island-wide real-time GPS tracking of all public buses and SLR locomotives.
- Deterministic landslide occurrence prediction (system assesses vulnerability & trigger context only).
- Comprehensive crime, road-accident blackspot, and live riverine flood inundation (`DMC` currently `NOT_INTEGRATED`).
- Inter-agent autonomous multi-day replanning across stubbed modules (`app/agents/graph.py`, `app/routers/recommend.py`).

### Measurement & Data Provenance Distinction
- **Verified:** Official SLR/NTC gazetted tariffs, official Ceypetco fuel prices (`fuel_service.py`), NBRO datasets (`All_Sri_Lanka_Master.csv`, `LHMP_LHZM_50000_ALL_LHMP_50000.csv`, `All_Sri_Lanka_Dithawa_HR_Inspections.csv`, `All_Sri_Lanka_Polygons.csv`).
- **Scheduled:** Railway & trunk bus timetable durations.
- **Live / Stale:** OpenWeatherMap point forecasts + NBRO/Met official alert scraping (when online and cached within validity window).
- **Estimated / Unknown:** Local road speeds/curvatures when OpenRouteService fails over, fallback `14.0 km/L` fuel benchmark when no vehicle spec is chosen, missing-data uncertainty (`0.75` normalized penalty, `+15.0` risk uncertainty penalty, `SafetyScore = null` when coverage `< 50%`).

---

## 4. Progress Presentation Material (Slide-by-Slide Outline)

1. **Title & Research Problem:** *WANDARAYA Component 2 — Safety-Aware Multimodal Route Optimization for Sri Lanka*; moving beyond single-objective shortest paths to joint risk, time, cost, distance & transfer trade-offs.
2. **Response to SLIIT Panel Feedback (Overview):** 3 targeted upgrades—(1) Geographic fairness & 16-year NBRO clarifications, (2) Verified WANDARAYA + Component 2 architectures, (3) Explicit scope, assumptions & orchestrator integration.
3. **Resolving Geographical Fairness ("16 Historical Data"):** Data audit confirming `20,364` valid incidents over `2011–2026` (`16` primary years; `2008–2026` total) + `194k` LHZM grid + `3,347` inspections + `1,967` polygons; dual `GEOTECHNICAL_AND_WEATHER` vs `HYDRO_METEOROLOGICAL_PLAIN` scoring + coverage withholding `< 50%`.
4. **System & Component 2 Architecture:** Diagram A (actual Flask/FastAPI routers, PG/PostGIS, Qdrant, Weather, Onboarding, Replanning vs empty stubs) & Diagram B (13-stage optimization pipeline & JSON contracts).
5. **Multi-Objective Optimization Model:** `Dijkstra` (`7` objectives + modal baselines) → `RAGRO` (`pop=16`, `p_m<=0.60`, `detour<=130%`, `40/35/15/10`) → Hard Constraints → Min-Max Normalization → Pareto Front → `6` Preference Profiles + Custom Weights.
6. **Empirical Validation Across 6 Sri Lankan Corridors:** Results table (`Colombo–Negombo`, `Kandy–Nuwara Eliya`, `Galle–Matara`, `Ella–Badulla`, `Jaffna–Kilinochchi`, `Anuradhapura–Dambulla`), sensitivity shifts (`best_balanced`/`safest`/`cheapest` vs `fastest`/`shortest`), and segment consistency (`32.85 == 32.85`).
7. **Live Demo Flow & Group Orchestration Contract:** `Weligama -> Nuwara Eliya` nested JSON (`["bus", "train", "walking"]`, budget `<= 2000 LKR`, `safest`) live on FastAPI + Web Map UI + Flutter client, plus honest limitations & next steps.
