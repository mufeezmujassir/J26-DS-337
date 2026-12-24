# WANDARAYA Component 2 – Live Transit Baseline Audit

## 1. Existing Component 2 Architecture Audited
| Area | Existing Implementation | Status |
| :--- | :--- | :--- |
| **Transport Graph** | `MultimodalGraph`, `Node`, `Edge`, `GraphMode` (`road`, `bus`, `rail`, `walking`, `transfer`, `bike`, `car`) in `app/services/graph.py` | **Already implemented** |
| **Graph Loaders** | `RoadGraphLoader`, `StationGraphLoader`, `BusGraphLoader` (`bus_fares_clean.csv`, 60,967 rows / 629+ routes), `RailGraphLoader` (7 corridors), `build_transfers()` | **Already implemented** |
| **Database Models** | `BusFare`, `TrainStation`, `TrainFare` in `app/models/transport.py`; `Road` in `app/models/roads.py` | **Already implemented (static only)** |
| **Routing & Optimization** | `DijkstraRouter` (7 objectives + `operating_hours`/`available_months`/`is_closed`), `RAGROOptimizer`, `BestRouteSelector` | **Already implemented** |
| **Route APIs** | `POST /routes/dijkstra`, `POST /routes/best-select`, `POST /routes/chat`, `POST /route/validate` | **Already implemented** |
| **Flutter UI** | `RouteOptimizerScreen`, `ChatbotHomeScreen`, `RouteMapView`, `TurnByTurnTimeline`, `RouteApiService` | **Already implemented (static + risk)** |
| **Live Bus/Train Tracking** | No live vehicle GPS ingestion, ETA, delay/cancellation overlay, or `/api/transit/*` endpoints | **Missing** |
| **External Sri Lankan Transit Feeds** | LMT-GO, Central Province TSA, Southern Province, NTC, Sri Lanka Railways eServices, RDMNS | **Blocked by API Access** (no authorized public/documented open API keys or feeds) |
