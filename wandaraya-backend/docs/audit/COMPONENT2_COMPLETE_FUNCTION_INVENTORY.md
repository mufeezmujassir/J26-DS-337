# Component 2 – Complete Function Inventory

Discovered via Python AST & Dart source inspection across **40 backend Python files (104 classes, 311 functions/methods)** and **18 Flutter Dart files (41 classes, ~70 methods)**.

| Module | Class / Key Functions | Purpose | Implemented? | Tested? | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `app/services/graph.py` | `MultimodalGraph`, `Node`, `Edge`, `GraphMode`, `get_connectivity_report`, `get_metadata` | 7-mode multigraph + connectivity & source metadata | Yes | Yes | PASS |
| `app/services/graph_builder.py` | `MultimodalGraphBuilder.build` | Builds & caches PostGIS/local multimodal graph | Yes | Yes | PASS |
| `app/services/road_graph_loader.py` | `RoadGraphLoader.load` | Loads PostGIS `roads` edges | Yes | Partial (DB offline) | PARTIAL |
| `app/services/station_loader.py` | `StationGraphLoader.load` | Loads PostGIS `train_stations` | Yes | Partial (DB offline) | PARTIAL |
| `app/services/rail_graph_loader.py` | `RailGraphLoader.load_into_graph` | 7 Sri Lanka railway corridors & SLR fares | Yes | Yes | PASS |
| `app/services/bus_graph_loader.py` | `BusGraphLoader.load_into_graph` | 60,967 NTC bus stages across 629+ routes | Yes | Yes | PASS |
| `app/services/transfer_loader.py` | `build_transfers`, `haversine` | Proximity walking/interchange transfers | Yes | Yes | PASS |
| `app/services/spatial.py` | `haversine_km`, `find_nearest_routable_node` | Spatial snapping within radius | Yes | Yes | PASS |
| `app/services/island_geocoder.py` | `IslandGeocoder` (`resolve`, `validate_coordinates`, `find_ambiguous_matches`, `reverse_geocode`) | All-island gazetteer + Nominatim fallback | Yes | Yes | PASS |
| `app/services/dijkstra.py` | `DijkstraRouter` + 7 cost models (`Distance`, `Time`, `Cost`, `Slower`, `Scenic`, `EnvironmentalRisk`, `MinTransfer`) | Multi-objective shortest-path routing + closure/hours/season filters | Yes | Yes | PASS |
| `app/services/ragro.py` | `RAGROOptimizer`, `RAGROChromosome`, `RouteSegmentEvaluation` | Genetic multi-objective optimizer + ablations + perf | Yes | Yes | PASS |
| `app/services/best_route_selector.py` | `BestRouteSelector` (`select_best_routes`, `normalize_objectives_minmax`, `compute_pareto_front_flags`, `deduplicate_candidates`) | 6-profile Pareto filtering & hard-constraint ranking | Yes | Yes | PASS |
| `app/services/environmental_risk_service.py` | `EnvironmentalRiskService` (`evaluate_segment_risk`, `aggregate_route_risk_by_length`, `assess_route`, `evaluate_ed_threshold`, `evaluate_three_stage_landslide_pipeline`), `DMCFutureAdapter` | Unified R_i = f(H_i,L_i,W_i,F_i,Q_i) + 3-stage pipeline | Yes | Yes | PASS (DMC CAP = BLOCKED) |
| `app/services/landslide_service.py` | `LandslideService` (`evaluate_segment_hazard_evidence`, `get_spatial_coverage_report`) | 194,016 LHZM, 1,967 polygons, 20,364 incidents, 3,347 inspections | Yes | Yes | PASS |
| `app/services/weather_risk_service.py` | `WeatherRiskService` (`assess_point_weather`, `assess_route_weather`) | OpenWeatherMap + R24/R72/R7 + stale handling | Yes | Yes | PASS |
| `app/services/flood_warning_service.py` | `FloodWarningService` (`score_river_discharge`, `assess_point_flood`, `assess_route_flood`) | Google Flood Hub / GloFAS v4 / GDACS LKA | Yes | Yes | PASS |
| `app/services/warning_service.py` | `OfficialWarningService` (`check_official_landslide_warnings`, `check_official_weather_warnings`) | DMC/NBRO/Met bulletin parsing (25 districts, 13 NBRO) | Yes | Yes | PASS |
| `app/services/elevation_service.py` | `ElevationService` (`assess_point_terrain`, `compute_slope_from_stencil`) | Copernicus/SRTM 90m DEM elevation & slope degrees | Yes | Yes | PASS |
| `app/services/fuel_service.py` | `FuelService` (`estimate_fuel_cost`, tariffs & catalog) | CEYPETCO fuel cost (km/L, L/100km, return trip) | Yes | Yes | PASS |
| `app/services/fare_verifier.py` | `FareVerifier.verify_fares` | Groq AI SLR/NTC fare audit | Yes | Partial (API key) | PARTIAL |
| `app/services/route_metrics.py` | `RouteMetricsService.calculate_metrics` | Distance, fare, time, transfer completeness | Yes | Yes | PASS |
| `app/services/road_distance_service.py` | `RoadDistanceService` | Empirical Sri Lanka city-pair distances | Yes | Yes | PASS |
| `app/services/route_validation.py` | `RouteValidationService` (`validate_route`, `validate_route_structure`) | API fallback + structural connectivity/constraint validation | Yes | Yes | PASS |
| `app/services/scenic_service.py` & `scenic_integration.py` | `ScenicService`, `associate_scenic_places` | Scenic scoring & route POI association | Yes | Yes | PASS |
| `app/services/route_chat_service.py` | `RouteChatbotService` (`process_message`, `_normalize_multilingual_text`, `handle_chat_turn`) | Guided multilingual (EN/SI/TA) Q&A backed by BestRouteSelector | Yes | Yes | PASS |
| `app/services/transit_providers.py` | `TransitProviderInterface` + 6 Sri Lankan adapters | Provider-independent bus/rail adapters | Yes | Yes | BLOCKED (External APIs) |
| `app/services/live_transit_service.py` | `LiveTransitTrackingEngine`, `TransitETAService`, `LiveGraphOverlayService` | Freshness, bus/rail ETA, non-destructive graph overlay | Yes | Yes | PASS |
| `app/routers/*.py` | `routes.py`, `fuel.py`, `route_validation.py`, `transit.py` | FastAPI endpoints (`/routes/*`, `/api/fuel-*`, `/api/transit/*`) | Yes | Yes | PASS |
| `wandaraya-frontend/lib/**` | `RouteOptimizerScreen`, `ChatbotHomeScreen`, `RouteMapView`, `TurnByTurnTimeline`, `RouteApiService`, `EnvironmentalRiskCard` | Flutter UI, Yellow/Red risk markers, live transit markers | Yes | Manual Chrome | PASS |
