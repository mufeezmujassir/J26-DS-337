# WANDARAYA Component 2 – Live Transit Demonstration Guide

## 1. Normal State (No Authorized External Keys Configured)
1. Start backend: `python scripts/run_swagger.py`
2. Check providers: `GET /api/transit/providers/status` -> shows all 6 Sri Lankan providers honestly marked `BLOCKED_BY_API_ACCESS`.
3. Recalculate without live GPS: `POST /api/transit/routes/recalculate` -> uses timetable estimates and returns `LIVE_DATA_UNAVAILABLE` notification (zero fake GPS).

## 2. Simulated Disruption Demo (Clearly Labeled `SIMULATED_DEMO`)
1. Trigger a simulated train cancellation or bus delay:
   `POST /api/transit/demo/scenario` with `{"scenario": "train_cancellation", "route_id": "rail_colombo->rail_kandy"}`
   (or `"scenario": "bus_delay", "route_id": "bus_colombo->bus_kandy", "delay_minutes": 25`).
2. Call `POST /api/transit/routes/recalculate` with `{"origin": "Colombo", "destination": "Kandy"}` -> observes `recalculation_triggered: true`, `applied_disruptions`, `notifications`, and updated alternative route.
3. Open Flutter (`flutter run -d chrome`), click **Optimize Routes** -> live/demo vehicle markers (`🚌` / `🚆`) appear on the map with provider, `source_type`, and timestamp popup.
4. Clear demo state: `POST /api/transit/demo/scenario` with `{"scenario": "clear"}`.
