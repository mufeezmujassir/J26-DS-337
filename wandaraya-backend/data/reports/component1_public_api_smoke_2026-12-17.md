# Component 1 Public API Smoke Test

Date: 2026-12-17  
Base URL: `http://localhost:8000`

## Results

| Area | Endpoint | Result |
|---|---|---|
| Health | `GET /health` | `200 OK`; database, Redis, and Qdrant healthy |
| Attraction list | `GET /api/v1/knowledge-base/attractions?limit=1` | `200 OK` |
| Attraction detail | `GET /api/v1/knowledge-base/attractions/1` | `200 OK` |
| Holidays | `GET /api/v1/calendar/holidays?limit=5` | `200 OK` |
| Poya days | `GET /api/v1/calendar/poya-days?limit=5` | `200 OK` |
| Weather forecasts | `GET /api/v1/weather/forecasts/1` | `200 OK`; no approved forecast available |
| Weather status | `GET /api/v1/weather/forecasts/1/status` | `200 OK`; no persisted model available for district 1 |
| Content recommendation | `POST /api/v1/recommendations/content-based` | `200 OK`; 20 candidates retrieved, 5 recommendations returned |
| Holiday context | `POST /api/v1/context/holiday-events/evaluate` | `200 OK` |
| Malformed holiday request | Invalid date/missing fields | `422 Unprocessable Entity` |
| Empty recommendation interest | Empty `interests` | `422 Unprocessable Entity` |
| Missing attraction | `GET /api/v1/knowledge-base/attractions/999999` | `404 Not Found` |

The first recommendation request required model warm-up; subsequent model loading was successful.
No tested endpoint returned an unexpected `500` response.
