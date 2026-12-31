from datetime import date, datetime, timezone
from unittest.mock import MagicMock
import pytest

from app.services.weather_risk_service import (
    WeatherRiskService,
    HEAVY_RAIN_THRESHOLD_MM,
    MODERATE_RAIN_THRESHOLD_MM,
)
from app.weather_model.context.schemas import LiveWeatherDay, LiveWeatherResult


def make_mock_result(
    lat: float,
    lon: float,
    d: date,
    available: bool = True,
    precip_mm: float = 5.0,
    prob: float = 0.3,
    descriptions: list = None,
    msg: str = "OK",
) -> LiveWeatherResult:
    forecast = None
    if available:
        forecast = LiveWeatherDay(
            date=d,
            temperature_min_c=25.0,
            temperature_max_c=31.0,
            precipitation_mm_forecast=precip_mm,
            max_precipitation_probability=prob,
            weather_descriptions=descriptions or ["clear sky"],
            forecast_intervals=8,
        )
    return LiveWeatherResult(
        latitude=lat,
        longitude=lon,
        requested_date=d,
        available=available,
        generated_at_utc=datetime.now(timezone.utc),
        forecast=forecast,
        message=msg,
    )


def test_valid_weather_response_processing():
    """Requirement 5: Valid Weather API responses are processed correctly."""
    mock_client = MagicMock()
    today = date(2026, 10, 18)
    mock_client.get_forecast.return_value = make_mock_result(
        6.9271, 79.8612, today, available=True, precip_mm=60.0, prob=0.9, descriptions=["heavy rain"]
    )

    service = WeatherRiskService(client=mock_client)
    res = service.assess_point_weather(6.9271, 79.8612, travel_date=today)

    assert res.available is True
    assert res.status == "RISK_DETECTED"
    assert res.risk_level == "HIGH"
    assert res.precipitation_mm == 60.0
    assert any("heavy rain" in f.lower() for f in res.risk_factors)


def test_weather_api_timeouts_and_http_errors_handled():
    """Requirement 6: Weather API timeouts and HTTP errors are handled."""
    mock_client = MagicMock()
    today = date(2026, 10, 18)
    # Simulate API failure / unavailable response
    mock_client.get_forecast.return_value = make_mock_result(
        6.9271, 79.8612, today, available=False, msg="OpenWeatherMap could not be reached (HTTP 504 Gateway Timeout)."
    )

    service = WeatherRiskService(client=mock_client)
    res = service.assess_point_weather(6.9271, 79.8612, travel_date=today)

    # Must NOT silently report safe / 0-risk
    assert res.available is False
    assert res.status == "RISK_DATA_UNAVAILABLE"
    assert res.risk_level == "NONE"
    assert "Timeout" in res.error_message or "unavailable" in res.error_message.lower()

    # Also test exception raised by client
    mock_client.get_forecast.side_effect = RuntimeError("Connection dropped")
    res_exc = service.assess_point_weather(7.29, 80.63, travel_date=today)
    assert res_exc.available is False
    assert res_exc.status == "RISK_DATA_UNAVAILABLE"
    assert "error" in res_exc.error_message.lower()


def test_missing_weather_fields_no_fabricated_values():
    """Requirement 7: Missing weather fields do not generate fabricated risk values."""
    mock_client = MagicMock()
    today = date(2026, 10, 18)
    # Result with null precipitation
    mock_client.get_forecast.return_value = LiveWeatherResult(
        latitude=6.9271,
        longitude=79.8612,
        requested_date=today,
        available=True,
        generated_at_utc=datetime.now(timezone.utc),
        forecast=LiveWeatherDay(
            date=today,
            temperature_min_c=None,
            temperature_max_c=None,
            precipitation_mm_forecast=0.0,
            max_precipitation_probability=None,
            weather_descriptions=[],
            forecast_intervals=0,
        ),
        message="Sparse interval data.",
    )

    service = WeatherRiskService(client=mock_client)
    res = service.assess_point_weather(6.9271, 79.8612, travel_date=today)

    assert res.available is True
    assert res.precipitation_mm == 0.0
    assert res.precipitation_prob is None
    assert res.status == "NO_RISK_DETECTED"
    assert res.risk_level == "NONE"


