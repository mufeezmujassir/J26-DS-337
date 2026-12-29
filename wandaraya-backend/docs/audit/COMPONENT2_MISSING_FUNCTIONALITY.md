# Component 2 – Missing Functionality & External Blockers

## 1. Blocked by External API Access / Institutional Permissions (Not Fabricated)
1. **6 Sri Lankan Live Transit Feeds** (`LMT-GO`, `Central Province TSA`, `Southern Province SP Bus`, `NTC Live GPS`, `Sri Lanka Railways Live`, `RDMNS`):
   - **Status:** `BLOCKED_BY_API_ACCESS` — adapters are implemented in `app/services/transit_providers.py` and activate via `.env` once authorized URLs/keys are obtained.
2. **Official Sri Lanka DMC CAP Flood Feed:**
   - **Status:** `NOT_INTEGRATED` (`DMCFutureAdapter` in `environmental_risk_service.py`) — live flood telemetry currently uses Open-Meteo GloFAS v4 + GDACS.
3. **Orographic 500m CNN/WRF Downscaling & GPM IMERG 30-min Satellite Feed:**
   - **Status:** `NOT_INTEGRATED` — explicitly disclosed in `evaluate_three_stage_landslide_pipeline()`.

## 2. Partial / Scope-Excluded Items
1. **Per-Service Departure Timetables in CSV Loaders:** `DijkstraRouter` enforces `operating_hours` and `available_months`, while local `bus_fares_clean.csv` / rail CSVs do not include full per-trip departure schedules (fixed `waiting_time_min = 10.0`).
2. **Live Micro-Traffic, Road Surface/Conditions, Accidents & Crime:** Explicitly excluded from Component 2 scope (confirmed by user).
3. **Flutter Automated Widget Tests:** Component 2 Flutter UI was verified live in Chrome (`route_optimizer_screen.dart`, `route_map_view.dart`, `turn_by_turn_timeline.dart`), while automated `flutter test` widget tests for the new live-transit markers were not run in this environment (`flutter` CLI not on sandbox PATH).
