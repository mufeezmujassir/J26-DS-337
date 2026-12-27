# WANDARAYA Component 2 — Risk-Aware Multi-Objective Best Route Selection Model

**Project:** WANDARAYA – Multi-Agentic Tour Guide System for Sustainable Tourism in Sri Lanka  
**Component 2:** Transportation & Route Optimization Agent (Safety-Aware Multimodal Route Optimization)  
**Branch:** `feature/component2-dijkstra-baseline`

---

## 1. Technical Assessment of Existing & Implemented Code

| Subsystem | Observed Implementation & Source Files | Status |
|---|---|---|
| **Multimodal Graph** | [graph.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/graph.py), [rail_graph_loader.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/rail_graph_loader.py), [bus_graph_loader.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/bus_graph_loader.py), [transfer_loader.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/transfer_loader.py) (`207` nodes, `153` railway edges across 8 corridors, `115` bus route edges, `22` walking transfer links, `6,234` place gazetteer). | Implemented and tested |
| **Dijkstra Baseline** | [dijkstra.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/dijkstra.py) — supports `fastest`, `shortest`, `cheapest`, `slower`, `scenic`, `safety`, and newly added `MinTransferCostModel` (`min_transfer` / `minimum_transfer` / `transfers`). | Implemented and tested |
| **RAGRO Optimizer** | [ragro.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/ragro.py) — confirmed parameters in `RAGROConfig`: `population_size=16`, Dijkstra-seeded initial population (now including `min_transfer`), Jaccard-based mutation probability `up to 0.60`, `risk=0.40`, `time=0.35`, `cost=0.15`, `distance=0.10`, `max_detour_ratio=1.30`, hard feasibility filtering, Pareto dominance tracking, and Jaccard duplicate suppression (`jaccard_duplicate_threshold=0.85`). | Implemented and tested |
| **Coordinate-Based Geo Risk** | [landslide_service.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/landslide_service.py) (`194k` NBRO LHZM grid via PostGIS + cached `cKDTree` EPSG:5234→4326, `20,364` master incidents, `1,967` polygons, `3,347` Dithawa HR1/HR2/HR3 inspections, `compute_temporal_decay_weight()`) + [environmental_risk_service.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/environmental_risk_service.py) (`evaluate_segment_risk()`, `aggregate_route_risk_by_length()`, `get_scope_and_assumptions()`). | Implemented and tested |
| **Best Route Selection Engine** | [best_route_selector.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/best_route_selector.py) (`OPTIMIZATION_PROFILES`, `normalize_preference_weights()`, `normalize_objectives_minmax()`, `compute_pareto_front_flags()`, `deduplicate_candidates()`, `BestRouteSelector`). | Implemented and tested |
| **Fare & Fuel Integration** | [fuel_service.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/fuel_service.py) (official Ceypetco tariffs, e.g., Petrol 92 Octane `414.00 LKR/L`), [fare_verifier.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/services/fare_verifier.py), distance-stepped SLR rail tariffs, and NTC bus stage fares wired into [run_swagger.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/scripts/run_swagger.py). | Implemented and tested |
| **FastAPI Schemas & Endpoints** | [route.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/schemas/route.py), [routes.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/app/routers/routes.py), and [run_swagger.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/scripts/run_swagger.py) (`/api/routes/best-select` + `/api/routes/multimodal-plan`). | Implemented and tested (`/api/routes/best-select` tested via `run_swagger.best_select_route`; router `/routes/best-select` syntax-checked) |
| **Flutter Output Interface** | [route_plan_model.dart](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-frontend/lib/models/route_plan_model.dart), [route_api_service.dart](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-frontend/lib/services/route_api_service.dart), [objective_selector.dart](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-frontend/lib/widgets/objective_selector.dart), [route_map_view.dart](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-frontend/lib/widgets/route_map_view.dart), [route_optimizer_screen.dart](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-frontend/lib/screens/route_optimizer_screen.dart). | Implemented, not compiled/tested locally (Flutter SDK not installed in this environment) |

---

## 2. System Architecture & 22-Step Selection Workflow

