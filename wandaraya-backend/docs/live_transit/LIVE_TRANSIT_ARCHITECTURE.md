# WANDARAYA Component 2 – Live Transit Integration Architecture

```
+-------------------------------------------------------------------+
|                     TransitProviderInterface                      |
|  - LankaMetroTransitAdapter   (BLOCKED_BY_API_ACCESS unless key)  |
|  - CentralProvinceBusAdapter  (BLOCKED_BY_API_ACCESS unless key)  |
|  - SouthernProvinceBusAdapter (BLOCKED_BY_API_ACCESS unless key)  |
|  - NTCBusTrackingAdapter      (BLOCKED_BY_API_ACCESS unless key)  |
|  - SriLankaRailwayAdapter     (BLOCKED_BY_API_ACCESS unless key)  |
|  - CommunityTrainStatusAdapter(BLOCKED_BY_API_ACCESS unless key)  |
+---------------------------------+---------------------------------+
                                  | Independent error handling & health
                                  v
+-------------------------------------------------------------------+
|                 LiveTransitTrackingEngine                         |
|  - GPS validation (Sri Lanka bounds), route matching              |
|  - Freshness thresholds -> LIVE / DELAYED / STALE / OFFLINE       |
|  - Preserves last known position without faking live GPS          |
+---------------------------------+---------------------------------+
                                  |
          +-----------------------+-----------------------+
          v                                               v
+-------------------------------+       +---------------------------+
|     TransitETAService         |       | LiveGraphOverlayService   |
| - Bus ETA (speed/dist/delay)  |       | - Non-destructive overlay |
| - Rail ETA (station sequence) |       |   over MultimodalGraph    |
| - Timetable fallback labeled  |       | - Keeps env risk separate |
+-------------------------------+       +-------------+-------------+
                                                      |
                                                      v
                              +-------------------------------------+
                              | DijkstraRouter / RAGROOptimizer /   |
                              | BestRouteSelector (Reoptimization)  |
                              +-------------------------------------+
                                                      |
                                                      v
                              +-------------------------------------+
                              | FastAPI /api/transit/* + Flutter UI |
                              +-------------------------------------+
```