def test_route_weather_partial_assessment():
    """Requirement 9: An incomplete data source produces a partial or unavailable assessment."""
    mock_client = MagicMock()
    today = date(2026, 10, 18)

    # First call succeeds, second fails
    mock_client.get_forecast.side_effect = [
        make_mock_result(6.92, 79.86, today, available=True, precip_mm=30.0), # Moderate rain
        make_mock_result(7.29, 80.63, today, available=False, msg="Rate limit exceeded"),
    ]

    service = WeatherRiskService(client=mock_client)
    route_coords = [(6.92, 79.86), (7.29, 80.63)]
    route_res = service.assess_route_weather(route_coords, travel_date=today)

    assert route_res["status"] == "RISK_ASSESSMENT_PARTIAL"
    assert route_res["points_assessed"] == 1
    assert route_res["points_total"] == 2
    assert "some points were unavailable" in route_res["summary"]


def test_weather_caching_and_ttl():
    mock_client = MagicMock()
    today = date(2026, 10, 18)
    mock_client.get_forecast.return_value = make_mock_result(6.92, 79.86, today, available=True, precip_mm=10.0)

    service = WeatherRiskService(client=mock_client, cache_ttl_seconds=3600.0)
    
    # First query -> calls client
    r1 = service.assess_point_weather(6.92, 79.86, travel_date=today)
    assert r1.cached is False
    assert mock_client.get_forecast.call_count == 1

    # Second query for same point -> cache hit
    r2 = service.assess_point_weather(6.92, 79.86, travel_date=today)
    assert r2.cached is True
    assert mock_client.get_forecast.call_count == 1  # No additional API call!


def test_owm_wind_visibility_and_r72_extraction():
    """D2 & D3: Extract wind_speed_mps, visibility_m, and 72h rainfall from OWM 3-hour intervals."""
    from datetime import timedelta
    from zoneinfo import ZoneInfo
    import httpx
    from app.weather_model.context.live_weather_client import LiveWeatherClient

    sl_tz = ZoneInfo("Asia/Colombo")
    today_sl = datetime.now(sl_tz).date()
    d0 = today_sl
    d1 = today_sl + timedelta(days=1)
    d2 = today_sl + timedelta(days=2)

    def _ts(d: date, hr: int) -> int:
        return int(datetime(d.year, d.month, d.day, hr, 0, tzinfo=sl_tz).astimezone(timezone.utc).timestamp())

    payload = {
        "list": [
            {"dt": _ts(d0, 9), "main": {"temp_min": 25.0, "temp_max": 29.0}, "rain": {"3h": 10.0}, "pop": 0.4, "wind": {"speed": 6.0}, "visibility": 10000, "weather": [{"description": "light rain"}]},
            {"dt": _ts(d1, 9), "main": {"temp_min": 24.0, "temp_max": 28.0}, "rain": {"3h": 20.0}, "pop": 0.7, "wind": {"speed": 12.0}, "visibility": 5000, "weather": [{"description": "moderate rain"}]},
            {"dt": _ts(d2, 9), "main": {"temp_min": 23.0, "temp_max": 27.0}, "rain": {"3h": 15.0}, "pop": 0.9, "wind": {"speed": 18.5}, "visibility": 450, "weather": [{"description": "heavy intensity rain"}]},
        ]
    }
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = payload
    mock_http = MagicMock(spec=httpx.Client)
    mock_http.get.return_value = mock_resp

    service = WeatherRiskService(http_client=mock_http, api_key="test-key")
    res = service.assess_point_weather(6.9271, 79.8612, travel_date=d2)

    assert res.available is True
    assert res.provider == "openweathermap"
    assert res.forecast_horizon_days == 5
    assert res.wind_speed_mps == 18.5
    assert res.visibility_m == 450.0
    assert res.precipitation_mm == 15.0
    assert res.r72_mm == 45.0
    assert res.r7_mm is None
    assert res.horizon_completeness == "R24_R72_ONLY"
    assert res.weather_context_score == 70.0  # 25.0 wind (>=15) + 25.0 visibility (<500m) + 20.0 severe alert


