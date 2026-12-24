# WANDARAYA Component 2 – Live Transit Test Report

Test Suite: `wandaraya-backend/tests/test_live_transit_integration.py`

## Covered Scenarios
1. **Provider Tests:** Unconfigured `BLOCKED_BY_API_ACCESS` state for all 6 adapters, HTTP `401` auth failure, HTTP `429` rate limit (`DEGRADED`), and valid HTTP `200` JSON ingestion (`CONNECTED`).
2. **Live Tracking Tests:** `LIVE`, `STALE` (`LAST_KNOWN_GPS` preservation), `OFFLINE`, and out-of-bounds Sri Lanka GPS rejection (`UNKNOWN`).
3. **ETA Tests:** Bus live GPS ETA with delay, bus `TIMETABLE_ESTIMATE` fallback, railway `DELAYED` ETA, and railway `CANCELLED` ETA (`estimated_arrival=None`).
4. **Routing & Overlay Tests:** Train cancellation disables affected rail edge in scoped overlay (`base_graph` untouched), triggering recalculation via Bus.
5. **FastAPI Endpoint Tests:** `/api/transit/providers/status`, `/api/transit/demo/scenario`, `/api/transit/vehicles/live`, and `/api/transit/stops/{stop_id}/arrivals`.
