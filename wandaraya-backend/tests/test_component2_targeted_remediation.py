"""
Isolated Regression Tests for WANDARAYA Component 2 Targeted Remediation (Fixes 1-5).
Validates:
  1. RAGRO official SLR Gazette & NTC fare repricing + deduplication parity
  2. Weather travel_date forwarding & provenance preservation (provider, timestamp_utc, forecast_horizon_days)
  3. Warning freshness metadata (retrieval_time_utc, data_freshness_seconds, source_status,
     ACTIVE/EXPIRED/NO_ACTIVE_WARNING/UNAVAILABLE states, future-date applicability)
  4. Consecutive multi-day itinerary dates (including intermediate days & month rollovers)
  5. Safety-preserving performance optimizations (ORS skip when allow_car=False, hoisted
     per-candidate weather warning checks, Groq empty-key fast path, compacted objectives payload)
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import patch
import pytest

from app.services.best_route_selector import (
    BestRouteSelector,
    RouteSelectionPreferences,
    deduplicate_candidates,
)
from app.services.environmental_risk_service import EnvironmentalRiskService
from app.services.fare_verifier import FareVerifier
from app.services.rail_graph_loader import rail_graph_loader
from app.services.route_chat_service import RouteChatbotService
from app.services.warning_service import (
    OfficialWarningRecord,
    OfficialWarningService,
    STATUS_ACTIVE,
    STATUS_NONE_FOUND,
    STATUS_UNKNOWN,
)
from app.services.weather_risk_service import WeatherPointAssessment
import scripts.run_swagger as sw


# ---------------------------------------------------------------------------
# Fix (1): RAGRO Official SLR Gazette & NTC Fare Repricing + Deduplication
# ---------------------------------------------------------------------------
def test_reprice_ragro_rail_and_bus_matches_official_gazette_tariffs():
    """RAGRO rail segments must use official SLR distance tariff (LKR 240), not raw 1.80 LKR/km (LKR 213.91)."""
    # Simulate 118.84 km Kandy -> Maradana rail route with raw linear 1.80 LKR/km edge costs
    segs_maradana = [
        SimpleNamespace(mode="walking", distance_km=0.57, cost_lkr=0.0),
        SimpleNamespace(mode="rail", distance_km=58.84, cost_lkr=round(58.84 * 1.8, 2)),
        SimpleNamespace(mode="rail", distance_km=60.00, cost_lkr=round(60.00 * 1.8, 2)),
        SimpleNamespace(mode="walking", distance_km=1.72, cost_lkr=0.0),
    ]
    fares_m, total_m = sw.reprice_candidate_legs_with_official_tariffs(segs_maradana)
    expected_slr_m = float(rail_graph_loader.lookup_distance_tariff(118.84)["3rd_class_rs"])
    assert abs(total_m - expected_slr_m) <= 0.05
    assert total_m > 235.0  # Official Gazette ~240 LKR, NOT uncalibrated 213.91 LKR
    assert fares_m[0] == 0.0 and fares_m[-1] == 0.0

    # Simulate 120.74 km Kandy -> Colombo Fort rail route
    segs_fort = [
        SimpleNamespace(mode="walking", distance_km=0.57, cost_lkr=0.0),
        SimpleNamespace(mode="rail", distance_km=120.74, cost_lkr=round(120.74 * 1.8, 2)),
        SimpleNamespace(mode="walking", distance_km=0.74, cost_lkr=0.0),
    ]
    _, total_f = sw.reprice_candidate_legs_with_official_tariffs(segs_fort)
    expected_slr_f = float(rail_graph_loader.lookup_distance_tariff(120.74)["3rd_class_rs"])
    assert abs(total_f - expected_slr_f) <= 0.05
    assert abs(total_f - total_m) <= 0.05  # Same official SLR Gazette tariff bracket

    # Simulate 114.4 km Colombo -> Kandy bus route with bloated raw edge cost (LKR 521)
    from app.services.component2.transit_timetables.fare_verifier import estimate_ntc_bus_fare

    segs_bus = [
        SimpleNamespace(mode="bus", distance_km=114.4, cost_lkr=521.0),
    ]
    _, total_bus = sw.reprice_candidate_legs_with_official_tariffs(segs_bus)
    expected_ntc = float(estimate_ntc_bus_fare(114.4, service_type="normal")["fare_lkr"])
    assert total_bus == expected_ntc  # Calibrated post-2024 NTC stage fallback (303.85 LKR)


def test_deduplicate_candidates_ignores_zero_distance_virtual_walk_detour():
    """Adding a 0.0 km virtual bus-stand hop must not spoof Jaccard uniqueness, while genuine cost differences stay distinct."""
    rail_hops = [
        {"from_node": f"rail_{i}", "to_node": f"rail_{i+1}", "mode": "rail", "distance_km": 8.0}
        for i in range(14)
    ]
    dijk = {
        "route_id": "objective_cheapest",
        "modes": ["rail"],
        "distance_km": 121.13,
        "travel_time_min": 239.3,
        "total_cost_lkr": 479.98,
        "route_risk": 16.22,
        "segments": [
            {"from_node": "origin_point", "to_node": "rail_0", "mode": "walking", "distance_km": 0.57},
            *rail_hops,
            {"from_node": "rail_14", "to_node": "bus_colombo", "mode": "walking", "distance_km": 1.72},
            {"from_node": "bus_colombo", "to_node": "destination_point", "mode": "walking", "distance_km": 0.0},
        ],
    }
    ragro_same_price = {
        "route_id": "ragro_optimized",
        "modes": ["rail"],
        "distance_km": 121.13,
        "travel_time_min": 244.3,
        "total_cost_lkr": 479.98,
        "route_risk": 16.22,
        "segments": [
            {"from_node": "origin_point", "to_node": "bus_kandy", "mode": "walking", "distance_km": 0.0},
            {"from_node": "bus_kandy", "to_node": "rail_0", "mode": "walking", "distance_km": 0.57},
            *rail_hops,
            {"from_node": "rail_14", "to_node": "bus_colombo", "mode": "walking", "distance_km": 1.72},
            {"from_node": "bus_colombo", "to_node": "destination_point", "mode": "walking", "distance_km": 0.0},
        ],
    }
    kept = deduplicate_candidates([dijk, ragro_same_price])
    assert len(kept) == 1
    assert kept[0]["route_id"] == "objective_cheapest"
    assert "ragro_optimized" in kept[0].get("merged_aliases", [])

    # Distinct-cost candidate (>5% cost delta) must NOT be silently dropped
    ragro_diff_cost = dict(ragro_same_price, route_id="ragro_express", total_cost_lkr=900.0)
    kept_diff = deduplicate_candidates([dijk, ragro_diff_cost])
    assert len(kept_diff) == 2


# ---------------------------------------------------------------------------
# Fix (2): Weather travel_date Forwarding & Provenance Preservation
# ---------------------------------------------------------------------------
def test_plan_journey_preserves_weather_provenance_and_forwards_travel_date(monkeypatch):
    """route_risk_profile.weather must report real provider ('open_meteo'), timestamp_utc, horizon=16, never 'SNAPSHOT'; assess_route must receive travel_date."""
    target_date = date(2027, 1, 8)
    fixed_ts = datetime(2026, 12, 31, 4, 0, 0, tzinfo=timezone.utc).timestamp()

    sw._GLOBAL_WEATHER_TTL_CACHE.clear()
    sw._GLOBAL_FLOOD_TTL_CACHE.clear()
    sw._GLOBAL_SEG_RISK_CACHE.clear()
    sw._GLOBAL_ASSESS_ROUTE_CACHE.clear()
    sw._GLOBAL_FARE_AUDIT_CACHE.clear()

    seen_assess_route_dates = []
    orig_assess_route = sw.environmental_risk_service.assess_route

    def spy_assess_route(coords, route_id=None, travel_date=None, **kwargs):
        seen_assess_route_dates.append(travel_date)
        return orig_assess_route(coords, route_id=route_id, travel_date=travel_date, **kwargs)

    def fake_point_weather(lat, lon, travel_date=None, arrival_time_utc=None):
        td = travel_date or date.today()
        if td == target_date:
            return WeatherPointAssessment(
                latitude=lat,
                longitude=lon,
                travel_date=td,
                available=True,
                status="NO_RISK_DETECTED",
                precipitation_mm=6.2,
                precipitation_prob=0.45,
                wind_speed_mps=4.1,
                visibility_m=None,
                r72_mm=14.0,
                r7_mm=30.0,
                horizon_completeness="FULL_R24_R72_R7",
                provider="open_meteo",
                forecast_horizon_days=16,
                matched_by="daily_open_meteo",
                weather_descriptions=["rain showers"],
                risk_level="LOW",
                fetched_at=fixed_ts,
            )
        return WeatherPointAssessment(
            latitude=lat,
            longitude=lon,
            travel_date=td,
            available=False,
            status="RISK_DATA_UNAVAILABLE",
            provider="UNAVAILABLE",
            forecast_horizon_days=16,
            fetched_at=fixed_ts,
            error_message="Outside forecast horizon",
        )

    fake_flood = SimpleNamespace(
        to_dict=lambda: {
            "available": True,
            "flood_risk_score": 5.0,
            "flood_warning_level": "NONE",
            "river_discharge_m3s": 12.0,
            "source": "GLOFAS_LIVE",
            "google_flood_hub_status": "UNCONFIGURED",
        }
    )

    monkeypatch.setattr(sw.weather_risk_service, "assess_point_weather", fake_point_weather)
    monkeypatch.setattr(sw.flood_warning_service, "assess_point_flood", lambda *a, **kw: fake_flood)
    monkeypatch.setattr(sw.environmental_risk_service, "assess_route", spy_assess_route)
    monkeypatch.setattr(sw.fare_verifier, "verify_fares", lambda **kw: {"source": "LOCAL_GAZETTE_BASELINE", "status": "VERIFIED ACCURATE", "analysis_text": "OK"})

    # Mock warnings so test is fast & offline-deterministic
    mock_warn_svc = OfficialWarningService()
    mock_warn_svc.set_mock_bulletins(landslide_warnings=[], weather_warnings=[], flood_warnings=[])
    monkeypatch.setattr(sw, "warning_service", mock_warn_svc)
    monkeypatch.setattr(sw.best_route_selector, "warning_service", mock_warn_svc)
    monkeypatch.setattr(sw.environmental_risk_service, "warning_service", mock_warn_svc)

    req = sw.MultimodalPlanRequest(
        origin="Colombo",
        destination="Kandy",
        modes="train,bus,walking",
        excluded_modes=["car", "bike"],
        travel_date="2027-01-08",
        num_travellers=2,
        max_budget_lkr=18000.0,
        optimization_preference="cheapest",
    )
    res = sw.plan_journey(payload=req)
    assert res["status"] == "OPTIMAL"

    # Verify route_risk_profile.weather provenance
    wx_prof = res["recommended_route"]["route_risk_profile"]["weather"]
    assert wx_prof["provider"] == "open_meteo"
    assert wx_prof["provider"] != "SNAPSHOT"
    assert wx_prof["timestamp_utc"] is not None and "2026-12-31T04:00:00" in wx_prof["timestamp_utc"]
    assert wx_prof["forecast_horizon_days"] == 16
    assert wx_prof["visibility_m"] is None
    assert wx_prof["visibility_disclosure"] is not None

    # Verify assess_route received travel_date=2027-01-08 everywhere (not None/today)
    assert seen_assess_route_dates and all(d == target_date for d in seen_assess_route_dates)
    ea_wx = res["environmental_assessment"]["weather_assessment"]
    assert ea_wx["providers_used"] == ["open_meteo"]
    assert all(pt["travel_date"] == "2027-01-08" for pt in ea_wx["weather_points"])

    # Verify beyond-horizon (+40 days) discloses unavailable forecast cleanly without zero-risk assumption
    sw._GLOBAL_WEATHER_TTL_CACHE.clear()
    sw._GLOBAL_SEG_RISK_CACHE.clear()
    sw._GLOBAL_ASSESS_ROUTE_CACHE.clear()
    req_far = sw.MultimodalPlanRequest(
        origin="Colombo",
        destination="Kandy",
        modes="train,bus,walking",
        excluded_modes=["car", "bike"],
        travel_date="2027-02-20",
        num_travellers=2,
        max_budget_lkr=18000.0,
        optimization_preference="cheapest",
    )
    res_far = sw.plan_journey(payload=req_far)
    wx_far = res_far["recommended_route"]["route_risk_profile"]["weather"]
    assert wx_far["weather_forecast_available"] is False
    assert wx_far["provider"] == "UNAVAILABLE"
    assert wx_far["score_0_100"] is None


# ---------------------------------------------------------------------------
# Fix (3): Warning Freshness Metadata & Explicit States
# ---------------------------------------------------------------------------
def test_warning_service_distinguishes_active_expired_none_and_unavailable_states():
    now_utc = datetime.now(timezone.utc)
    svc = OfficialWarningService()

    # 1. ACTIVE state
    active_rec = OfficialWarningRecord(
        warning_id="NBRO-ACTIVE-1",
        official_source="DMC/NBRO",
        source_reference="NBRO-2026-12-31",
        warning_type="LANDSLIDE_ALERT",
        severity_level="LEVEL_2_AMBER",
        affected_districts=["kandy"],
        affected_ds_divisions=["Kandy"],
        effective_from_utc=(now_utc - timedelta(hours=2)).isoformat(),
        expires_at_utc=(now_utc + timedelta(hours=20)).isoformat(),
        is_active=True,
        retrieval_time_utc=now_utc.isoformat(),
        headline="NBRO Amber Alert: Kandy",
        details="Active NBRO alert test",
    )
    svc.set_mock_bulletins(landslide_warnings=[active_rec])
    r_act = svc.check_official_landslide_warnings([(7.29, 80.63)], destination_name="Kandy")
    assert r_act.warning_status == STATUS_ACTIVE
    assert r_act.bulletin_state == "ACTIVE"
    assert r_act.latest_bulletin_is_expired is False
    assert r_act.retrieval_time_utc is not None

    # 2. EXPIRED state (must NOT trigger active warning, MUST mark EXPIRED & not confirm safety)
    exp_rec = OfficialWarningRecord(
        warning_id="NBRO-EXP-1",
        official_source="DMC/NBRO",
        source_reference="NBRO-2026-12-26",
        warning_type="LANDSLIDE_WATCH",
        severity_level="LEVEL_1_YELLOW",
        affected_districts=["kandy"],
        affected_ds_divisions=["Kandy"],
        effective_from_utc=(now_utc - timedelta(hours=117)).isoformat(),
        expires_at_utc=(now_utc - timedelta(hours=93)).isoformat(),
        is_active=True,
        retrieval_time_utc=now_utc.isoformat(),
        headline="NBRO Yellow Watch: Kandy",
        details="Expired NBRO bulletin test",
    )
    svc._latest_landslide_meta = {
        "title": "Landslide Early Warning",
        "date": "2026-12-26",
        "time": "12:00",
        "validity_period": "From 12:00 hrs on 26.12.2026 To 12:00 hrs on 27.12.2026",
    }
    svc.set_mock_bulletins(landslide_warnings=[exp_rec])
    r_exp = svc.check_official_landslide_warnings([(7.29, 80.63)], destination_name="Kandy")
    assert r_exp.warning_status == STATUS_NONE_FOUND
    assert r_exp.bulletin_state == "EXPIRED"
    assert r_exp.latest_bulletin_is_expired is True
    assert r_exp.expired_hours_ago is not None and r_exp.expired_hours_ago > 90.0
    assert r_exp.latest_bulletin_info["bulletin_status"] == "EXPIRED"
    assert "expired" in r_exp.disclosures_and_limitations.lower()
    assert "do not confirm" in r_exp.disclosures_and_limitations.lower()

    # 3. NO_ACTIVE_WARNING state (fresh check, no alerts)
    svc._latest_landslide_meta = {
        "title": "Landslide Early Warning",
        "date": now_utc.strftime("%Y-%m-%d"),
        "time": "06:30",
    }
    svc.set_mock_bulletins(landslide_warnings=[])
    r_none = svc.check_official_landslide_warnings([(7.29, 80.63)], destination_name="Kandy")
    assert r_none.warning_status == STATUS_NONE_FOUND
    assert r_none.bulletin_state == "NO_ACTIVE_WARNING"
    assert r_none.latest_bulletin_is_expired is False

    # 4. UNAVAILABLE state
    svc._landslide_cache = (now_utc.timestamp(), [])
    svc._last_landslide_source_status = "SOURCE_UNAVAILABLE"
    r_unavail = svc.check_official_landslide_warnings([(7.29, 80.63)], destination_name="Kandy")
    assert r_unavail.warning_status == STATUS_UNKNOWN
    assert r_unavail.bulletin_state == "UNAVAILABLE"
    assert "does not confirm" in r_unavail.disclosures_and_limitations.lower()


def test_route_risk_profile_preserves_warning_retrieval_metadata_and_future_applicability():
    now_utc = datetime.now(timezone.utc)
    warn_svc = OfficialWarningService()
    exp_nbro = OfficialWarningRecord(
        warning_id="NBRO-OLD",
        official_source="DMC/NBRO",
        source_reference="NBRO-OLD",
        warning_type="LANDSLIDE_WATCH",
        severity_level="LEVEL_1_YELLOW",
        affected_districts=["kandy"],
        affected_ds_divisions=["Kandy"],
        effective_from_utc=(now_utc - timedelta(hours=100)).isoformat(),
        expires_at_utc=(now_utc - timedelta(hours=76)).isoformat(),
        is_active=True,
        retrieval_time_utc=now_utc.isoformat(),
        headline="Expired NBRO Watch",
        details="Expired NBRO route risk profile test",
    )
    warn_svc._latest_landslide_meta = {"title": "Landslide Early Warning", "date": "2026-12-26", "time": "12:00"}
    warn_svc.set_mock_bulletins(landslide_warnings=[exp_nbro], flood_warnings=[], weather_warnings=[])

    future_date = date.today() + timedelta(days=8)
    eval_segs = [
        {
            "from_name": "Colombo",
            "to_name": "Kandy",
            "mode": "rail",
            "distance_km": 120.0,
            "coords": [[6.93, 79.85], [7.29, 80.63]],
            "h_susceptibility": 40.0,
            "f_flood_risk": 10.0,
            "flood_warning_level": "NONE",
            "flood_source": "GLOFAS_LIVE",
            "w_weather_trigger": 5.0,
            "weather_available": True,
            "weather_provider": "open_meteo",
            "weather_timestamp_utc": now_utc.isoformat(),
            "weather_forecast_horizon_days": 16,
            "weather_visibility_m": None,
            "segment_risk": 18.0,
            "safety_score": 82.0,
        }
    ]
    agg = {"route_risk_score": 18.0, "safety_score": 82.0, "data_coverage_pct": 95.0, "missing_data_pct": 5.0, "risk_confidence": "HIGH"}
    profile = BestRouteSelector._build_route_risk_profile(
        eval_segs,
        agg,
        highest_flood_lvl="NONE",
        flood_srcs=["GLOFAS_LIVE"],
        stops=["Colombo", "Kandy"],
        warning_svc=warn_svc,
        coordinates=[(6.93, 79.85), (7.29, 80.63)],
        travel_date=future_date,
    )

    ow = profile["official_warnings"]
    assert ow["landslide_valid_for_travel_date"] is False
    assert ow["flood_valid_for_travel_date"] is False
    assert ow["weather_valid_for_travel_date"] is False
    assert ow["expired_bulletins_present"] is True
    assert ow["future_date_applicability_disclosure"] is not None
    assert future_date.isoformat() in ow["future_date_applicability_disclosure"]

    for key in ("landslide", "flood", "weather"):
        sub = profile[key]
        assert sub["retrieval_time_utc"] is not None
        assert sub["data_freshness_seconds"] >= 0.0
        assert sub["source_status"] == "MOCK_VERIFIED"
        assert sub["valid_for_travel_date"] is False
    assert profile["landslide"]["bulletin_state"] == "EXPIRED"
    assert profile["landslide"]["latest_bulletin_is_expired"] is True


# ---------------------------------------------------------------------------
# Fix (4): Consecutive Multi-Day Itinerary Dates
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "start_iso,end_iso,trip_days,expected_dates",
    [
        ("2027-01-08", "2027-01-10", 3, ["2027-01-08", "2027-01-09", "2027-01-10"]),
        ("2027-01-08", None, 3, ["2027-01-08", "2027-01-09", "2027-01-10"]),
        ("2027-01-30", "2027-02-03", 5, ["2027-01-30", "2027-01-31", "2027-02-01", "2027-02-02", "2027-02-03"]),
        ("2027-01-08", None, 1, ["2027-01-08"]),
        (None, None, 3, [None, None, None]),
    ],
)
def test_itinerary_assigns_consecutive_dates_for_all_days(start_iso, end_iso, trip_days, expected_dates):
    session = {
        "origin": "Colombo",
        "destination": "Kandy",
        "origin_coord": (6.938861, 79.8542),
        "destination_coord": (7.293121, 80.635036),
        "travel_date": start_iso,
        "return_date": end_iso,
        "trip_days": trip_days,
        "num_travellers": 2,
        "allowed_modes": ["bus", "train", "walking"],
        "optimization_preference": "cheapest",
    }
    opt_res = {
        "status": "OPTIMAL",
        "origin": {"name": "Colombo", "lat": 6.938861, "lon": 79.8542},
        "destination": {"name": "Kandy", "lat": 7.293121, "lon": 80.635036},
        "optimization_preference": "cheapest",
        "pareto_front_ids": ["r1"],
        "ranked_routes": [],
        "recommended_route": {
            "route_id": "r1",
            "route_name": "Cheapest Recommended Route",
            "modes": ["rail"],
            "distance_km": 122.05,
            "travel_time_min": 224.6,
            "travel_time_formatted": "3h 45m",
            "total_cost_lkr": 479.98,
            "route_risk": 18.7,
            "safety_score": 81.3,
            "data_coverage_pct": 99.8,
            "transfers": 0,
            "coordinates": [[6.938861, 79.8542], [7.293121, 80.635036]],
            "segments": [
                {
                    "mode": "rail",
                    "from_node": "rail_colombo_fort",
                    "to_node": "rail_kandy",
                    "from_name": "Colombo Fort Railway Station",
                    "to_name": "Kandy Railway Station",
                    "distance_km": 120.74,
                    "travel_time_min": 207.1,
                    "cost_lkr": 239.99,
                    "segment_risk": 18.7,
                    "travel_time_data_quality": "SCHEDULED",
                }
            ],
        },
    }
    _, itinerary, _ = RouteChatbotService.build_itinerary_and_reply(session, opt_res)
    assert itinerary is not None
    actual_dates = [d["date"] for d in itinerary["day_by_day_plan"]]
    assert actual_dates == expected_dates


# ---------------------------------------------------------------------------
# Fix (5): Performance & Payload Optimizations (Safety-Preserving)
# ---------------------------------------------------------------------------
def test_plan_journey_skips_ors_osrm_when_allow_car_is_false(monkeypatch):
    """When allow_car=False, RouteValidationService.validate_route must NEVER be called."""
    sw._SWAGGER_ROAD_BENCHMARK_CACHE.clear()
    called = {"count": 0}

    async def fail_if_called(self, *args, **kwargs):
        called["count"] += 1
        raise AssertionError("RouteValidationService.validate_route should not be called when allow_car=False")

    monkeypatch.setattr(sw.RouteValidationService, "validate_route", fail_if_called)
    monkeypatch.setattr(sw.fare_verifier, "verify_fares", lambda **kw: {"source": "LOCAL_GAZETTE_BASELINE", "status": "VERIFIED ACCURATE", "analysis_text": "OK"})

    fake_wp = WeatherPointAssessment(
        latitude=7.0, longitude=80.0, travel_date=date(2027, 1, 8),
        available=True, status="NO_RISK_DETECTED", precipitation_mm=1.0,
        provider="open_meteo", forecast_horizon_days=16,
    )
    fake_fp = SimpleNamespace(to_dict=lambda: {"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE", "source": "GLOFAS_LIVE"})
    monkeypatch.setattr(sw.weather_risk_service, "assess_point_weather", lambda *a, **kw: fake_wp)
    monkeypatch.setattr(sw.flood_warning_service, "assess_point_flood", lambda *a, **kw: fake_fp)
    mock_warn = OfficialWarningService()
    mock_warn.set_mock_bulletins(landslide_warnings=[], weather_warnings=[], flood_warnings=[])
    monkeypatch.setattr(sw, "warning_service", mock_warn)
    monkeypatch.setattr(sw.best_route_selector, "warning_service", mock_warn)
    monkeypatch.setattr(sw.environmental_risk_service, "warning_service", mock_warn)

    req = sw.MultimodalPlanRequest(
        origin="Colombo",
        destination="Kandy",
        modes="train,bus,walking",
        excluded_modes=["car", "bike"],
        travel_date="2027-01-08",
        num_travellers=2,
        optimization_preference="cheapest",
    )
    res = sw.plan_journey(payload=req)
    assert called["count"] == 0
    assert res["route_api_benchmark"]["source"] == "skipped_car_not_requested"
    assert res["route_api_benchmark"]["status"] == "skipped"
    perf = res["performance_breakdown_ms"]
    for k in ("road_api_ms", "weather_flood_fetch_ms", "edge_pretag_ms", "groq_audit_ms", "official_warnings_ms"):
        assert k in perf


def test_hoisted_weather_warning_check_preserves_amber_floor_with_single_call():
    """evaluate_candidate_route must check official weather warnings once per route (not N times per segment) while preserving the exact Amber 55.0 floor."""
    now_utc = datetime.now(timezone.utc)
    today_sl = now_utc.astimezone(timezone(timedelta(hours=5, minutes=30))).date()
    warn_svc = OfficialWarningService()
    amber_rec = OfficialWarningRecord(
        warning_id="MET-AMBER-1",
        official_source="Met Dept",
        source_reference="MET-1",
        warning_type="SEVERE_THUNDERSTORM",
        severity_level="LEVEL_2_AMBER",
        affected_districts=["kandy"],
        affected_ds_divisions=["Kandy"],
        effective_from_utc=(now_utc - timedelta(hours=1)).isoformat(),
        expires_at_utc=(now_utc + timedelta(hours=10)).isoformat(),
        is_active=True,
        retrieval_time_utc=now_utc.isoformat(),
        headline="Thunderstorm Advisory (Level 2 Amber)",
        details="Active Met Amber thunderstorm test",
    )
    warn_svc.set_mock_bulletins(landslide_warnings=[], flood_warnings=[], weather_warnings=[amber_rec])

    call_count = {"n": 0}
    orig_check = warn_svc.check_official_weather_warnings

    def counted_check(*args, **kwargs):
        call_count["n"] += 1
        return orig_check(*args, **kwargs)

    warn_svc.check_official_weather_warnings = counted_check

    selector = BestRouteSelector(warning_svc=warn_svc)
    segs = [
        {
            "from_node": f"n{i}", "to_node": f"n{i+1}",
            "from_name": "Kandy" if i >= 5 else "Colombo",
            "to_name": "Kandy" if i >= 4 else "Gampaha",
            "mode": "rail", "distance_km": 10.0, "travel_time_min": 15.0, "fare_lkr": 20.0,
            "coords": [[7.29, 80.63], [7.29, 80.63]] if i >= 5 else [[6.93, 79.85], [7.08, 80.00]],
        }
        for i in range(10)
    ]
    prefs = RouteSelectionPreferences(optimization_preference="cheapest", travel_date=today_sl)
    w_snap = {(6.93, 79.85): {"available": True, "status": "NO_RISK_DETECTED", "precipitation_mm": 0.5, "provider": "open_meteo"},
              (7.29, 80.63): {"available": True, "status": "NO_RISK_DETECTED", "precipitation_mm": 0.5, "provider": "open_meteo"}}
    f_snap = {(6.9, 79.9): {"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE", "source": "GLOFAS_LIVE"},
              (7.3, 80.6): {"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE", "source": "GLOFAS_LIVE"}}

    ev = selector.evaluate_candidate_route(
        route_id="r_test", route_name="Test", source_algorithm="DIJKSTRA",
        segments_raw=segs, nodes=[f"n{i}" for i in range(11)],
        prefs=prefs, weather_by_point=w_snap, flood_by_point=f_snap,
    )
    # 1 call in evaluate_candidate_route + 1 call in _build_route_risk_profile = 2 total (vs 11 previously!)
    assert call_count["n"] == 2
    # Kandy segments MUST still get the exact Level 2 Amber floor (55.0)
    kandy_segs = [s for s in ev["segments"] if s["to_name"] == "Kandy"]
    assert kandy_segs and all(s["w_weather_trigger"] >= 55.0 for s in kandy_segs)


def test_fare_verifier_empty_key_skips_http_and_compact_env_preserves_flutter_fields():
    import json
    with patch("httpx.Client") as mock_client:
        fv = FareVerifier(api_key="")
        fv.api_key = ""
        res = fv.verify_fares("Colombo", "Kandy", 120.0, train_fares={"third_class": 240.0, "second_class": 500.0})
        assert mock_client.call_count == 0
        assert res["source"] == "LOCAL_GAZETTE_BASELINE"

    # Build a realistic large 3,200-vertex PostGIS GeoJSON Polygon (~75 KB) + 19 point hazards
    big_ring = [[80.60 + 0.0001 * i, 7.25 + 0.00005 * (i % 40)] for i in range(3200)]
    big_ring.append(list(big_ring[0]))
    big_geojson = json.dumps({"type": "Polygon", "coordinates": [big_ring]})
    assert len(big_geojson) > 70000

    hazards = [
        {
            "record": {
                "record_id": "poly_0",
                "incident_type": "NBRO Hazard Polygon",
                "district": "Kandy",
                "latitude": 7.29,
                "longitude": 80.63,
                "source": "NBRO PostGIS Database",
                "is_polygon": True,
                "polygon_layer": "High_Hazard",
                "polygon_name": "Kadugannawa Slope",
                "geojson": big_geojson,
            },
            "distance_meters": 120.5,
            "is_warning_active": False,
            "warning_title": "Normal Slope Stability",
            "advisory": "Monitor during heavy rain",
            "historical_trigger_rainfall_mm": 75.0,
        }
    ] + [
        {
            "record": {
                "record_id": f"pt_{i}",
                "incident_type": "Landslide",
                "district": "Kandy",
                "latitude": 7.28 + 0.001 * i,
                "longitude": 80.61 + 0.001 * i,
                "source": "NBRO PostGIS Database",
                "is_polygon": False,
                "polygon_layer": None,
                "polygon_name": None,
                "geojson": None,
            },
            "distance_meters": 300.0 + i * 10,
            "is_warning_active": False,
            "warning_title": "Normal",
            "advisory": "Historical point",
            "historical_trigger_rainfall_mm": 75.0,
        }
        for i in range(1, 20)
    ]
    fake_env = {
        "status": "RISK_DETECTED",
        "environmental_risk_score": 25.0,
        "environmental_safety_indicator": 75.0,
        "risk_rating": "MODERATE",
        "risk_score_breakdown": {"landslide_proximity_score": 40, "weather_severity_score": 5, "compound_trigger_score": 10, "flood_hazard_score": 5, "flood_warning_level": "NONE"},
        "detected_risks": ["LANDSLIDE_HAZARD_ZONE"],
        "evidence_and_limitations": "Test disclosure",
        "landslide_assessment": {
            "status": "RISK_DETECTED",
            "hazard_count": 20,
            "hazards": hazards,
        },
    }
    compact = sw._compact_objective_env_dict(fake_env)
    comp_hazards = compact["landslide_assessment"]["hazards"]
    # R3: ZERO truncation — ALL 20 hazards preserved for Flutter's ObjectivePlan.fromJson
    assert len(comp_hazards) == 20
    poly_rec = comp_hazards[0]["record"]
    assert poly_rec["is_polygon"] is True
    assert poly_rec["polygon_layer"] == "High_Hazard"
    assert poly_rec["polygon_name"] == "Kadugannawa Slope"
    assert isinstance(poly_rec["geojson"], str) and len(poly_rec["geojson"]) < 4000
    parsed_poly = json.loads(poly_rec["geojson"])
    assert parsed_poly["type"] == "Polygon"
    ring0 = parsed_poly["coordinates"][0]
    assert len(ring0) >= 4 and ring0[0] == ring0[-1]
    # Original top-level dict remains 100% verbatim untouched
    assert fake_env["landslide_assessment"]["hazards"][0]["record"]["geojson"] == big_geojson


def test_colombo_kandy_outbound_and_return_cheapest_symmetry_and_endpoint_semantics(monkeypatch):
    """Both outbound (Colombo->Kandy) and return (Kandy->Colombo) cheapest rail routes must use official SLR Gazette tariff (~LKR 480 for 2 pax), avoid uncalibrated RAGRO LKR 427.82 distortion, and terminate at Colombo (Destination)."""
    fixed_ts = datetime(2026, 12, 31, 4, 0, 0, tzinfo=timezone.utc).timestamp()
    sw._GLOBAL_WEATHER_TTL_CACHE.clear()
    sw._GLOBAL_FLOOD_TTL_CACHE.clear()
    sw._GLOBAL_SEG_RISK_CACHE.clear()
    sw._GLOBAL_ASSESS_ROUTE_CACHE.clear()
    sw._GLOBAL_FARE_AUDIT_CACHE.clear()

    def fake_pw(lat, lon, travel_date=None, arrival_time_utc=None):
        return WeatherPointAssessment(
            latitude=lat, longitude=lon, travel_date=travel_date or date(2027, 1, 8),
            available=True, status="NO_RISK_DETECTED", precipitation_mm=4.0,
            wind_speed_mps=3.5, visibility_m=None, provider="open_meteo",
            forecast_horizon_days=16, fetched_at=fixed_ts,
        )

    fake_fp = SimpleNamespace(to_dict=lambda: {"available": True, "flood_risk_score": 5.0, "flood_warning_level": "NONE", "source": "GLOFAS_LIVE"})
    monkeypatch.setattr(sw.weather_risk_service, "assess_point_weather", fake_pw)
    monkeypatch.setattr(sw.flood_warning_service, "assess_point_flood", lambda *a, **kw: fake_fp)
    monkeypatch.setattr(sw.fare_verifier, "verify_fares", lambda **kw: {"source": "LOCAL_GAZETTE_BASELINE", "status": "VERIFIED ACCURATE", "analysis_text": "OK"})
    mock_warn = OfficialWarningService()
    mock_warn.set_mock_bulletins(landslide_warnings=[], weather_warnings=[], flood_warnings=[])
    monkeypatch.setattr(sw, "warning_service", mock_warn)
    monkeypatch.setattr(sw.best_route_selector, "warning_service", mock_warn)
    monkeypatch.setattr(sw.environmental_risk_service, "warning_service", mock_warn)

    out_req = sw.MultimodalPlanRequest(
        origin="Colombo", destination="Kandy",
        modes="train,bus,walking", excluded_modes=["car", "bike"],
        travel_date="2027-01-08", num_travellers=2,
        max_budget_lkr=18000.0, optimization_preference="cheapest",
    )
    ret_req = sw.MultimodalPlanRequest(
        origin="Kandy", destination="Colombo",
        modes="train,bus,walking", excluded_modes=["car", "bike"],
        travel_date="2027-01-10", num_travellers=2,
        max_budget_lkr=18000.0, optimization_preference="cheapest",
    )
    out_res = sw.plan_journey(payload=out_req)
    ret_res = sw.plan_journey(payload=ret_req)

    assert out_res["status"] == "OPTIMAL" and ret_res["status"] == "OPTIMAL"
    out_rec = out_res["recommended_route"]
    ret_rec = ret_res["recommended_route"]

    # Official Gazette tariff for 2 travellers (~LKR 480, never uncalibrated LKR 427.82!)
    assert abs(out_rec["total_cost_lkr"] - 480.0) <= 0.10
    assert abs(ret_rec["total_cost_lkr"] - 480.0) <= 0.10
    assert abs(out_rec["total_cost_lkr"] - ret_rec["total_cost_lkr"]) <= 0.10

    # Return route must select Colombo Fort terminal (faster/safer than Maradana) and terminate at Colombo (Destination)
    ret_rail_segs = [s for s in ret_rec["segments"] if s["mode"] == "rail"]
    assert ret_rail_segs[-1]["to_node"] == "rail_colombo_fort"
    assert ret_rec["segments"][-1]["to_node"] == "destination_point"
    assert "Colombo" in ret_rec["segments"][-1]["to_name"]


# ---------------------------------------------------------------------------
# R1–R8 Promotion-Review Hardening Regression Tests
# ---------------------------------------------------------------------------
def test_r1_same_day_fresh_verified_warnings_have_consistent_valid_for_travel_date():
    """R1: For a same-day trip with fresh verified non-expired NO_ACTIVE_WARNING feeds, all three *_valid_for_travel_date flags must consistently be True (and False when expired/unavailable/future)."""
    now_utc = datetime.now(timezone.utc)
    now_sl = now_utc.astimezone(timezone(timedelta(hours=5, minutes=30)))
    today_sl = now_sl.date()
    fresh_dt = now_sl - timedelta(hours=1)
    warn_svc = OfficialWarningService()
    fresh_meta = {"title": "Daily Bulletin", "date": fresh_dt.date().isoformat(), "time": fresh_dt.strftime("%H:%M")}
    warn_svc._latest_landslide_meta = dict(fresh_meta)
    warn_svc._latest_flood_meta = dict(fresh_meta)
    warn_svc._latest_weather_meta = dict(fresh_meta)
    warn_svc.set_mock_bulletins(landslide_warnings=[], flood_warnings=[], weather_warnings=[])

    eval_segs = [
        {
            "from_name": "Colombo", "to_name": "Kandy", "mode": "rail", "distance_km": 120.0,
            "coords": [[6.93, 79.85], [7.29, 80.63]], "h_susceptibility": 20.0, "f_flood_risk": 5.0,
            "flood_warning_level": "NONE", "flood_source": "GLOFAS_LIVE", "w_weather_trigger": 2.0,
            "weather_available": True, "weather_provider": "openweathermap",
            "weather_timestamp_utc": now_utc.isoformat(), "weather_forecast_horizon_days": 5,
            "weather_visibility_m": 10000.0, "segment_risk": 10.0, "safety_score": 90.0,
        }
    ]
    agg = {"route_risk_score": 10.0, "safety_score": 90.0, "data_coverage_pct": 95.0, "missing_data_pct": 5.0, "risk_confidence": "HIGH"}

    prof_today = BestRouteSelector._build_route_risk_profile(
        eval_segs, agg, highest_flood_lvl="NONE", flood_srcs=["GLOFAS_LIVE"], stops=["Colombo", "Kandy"],
        warning_svc=warn_svc, coordinates=[(6.93, 79.85), (7.29, 80.63)], travel_date=today_sl,
    )
    ow_today = prof_today["official_warnings"]
    assert ow_today["landslide_valid_for_travel_date"] is True
    assert ow_today["flood_valid_for_travel_date"] is True
    assert ow_today["weather_valid_for_travel_date"] is True
    assert prof_today["weather"]["valid_for_travel_date"] is True

    # Expire Met weather feed -> weather_valid_for_travel_date must flip to False while fresh flood stays True
    warn_svc._latest_weather_meta = {"title": "Old Advisory", "date": (today_sl - timedelta(days=3)).isoformat(), "time": "12:00"}
    prof_exp = BestRouteSelector._build_route_risk_profile(
        eval_segs, agg, highest_flood_lvl="NONE", flood_srcs=["GLOFAS_LIVE"], stops=["Colombo", "Kandy"],
        warning_svc=warn_svc, coordinates=[(6.93, 79.85), (7.29, 80.63)], travel_date=today_sl,
    )
    assert prof_exp["official_warnings"]["weather_valid_for_travel_date"] is False
    assert prof_exp["weather"]["expired_hours_ago"] is not None and prof_exp["weather"]["expired_hours_ago"] > 0
    assert prof_exp["official_warnings"]["flood_valid_for_travel_date"] is True


def test_r2_hoisted_weather_warning_normalizes_hyphenated_and_alias_districts():
    """R2: Hoisted per-segment weather warning check must normalize 'Nuwara-Eliya' / 'Moneragala' identically to warning_service._normalize_district_name."""
    now_utc = datetime.now(timezone.utc)
    today_sl = now_utc.astimezone(timezone(timedelta(hours=5, minutes=30))).date()
    warn_svc = OfficialWarningService()
    alias_amber = OfficialWarningRecord(
        warning_id="MET-ALIAS-1",
        official_source="Met Dept",
        source_reference="MET-ALIAS",
        warning_type="SEVERE_THUNDERSTORM",
        severity_level="LEVEL_2_AMBER",
        affected_districts=["Nuwara-Eliya", "Moneragala"],  # hyphenated + alias spellings
        affected_ds_divisions=["Nuwara Eliya"],
        effective_from_utc=(now_utc - timedelta(hours=1)).isoformat(),
        expires_at_utc=(now_utc + timedelta(hours=10)).isoformat(),
        is_active=True,
        retrieval_time_utc=now_utc.isoformat(),
        headline="Amber Advisory Nuwara-Eliya",
        details="Alias normalization check",
    )
    warn_svc.set_mock_bulletins(landslide_warnings=[], flood_warnings=[], weather_warnings=[alias_amber])
    selector = BestRouteSelector(warning_svc=warn_svc)
    segs = [
        {
            "from_node": "n0", "to_node": "n1", "from_name": "Nanu Oya", "to_name": "Nuwara Eliya",
            "mode": "bus", "distance_km": 9.0, "travel_time_min": 20.0, "fare_lkr": 35.0,
            "coords": [[6.94, 80.74], [6.97, 80.78]],
        }
    ]
    prefs = RouteSelectionPreferences(optimization_preference="safest", travel_date=today_sl)
    w_snap = {(6.96, 80.76): {"available": True, "status": "NO_RISK_DETECTED", "precipitation_mm": 0.5, "provider": "open_meteo"}}
    f_snap = {(7.0, 80.8): {"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE", "source": "GLOFAS_LIVE"}}

    ev = selector.evaluate_candidate_route(
        route_id="r_alias", route_name="Alias Test", source_algorithm="DIJKSTRA",
        segments_raw=segs, nodes=["n0", "n1"], prefs=prefs, weather_by_point=w_snap, flood_by_point=f_snap,
    )
    assert ev["segments"][0]["w_weather_trigger"] >= 55.0


def test_r4_source_unavailable_annotates_cached_metadata_across_all_three_feeds():
    """R4: SOURCE_UNAVAILABLE must route through _annotate_bulletin_freshness across all 3 feeds without mutating cached metadata."""
    now_ts = datetime.now(timezone.utc).timestamp()
    svc = OfficialWarningService()
    orig_ls_meta = {"title": "Old NBRO", "date": "2026-12-26", "time": "12:00"}
    orig_fl_meta = {"title": "Old Flood", "date": "2026-12-31", "time": "06:30"}
    orig_wx_meta = {"title": "Old Met", "date": "2026-12-30", "time": "12:00"}
    svc._latest_landslide_meta = dict(orig_ls_meta)
    svc._latest_flood_meta = dict(orig_fl_meta)
    svc._latest_weather_meta = dict(orig_wx_meta)
    svc._landslide_cache = (now_ts, [])
    svc._flood_cache = (now_ts, [])
    svc._weather_cache = (now_ts, [])
    svc._last_landslide_source_status = "SOURCE_UNAVAILABLE"
    svc._last_flood_source_status = "SOURCE_UNAVAILABLE"
    svc._last_weather_source_status = "SOURCE_UNAVAILABLE"

    r_ls = svc.check_official_landslide_warnings([(7.29, 80.63)], destination_name="Kandy")
    r_fl = svc.check_official_flood_warnings([(7.29, 80.63)], destination_name="Kandy")
    r_wx = svc.check_official_weather_warnings([(7.29, 80.63)], destination_name="Kandy")

    for res in (r_ls, r_fl, r_wx):
        assert res.warning_status == STATUS_UNKNOWN
        assert res.bulletin_state == "UNAVAILABLE"
        assert res.latest_bulletin_info is not None
        assert res.latest_bulletin_info["bulletin_status"] == "UNAVAILABLE"

    # Cached originals must NOT be mutated in place
    assert "bulletin_status" not in svc._latest_landslide_meta
    assert "bulletin_status" not in svc._latest_flood_meta
    assert "bulletin_status" not in svc._latest_weather_meta


def test_r5_bot_message_surfaces_expired_warnings_and_future_date_applicability():
    """R5: Chatbot bot_message must explicitly surface EXPIRED bulletin state and future-date non-applicability to human travellers."""
    session = {
        "origin": "Colombo", "destination": "Kandy",
        "travel_date": "2027-01-08", "return_date": "2027-01-10",
        "trip_days": 3, "num_travellers": 2, "optimization_preference": "cheapest",
    }
    rr_prof = {
        "landslide": {
            "has_risk": True, "score_0_100": 48.6, "peak_segment_score": 80.2,
            "affected_places": ["Kadugannawa"],
            "official_warning_status": "NO_ACTIVE_WARNING_FOUND",
            "bulletin_state": "EXPIRED", "latest_bulletin_is_expired": True, "expired_hours_ago": 93.1,
        },
        "flood": {
            "has_risk": False, "score_0_100": 10.0, "peak_segment_score": 15.0,
            "warning_level": "NONE", "affected_places": [],
            "official_warning_status": "NO_ACTIVE_WARNING_FOUND",
            "bulletin_state": "NO_ACTIVE_WARNING", "latest_bulletin_is_expired": False,
        },
        "weather": {
            "has_risk": False, "score_0_100": 5.1, "peak_segment_score": 6.6,
            "weather_forecast_available": True, "provider": "open_meteo",
            "travel_date": "2027-01-08", "valid_for_travel_date": False,
            "visibility_disclosure": "Visibility data unavailable from forecast provider (not assumed clear or zero risk).",
            "affected_places": [], "official_warning_status": "NO_ACTIVE_WARNING_FOUND",
            "bulletin_state": "EXPIRED", "latest_bulletin_is_expired": True, "expired_hours_ago": 7.1,
        },
        "official_warnings": {
            "corridor_districts": ["Colombo", "Kandy"],
            "active_warnings": [],
            "future_date_applicability_disclosure": (
                "Official NBRO, DMC/Irrigation, and Met Dept bulletins cover real-time short-horizon (12–24h) conditions only "
                "and are NOT applicable to future travel date 2027-01-08; absence or expiration of current bulletins does NOT confirm future safety."
            ),
        },
    }
    opt_res = {
        "status": "OPTIMAL",
        "optimization_preference": "cheapest",
        "pareto_front_ids": ["r1"],
        "ranked_routes": [],
        "recommended_route": {
            "route_id": "r1", "route_name": "Cheapest Recommended Route",
            "modes": ["rail"], "distance_km": 122.05, "travel_time_formatted": "3h 45m",
            "total_cost_lkr": 479.98, "route_risk": 18.7, "safety_score": 81.3,
            "data_coverage_pct": 99.8, "missing_data_pct": 0.2, "risk_confidence": "HIGH",
            "transfers": 0, "explanation": "Cheapest.", "flood_sources": ["GLOFAS_LIVE"],
            "route_risk_profile": rr_prof,
        },
    }
    msg = RouteChatbotService.format_optimization_reply(session, opt_res)
    assert "Official NBRO/DMC: `NO_ACTIVE_WARNING_FOUND` [latest bulletin EXPIRED 93h ago]" in msg
    assert "Official Met Dept: `NO_ACTIVE_WARNING_FOUND` [latest bulletin EXPIRED 7h ago]" in msg
    assert "Official Warning Horizon:" in msg
    assert "2027-01-08" in msg and "does NOT confirm future safety" in msg


def test_r6_ragro_internal_chromosome_and_budget_filter_use_official_slr_ntc_tariffs():
    """R6: RAGROOptimizer._evaluate_chromosome and internal max_budget_lkr must apply official SLR Gazette & NTC stage tariffs on Sri Lanka transit graphs."""
    from app.services.graph import Edge, GraphMode, MultimodalGraph, Node
    from app.services.ragro import RAGROConfig, RAGROOptimizer

    g = MultimodalGraph()
    g.add_node(Node("origin_point", lat=6.9389, lon=79.8542, properties={"name": "Colombo"}))
    g.add_node(Node("rail_colombo_fort", lat=6.9334, lon=79.8503, properties={"name": "Colombo Fort"}))
    g.add_node(Node("rail_kandy", lat=7.2893, lon=80.6316, properties={"name": "Kandy Railway Station"}))
    g.add_node(Node("bus_colombo", lat=6.9389, lon=79.8542, properties={"name": "Colombo Bus Stand"}))
    g.add_node(Node("bus_kandy", lat=7.2931, lon=80.6350, properties={"name": "Kandy Bus Stand"}))
    g.add_node(Node("destination_point", lat=7.2931, lon=80.6350, properties={"name": "Kandy"}))

    g.add_edge(Edge("origin_point", "rail_colombo_fort", GraphMode.WALKING, True, {"distance_km": 0.74, "travel_time_min": 10.0, "cost_lkr": 0.0, "environmental_risk_score": 8.0}))
    # Raw graph edge uses uncalibrated 1.80 LKR/km = 217.33 LKR (official SLR Gazette = 240.00 LKR)
    g.add_edge(Edge("rail_colombo_fort", "rail_kandy", GraphMode.RAIL, False, {"distance_km": 120.74, "travel_time_min": 207.0, "cost_lkr": 217.33, "source_dataset": "sri_lanka_railway_train_price", "environmental_risk_score": 18.0}))
    g.add_edge(Edge("rail_kandy", "destination_point", GraphMode.WALKING, True, {"distance_km": 0.57, "travel_time_min": 8.0, "cost_lkr": 0.0, "environmental_risk_score": 25.0}))

    g.add_edge(Edge("origin_point", "bus_colombo", GraphMode.WALKING, True, {"distance_km": 0.0, "travel_time_min": 0.0, "cost_lkr": 0.0, "environmental_risk_score": 8.0}))
    # Raw bus edge has bloated 521.00 LKR (official NTC = 114.4 * 2.25 = 257.40 LKR)
    g.add_edge(Edge("bus_colombo", "bus_kandy", GraphMode.BUS, False, {"distance_km": 114.4, "travel_time_min": 167.0, "cost_lkr": 521.0, "environmental_risk_score": 22.0}))
    g.add_edge(Edge("bus_kandy", "destination_point", GraphMode.WALKING, True, {"distance_km": 0.0, "travel_time_min": 0.0, "cost_lkr": 0.0, "environmental_risk_score": 25.0}))

    # Tight budget LKR 225: raw rail (217.33) would pass, but official SLR Gazette (240.00) must FAIL internally
    opt_tight = RAGROOptimizer(g, config=RAGROConfig(max_budget_lkr=225.0))
    rail_chrom_tight = opt_tight._evaluate_chromosome(["origin_point", "rail_colombo_fort", "rail_kandy", "destination_point"])
    expected_slr = float(rail_graph_loader.lookup_distance_tariff(120.74)["3rd_class_rs"])
    assert abs(rail_chrom_tight.total_cost_lkr - expected_slr) <= 0.05
    assert rail_chrom_tight.is_eligible is False

    # Budget LKR 320: raw bus (521.00) would wrongly FAIL, but calibrated post-2024 NTC fallback (303.85) must PASS internally
    from app.services.component2.transit_timetables.fare_verifier import estimate_ntc_bus_fare

    opt_bus = RAGROOptimizer(g, config=RAGROConfig(max_budget_lkr=320.0))
    bus_chrom = opt_bus._evaluate_chromosome(["origin_point", "bus_colombo", "bus_kandy", "destination_point"])
    assert bus_chrom.total_cost_lkr == float(estimate_ntc_bus_fare(114.4, service_type="normal")["fare_lkr"])
    assert bus_chrom.is_eligible is True


def test_r6_standalone_routes_router_reprices_dijkstra_and_ragro_candidates(monkeypatch):
    """R6: app/routers/routes.py standalone /best-select endpoint must also apply official SLR/NTC tariff repricing to Dijkstra and RAGRO candidates."""
    import asyncio
    from app.routers import routes as routes_router
    from app.schemas.route import BestRouteSelectionRequest, Coordinate
    from app.services.graph import Edge, GraphMode, MultimodalGraph, Node
    from app.services import best_route_selector as brs_mod

    g = MultimodalGraph()
    g.add_node(Node("rail_colombo_fort", lat=6.9334, lon=79.8503, properties={"name": "Colombo Fort Railway Station"}))
    g.add_node(Node("rail_maradana", lat=6.9290, lon=79.8662, properties={"name": "Maradana Railway Station"}))
    g.add_node(Node("rail_kandy", lat=7.2893, lon=80.6316, properties={"name": "Kandy Railway Station"}))
    g.add_edge(Edge("rail_colombo_fort", "rail_maradana", GraphMode.RAIL, False, {"distance_km": 1.9, "travel_time_min": 3.3, "cost_lkr": 3.42, "source_dataset": "sri_lanka_railway_train_price", "environmental_risk_score": 5.0}))
    g.add_edge(Edge("rail_maradana", "rail_kandy", GraphMode.RAIL, False, {"distance_km": 118.84, "travel_time_min": 203.8, "cost_lkr": 213.91, "source_dataset": "sri_lanka_railway_train_price", "environmental_risk_score": 18.0}))

    captured_candidates = []
    orig_sel = brs_mod.best_route_selector.select_best_routes

    def spy_sel(cands, prefs, *a, **kw):
        captured_candidates.extend(cands)
        return {
            "status": "OPTIMAL", "optimization_preference": prefs.optimization_preference,
            "preference_rationale": "test", "weights_used": {}, "recommended_route": None,
            "ranked_routes": [], "infeasible_routes": [], "pareto_front_ids": [],
            "recommendation_categories": {}, "safest_withheld_reason": None, "feasibility_diagnostics": {},
            "normalization_ranges": {}, "scope_and_assumptions": {},
        }

    monkeypatch.setattr(brs_mod.best_route_selector, "select_best_routes", spy_sel)
    payload = BestRouteSelectionRequest(
        origin="Colombo Fort",
        destination="Kandy",
        origin_coord=Coordinate(latitude=6.9334, longitude=79.8503),
        destination_coord=Coordinate(latitude=7.2893, longitude=80.6316),
        allowed_modes=["rail"],
        optimization_preference="cheapest",
        num_travellers=2,
        include_scenic_stopovers=False,
    )
    asyncio.run(routes_router.select_best_multimodal_route(payload=payload, graph=g))
    assert captured_candidates
    expected_slr = float(rail_graph_loader.lookup_distance_tariff(120.74)["3rd_class_rs"])
    dijk_cands = [c for c in captured_candidates if c["source_algorithm"] == "DIJKSTRA"]
    ragro_cands = [c for c in captured_candidates if c["source_algorithm"] == "RAGRO"]
    assert dijk_cands and ragro_cands
    for c in dijk_cands + ragro_cands:
        tot_fare = round(sum(float(s.get("fare_lkr") or 0.0) for s in c["segments"]), 2)
        assert abs(tot_fare - expected_slr) <= 0.05  # Official ~240 LKR, NEVER raw 217.33 LKR


def test_r7_deduplicate_candidates_preserves_known_cost_vs_none_cost():
    """R7: deduplicate_candidates must never collapse a known-cost candidate into a None-cost duplicate (or vice versa)."""
    segs = [
        {"from_node": "a", "to_node": "b", "mode": "rail", "distance_km": 50.0},
        {"from_node": "b", "to_node": "c", "mode": "rail", "distance_km": 50.0},
    ]
    c_none = {
        "route_id": "cand_unknown_fare", "modes": ["rail"],
        "distance_km": 100.0, "travel_time_min": 120.0, "total_cost_lkr": None, "route_risk": 15.0, "segments": segs,
    }
    c_known = {
        "route_id": "cand_known_fare", "modes": ["rail"],
        "distance_km": 100.0, "travel_time_min": 120.0, "total_cost_lkr": 480.0, "route_risk": 15.0, "segments": segs,
    }
    kept_1 = deduplicate_candidates([c_none, c_known])
    kept_2 = deduplicate_candidates([c_known, c_none])
    assert len(kept_1) == 2
    assert len(kept_2) == 2


# ---------------------------------------------------------------------------
# Final Remaining Issues Regression Tests (Flood States & Cold-Start Timeouts)
# ---------------------------------------------------------------------------
def test_flood_service_distinguishes_assessed_zero_timeout_failed_insufficient_and_short_failure_ttl(monkeypatch):
    """FloodWarningService must never convert timeout/failed/insufficient GloFAS states to 0.0 and must recover after short failure TTL."""
    import httpx
    from app import config
    from app.services.flood_warning_service import (
        FloodWarningService,
        FLOOD_FAILURE_CACHE_TTL_SECONDS,
        FLOOD_STATE_ASSESSED_ZERO,
        FLOOD_STATE_INSUFFICIENT,
        FLOOD_STATE_TIMEOUT,
        FLOOD_STATE_FAILED,
        FLOOD_STATE_UNAVAILABLE,
    )

    svc = FloodWarningService()
    monkeypatch.setattr(config.settings, "GOOGLE_FLOOD_API_KEY", "")
    monkeypatch.setattr(svc, "_fetch_gdacs_lka_events", lambda: ([], "NO_ACTIVE_ALERTS"))

    # 1. Valid assessed zero risk (0.0 m3/s dry seasonal stream -> assessed 0.0, NONE, ASSESSED_ZERO_RISK)
    monkeypatch.setattr(svc, "_query_glofas", lambda lat, lon, d: {
        "discharge": 0.0, "mean": 15.0, "max": 0.0, "p75": 15.0,
    })
    p_zero = svc.assess_point_flood(7.29, 80.63, travel_date=date(2027, 1, 8), force_fresh=True)
    assert p_zero.available is True
    assert p_zero.flood_risk_score == 0.0
    assert p_zero.flood_warning_level == "NONE"
    assert p_zero.telemetry_state == FLOOD_STATE_ASSESSED_ZERO
    assert p_zero.to_dict()["flood_risk_score"] == 0.0

    # 2. GloFAS timeout -> available=False, score=None (NEVER 0.0), SOURCE_TIMEOUT
    class _TimeoutClient:
        def __init__(self, *a, **kw): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def get(self, *a, **kw): raise httpx.ReadTimeout("GloFAS read timed out")

    monkeypatch.setattr(svc, "_query_glofas", FloodWarningService._query_glofas.__get__(svc, FloodWarningService))
    with patch("app.services.flood_warning_service.httpx.Client", _TimeoutClient):
        p_to = svc.assess_point_flood(6.93, 79.85, travel_date=date(2027, 1, 8), force_fresh=True)
    assert p_to.available is False
    assert p_to.flood_risk_score is None
    assert p_to.flood_warning_level == "UNKNOWN"
    assert p_to.source == "UNAVAILABLE"
    assert p_to.telemetry_state == FLOOD_STATE_TIMEOUT
    assert p_to.to_dict()["flood_risk_score"] is None

    # 3. GloFAS HTTP 503 failure -> SOURCE_FAILED, score=None
    class _Fail503Client:
        def __init__(self, *a, **kw): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def get(self, *a, **kw): return SimpleNamespace(status_code=503, json=lambda: {})

    with patch("app.services.flood_warning_service.httpx.Client", _Fail503Client):
        p_fail = svc.assess_point_flood(6.50, 80.10, travel_date=date(2027, 1, 8), force_fresh=True)
    assert p_fail.available is False
    assert p_fail.flood_risk_score is None
    assert p_fail.telemetry_state == FLOOD_STATE_FAILED

    # 4. GloFAS HTTP 200 with null discharge -> INSUFFICIENT_DATA, score=None
    class _NullDischargeClient:
        def __init__(self, *a, **kw): pass
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def get(self, *a, **kw):
            return SimpleNamespace(
                status_code=200,
                json=lambda: {"daily": {"time": ["2027-01-08"], "river_discharge": [None]}},
            )

    with patch("app.services.flood_warning_service.httpx.Client", _NullDischargeClient):
        p_insuff = svc.assess_point_flood(9.66, 80.02, travel_date=date(2027, 1, 8), force_fresh=True)
    assert p_insuff.available is False
    assert p_insuff.flood_risk_score is None
    assert p_insuff.telemetry_state == FLOOD_STATE_INSUFFICIENT

    # 5. External None fallback -> SOURCE_UNAVAILABLE, score=None
    monkeypatch.setattr(svc, "_query_glofas", lambda lat, lon, d: None)
    p_unav = svc.assess_point_flood(8.31, 80.40, travel_date=date(2027, 1, 8), force_fresh=True)
    assert p_unav.available is False
    assert p_unav.flood_risk_score is None
    assert p_unav.telemetry_state == FLOOD_STATE_UNAVAILABLE

    # 6. Failure cache expires after short FLOOD_FAILURE_CACHE_TTL_SECONDS (not 1 hour!) and recovers
    ck = (round(6.93, 1), round(79.85, 1), "2027-01-08")
    svc._point_cache[ck].fetched_at -= (FLOOD_FAILURE_CACHE_TTL_SECONDS + 5.0)
    monkeypatch.setattr(svc, "_query_glofas", lambda lat, lon, d: {
        "discharge": 40.0, "mean": 42.0, "max": 45.0, "p75": 48.0,
    })
    p_recov = svc.assess_point_flood(6.93, 79.85, travel_date=date(2027, 1, 8), force_fresh=False)
    assert p_recov.available is True
    assert p_recov.source == "GLOFAS_LIVE"
    assert p_recov.flood_risk_score is not None and p_recov.flood_risk_score > 0.0


def test_assess_route_flood_concurrent_partial_and_unavailable_states(monkeypatch):
    """assess_route_flood runs points concurrently, returns None scores when all fail, and marks partial failures as INSUFFICIENT_DATA."""
    import time
    from app.services.flood_warning_service import (
        FloodPointAssessment,
        FloodWarningService,
        FLOOD_STATE_ASSESSED,
        FLOOD_STATE_INSUFFICIENT,
        FLOOD_STATE_TIMEOUT,
    )

    svc = FloodWarningService()
    coords = [(6.93, 79.85), (7.05, 80.05), (7.15, 80.25), (7.22, 80.45), (7.29, 80.63)]

    # Concurrent timing + all-timeout verification (5 points × 0.12s in parallel << 0.60s sequential)
    def slow_timeout(lat, lon, travel_date=None):
        time.sleep(0.12)
        return FloodPointAssessment(
            latitude=lat, longitude=lon, travel_date=travel_date or date(2027, 1, 8),
            available=False, flood_warning_level="UNKNOWN", flood_risk_score=None,
            source="UNAVAILABLE", telemetry_state=FLOOD_STATE_TIMEOUT, error_message="timeout",
        )

    monkeypatch.setattr(svc, "assess_point_flood", slow_timeout)
    t0 = time.perf_counter()
    res_to = svc.assess_route_flood(coords, travel_date=date(2027, 1, 8))
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.45  # True concurrency across 5 points
    assert res_to["available"] is False
    assert res_to["max_flood_risk_score"] is None
    assert res_to["mean_flood_risk_score"] is None
    assert res_to["telemetry_state"] == FLOOD_STATE_TIMEOUT
    assert res_to["flood_coverage_pct"] == 0.0

    # Partial coverage: 2 points succeed (score 24.0), 3 fail -> max/mean computed ONLY over assessed points, state=INSUFFICIENT_DATA
    def partial_fn(lat, lon, travel_date=None):
        if lat < 7.10:
            return FloodPointAssessment(
                latitude=lat, longitude=lon, travel_date=travel_date or date(2027, 1, 8),
                available=True, flood_warning_level="NONE", flood_risk_score=24.0,
                source="GLOFAS_LIVE", telemetry_state=FLOOD_STATE_ASSESSED,
            )
        return FloodPointAssessment(
            latitude=lat, longitude=lon, travel_date=travel_date or date(2027, 1, 8),
            available=False, flood_warning_level="UNKNOWN", flood_risk_score=None,
            source="UNAVAILABLE", telemetry_state=FLOOD_STATE_TIMEOUT,
        )

    monkeypatch.setattr(svc, "assess_point_flood", partial_fn)
    res_part = svc.assess_route_flood(coords, travel_date=date(2027, 1, 8))
    assert res_part["available"] is True
    assert res_part["telemetry_state"] == FLOOD_STATE_INSUFFICIENT
    assert res_part["flood_coverage_pct"] == 40.0
    assert res_part["max_flood_risk_score"] == 24.0
    assert res_part["mean_flood_risk_score"] == 24.0  # NOT diluted by missing points!
    assert "Partial coverage" in res_part["summary"]


def test_selector_and_chatbot_never_render_zero_flood_when_unavailable_or_timed_out():
    """End-to-end BestRouteSelector + RouteChatbotService must distinguish TIMEOUT, FAILED, INSUFFICIENT, PARTIAL, and ASSESSED_ZERO_RISK."""
    from datetime import date as dt_date
    from unittest.mock import MagicMock
    from app.services.environmental_risk_service import EnvironmentalRiskService

    mock_warn = OfficialWarningService()
    mock_warn.set_mock_bulletins(landslide_warnings=[], flood_warnings=[], weather_warnings=[])
    selector = BestRouteSelector(warning_svc=mock_warn)

    base_segs = [
        {
            "from_node": "a", "to_node": "b", "from_name": "Colombo", "to_name": "Gampaha",
            "mode": "rail", "distance_km": 30.0, "travel_time_min": 40.0, "fare_lkr": 60.0,
            "coords": [[6.93, 79.85], [7.09, 80.00]],
        },
        {
            "from_node": "b", "to_node": "c", "from_name": "Gampaha", "to_name": "Kandy",
            "mode": "rail", "distance_km": 90.0, "travel_time_min": 140.0, "fare_lkr": 180.0,
            "coords": [[7.09, 80.00], [7.29, 80.63]],
        },
    ]
    w_ok = {
        (6.93, 79.85): {"available": True, "status": "NO_RISK_DETECTED", "precipitation_mm": 1.0, "provider": "open_meteo"},
        (7.29, 80.63): {"available": True, "status": "NO_RISK_DETECTED", "precipitation_mm": 1.0, "provider": "open_meteo"},
    }
    prefs = RouteSelectionPreferences(optimization_preference="cheapest", travel_date=dt_date(2027, 1, 8))
    session = {
        "origin": "Colombo", "destination": "Kandy",
        "travel_date": "2027-01-08", "return_date": "2027-01-10",
        "trip_days": 3, "num_travellers": 2, "optimization_preference": "cheapest",
    }

    # Case 1: GloFAS timed out on all segments -> score_0_100=None, max_flood_risk=None, bot_message NEVER says "0.0/100" or "NO ACTIVE RISK" for flood
    f_timeout = {
        (6.9, 79.9): {"available": False, "flood_risk_score": None, "flood_warning_level": "UNKNOWN", "source": "UNAVAILABLE", "telemetry_state": "SOURCE_TIMEOUT"},
        (7.3, 80.6): {"available": False, "flood_risk_score": None, "flood_warning_level": "UNKNOWN", "source": "UNAVAILABLE", "telemetry_state": "SOURCE_TIMEOUT"},
    }
    ev_to = selector.evaluate_candidate_route("r_to", "Timeout Route", "DIJKSTRA", base_segs, ["a", "b", "c"], prefs, weather_by_point=w_ok, flood_by_point=f_timeout)
    assert ev_to["max_flood_risk"] is None
    assert ev_to["flood_data_available"] is False
    assert ev_to["flood_sources"] == []
    fl_to = ev_to["route_risk_profile"]["flood"]
    assert fl_to["score_0_100"] is None
    assert fl_to["peak_segment_score"] is None
    assert fl_to["flood_data_available"] is False
    assert fl_to["telemetry_state"] == "SOURCE_TIMEOUT"
    assert fl_to["status"] == "UNAVAILABLE"
    msg_to = RouteChatbotService.format_optimization_reply(session, {
        "status": "OPTIMAL", "optimization_preference": "cheapest", "pareto_front_ids": ["r_to"],
        "ranked_routes": [ev_to], "recommended_route": ev_to,
    })
    flood_line_to = next(ln for ln in msg_to.splitlines() if "Flood Risk & Warning" in ln)
    assert "HYDROLOGY UNAVAILABLE" in flood_line_to
    assert "Timed Out" in flood_line_to
    assert "NOT assumed zero flood risk" in flood_line_to
    assert "0.0/100" not in flood_line_to
    assert "NO ACTIVE RISK" not in flood_line_to

    # Case 2: Valid assessed zero risk -> score_0_100=0.0, ASSESSED_ZERO_RISK, bot_message prints ASSESSED ZERO RISK
    f_zero = {
        (6.9, 79.9): {"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE", "source": "GLOFAS_LIVE", "telemetry_state": "ASSESSED_ZERO_RISK"},
        (7.3, 80.6): {"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE", "source": "GLOFAS_LIVE", "telemetry_state": "ASSESSED_ZERO_RISK"},
    }
    ev_zero = selector.evaluate_candidate_route("r_z", "Zero Flood Route", "DIJKSTRA", base_segs, ["a", "b", "c"], prefs, weather_by_point=w_ok, flood_by_point=f_zero)
    assert ev_zero["max_flood_risk"] == 0.0
    assert ev_zero["flood_data_available"] is True
    assert ev_zero["route_risk_profile"]["flood"]["telemetry_state"] == "ASSESSED_ZERO_RISK"
    assert ev_zero["route_risk_profile"]["flood"]["score_0_100"] == 0.0
    msg_zero = RouteChatbotService.format_optimization_reply(session, {
        "status": "OPTIMAL", "optimization_preference": "cheapest", "pareto_front_ids": ["r_z"],
        "ranked_routes": [ev_zero], "recommended_route": ev_zero,
    })
    flood_line_zero = next(ln for ln in msg_zero.splitlines() if "Flood Risk & Warning" in ln)
    assert "ASSESSED ZERO RISK" in flood_line_zero
    assert "Score **0.0/100**" in flood_line_zero
    assert "GLOFAS_LIVE" in flood_line_zero

    # Case 3: Partial flood coverage (1 of 2 segments assessed at 20.0, other timed out) -> weighted score stays 20.0 (NOT diluted to 5.0!)
    f_partial = {
        (7.0, 79.9): {"available": True, "flood_risk_score": 20.0, "flood_warning_level": "NONE", "source": "GLOFAS_LIVE", "telemetry_state": "ASSESSED"},
        (7.2, 80.3): {"available": False, "flood_risk_score": None, "flood_warning_level": "UNKNOWN", "source": "UNAVAILABLE", "telemetry_state": "SOURCE_TIMEOUT"},
    }
    ev_part = selector.evaluate_candidate_route("r_p", "Partial Flood Route", "DIJKSTRA", base_segs, ["a", "b", "c"], prefs, weather_by_point=w_ok, flood_by_point=f_partial)
    fl_part = ev_part["route_risk_profile"]["flood"]
    # D4: Distance-weighted flood coverage: 20 km / (20 km + 60 km) = 25.0%
    assert fl_part["flood_coverage_pct"] == 25.0
    assert fl_part["flood_data_status"] == "PARTIAL"
    assert fl_part["telemetry_state"] == "INSUFFICIENT_DATA"
    assert fl_part["score_0_100"] == 20.0  # Computed ONLY over assessed segments!
    assert fl_part["peak_segment_score"] == 20.0
    msg_part = RouteChatbotService.format_optimization_reply(session, {
        "status": "OPTIMAL", "optimization_preference": "cheapest", "pareto_front_ids": ["r_p"],
        "ranked_routes": [ev_part], "recommended_route": ev_part,
    })
    flood_line_part = next(ln for ln in msg_part.splitlines() if "Flood Risk & Warning" in ln)
    assert "PARTIAL HYDROLOGY" in flood_line_part
    assert "25.0%" in flood_line_part
    assert "NOT assumed zero flood risk" in flood_line_part

    # Case 4: EnvironmentalRiskService.assess_route downgrades clear route to RISK_ASSESSMENT_PARTIAL when flood times out
    mock_ls = MagicMock()
    mock_ls.assess_route_summary.return_value = {"status": "NO_RISK_DETECTED", "hazard_count": 0, "closest_hazard_distance_m": None, "hazards": []}
    mock_w = MagicMock()
    mock_w.assess_route_weather.return_value = {"status": "NO_RISK_DETECTED", "available": True, "overall_risk_level": "NONE", "max_precipitation_forecast_mm": 0.0, "weather_points": []}
    mock_f = MagicMock()
    mock_f.assess_route_flood.return_value = {
        "available": False, "status": "FLOOD_DATA_UNAVAILABLE", "telemetry_state": "SOURCE_TIMEOUT",
        "highest_warning_level": "UNKNOWN", "max_flood_risk_score": None, "mean_flood_risk_score": None,
        "flood_coverage_pct": 0.0, "sources_checked": [], "google_flood_hub_status": "UNCONFIGURED",
    }
    env_svc = EnvironmentalRiskService(landslide_svc=mock_ls, weather_svc=mock_w, flood_svc=mock_f, warning_svc=mock_warn)
    route_res = env_svc.assess_route([(6.93, 79.85), (7.29, 80.63)], travel_date=dt_date(2027, 1, 8))
    assert route_res.status == "RISK_ASSESSMENT_PARTIAL"
    assert route_res.confidence_status == "PARTIAL_CONFIDENCE"
    assert route_res.risk_score_breakdown["flood_hazard_score"] is None
    assert route_res.risk_score_breakdown["flood_data_available"] is False
    assert route_res.risk_score_breakdown["flood_telemetry_state"] == "SOURCE_TIMEOUT"

    # Case 5: Verify SOURCE_FAILED, INSUFFICIENT_DATA, SOURCE_UNAVAILABLE, and active-DMC-with-unavailable-GloFAS chatbot renderings
    for t_state, expected_phrase in [
        ("SOURCE_FAILED", "Hydrology Source Failed"),
        ("INSUFFICIENT_DATA", "Insufficient Hydrological Data"),
        ("SOURCE_UNAVAILABLE", "Hydrology Unavailable"),
    ]:
        cand_st = {
            "route_id": f"r_{t_state}", "route_name": "Test", "modes": ["rail"],
            "distance_km": 120.0, "travel_time_formatted": "3h 45m", "total_cost_lkr": 480.0,
            "route_risk": 18.0, "safety_score": 82.0, "data_coverage_pct": 95.0,
            "missing_data_pct": 5.0, "risk_confidence": "HIGH", "transfers": 0,
            "explanation": "OK", "flood_sources": [], "max_flood_risk": None, "flood_warning_level": "UNKNOWN",
            "route_risk_profile": {
                "landslide": {"has_risk": False, "score_0_100": 10.0, "peak_segment_score": 10.0, "official_warning_status": "NO_ACTIVE_WARNING_FOUND"},
                "weather": {"has_risk": False, "score_0_100": 5.0, "peak_segment_score": 5.0, "weather_forecast_available": True, "provider": "open_meteo", "official_warning_status": "NO_ACTIVE_WARNING_FOUND"},
                "flood": {
                    "has_risk": False, "score_0_100": None, "peak_segment_score": None,
                    "flood_data_available": False, "telemetry_state": t_state,
                    "warning_level": "UNKNOWN", "flood_coverage_pct": 0.0,
                    "official_warning_status": "NO_ACTIVE_WARNING_FOUND",
                    "sources": [], "sources_display": f"{t_state} (Not reached)",
                },
                "official_warnings": {"corridor_districts": ["Colombo", "Kandy"], "active_warnings": []},
            },
        }
        msg_st = RouteChatbotService.format_optimization_reply(session, {
            "status": "OPTIMAL", "optimization_preference": "cheapest", "pareto_front_ids": [cand_st["route_id"]],
            "ranked_routes": [cand_st], "recommended_route": cand_st,
        })
        fl_ln = next(ln for ln in msg_st.splitlines() if "Flood Risk & Warning" in ln)
        assert "HYDROLOGY UNAVAILABLE" in fl_ln
        assert expected_phrase in fl_ln
        assert "NOT assumed zero flood risk" in fl_ln
        assert "0.0/100" not in fl_ln


def test_warning_service_prefetch_all_bulletins_concurrent_and_preserves_timeout_failures(monkeypatch):
    """OfficialWarningService.prefetch_all_bulletins must fetch all 3 DMC feeds concurrently and honestly report SOURCE_UNAVAILABLE on timeout without suppressing failures."""
    import time

    svc = OfficialWarningService()

    def fake_ls(now_ts):
        time.sleep(0.15)
        svc._landslide_cache = (now_ts, [])
        svc._last_landslide_source_status = "VERIFIED_OFFICIAL_FEED"
        svc._latest_landslide_meta = {"title": "NBRO OK", "date": "2026-12-31", "time": "06:30"}
        return [], "VERIFIED_OFFICIAL_FEED", None

    def fake_fl_timeout(now_ts):
        time.sleep(0.15)
        svc._flood_cache = (now_ts, [])
        svc._last_flood_source_status = "SOURCE_UNAVAILABLE"
        return [], "SOURCE_UNAVAILABLE", "DMC flood portal timed out"

    def fake_wx(now_ts):
        time.sleep(0.15)
        svc._weather_cache = (now_ts, [])
        svc._last_weather_source_status = "VERIFIED_OFFICIAL_FEED"
        svc._latest_weather_meta = {"title": "Met OK", "date": "2026-12-31", "time": "06:30"}
        return [], "VERIFIED_OFFICIAL_FEED", None

    monkeypatch.setattr(svc, "_fetch_nbro_bulletins", fake_ls)
    monkeypatch.setattr(svc, "_fetch_flood_bulletins", fake_fl_timeout)
    monkeypatch.setattr(svc, "_fetch_met_warnings", fake_wx)

    t0 = time.perf_counter()
    st = svc.prefetch_all_bulletins(timeout_seconds=3.0)
    elapsed = time.perf_counter() - t0

    # 3 feeds × 0.15s run concurrently -> << 0.45s sequential
    assert elapsed < 0.38
    assert st["landslide"] == "VERIFIED_OFFICIAL_FEED"
    assert st["flood"] == "SOURCE_UNAVAILABLE"
    assert st["weather"] == "VERIFIED_OFFICIAL_FEED"

    # Subsequent check must preserve WARNING_STATUS_UNKNOWN / UNAVAILABLE for the failed flood feed
    fl_res = svc.check_official_flood_warnings([(7.29, 80.63)], destination_name="Kandy")
    assert fl_res.warning_status == STATUS_UNKNOWN
    assert fl_res.bulletin_state == "UNAVAILABLE"
    assert fl_res.source_status == "SOURCE_UNAVAILABLE"
    ls_res = svc.check_official_landslide_warnings([(7.29, 80.63)], destination_name="Kandy")
    assert ls_res.warning_status == STATUS_NONE_FOUND
    assert ls_res.source_status == "VERIFIED_OFFICIAL_FEED"


# ---------------------------------------------------------------------------
# F1–F5 8-Corridor Independent Acceptance Audit Remediation Regression Tests
# ---------------------------------------------------------------------------
def test_f1_enrich_corridor_coords_uses_real_geometry_and_never_fabricates_ellipse():
    """F1: enrich_corridor_coords must NEVER sample unrelated highland transit nodes via a 1.15x ellipse; it must only enrich using verified road geometry (OSRM/ORS) and otherwise preserve the 2-point chord."""
    from scripts.run_swagger import enrich_corridor_coords
    from app.services.graph import MultimodalGraph, Node

    g = MultimodalGraph()
    # Add an unrelated Central Highland node (Nuwara Eliya) inside the Point Pedro -> Galle 1.15x ellipse
    g.add_node(Node("nuwara_eliya", lat=6.9708, lon=80.7829, properties={"name": "Nuwara Eliya"}))
    g.add_node(Node("badulla", lat=6.9934, lon=81.0550, properties={"name": "Badulla"}))

    pt_pedro = (9.8167, 80.2333)
    galle = (6.0535, 80.2210)

    # Without real road geometry -> honest 2-point chord only (no Nuwara Eliya/Badulla fabrication)
    chord_only = enrich_corridor_coords([pt_pedro, galle], g, route_geometry=None)
    assert chord_only == [pt_pedro, galle]

    # With verified GeoJSON highway geometry along coastal A9/A1 -> returns points strictly on that road
    coastal_geojson = {
        "type": "LineString",
        "coordinates": [
            [80.2333, 9.8167],  # Point Pedro
            [80.4106, 8.3350],  # Anuradhapura
            [79.8612, 6.9271],  # Colombo
            [80.2210, 6.0535],  # Galle
        ],
    }
    enriched = enrich_corridor_coords([pt_pedro, galle], g, route_geometry=coastal_geojson)
    assert len(enriched) == 4
    assert enriched[0] == (9.8167, 80.2333)
    assert enriched[-1] == (6.0535, 80.221)
    # Must NOT include Nuwara Eliya (6.9708, 80.7829) or Badulla (6.9934, 81.0550)
    assert all(lon < 80.6 for (_, lon) in enriched)


def test_f2_consecutive_bus_legs_with_empty_label_count_as_transfer_while_rail_hops_do_not():
    """F2: Two distinct consecutive inter-city bus legs with empty label (e.g., Kalmunai->Mahiyanganaya->Kandy) must count as 1 transfer, while consecutive rail hops with empty label stay 0 transfers."""
    warn_svc = OfficialWarningService()
    warn_svc.set_mock_bulletins(landslide_warnings=[], flood_warnings=[], weather_warnings=[])
    selector = BestRouteSelector(warning_svc=warn_svc)
    prefs = RouteSelectionPreferences(optimization_preference="best_balanced")
    w_snap = {(7.3, 81.3): {"available": True, "status": "NO_RISK_DETECTED", "precipitation_mm": 0.0, "provider": "open_meteo"}}
    f_snap = {(7.3, 81.3): {"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE", "source": "GLOFAS_LIVE"}}

    # Kalmunai -> Mahiyanganaya -> Kandy: 2 bus legs with empty label=""
    bus_segs = [
        {"from_node": "o", "to_node": "b1", "from_name": "Kalmunai", "to_name": "Kalmunai Bus Stand", "mode": "walking", "distance_km": 0.0, "travel_time_min": 0.0, "fare_lkr": 0.0, "coords": [[7.41, 81.82], [7.41, 81.82]]},
        {"from_node": "b1", "to_node": "b2", "from_name": "Kalmunai Bus Stand", "to_name": "Mahiyanganaya Bus Stand", "mode": "bus", "distance_km": 140.8, "travel_time_min": 226.0, "fare_lkr": 367.74, "label": "", "coords": [[7.41, 81.82], [7.33, 80.99]]},
        {"from_node": "b2", "to_node": "b3", "from_name": "Mahiyanganaya Bus Stand", "to_name": "Kandy Bus Stand", "mode": "bus", "distance_km": 76.6, "travel_time_min": 121.5, "fare_lkr": 406.0, "label": "", "coords": [[7.33, 80.99], [7.29, 80.63]]},
        {"from_node": "b3", "to_node": "d", "from_name": "Kandy Bus Stand", "to_name": "Kandy", "mode": "walking", "distance_km": 0.0, "travel_time_min": 0.0, "fare_lkr": 0.0, "coords": [[7.29, 80.63], [7.29, 80.63]]},
    ]
    ev_bus = selector.evaluate_candidate_route(
        route_id="f2_bus", route_name="Kalmunai-Kandy Bus", source_algorithm="DIJKSTRA",
        segments_raw=bus_segs, nodes=["o", "b1", "b2", "b3", "d"], prefs=prefs,
        weather_by_point=w_snap, flood_by_point=f_snap,
    )
    assert ev_bus["transfers"] == 1

    # Rail multi-hop with empty label="" must remain 0 transfers
    rail_segs = [
        {"from_node": "r1", "to_node": "r2", "from_name": "Jaffna", "to_name": "Navatkuli", "mode": "rail", "distance_km": 7.2, "travel_time_min": 7.0, "fare_lkr": 11.25, "label": "", "coords": [[9.66, 80.01], [9.65, 80.06]]},
        {"from_node": "r2", "to_node": "r3", "from_name": "Navatkuli", "to_name": "Chavakachcheri", "mode": "rail", "distance_km": 8.6, "travel_time_min": 8.0, "fare_lkr": 13.54, "label": "", "coords": [[9.65, 80.06], [9.66, 80.16]]},
    ]
    ev_rail = selector.evaluate_candidate_route(
        route_id="f2_rail", route_name="Northern Rail", source_algorithm="DIJKSTRA",
        segments_raw=rail_segs, nodes=["r1", "r2", "r3"], prefs=prefs,
        weather_by_point=w_snap, flood_by_point=f_snap,
    )
    assert ev_rail["transfers"] == 0


def test_f3_unavailable_flood_telemetry_reduces_overall_segment_coverage():
    """F3: When include_flood=True and flood telemetry is unavailable, overall q_coverage_pct must NOT report 100.0% / 0.0% missing."""
    from app.services.environmental_risk_service import EnvironmentalRiskService

    svc = EnvironmentalRiskService()
    w_ok = {"available": True, "status": "LIVE", "precipitation_mm": 0.0, "provider": "open_meteo"}
    f_unavail = {"available": False, "flood_risk_score": None, "flood_warning_level": "UNKNOWN", "source": "UNAVAILABLE", "telemetry_state": "SOURCE_UNAVAILABLE"}
    f_ok = {"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE", "source": "GLOFAS_LIVE", "telemetry_state": "ASSESSED_ZERO_RISK"}

    # Point inside NBRO/geo-covered hill country (Kandy)
    res_no_flood = svc.evaluate_segment_risk(
        [(7.2906, 80.6337), (7.2500, 80.5900)],
        mode="bus",
        distance_km=6.0,
        weather_snapshot=w_ok,
        flood_snapshot=f_unavail,
    )
    res_with_flood = svc.evaluate_segment_risk(
        [(7.2906, 80.6337), (7.2500, 80.5900)],
        mode="bus",
        distance_km=6.0,
        weather_snapshot=w_ok,
        flood_snapshot=f_ok,
    )

    assert res_no_flood["flood_available"] is False
    assert res_no_flood["q_coverage_pct"] < 100.0
    assert res_no_flood["q_missing_pct"] > 0.0
    assert res_no_flood["q_coverage_pct"] < res_with_flood["q_coverage_pct"]


def test_f4_and_f5_chat_return_policy_and_estimated_cost_classification():
    """F4 & F5: Auto return policy must keep public transit when outbound is BUS (no silent switch to private CAR), and ESTIMATED_FALLBACK bus fares must be classified as Estimated (not Known)."""
    import asyncio
    from app.services.route_chat_service import RouteChatbotService

    svc = RouteChatbotService()
    captured_payloads = []

    async def fake_optimizer(payload):
        captured_payloads.append(dict(payload))
        is_ret = payload["origin"] == "Polonnaruwa"
        return {
            "status": "OPTIMAL",
            "optimization_preference": "best_balanced",
            "origin": {"lat": 7.9395 if is_ret else 6.6804, "lon": 81.0003 if is_ret else 80.4023},
            "destination": {"lat": 6.6804 if is_ret else 7.9395, "lon": 80.4023 if is_ret else 81.0003},
            "pareto_front_ids": ["r1"],
            "ranked_routes": [],
            "recommended_route": {
                "route_id": "r1",
                "route_name": "Best Balanced Recommended Route",
                "modes": ["bus"],
                "distance_km": 245.0,
                "travel_time_min": 331.7,
                "travel_time_formatted": "5h 32m",
                "total_cost_lkr": 1239.80,
                "route_risk": 16.9,
                "safety_score": 83.1,
                "data_coverage_pct": 100.0,
                "missing_data_pct": 0.0,
                "risk_confidence": "HIGH",
                "transfers": 1,
                "data_quality": {"travel_time_status": "ESTIMATED_WITH_HEADWAY", "cost_status": "ESTIMATED_FALLBACK"},
                "coordinates": [[6.6804, 80.4023], [7.9395, 81.0003]],
                "segments": [
                    {"from_node": "b1", "to_node": "b2", "from_name": "Ratnapura Bus Stand", "to_name": "Dambulla Bus Stand", "mode": "bus", "distance_km": 178.0, "travel_time_min": 241.7, "cost_lkr": 450.38, "label": "BUS 069/015-001", "travel_time_data_quality": "ESTIMATED_HEADWAY"},
                    {"from_node": "b2", "to_node": "b3", "from_name": "Dambulla Bus Stand", "to_name": "Polonnaruwa Bus Stand", "mode": "bus", "distance_km": 67.0, "travel_time_min": 90.0, "cost_lkr": 169.52, "label": "BUS 48", "travel_time_data_quality": "ESTIMATED_HEADWAY"},
                ],
                "route_risk_profile": {
                    "corridor_districts": ["Matale", "Polonnaruwa", "Ratnapura"],
                    "coverage_breakdown": {"overall_data_coverage_pct": 100.0, "flood_coverage_pct": 100.0, "weather_coverage_pct": 100.0, "landslide_lhzm_coverage_pct": 100.0},
                    "landslide": {"has_risk": False, "score_0_100": 10.0, "peak_segment_score": 10.0, "affected_places": [], "official_warning_status": "NO_ACTIVE_WARNING_FOUND"},
                    "flood": {"has_risk": False, "score_0_100": 1.1, "peak_segment_score": 1.1, "warning_level": "NONE", "flood_data_available": True, "flood_coverage_pct": 100.0, "telemetry_state": "ASSESSED", "affected_places": [], "official_warning_status": "NO_ACTIVE_WARNING_FOUND"},
                    "weather": {"has_risk": False, "score_0_100": 5.0, "peak_segment_score": 5.0, "weather_forecast_available": True, "provider": "open_meteo", "affected_places": [], "official_warning_status": "NO_ACTIVE_WARNING_FOUND"},
                    "official_warnings": {"corridor_districts": ["Matale", "Polonnaruwa", "Ratnapura"], "active_warnings": []},
                },
            },
        }

    turn = asyncio.run(
        svc.handle_chat_turn(
            session_id="test_f4_f5_rat_pol",
            message="Plan a 2-day return trip from Ratnapura to Polonnaruwa departing 10 January 2027 returning 11 January 2027 for 2 travellers with budget LKR 20,000. Compare bus, train, and car options. Best balanced.",
            optimizer_fn=fake_optimizer,
        )
    )
    assert len(captured_payloads) == 2
    ret_req = captured_payloads[1]
    # F5: Outbound was BUS -> auto return policy must NOT include private car/bike
    assert "car" not in [m.lower() for m in (ret_req.get("allowed_modes") or [])]
    assert "car" in [m.lower() for m in (ret_req.get("excluded_modes") or [])]

    # F4: ESTIMATED_FALLBACK bus fares must be classified as Estimated, NOT Known
    cb = (turn.get("itinerary") or {}).get("complete_trip_budget") or {}
    assert cb.get("known_costs_lkr") == 0.0
    assert cb.get("estimated_costs_lkr", 0.0) >= 2479.60
    assert cb.get("scheduled_fare_status") == "ESTIMATED_FUEL_OR_RENTAL"


def test_nsdi_polygon_district_attribution_eliminates_batticaloa_nuwara_eliya_false_overlaps():
    """Authoritative NSDI 25-district polygons must map Batticaloa->Ampara->Badulla->Welimada->Nuwara Eliya strictly to ['ampara','badulla','batticaloa','nuwara eliya'] without false Ratnapura/Monaragala overlaps, while preserving accurate attribution across the other 7 audited corridors and D1 Talaimannar/Mannar."""
    svc = OfficialWarningService()

    # Exact Batticaloa -> Nuwara Eliya corridor stops (previously falsely added Ratnapura via Welimada and Monaragala via Badulla)
    batti_ne_coords = [
        (7.735603, 81.694196),  # Batticaloa
        (7.297812, 81.679019),  # Ampara
        (6.990035, 81.057032),  # Badulla
        (6.905839, 80.909812),  # Welimada (Badulla District)
        (6.973974, 80.766986),  # Nuwara Eliya
    ]
    matched_batti_ne = svc.match_corridor_to_districts(batti_ne_coords)
    assert matched_batti_ne == ["ampara", "badulla", "batticaloa", "nuwara eliya"]
    assert "ratnapura" not in matched_batti_ne
    assert "monaragala" not in matched_batti_ne

    # Legitimate single-district verification across all other 7 audited corridors + D1 Talaimannar/Mannar
    expected_single = {
        "Negombo": ((7.209428, 79.833117), "gampaha"),
        "Anuradhapura": ((8.334985, 80.410610), "anuradhapura"),
        "Weligama": ((5.975130, 80.429139), "matara"),
        "Trincomalee": ((8.576425, 81.234495), "trincomalee"),
        "Jaffna": ((9.665093, 80.009303), "jaffna"),
        "Ella": ((6.873606, 81.048993), "badulla"),
        "Kalmunai": ((7.413156, 81.826933), "ampara"),
        "Kandy": ((7.293121, 80.635036), "kandy"),
        "Mannar": ((8.981290, 79.904394), "mannar"),
        "Talaimannar": ((9.105524, 79.730743), "mannar"),
        "Haputale": ((6.768153, 80.960230), "badulla"),
        "Point Pedro": ((9.824101, 80.236184), "jaffna"),
        "Galle": ((6.032814, 80.214955), "galle"),
        "Ratnapura": ((6.680369, 80.402298), "ratnapura"),
        "Polonnaruwa": ((7.939536, 81.000339), "polonnaruwa"),
    }
    for town, ((la, lo), exp_dist) in expected_single.items():
        got = svc.match_coordinate_to_districts(la, lo)
        assert got == [exp_dist], f"{town} ({la},{lo}): expected [{exp_dist}], got {got}"

    # Open ocean outside Sri Lanka must still return empty list
    assert svc.match_coordinate_to_districts(4.5, 78.0) == []