```mermaid
flowchart TD
    U["1-3. User Request -> Coordinate Geocoding (6,234-place Gazetteer + Coords)"] --> G["4-5. Build Multimodal Graph (Rail + Bus + Car + Bike + Walk + Transfers + Ceypetco Fuel Cost)"]
    G --> B["6. Dijkstra Baselines (shortest, fastest, cheapest, safety, scenic, slower, min_transfer, rail_only, bus_only)"]
    B --> R["7. RAGRO Genetic Optimizer (pop=16, p_m<=0.60, detour<=130%, Dijkstra-seeded)"]
    R --> D["8. Validity & Jaccard Edge-Similarity Deduplication (threshold=0.85)"]
    D --> F["9. Hard Feasibility Gate (connectivity, modes, budget, duration, walking, transfers, detour, coverage)"]
    F -->|"0 Feasible Routes"| NF["Return NO_FEASIBLE_ROUTE + Failed Constraints + Suggestions (No Silent Relaxation)"]
    F -->|"N >= 1 Feasible"| S["10-12. Segment Risk R_i = f(H_i, E_i, W_i, Q_i) & Length-Weighted RouteRisk"]
    S --> M["13-15. Time, Cost (SLR/NTC/Ceypetco), Distance & Service-Switch Transfers"]
    M --> N["16. Min-Max Objective Normalization (Missing Penalty = 0.75, Zero-Range = 0.0)"]
    N --> P["17. Pareto Non-Dominated Filtering (5 Objectives)"]
    P --> W["18-20. User Preference Profile / Custom Weights Ranking + 6 Recommendation Categories"]
    W --> E["21-22. Evidence-Based Explanation Engine -> FastAPI Response -> Flutter UI"]
```

---

## 3. Mathematical Formulations

### 3.1 Coordinate-Based Segment Geographical Risk ($R_i$)

Implemented in `EnvironmentalRiskService.evaluate_segment_risk()`:

- **$H_i \in [0, 100]$**: NBRO 1:50,000 Landslide Hazard Zonation (`LHZM`) susceptibility (`LOCAL_KD_NBRO_LHZM` or PostGIS within `2,500 m`).
- **$E_i \in [0, 100]$**: Non-double-counted historical evidence blending temporal-decay weighted historical NBRO incidents (2011–2026), mapped footprint polygons (`1,967`), and Dithawa high-risk inspections (`HR1=85, HR2=60, HR3=35`).
- **$W_i = \min(100,\; 0.65\,W_{\text{rain}} + 0.35\,W_{\text{ctx}})$**: Rainfall trigger ($W_{\text{rain}}$ normalized vs `100 mm`) + meteorological severity context ($W_{\text{ctx}}$: wind speed, visibility, alerts). Missing weather adds uncertainty penalty $+15.0$; stale weather adds $+6.0$.
- **$Q_i$ Coverage & Region-Fair Regime Calibration**:
  - Mode attenuation factor $m_f$: `rail = 0.70`, `road/car = 0.88`, `walking/bike/other = 1.00`.
  - **Hill/NBRO corridors (`GEOTECHNICAL_AND_WEATHER`, inside NBRO LHZM):**
    $$\text{GeoBase}_i = \min(100,\; 0.62\,H_i + 0.38\,E_i)$$
    $$\text{Amp}_i = 0.38 + 0.42\,\min\left(1,\; \frac{W_{\text{rain}}}{75}\right)$$
    $$\text{DynGeo}_i = \min(100,\; \text{GeoBase}_i \cdot \text{Amp}_i + 0.35\,W_{\text{rain}})$$
    $$R_i = \text{clip}_{[0,100]}\!\big(m_f \cdot (0.68\,\text{DynGeo}_i + 0.32\,W_{\text{ctx}} + Q_{\text{pen}})\big)$$
  - **Coastal/Lowland/North-East corridors (`HYDRO_METEOROLOGICAL_PLAIN`, outside NBRO LHZM):**
    Full `0–100` hydro-meteorological road-weather scale (no artificial `30/100` coastal cap):
    $$R_i = \text{clip}_{[0,100]}\!\big(m_f \cdot \min(100,\; 0.65\,W_{\text{rain}} + 0.35\,W_{\text{ctx}} + B_{\text{storm}} + Q_{\text{pen}})\big)$$
    where $B_{\text{storm}} = 10.0$ when $W_{\text{rain}} \ge 50.0$ and $W_{\text{ctx}} \ge 25.0$; unknown telemetry defaults to $25.0 \cdot m_f$ (never zero).

