# WANDARAYA Component 2 – Live Transit API Documentation

Base Prefix: `/api/transit`

| Method & Path | Purpose |
| :--- | :--- |
| `GET /api/transit/providers` | Lists all 6 Sri Lankan transit provider adapters and configuration metadata. |
| `GET /api/transit/providers/status` | Summarizes `CONNECTED` vs `BLOCKED_BY_API_ACCESS` counts and health timestamps. |
| `GET /api/transit/vehicles/live` | Paginated live/stale/offline vehicle positions (`mode`, `provider_id`, `limit`, `offset`). |
| `GET /api/transit/vehicles/{vehicle_id}` | Single vehicle position, freshness, and source type. |
| `GET /api/transit/routes/{route_id}/vehicles` | Active vehicles matched to `route_id`. |
| `GET /api/transit/stops/{stop_id}/arrivals` | Stop arrivals with live GPS ETA or labeled `TIMETABLE_ESTIMATE` fallback. |
| `GET /api/transit/trains/{train_id}/status` | Railway-specific running status, delay, and cancellation state. |
| `GET /api/transit/routes/{route_id}/disruptions` | Active delays and cancellations for `route_id`. |
| `POST /api/transit/routes/recalculate` | Re-runs `DijkstraRouter` + `RAGROOptimizer` + `BestRouteSelector` over the live graph overlay. |
| `GET /api/transit/routes/{route_id}/live-status` | Combined vehicles, disruptions, and provider health for a route. |
| `POST /api/transit/demo/scenario` | **SIMULATED_DEMO only:** triggers/clears `bus_delay` or `train_cancellation` for Phase 12 demos. |
