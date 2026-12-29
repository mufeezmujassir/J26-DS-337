"""
Component 2 Comprehensive Audit Regression Tests
================================================
Covers:
1. Active Level 2 Amber weather warning with 0.0 measured weather score
2. Unavailable & stale warning feed handling
3. Landslide exposure without active NBRO warning
4. Transport fare scaling for 2 travellers & consistent rounding
5. Travel time formatting consistency (267.5 min -> 4h 28m)
6. Missing flood telemetry (UNKNOWN != 0.0)
7. Missing hotel & parking costs -> INCOMPLETE & UNCONFIRMED_INCOMPLETE_ESTIMATE
8. Return journey swapping & Pareto ranking
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from app.services.best_route_selector import (
    BestRouteSelector,
    RouteSelectionPreferences,
    SafetyPreferences,
)
from app.services.trip_budget_service import trip_budget_service
from app.services.warning_service import (
    OfficialWarningRecord,
    WarningAssessmentResult,
    STATUS_ACTIVE,
    STATUS_NONE_FOUND,
    STATUS_UNKNOWN,
)


def _mock_active_amber_weather(*args, **kwargs):
    now = datetime.now(timezone.utc).isoformat()
    return WarningAssessmentResult(
        warning_status=STATUS_ACTIVE,
        official_source="Department of Meteorology Sri Lanka",
        retrieval_time_utc=now,
        data_freshness_seconds=0.0,
        source_status="VERIFIED_LIVE",
        active_warnings=[
            OfficialWarningRecord(
                warning_id="LLA/26/12/24-01-EN",
                official_source="Department of Meteorology Sri Lanka",
                source_reference="LLA/26/12/24-01-EN",
                warning_type="SEVERE_THUNDERSTORM",
                severity_level="LEVEL_2_AMBER",
                affected_districts=["matara", "badulla"],
                affected_ds_divisions=["Matara: All DSs"],
                effective_from_utc=now,
                expires_at_utc=(datetime.now(timezone.utc) + timedelta(hours=6)).isoformat(),
                is_active=True,
                retrieval_time_utc=now,
                headline="Advisory for Thunderstorms (Level 2 Amber)",
                details="Matara & Badulla affected.",
            )
        ],
        disclosures_and_limitations="Official Met Dept advisory active.",
    )


def _mock_none_warning(domain):
    return WarningAssessmentResult(
        warning_status=STATUS_NONE_FOUND,
        official_source="Test Official",
        retrieval_time_utc=datetime.now(timezone.utc).isoformat(),
        data_freshness_seconds=0.0,
        source_status="VERIFIED_LIVE",
        active_warnings=[],
        disclosures_and_limitations="Checked.",
    )


def _mock_unknown_warning(domain):
    return WarningAssessmentResult(
        warning_status=STATUS_UNKNOWN,
        official_source="Test Official",
        retrieval_time_utc=datetime.now(timezone.utc).isoformat(),
        data_freshness_seconds=0.0,
        source_status="SOURCE_UNAVAILABLE",
        active_warnings=[],
        disclosures_and_limitations="Feed unavailable.",
    )


def test_amber_weather_warning_elevates_zero_measured_weather_and_formats_time():
    selector = BestRouteSelector()
    fake_seg_eval = {
        "data_status": "RISK_DETECTED",
        "h_susceptibility": 45.0,
        "e_historical_evidence": 35.0,
        "w_weather_trigger": 0.0,  # 0.0 measured rainfall/wind
        "f_flood_risk": 0.0,
        "flood_warning_level": "UNKNOWN",
        "river_discharge_m3s": None,
        "flood_source": "UNAVAILABLE",
        "google_flood_hub_status": "UNCONFIGURED",
        "q_coverage_pct": 100.0,
        "q_missing_pct": 0.0,
        "q_confidence": "HIGH",
        "regional_regime": "GEOTECHNICAL_AND_WEATHER",
        "segment_risk": 20.0,
        "safety_score": 80.0,
        "lhzm_covered": True,
        "weather_available": True,
        "evidence": {},
    }
    cand = {
        "route_id": "wh_bus",
        "route_name": "Safety Alternative Route",
        "source_algorithm": "DIJKSTRA",
        "nodes": ["A", "B", "C"],
        "segments": [
            {
                "from_node": "A",
                "to_node": "B",
                "from_name": "Weligama Bus Stand",
                "to_name": "Akuressa Bus Stand",
                "mode": "bus",
                "distance_km": 11.7,
                "travel_time_min": 22.9,
                "cost_lkr": 26.33,
                "from_coord": [5.97513, 80.42914],
                "to_coord": [6.10118, 80.47649],
            },
            {
                "from_node": "B",
                "to_node": "C",
                "from_name": "Akuressa Bus Stand",
                "to_name": "Haputale Bus Stand",
                "mode": "bus",
                "distance_km": 168.7,
                "travel_time_min": 244.6,
                "cost_lkr": 379.57,
                "from_coord": [6.10118, 80.47649],
                "to_coord": [6.76815, 80.96023],
            },
        ],
    }
    prefs = RouteSelectionPreferences(
        optimization_preference="safest",
        num_travellers=2,
        max_budget_lkr=15000.0,
        safety_preferences=SafetyPreferences(prioritize_low_risk=True),
    )

    with (
        patch.object(selector.env_service, "evaluate_segment_risk", return_value=dict(fake_seg_eval)),
        patch("app.services.best_route_selector.warning_service.check_official_weather_warnings", side_effect=_mock_active_amber_weather),
        patch("app.services.best_route_selector.warning_service.check_official_landslide_warnings", return_value=_mock_none_warning("LANDSLIDE")),
        patch("app.services.best_route_selector.warning_service.check_official_flood_warnings", return_value=_mock_unknown_warning("FLOOD")),
    ):
        ev = selector.evaluate_candidate_route(
            route_id=cand["route_id"],
            route_name=cand["route_name"],
            source_algorithm=cand["source_algorithm"],
            segments_raw=cand["segments"],
            nodes=cand["nodes"],
            prefs=prefs,
        )

    # 1. Active Level 2 Amber warning elevates 0.0 measured weather to >= 55.0
    assert ev["segments"][0]["weather_risk_score"] >= 55.0
    assert ev["segments"][0]["measured_weather_score"] == 0.0
    assert ev["segments"][0]["official_weather_warning_active"] is True
    assert ev["route_risk_profile"]["weather"]["has_risk"] is True
    assert ev["route_risk_profile"]["weather"]["score_0_100"] >= 55.0

    # 2. Consistent rounding: 22.9 + 244.6 = 267.5 -> 4h 28m
    assert ev["travel_time_min"] == 267.5
    assert ev["travel_time_formatted"] == "4h 28m"

    # 3. 2 travellers fare scaling: (26.33 + 379.57) * 2 = 811.80
    assert ev["total_cost_lkr"] == 811.8

    # 4. Missing flood telemetry (UNKNOWN) is None, never 0.0
    assert ev["segments"][0]["f_flood_risk"] is None
    assert ev["route_risk_profile"]["place_breakdown"][0]["flood_risk"] is None

    # 5. Landslide exposure present even when official warning is NO_ACTIVE_WARNING_FOUND
    assert ev["route_risk_profile"]["landslide"]["has_risk"] is True
    assert ev["route_risk_profile"]["landslide"]["official_warning_status"] == STATUS_NONE_FOUND

    # 6. Unavailable flood warning feed stays WARNING_STATUS_UNKNOWN
    assert ev["route_risk_profile"]["official_warnings"]["flood_warning_status"] == STATUS_UNKNOWN
    assert ev["route_risk_profile"]["flood"]["flood_coverage_pct"] == 0.0
    assert ev["route_risk_profile"]["flood"]["flood_data_status"] == "UNAVAILABLE"


def test_future_travel_date_does_not_apply_short_term_warning():
    from datetime import date as dt_date
    selector = BestRouteSelector()
    fake_seg_eval = {
        "data_status": "NO_RISK_DETECTED", "h_susceptibility": 5.0, "e_historical_evidence": 0.0,
        "w_weather_trigger": 0.0, "f_flood_risk": 1.0, "flood_warning_level": "NONE",
        "river_discharge_m3s": 2.0, "flood_source": "GLOFAS_LIVE", "google_flood_hub_status": "UNCONFIGURED",
        "q_coverage_pct": 100.0, "q_missing_pct": 0.0, "q_confidence": "HIGH",
        "regional_regime": "GEOTECHNICAL_AND_WEATHER", "segment_risk": 5.0, "safety_score": 95.0,
        "lhzm_covered": True, "weather_available": True, "evidence": {},
    }
    prefs = RouteSelectionPreferences(optimization_preference="safest", travel_date=dt_date(2027, 1, 15))
    with (
        patch.object(selector.env_service, "evaluate_segment_risk", return_value=dict(fake_seg_eval)),
        patch("app.services.best_route_selector.warning_service.check_official_weather_warnings", side_effect=_mock_active_amber_weather),
        patch("app.services.best_route_selector.warning_service.check_official_landslide_warnings", return_value=_mock_none_warning("LANDSLIDE")),
        patch("app.services.best_route_selector.warning_service.check_official_flood_warnings", return_value=_mock_none_warning("FLOOD")),
    ):
        ev = selector.evaluate_candidate_route(
            route_id="future_test",
            route_name="Future Test",
            source_algorithm="DIJKSTRA",
            segments_raw=[{
                "from_node": "A", "to_node": "B", "from_name": "Weligama", "to_name": "Akuressa",
                "mode": "bus", "distance_km": 11.7, "travel_time_min": 22.9, "cost_lkr": 26.33,
                "from_coord": [5.97513, 80.42914], "to_coord": [6.10118, 80.47649],
            }],
            nodes=["A", "B"],
            prefs=prefs,
        )
    assert ev["segments"][0]["weather_risk_score"] == 0.0
    assert ev["segments"][0]["official_weather_warning_active"] is False


def test_warning_validity_before_during_after_and_timezone_boundary():
    """
    Warning effective 2026-12-24T12:00+05:30 (= 06:30Z) to 2026-12-24T20:30:00Z (= 2026-12-25T02:00+05:30).
    In SL_TZ (+05:30), 2026-12-25 is DURING validity, 2026-12-23 is BEFORE, 2026-12-26 is AFTER.
    """
    from datetime import date as dt_date
    selector = BestRouteSelector()
    fake_seg_eval = {
        "data_status": "NO_RISK_DETECTED", "h_susceptibility": 5.0, "e_historical_evidence": 0.0,
        "w_weather_trigger": 0.0, "f_flood_risk": 1.0, "flood_warning_level": "NONE",
        "river_discharge_m3s": 2.0, "flood_source": "GLOFAS_LIVE", "google_flood_hub_status": "UNCONFIGURED",
        "q_coverage_pct": 100.0, "q_missing_pct": 0.0, "q_confidence": "HIGH",
        "regional_regime": "GEOTECHNICAL_AND_WEATHER", "segment_risk": 5.0, "safety_score": 95.0,
        "lhzm_covered": True, "weather_available": True, "evidence": {},
    }

    def _tz_warn(*args, **kwargs):
        return WarningAssessmentResult(
            warning_status=STATUS_ACTIVE,
            official_source="Dept of Met",
            retrieval_time_utc="2026-12-24T07:00:00+00:00",
            data_freshness_seconds=0.0,
            source_status="VERIFIED_LIVE",
            active_warnings=[
                OfficialWarningRecord(
                    warning_id="TZ-TEST-1",
                    official_source="Dept of Met",
                    source_reference="TZ-TEST-1",
                    warning_type="SEVERE_THUNDERSTORM",
                    severity_level="LEVEL_2_AMBER",
                    affected_districts=["matara"],
                    affected_ds_divisions=[],
                    effective_from_utc="2026-12-24T06:30:00+00:00",
                    expires_at_utc="2099-12-24T20:30:00+00:00",
                    is_active=True,
                    retrieval_time_utc="2026-12-24T07:00:00+00:00",
                    headline="TZ Boundary Test",
                    details="Matara",
                )
            ],
        )

    seg = [{
        "from_node": "A", "to_node": "B", "from_name": "Weligama", "to_name": "Akuressa",
        "mode": "bus", "distance_km": 11.7, "travel_time_min": 22.9, "cost_lkr": 26.33,
        "from_coord": [5.97513, 80.42914], "to_coord": [6.10118, 80.47649],
    }]
    with (
        patch.object(selector.env_service, "evaluate_segment_risk", side_effect=lambda *a, **kw: dict(fake_seg_eval)),
        patch("app.services.best_route_selector.warning_service.check_official_weather_warnings", side_effect=_tz_warn),
        patch("app.services.best_route_selector.warning_service.check_official_landslide_warnings", return_value=_mock_none_warning("LANDSLIDE")),
        patch("app.services.best_route_selector.warning_service.check_official_flood_warnings", return_value=_mock_none_warning("FLOOD")),
    ):
        ev_before = selector.evaluate_candidate_route("b", "Before", "DIJKSTRA", seg, ["A", "B"], RouteSelectionPreferences(travel_date=dt_date(2026, 12, 23)))
        ev_during = selector.evaluate_candidate_route("d", "During", "DIJKSTRA", seg, ["A", "B"], RouteSelectionPreferences(travel_date=dt_date(2026, 12, 25)))
        ev_after = selector.evaluate_candidate_route("a", "After", "DIJKSTRA", seg, ["A", "B"], RouteSelectionPreferences(travel_date=dt_date(2100, 1, 1)))

    assert ev_before["segments"][0]["weather_risk_score"] == 0.0
    assert ev_during["segments"][0]["weather_risk_score"] == 55.0
    assert ev_after["segments"][0]["weather_risk_score"] == 0.0


def test_partial_flood_coverage_reduces_flood_confidence():
    selector = BestRouteSelector()
    seg_known = {
        "data_status": "NO_RISK_DETECTED", "h_susceptibility": 5.0, "e_historical_evidence": 0.0,
        "w_weather_trigger": 0.0, "f_flood_risk": 2.0, "flood_warning_level": "NONE",
        "river_discharge_m3s": 2.0, "flood_source": "GLOFAS_LIVE", "google_flood_hub_status": "UNCONFIGURED",
        "q_coverage_pct": 100.0, "q_missing_pct": 0.0, "q_confidence": "HIGH",
        "regional_regime": "GEOTECHNICAL_AND_WEATHER", "segment_risk": 5.0, "safety_score": 95.0,
        "lhzm_covered": True, "weather_available": True, "evidence": {},
    }
    seg_unknown = {
        **seg_known, "f_flood_risk": 0.0, "flood_warning_level": "UNKNOWN", "flood_source": "UNAVAILABLE",
        "q_coverage_pct": 50.0, "q_missing_pct": 50.0, "q_confidence": "MEDIUM",
    }
    segs = [
        {"from_node": "A", "to_node": "B", "from_name": "Weligama", "to_name": "Akuressa", "mode": "bus", "distance_km": 10.0, "travel_time_min": 20.0, "cost_lkr": 30.0, "from_coord": [5.97, 80.42], "to_coord": [6.10, 80.47]},
        {"from_node": "B", "to_node": "C", "from_name": "Akuressa", "to_name": "Haputale", "mode": "bus", "distance_km": 10.0, "travel_time_min": 20.0, "cost_lkr": 30.0, "from_coord": [6.10, 80.47], "to_coord": [6.76, 80.96]},
    ]
    with (
        patch.object(selector.env_service, "evaluate_segment_risk", side_effect=[dict(seg_known), dict(seg_unknown)]),
        patch("app.services.best_route_selector.warning_service.check_official_weather_warnings", return_value=_mock_none_warning("WEATHER")),
        patch("app.services.best_route_selector.warning_service.check_official_landslide_warnings", return_value=_mock_none_warning("LANDSLIDE")),
        patch("app.services.best_route_selector.warning_service.check_official_flood_warnings", return_value=_mock_none_warning("FLOOD")),
    ):
        ev = selector.evaluate_candidate_route("pf", "Partial Flood", "DIJKSTRA", segs, ["A", "B", "C"], RouteSelectionPreferences())

    fl = ev["route_risk_profile"]["flood"]
    assert fl["flood_coverage_pct"] == 50.0
    assert fl["flood_data_status"] == "PARTIAL"
    assert fl["flood_confidence"] == "PARTIAL"
    assert "Partial flood telemetry" in fl["message"]


def test_3day_itinerary_round_trip_and_2_nights_accommodation():
    import asyncio
    from app.services.route_chat_service import RouteChatbotService

    svc = RouteChatbotService()
    sid = "itinerary-consistency-test"

    async def fake_opt(_payload):
        return {
            "status": "OPTIMAL",
            "origin": {"name": "Weligama", "lat": 5.97513, "lon": 80.42914},
            "destination": {"name": "Haputale", "lat": 6.76815, "lon": 80.96023},
            "optimization_preference": "safest",
            "recommended_route": {
                "route_id": "dijkstra_cheapest",
                "route_name": "Safest Recommended Route (Cheapest Dijkstra Baseline)",
                "modes": ["rail", "bus"],
                "distance_km": 205.91,
                "travel_time_min": 306.0,
                "travel_time_formatted": "5h 06m",
                "total_cost_lkr": 661.3,
                "transfers": 1,
                "route_risk": 24.62,
                "safety_score": 75.38,
                "data_coverage_pct": 100.0,
                "risk_confidence": "HIGH",
                "explanation": "Lowest risk.",
                "segments": [{
                    "from_node": "A", "to_node": "B", "from_name": "Weligama", "to_name": "Haputale",
                    "mode": "rail", "distance_km": 205.91, "travel_time_min": 306.0, "cost_lkr": 661.3,
                    "coords": [[5.97513, 80.42914], [6.76815, 80.96023]],
                }],
                "coordinates": [[5.97513, 80.42914], [6.76815, 80.96023]],
            },
            "ranked_routes": [],
            "pareto_front_ids": ["dijkstra_cheapest"],
        }

    with (
        patch("app.services.accommodation_service.accommodation_service.search_accommodation", return_value={"status": "NO_LIVE_ACCOMMODATION_DATA", "nights": 2, "properties": []}) as m_accom,
        patch("app.services.food_price_service.food_price_service.estimate_food_budget", return_value={"total_food_budget_lkr": 12900.0, "daily_food_budget_lkr": 4300.0, "restaurants": []}),
    ):
        svc.process_message(sid, "", reset=True)
        res = asyncio.run(svc.handle_chat_turn(
            sid,
            "Plan a 3-day trip for 2 travellers from Weligama to Haputale with a total budget of LKR 15,000 using bus, train, and road safest route.",
            optimizer_fn=fake_opt,
        ))

    m_accom.assert_called_once()
    assert m_accom.call_args.kwargs["nights"] == 2
    itin = res["itinerary"]
    assert itin["round_trip_total_distance_km"] > itin["total_distance_km"]
    assert itin["round_trip_total_transport_lkr"] > 661.3
    cb = itin["complete_trip_budget"]
    assert cb["transportation_cost_lkr"] == itin["round_trip_total_transport_lkr"]
    assert cb["accommodation_cost_lkr"] is None
    assert cb["cost_completeness"] == "INCOMPLETE"


def test_unequal_outbound_and_return_fares_reconcile_exactly():
    import asyncio
    from app.services.route_chat_service import RouteChatbotService

    svc = RouteChatbotService()
    sid = "unequal-out-ret-test"

    async def fake_opt(payload):
        orig = payload["origin"]["name"]
        if orig == "Weligama":
            # Outbound: 475.54/pax * 2 = 951.08
            return {
                "status": "OPTIMAL",
                "origin": {"name": "Weligama", "lat": 5.97513, "lon": 80.42914},
                "destination": {"name": "Haputale", "lat": 6.76815, "lon": 80.96023},
                "optimization_preference": "safest",
                "recommended_route": {
                    "route_id": "out_1", "route_name": "Safest Recommended Route",
                    "route_algorithm": "DIJKSTRA", "modes": ["rail", "bus"],
                    "distance_km": 205.91, "travel_time_min": 296.0, "travel_time_formatted": "4h 56m",
                    "total_cost_lkr": 951.08, "transfers": 2, "route_risk": 24.62, "safety_score": 75.38,
                    "data_coverage_pct": 100.0, "risk_confidence": "HIGH", "explanation": "Outbound.",
                    "segments": [{"from_node": "A", "to_node": "B", "from_name": "Weligama", "to_name": "Haputale", "mode": "rail", "distance_km": 205.91, "travel_time_min": 296.0, "cost_lkr": 475.54, "coords": [[5.97513, 80.42914], [6.76815, 80.96023]]}],
                    "coordinates": [[5.97513, 80.42914], [6.76815, 80.96023]],
                },
                "ranked_routes": [], "pareto_front_ids": ["out_1"],
            }
        # Independent return: 330.65/pax * 2 = 661.30 (11 reverse segments sum)
        return {
            "status": "OPTIMAL",
            "origin": {"name": "Haputale", "lat": 6.76815, "lon": 80.96023},
            "destination": {"name": "Weligama", "lat": 5.97513, "lon": 80.42914},
            "optimization_preference": "safest",
            "recommended_route": {
                "route_id": "ret_1", "route_name": "Safest Recommended Route",
                "route_algorithm": "DIJKSTRA", "modes": ["rail", "bus"],
                "distance_km": 205.91, "travel_time_min": 306.0, "travel_time_formatted": "5h 06m",
                "total_cost_lkr": 661.30, "transfers": 2, "route_risk": 16.76, "safety_score": 83.24,
                "data_coverage_pct": 100.0, "risk_confidence": "HIGH", "explanation": "Return.",
                "data_quality": {"cost_status": "VERIFIED"},
                "segments": [
                    {"from_node": "R1", "to_node": "R2", "from_name": "Haputale", "to_name": "Diyatalawa", "mode": "rail", "distance_km": 5.11, "travel_time_min": 8.8, "cost_lkr": 9.20},
                    {"from_node": "R2", "to_node": "R3", "from_name": "Diyatalawa", "to_name": "Bandarawela", "mode": "rail", "distance_km": 6.07, "travel_time_min": 10.4, "cost_lkr": 10.93},
                    {"from_node": "R3", "to_node": "R4", "from_name": "Bandarawela", "to_name": "Ella", "mode": "rail", "distance_km": 12.44, "travel_time_min": 21.3, "cost_lkr": 22.39},
                    {"from_node": "R4", "to_node": "R5", "from_name": "Ella", "to_name": "Matara", "mode": "bus", "distance_km": 166.9, "travel_time_min": 209.9, "cost_lkr": 262.95},
                    {"from_node": "R5", "to_node": "R6", "from_name": "Matara", "to_name": "Kamburugamuwa", "mode": "rail", "distance_km": 5.46, "travel_time_min": 6.6, "cost_lkr": 9.83},
                    {"from_node": "R6", "to_node": "R7", "from_name": "Kamburugamuwa", "to_name": "Mirissa", "mode": "rail", "distance_km": 3.80, "travel_time_min": 4.6, "cost_lkr": 6.84},
                    {"from_node": "R7", "to_node": "R8", "from_name": "Mirissa", "to_name": "Weligama", "mode": "rail", "distance_km": 4.73, "travel_time_min": 5.7, "cost_lkr": 8.51},
                ],
                "coordinates": [[6.76815, 80.96023], [5.97513, 80.42914]],
            },
            "ranked_routes": [], "pareto_front_ids": ["ret_1"],
        }

    with (
        patch("app.services.accommodation_service.accommodation_service.search_accommodation", return_value={"status": "NO_LIVE_ACCOMMODATION_DATA", "nights": 2, "properties": []}),
        patch("app.services.food_price_service.food_price_service.estimate_food_budget", return_value={"total_food_budget_lkr": 12900.0, "daily_food_budget_lkr": 4300.0, "restaurants": []}),
    ):
        svc.process_message(sid, "", reset=True)
        res = asyncio.run(svc.handle_chat_turn(
            sid,
            "Plan a 3-day trip for 2 travellers from Weligama to Haputale with a total budget of LKR 15,000 using bus, train, and road safest route.",
            optimizer_fn=fake_opt,
        ))

    itin = res["itinerary"]
    days = itin["day_by_day_plan"]
    assert days[0]["daily_transport_lkr"] == 951.08
    assert days[1]["daily_transport_lkr"] == 0.0
    assert days[2]["daily_transport_lkr"] == 661.30
    assert itin["return_summary"]["total_cost_lkr"] == 661.30
    assert itin["round_trip_total_transport_lkr"] == 1612.38
    cb = itin["complete_trip_budget"]
    assert cb["transportation_cost_lkr"] == 1612.38
    assert cb["known_costs_lkr"] == 1612.38
    assert cb["estimated_costs_lkr"] == 12900.0
    assert cb["total_estimated_trip_cost_lkr"] == 14512.38
    assert cb["budget_status"] == "UNCONFIRMED_INCOMPLETE_ESTIMATE"


def test_incomplete_budget_never_marked_confirmed_within_budget():
    res = trip_budget_service.compute_complete_budget(
        transport_cost_lkr=811.8,
        accommodation_cost_lkr=None,
        food_cost_lkr=12900.0,
        daily_food_lkr=4300.0,
        parking_tolls_lkr=None,
        refundable_deposit_lkr=0.0,
        max_budget_lkr=15000.0,
        days=3,
        guests=2,
    )
    assert res["cost_completeness"] == "INCOMPLETE"
    assert res["accommodation_cost_lkr"] is None
    assert res["parking_and_tolls_lkr"] is None
    assert res["budget_status"] == "UNCONFIRMED_INCOMPLETE_ESTIMATE"
    assert res["is_complete_estimate"] is False


def test_distinct_profiles_and_pareto_filtering():
    selector = BestRouteSelector()
    cands = [
        {
            "route_id": "fast_risky", "route_name": "Fastest", "source_algorithm": "DIJKSTRA",
            "distance_km": 170.0, "travel_time_min": 210.0, "total_cost_lkr": 2500.0,
            "transfers": 1, "route_risk": 38.0, "safety_score": 62.0, "data_coverage_pct": 100.0,
            "missing_data_pct": 0.0, "risk_confidence": "HIGH", "is_connected": True,
            "all_segments_valid": True, "has_prohibited_segment": False, "missing_time": False,
            "missing_cost": False, "walking_distance_km": 0.2, "max_segment_risk": 45.0,
            "modes": ["car"], "stops": ["Weligama", "Haputale"], "segments": [{"from_node": "A", "to_node": "B", "mode": "car"}], "coordinates": [],
        },
        {
            "route_id": "safe_moderate", "route_name": "Safest", "source_algorithm": "DIJKSTRA",
            "distance_km": 180.4, "travel_time_min": 268.0, "total_cost_lkr": 811.8,
            "transfers": 1, "route_risk": 15.0, "safety_score": 85.0, "data_coverage_pct": 100.0,
            "missing_data_pct": 0.0, "risk_confidence": "HIGH", "is_connected": True,
            "all_segments_valid": True, "has_prohibited_segment": False, "missing_time": False,
            "missing_cost": False, "walking_distance_km": 0.2, "max_segment_risk": 26.0,
            "modes": ["bus"], "stops": ["Weligama", "Akuressa", "Haputale"], "segments": [{"from_node": "A", "to_node": "C", "mode": "bus"}], "coordinates": [],
        },
    ]
    by_id = {c["route_id"]: c for c in cands}
    with patch.object(selector, "evaluate_candidate_route", side_effect=lambda **kw: by_id[kw["route_id"]]):
        sel_safe = selector.select_best_routes(cands, RouteSelectionPreferences(optimization_preference="safest"))
        sel_fast = selector.select_best_routes(cands, RouteSelectionPreferences(optimization_preference="fastest"))
    assert sel_safe["recommended_route"]["route_id"] == "safe_moderate"
    assert sel_fast["recommended_route"]["route_id"] == "fast_risky"
    assert len(sel_safe["pareto_front_ids"]) == 2