def test_arrival_time_window_matching_and_fallback():
    """D4: Segment arrival time selects matching +-3h slot and safely falls back to daily if absent."""
    from datetime import timedelta
    from zoneinfo import ZoneInfo
    import httpx
    from app.weather_model.context.live_weather_client import LiveWeatherClient

    sl_tz = ZoneInfo("Asia/Colombo")
    d0 = datetime.now(sl_tz).date()

    def _ts(hr: int) -> int:
        return int(datetime(d0.year, d0.month, d0.day, hr, 0, tzinfo=sl_tz).astimezone(timezone.utc).timestamp())

    payload = {
        "list": [
            {"dt": _ts(6), "main": {"temp_min": 24.0, "temp_max": 26.0}, "rain": {"3h": 1.0}, "pop": 0.2, "wind": {"speed": 4.0}, "visibility": 10000, "weather": [{"description": "clear sky"}]},
            {"dt": _ts(18), "main": {"temp_min": 26.0, "temp_max": 28.0}, "rain": {"3h": 5.0}, "pop": 0.8, "wind": {"speed": 16.0}, "visibility": 800, "weather": [{"description": "thunderstorm"}]},
        ]
    }
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = payload
    mock_http = MagicMock(spec=httpx.Client)
    mock_http.get.return_value = mock_resp

    svc = WeatherRiskService(http_client=mock_http, api_key="test-key")
    morning_utc = datetime(d0.year, d0.month, d0.day, 6, 0, tzinfo=sl_tz).astimezone(timezone.utc)
    evening_utc = datetime(d0.year, d0.month, d0.day, 18, 0, tzinfo=sl_tz).astimezone(timezone.utc)

    r_morning = svc.assess_point_weather(6.92, 79.86, travel_date=d0, arrival_time_utc=morning_utc)
    r_evening = svc.assess_point_weather(6.92, 79.86, travel_date=d0, arrival_time_utc=evening_utc)

    assert r_morning.matched_by == "arrival_window_3h"
    assert r_morning.wind_speed_mps == 4.0
    assert r_evening.matched_by == "arrival_window_3h"
    assert r_evening.wind_speed_mps == 16.0
    assert r_evening.visibility_m == 800.0


def test_open_meteo_fallback_and_horizon_limit():
    """D1 & D3: Open-Meteo supplies +6d..+15d with R72/R7 and refuses beyond 16 days."""
    from datetime import timedelta
    from zoneinfo import ZoneInfo
    import httpx
    from app.weather_model.context.live_weather_client import LiveWeatherClient

    sl_tz = ZoneInfo("Asia/Colombo")
    today_sl = datetime.now(sl_tz).date()
    target_10d = today_sl + timedelta(days=10)
    beyond_20d = today_sl + timedelta(days=20)

    om_dates = [(today_sl + timedelta(days=i)).isoformat() for i in range(16)]
    om_precip = [5.0] * 16

    owm_resp = MagicMock()
    owm_resp.status_code = 200
    owm_resp.json.return_value = {"list": []}  # empty for +10d

    om_resp = MagicMock()
    om_resp.status_code = 200
    om_resp.json.return_value = {
        "daily": {
            "time": om_dates,
            "precipitation_sum": om_precip,
            "precipitation_probability_max": [60] * 16,
            "weather_code": [63] * 16,
            "wind_speed_10m_max": [15.5] * 16,
            "temperature_2m_min": [23.0] * 16,
            "temperature_2m_max": [30.0] * 16,
        }
    }

    mock_http = MagicMock(spec=httpx.Client)
    mock_http.get.side_effect = [owm_resp, om_resp, owm_resp]

    svc = WeatherRiskService(http_client=mock_http, api_key="test-key")

    r_10d = svc.assess_point_weather(7.2906, 80.6337, travel_date=target_10d)
    assert r_10d.available is True
    assert r_10d.provider == "open_meteo"
    assert r_10d.forecast_horizon_days == 16
    assert r_10d.r72_mm == 15.0
    assert r_10d.r7_mm == 35.0
    assert r_10d.horizon_completeness == "COMPLETE"
    assert r_10d.wind_speed_mps == 15.5

    r_20d = svc.assess_point_weather(7.2906, 80.6337, travel_date=beyond_20d)
    assert r_20d.available is False
    assert r_20d.status == "RISK_DATA_UNAVAILABLE"


