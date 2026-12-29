# Component 2 – End-to-End Test Report

## Live Server Verification (`http://127.0.0.1:8000`, `task-798`)
1. **`GET /api/fuel-prices`:** `200 OK` — returned 5 verified CEYPETCO retail tariffs.
2. **`POST /api/routes/best-select` (`Colombo -> Kandy`, `safest`):** `200 OK` — `status: "OPTIMAL"`, `recommended_route: "Scenic Alternative Route"`, `route_risk: 15.41`.
3. **`POST /api/routes/best-select` (`Weligama -> Ella`, `best_balanced`):** `200 OK` — `status: "OPTIMAL"`, `178.43 km`, `232.8 min`, `LKR 398.93`, `route_risk: 13.93`, `max_segment_risk: 32.24`, `coverage_pct: 100.0%` (`HIGH`).
4. **`POST /api/routes/best-select` (`Batticaloa -> Polonnaruwa`, live vs `2026-12-09`):**
   - Past date (`2026-12-09`): `coverage_pct: 20.0%` (`LOW`), `safety_score: null`, `route_risk: 33.26` (seasonal climatology + missing penalty).
   - Live today: `coverage_pct: 64.6%` (`MODERATE`), `safety_score: 94.26`, `route_risk: 5.74`, `max_segment_risk: 29.05`.
5. **`POST /api/routes/chat` (`Colombo to Kandy by train safest` + Sinhala/Tamil inputs):** `200 OK` — `ready_for_optimization: true`, returned ranked itinerary.
6. **Live Transit Reoptimization (`test_live_transit_integration.py`):** Simulated train cancellation disabled affected rail edge in scoped overlay and recalculated via bus (`modes: ['bus', ...]`), leaving base graph intact.