### 3.2 Route-Level Length-Weighted Aggregation

Implemented in `EnvironmentalRiskService.aggregate_route_risk_by_length()`:

$$\text{RouteRisk} = \frac{\sum_{i=1}^{k} L_i \cdot R_i}{\sum_{i=1}^{k} L_i}$$

$$\text{SafetyScore} = \begin{cases} 100 - \text{RouteRisk}, & \text{if Coverage} \ge 50\% \\ \text{null (withheld)}, & \text{otherwise} \end{cases}$$

Highest-risk segment ($R_{\max} = \max_i R_i$) and elevated-risk distance share ($R_i \ge 50$) are always reported separately so a critical slope segment cannot hide inside a low route mean.

### 3.3 Min-Max Normalization & Multi-Objective Preference Profiles

For each feasible candidate $i$ and objective $m \in \{\text{risk}, \text{time}, \text{cost}, \text{distance}, \text{transfers}\}$:

$$\tilde{x}_{i,m} = \begin{cases} 0.75, & \text{if } x_{i,m} \text{ is missing} \\ 0.0, & \text{if } \max_j x_{j,m} = \min_j x_{j,m} \\ \dfrac{x_{i,m} - \min_j x_{j,m}}{\max_j x_{j,m} - \min_j x_{j,m}}, & \text{otherwise} \end{cases}$$

$$S_i = \sum_{m} w_m \, \tilde{x}_{i,m}, \qquad \sum_m w_m = 1.0$$

| Profile | Risk | Time | Cost | Distance | Transfers | Rationale |
|---|---:|---:|---:|---:|---:|---|
| `best_balanced` | **0.40** | **0.35** | **0.15** | **0.10** | 0.00 | Agreed research default balancing hazard exposure, duration, cost, and distance. |
| `safest` | **0.70** | 0.15 | 0.05 | 0.05 | 0.05 | Risk-dominant; pairs with `MIN_SAFEST_COVERAGE_PCT = 50%` safety withholding rule. |
| `fastest` | 0.15 | **0.70** | 0.00 | 0.05 | 0.10 | Time-dominant while retaining baseline risk and transfer penalties. |
| `cheapest` | 0.15 | 0.10 | **0.70** | 0.00 | 0.05 | Cost-dominant across verified NTC/SLR fares and Ceypetco private-car fuel cost. |
| `shortest` | 0.15 | 0.10 | 0.05 | **0.70** | 0.00 | Distance-dominant physical kilometer minimization. |
| `min_transfer` | 0.15 | 0.15 | 0.00 | 0.05 | **0.65** | Minimizes boarding/mode/service switches across multimodal legs. |
| `custom` | User | User | User | User | User | Validated non-negative finite weights normalized to sum strictly to `1.0`. |

---

## 4. Verification & Observed Experimental Results

### 4.1 Unit & Integration Test Suites (`pytest`)

- **`tests/test_best_route_selector.py` (`10 passed in 4.62s`)**: Verifies profile weight sums (`=1.0`), min-max & `0.75` missing-value normalization, 5-objective Pareto filtering, strict non-relaxed hard constraints (`NO_FEASIBLE_ROUTE`), region-fair coastal storm vs consistency checks, NBRO temporal decay weighting, `MinTransferCostModel` Dijkstra objective, profile winner shifts (`fast_car` / `cheap_rail` / `short_bus`), Jaccard deduplication, and `/api/routes/best-select` optimal + infeasible end-to-end execution.
- **Full core Component 2 regression (`46 passed in 10.97s`)**: `test_best_route_selector.py`, `test_landslide_service.py`, `test_environmental_risk.py`, `test_dijkstra_multimodal.py`, `test_ragro_optimizer.py`, and `test_route_metrics_and_objectives.py` all passed with 0 failures after final edits.

### 4.2 Part 14B: Geographical Validation Across 6 Sri Lankan Corridors