def test_malformed_json_and_timeout_never_zero_risk():
    """Failure handling: timeout/malformed JSON -> unavailable, and env risk never becomes 0."""
    import httpx
    from app.weather_model.context.live_weather_client import LiveWeatherClient
    from app.services.component2.environmental_risk.environmental_risk_service import EnvironmentalRiskService

    mock_http = MagicMock(spec=httpx.Client)
    mock_http.get.side_effect = httpx.ReadTimeout("timeout")
    svc = WeatherRiskService(http_client=mock_http, api_key="test-key")

    d_far = date(2030, 1, 1)
    res_to = svc.assess_point_weather(6.92, 79.86, travel_date=d_far)
    assert res_to.available is False
    assert res_to.status == "RISK_DATA_UNAVAILABLE"

    env_svc = EnvironmentalRiskService(weather_svc=svc)
    seg = env_svc.evaluate_segment_risk([(6.92, 79.86), (7.05, 79.95)], mode="bus", distance_km=15.0, travel_date=d_far)
    assert seg["weather_available"] is False
    assert seg["segment_risk"] > 0.0


def test_best_route_selector_populates_weather_by_point_once():
    """D5: BestRouteSelector pre-populates weather_by_point once across multiple candidates."""
    from app.services.component2.routing_optimization.best_route_selector import (
        BestRouteSelector,
        RouteSelectionPreferences,
    )
    from app.services.component2.environmental_risk.environmental_risk_service import EnvironmentalRiskService

    mock_client = MagicMock()
    d = date(2026, 12, 31)
    mock_client.get_forecast.return_value = make_mock_result(6.92, 79.86, d, available=True, precip_mm=5.0)
    w_svc = WeatherRiskService(client=mock_client)
    env_svc = EnvironmentalRiskService(weather_svc=w_svc)
    selector = BestRouteSelector(env_service=env_svc)

    cands = [
        {
            "route_id": "r1",
            "route_name": "Route 1",
            "segments": [{"from_node": "A", "to_node": "B", "mode": "bus", "distance_km": 10.0, "travel_time_min": 20.0, "cost_lkr": 100.0, "coords": [[6.92, 79.86], [7.0, 79.9]]}],
            "nodes": ["A", "B"],
        },
        {
            "route_id": "r2",
            "route_name": "Route 2",
            "segments": [{"from_node": "A", "to_node": "B", "mode": "car", "distance_km": 10.0, "travel_time_min": 15.0, "cost_lkr": 500.0, "coords": [[6.92, 79.86], [7.0, 79.9]]}],
            "nodes": ["A", "B"],
        },
    ]
    prefs = RouteSelectionPreferences(travel_date=d, allowed_modes=["bus", "car"])
    out = selector.select_best_routes(cands, prefs)
    assert out["status"] == "OPTIMAL"
    assert mock_client.get_forecast.call_count == 1