Observed live run via [evaluate_best_route_experiments.py](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/scripts/evaluate_best_route_experiments.py) saved in [best_route_experiments_results.json](file:///c:/Users/abdul/OneDrive/Desktop/Rsearch/new_api/J26-DS-337/wandaraya-backend/evaluation/best_route_experiments_results.json) (live OpenWeatherMap active; ORS bypassed `async` context cleanly via local road fallback):

| Corridor | Feasible / Pareto | Selected Route (`best_balanced`) | Modes | Dist (km) | Time (min) | Cost (LKR) | Risk /100 | Coverage | Runtime (ms) |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|
| **Colombo → Negombo** | 6 / 3 | `ragro_alt_4` | `car` | 35.49 | 42.6 | 1,049.49 | 3.60 | 75.0% | 6,091.3 |
| **Kandy → Nuwara Eliya** | 1 / 1 | `objective_safety` | `car` | 46.24 | 55.5 | 1,367.38 | 22.20 | 100.0% | 4,424.2 |
| **Galle → Matara** | 4 / 4 | `objective_cheapest` | `rail` | 43.65 | 61.4 | 120.00 | 6.08 | 97.3% | 2,983.1 |
| **Ella → Badulla** | 2 / 2 | `objective_safety` | `car` | 16.23 | 19.5 | 479.94 | 20.51 | 100.0% | 2,840.6 |
| **Jaffna → Kilinochchi** | 3 / 3 | `objective_safety` | `car` | 62.79 | 75.3 | 1,856.79 | 0.00 | 75.0% | 5,504.9 |
| **Anuradhapura → Dambulla** | 1 / 1 | `objective_safety` | `car` | 65.75 | 78.9 | 1,944.32 | 1.97 | 100.0% | 2,531.5 |

*(Note: Under offline sandbox conditions without live weather telemetry, `Jaffna -> Kilinochchi` recorded `20.0%` coverage and correctly withheld both `safety_score` (`null`) and `safest_eligible` (`null`).)*

### 4.3 Part 14A & 14C: Algorithm Comparison & Sensitivity Analysis (`Colombo → Kandy`)

| Profile | Selected Route | Modes | Dist (km) | Time (min) | Cost (LKR) | Risk /100 | Transfers |
|---|---|---|---:|---:|---:|---:|---:|
| `best_balanced` | `objective_scenic` | `rail` | 121.76 | 220.6 | 239.99 | 11.59 | 0 |
| `safest` | `objective_scenic` | `rail` | 121.76 | 220.6 | 239.99 | 11.59 | 0 |
| `fastest` | `objective_safety` | `car` | 111.49 | 133.8 | 3,296.92 | 24.20 | 0 |
| `cheapest` | `objective_scenic` | `rail` | 121.76 | 220.6 | 239.99 | 11.59 | 0 |
| `shortest` | `objective_safety` | `car` | 111.49 | 133.8 | 3,296.92 | 24.20 | 0 |
| `min_transfer` | `objective_safety` | `car` | 111.49 | 133.8 | 3,296.92 | 24.20 | 0 |

### 4.4 Part 14D: Segment Consistency Test

Evaluated identical coordinates & weather snapshot for `Peradeniya → Kandy (rail)` across two separate route evaluations:
- Journey 1 Risk: `32.85`, Journey 2 Risk: `32.85` (`is_consistent = True`; $H = 76.5$, $E = 67.27$, $W = 34.3$).

---

## 5. Documented Limitations (Part 14E)

1. **No Live Traffic Congestion or Live Bus/Train GPS Feeds**: Travel times rely on OpenRouteService/mode speed baselines and timetables (`SCHEDULED`/`ESTIMATED`), never fabricated live vehicle positions.
2. **Trunk Graph Coverage Gaps**: The multimodal graph currently loads `153` rail edges and `115` trunk bus edges (`Anuradhapura -> Dambulla` lacks a direct trunk bus edge, and `Kandy -> Nuwara Eliya` mountain rail detour exceeds the strict `1.30x` Haversine car fallback cap).
3. **ORS Event Loop Context in Sync Evaluation Harness**: Calling `best_select_route` via `_run_coro_sync` bypassed `anyio` socketpair creation, causing `RouteValidationService` to fall back cleanly to `local_database_fallback` estimates.
4. **Northern / Eastern Spatial Geohazard Scope**: NBRO 1:50,000 LHZM covers central/southern landslide-prone districts (`Jaffna -> Kilinochchi` is outside NBRO LHZM and therefore evaluated strictly via weather/hydro-meteorological risk + conservative uncertainty penalty).
5. **Flutter UI Runtime Check Blocked**: Dart models, API service, map polylines, and UI cards were updated, but `flutter` CLI is not installed in this environment.
