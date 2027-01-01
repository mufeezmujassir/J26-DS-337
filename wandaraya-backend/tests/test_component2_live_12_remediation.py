"""
Focused Regression Tests for Component 2 Live 12-Scenario Remediation
=====================================================================
Covers:
1. Mode-exclusion / negation NLP parsing (Tests 6 & 7 + positive/negative combinations).
2. Priority expression parsing ("Prioritise safety", "prioritize safety", "best-balanced",
   "minimum journey time") without false-positive overrides ("acceptable safety").
3. Guided Q&A preservation + Turn-2 memory of Turn-1 preference/constraints.
4. Long-route hazard-location attribution (never blaming unrelated coastal destination).
5. Multilingual (Sinhala / Tamil) NLP slot extraction independence.
6. GloFAS unavailable / timeout / failed / insufficient-data non-zero disclosure invariant.
7. Weather provenance preservation (never SNAPSHOT) & beyond-16-day horizon handling.
"""

from datetime import date, timedelta
import pytest

from app.services.component2.trip_budget_chat.route_chat_service import RouteChatbotService
from app.services.component2.routing_optimization.best_route_selector import BestRouteSelector


# ---------------------------------------------------------------------------
# 1. Explicit Mode Exclusion / Negation & Positive/Negative Combinations
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "prompt,expected_allowed,expected_excluded_subset",
    [
        (
            "Plan a private car journey from Colombo to Ella on 10 January 2027 for 2 travellers. Exclude buses and trains.",
            {"car"},
            {"bus", "train"},
        ),
        (
            "Find a bus-only route from Matara to Trincomalee on 11 January 2027 for 2 travellers. Do not include train, private car or bicycle options.",
            {"bus", "walking"},
            {"train", "car", "bike"},
        ),
        (
            "Travel from Galle to Anuradhapura by car only on 10 January 2027.",
            {"car"},
            {"bus", "train", "bike"},
        ),
        (
            "Find a train-only journey from Colombo to Badulla on 12 January 2027 for 2 travellers.",
            {"train", "walking"},
            {"bus", "car", "bike"},
        ),
        (
            "Plan a trip from Colombo to Kandy without bus or bike.",
            {"train", "car", "walking"},
            {"bus", "bike"},
        ),
        (
            "Travel from Colombo to Kandy with no car and no bike.",
            {"bus", "train", "walking"},
            {"car", "bike"},
        ),
        (
            "Plan a multimodal route from Colombo to Kandy, avoid high landslide risk.",
            {"train", "bus", "car", "bike", "walking"},
            set(),
        ),
    ],
)
def test_mode_exclusion_and_negation_parsing(prompt, expected_allowed, expected_excluded_subset):
    svc = RouteChatbotService()
    session = svc.reset_session("test_mode_excl")
    svc._apply_mode_answer(session, prompt)
    allowed = set(session["allowed_modes"])
    excluded = set(session["excluded_modes"])
    assert allowed == expected_allowed, f"Prompt={prompt!r} -> allowed={allowed}, expected={expected_allowed}"
    assert expected_excluded_subset.issubset(excluded), f"Excluded={excluded} missing {expected_excluded_subset}"
    assert allowed.isdisjoint(expected_excluded_subset), f"Excluded modes leaked into allowed: {allowed & expected_excluded_subset}"


# ---------------------------------------------------------------------------
# 2. Priority Expressions ("Prioritise safety", "best-balanced", etc.)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "prompt,expected_pref",
    [
        ("Assess a journey from Ratnapura to Nuwara Eliya on 14 January 2027. Prioritise safety.", "safest"),
        ("Plan a route from Kandy to Badulla. Prioritize safety above all.", "safest"),
        ("Find a route from Kandy to Badulla. Prioritise environmental safety over travel time and cost.", "safest"),
        ("Plan a journey from Colombo to Jaffna on 25 January 2027 for 2 travellers. Find the best-balanced route.", "best_balanced"),
        ("Find a route from Colombo to Galle. Prioritise minimum journey time.", "fastest"),
        ("Plan a trip from Colombo to Kandy. Prioritize the fastest feasible route while maintaining acceptable safety.", "fastest"),
        ("Find the cheapest route from Colombo to Jaffna and compare with fastest and safest alternatives.", "cheapest"),
    ],
)
def test_priority_expression_parsing(prompt, expected_pref):
    svc = RouteChatbotService()
    session = svc.reset_session("test_pref")
    assert svc._mentions_preference(prompt) is True
    svc._apply_preference_answer(session, prompt)
    assert session["optimization_preference"] == expected_pref
    assert session.get("preference_explicitly_set") is True


# ---------------------------------------------------------------------------
# 3. Guided Q&A Preservation & Turn-2 Slot Memory (No Redundant Re-Asking)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_guided_qa_preserves_turn1_preference_and_constraints():
    svc = RouteChatbotService()
    sid = "test_qa_memory_10"
    svc.reset_session(sid)

    # Turn 1 omits transport mode -> MUST pause at Q3 (Transport Modes)
    r1 = await svc.handle_chat_turn(
        session_id=sid,
        message="Assess a journey from Ratnapura to Nuwara Eliya on 14 January 2027. Prioritise safety.",
        optimizer_fn=None,
    )
    assert r1["current_step"] == "ASK_MODES"
    assert r1["collected_inputs"]["optimization_preference"] == "safest"
    assert r1["collected_inputs"]["travel_date"] == "2027-01-14"

    # Turn 2 provides transport mode -> MUST NOT re-ask Q4 (Optimization Priority)
    r2 = await svc.handle_chat_turn(
        session_id=sid,
        message="All Multimodal",
        optimizer_fn=None,
    )
    assert r2["current_step"] == "COMPLETED"
    assert r2["ready_for_optimization"] is True
    assert r2["collected_inputs"]["optimization_preference"] == "safest"


@pytest.mark.asyncio
async def test_guided_qa_still_asks_when_slots_genuinely_missing():
    svc = RouteChatbotService()
    sid = "test_qa_minimal"
    svc.reset_session(sid)

    r1 = await svc.handle_chat_turn(session_id=sid, message="Colombo to Kandy", optimizer_fn=None)
    assert r1["current_step"] == "ASK_MODES"
    r2 = await svc.handle_chat_turn(session_id=sid, message="Train only", optimizer_fn=None)
    assert r2["current_step"] == "ASK_PREFERENCE"
    r3 = await svc.handle_chat_turn(session_id=sid, message="Safest", optimizer_fn=None)
    assert r3["current_step"] == "ASK_CONSTRAINTS"


# ---------------------------------------------------------------------------
# 4. Multilingual (Sinhala & Tamil) NLP Extraction
# ---------------------------------------------------------------------------

def test_multilingual_sinhala_and_tamil_normalization():
    svc = RouteChatbotService()
    si_norm = svc._normalize_multilingual_text("කොළඹ සිට මහනුවර දක්වා දුම්රිය ආරක්ෂිතම")
    o_si, d_si = svc._parse_location_pair(si_norm)
    assert o_si.lower() == "colombo" and d_si.lower() == "kandy"
    s1 = svc.reset_session("si_test")
    svc._apply_mode_answer(s1, si_norm)
    svc._apply_preference_answer(s1, si_norm)
    assert "train" in s1["allowed_modes"] and s1["optimization_preference"] == "safest"

    ta_norm = svc._normalize_multilingual_text("கொழும்பு இருந்து கண்டி வரை பஸ் மலிவான")
    o_ta, d_ta = svc._parse_location_pair(ta_norm)
    assert o_ta.lower() == "colombo" and d_ta.lower() == "kandy"
    s2 = svc.reset_session("ta_test")
    svc._apply_mode_answer(s2, ta_norm)
    svc._apply_preference_answer(s2, ta_norm)
    assert "bus" in s2["allowed_modes"] and s2["optimization_preference"] == "cheapest"


# ---------------------------------------------------------------------------
# 5. Long-Route Hazard-Location Attribution (Test 11: Monaragala -> Mannar)
# ---------------------------------------------------------------------------

def test_long_single_segment_hazard_not_blamed_on_destination():
    selector = BestRouteSelector()
    seg = {
        "from_name": "Monaragala (Start Point)",
        "to_name": "Mannar (Destination)",
        "mode": "car",
        "distance_km": 345.96,
        "coords": [(6.8728, 81.3507), (8.9813, 79.9044)],  # 2-point long car segment!
        "landslide_risk": 42.6,
        "h_susceptibility": 42.6,
        "lhzm_covered": True,
        "f_flood_risk": None,
        "flood_available": False,
        "flood_warning_level": "UNKNOWN",
        "flood_telemetry_state": "SOURCE_UNAVAILABLE",
        "flood_source": "UNAVAILABLE",
        "weather_available": False,
        "weather_provider": "UNAVAILABLE",
        "w_weather_trigger": None,
        "segment_risk": 18.0,
        "safety_score": 82.0,
        "evidence": {
            "hazards": [
                {"record": {"district": "Monaragala", "incident_type": "Landslide"}}
            ]
        },
    }
    agg = {
        "route_risk_score": 18.0,
        "safety_score": 82.0,
        "data_coverage_pct": 60.0,
        "missing_data_pct": 40.0,
        "risk_confidence": "MODERATE",
    }
    profile = selector._build_route_risk_profile(
        evaluated_segments=[seg],
        agg=agg,
        highest_flood_lvl="UNKNOWN",
        flood_srcs=[],
        stops=["Monaragala (Start Point)", "Mannar (Destination)"],
        coordinates=[(6.8728, 81.3507), (8.9813, 79.9044)],
        travel_date=date.today() + timedelta(days=25),
    )
    ls_places = profile["landslide"]["affected_places"]
    assert ls_places, "Expected affected_places to be populated"
    assert ls_places[0] != "Mannar (Destination)"
    assert "Monaragala" in ls_places[0]
    assert "corridor" in ls_places[0].lower()

    # Also verify unavailable flood telemetry NEVER reports 0.0 score or ASSESSED_ZERO_RISK
    fl = profile["flood"]
    assert fl["flood_data_available"] is False
    assert fl["score_0_100"] is None
    assert fl["telemetry_state"] != "ASSESSED_ZERO_RISK"
    assert "NOT assumed zero risk" in fl["message"]

    # Also verify beyond-16-day weather NEVER reports SNAPSHOT
    wx = profile["weather"]
    assert wx["provider"] != "SNAPSHOT"
    assert wx["weather_forecast_available"] is False
    assert wx["score_0_100"] is None


# ---------------------------------------------------------------------------
# P0 Audit Fix (H1): Identical origin & destination in /api/routes/chat -> HTTP 422
# ---------------------------------------------------------------------------


def test_p0_chat_identical_origin_and_destination_returns_422_not_500():
    """P0 (H1): Identical origin and destination must return HTTP 422 with a helpful message, never HTTP 500."""
    from fastapi.testclient import TestClient
    from scripts.run_swagger import app

    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.post(
            "/api/routes/chat",
            json={
                "message": "Travel from Colombo to Colombo on 2027-01-10 for 2 people by bus safest",
                "session_id": "p0_same_origin_dest_full",
            },
        )
        assert resp.status_code == 422, f"Expected 422, got {resp.status_code}: {resp.text}"
        body = resp.json()
        detail = str(body.get("detail", ""))
        assert "different" in detail.lower()
        assert "colombo" in detail.lower()


def test_p0_chat_identical_origin_and_destination_recovers_on_next_turn():
    """P0 (H1): Same origin=destination without modes also returns 422 and allows recovery with a valid destination."""
    from fastapi.testclient import TestClient
    from scripts.run_swagger import app

    with TestClient(app, raise_server_exceptions=False) as client:
        sid = "p0_same_origin_dest_recover"
        r1 = client.post("/api/routes/chat", json={"message": "Plan a trip from Kandy to Kandy", "session_id": sid})
        assert r1.status_code == 422
        assert "different" in str(r1.json().get("detail", "")).lower()

        # Recovery: supplying a valid different destination on next turn succeeds cleanly
        r2 = client.post("/api/routes/chat", json={"message": "Galle", "session_id": sid})
        assert r2.status_code == 200
        b2 = r2.json()
        assert (b2.get("collected_inputs") or {}).get("origin") == "Kandy"
        assert (b2.get("collected_inputs") or {}).get("destination") == "Galle"


def test_p0_handle_chat_turn_converts_validation_error_to_http_422():
    """P0 (H1): Unit test ensuring handle_chat_turn raises HTTPException(422) for identical coords and optimizer ValidationError."""
    import asyncio
    from fastapi import HTTPException
    from pydantic import BaseModel, field_validator

    svc = RouteChatbotService()

    async def _noop_opt(payload):
        return {"status": "OPTIMAL", "recommended_route": {"route_name": "Stub", "modes": ["bus"]}}

    with pytest.raises(HTTPException) as exc_same:
        asyncio.run(
            svc.handle_chat_turn(
                session_id="p0_unit_same",
                message="Colombo to Colombo by bus safest",
                optimizer_fn=_noop_opt,
            )
        )
    assert exc_same.value.status_code == 422
    assert "different" in str(exc_same.value.detail).lower()

    # Also verify a Pydantic ValidationError inside optimizer_fn becomes HTTP 422 (never 500)
    class _StrictModel(BaseModel):
        value: int

        @field_validator("value")
        @classmethod
        def _must_be_pos(cls, v):
            if v <= 0:
                raise ValueError("value must be positive")
            return v

    async def _failing_val_opt(_payload):
        _StrictModel.model_validate({"value": -1})
        return {}

    with pytest.raises(HTTPException) as exc_val:
        asyncio.run(
            svc.handle_chat_turn(
                session_id="p0_unit_valerr",
                message="Colombo to Kandy on 2027-01-10 for 2 people by bus safest",
                optimizer_fn=_failing_val_opt,
            )
        )
    assert exc_val.value.status_code == 422
    assert "value must be positive" in str(exc_val.value.detail).lower()


def test_p0_chat_valid_different_locations_normal_behavior_unchanged():
    """P0 (H1): Valid different locations continue through handle_chat_turn and invoke optimizer normally."""
    import asyncio

    svc = RouteChatbotService()
    called = {"count": 0}

    async def _stub_opt(payload):
        called["count"] += 1
        return {
            "status": "OPTIMAL",
            "recommended_route": {
                "route_name": "Safest Recommended Route",
                "modes": ["bus"],
                "distance_km": 115.0,
                "travel_time_min": 180.0,
                "transfers": 0,
                "total_cost_lkr": 520.0,
                "route_risk": 18.0,
                "safety_score": 82.0,
                "data_coverage_pct": 95.0,
                "segments": [],
            },
            "alternative_routes": [],
        }

    res = asyncio.run(
        svc.handle_chat_turn(
            session_id="p0_valid_diff",
            message="Colombo to Kandy on 2027-01-10 for 2 people by bus safest",
            optimizer_fn=_stub_opt,
        )
    )
    assert called["count"] == 1
    assert res["current_step"] == "COMPLETED"
    assert (res.get("collected_inputs") or {}).get("origin") == "Colombo"
    assert (res.get("collected_inputs") or {}).get("destination") == "Kandy"


def test_p0_chat_missing_and_invalid_locations_return_helpful_guidance():
    """P0 (H1): Empty message and unknown locations still return HTTP 200 with helpful guidance."""
    from fastapi.testclient import TestClient
    from scripts.run_swagger import app

    with TestClient(app, raise_server_exceptions=False) as client:
        r_empty = client.post("/api/routes/chat", json={"message": "", "session_id": "p0_empty_msg"})
        assert r_empty.status_code == 200
        assert "welcome" in r_empty.json().get("bot_message", "").lower()

        r_inv = client.post(
            "/api/routes/chat",
            json={"message": "Travel from Atlantis to Narnia on 2027-01-10 for 2 people", "session_id": "p0_inv_loc"},
        )
        assert r_inv.status_code == 200
        assert "couldn't locate" in r_inv.json().get("bot_message", "").lower()


# ---------------------------------------------------------------------------
# Improvement B & C: NTC Fare Calibration/Provenance & Rural Bus OCR Coverage
# ---------------------------------------------------------------------------


def test_improvement_b_ntc_calibrated_fallback_short_medium_long_mape_under_5pct():
    """Improvement B: Calibrated NTC stage fallback achieves <5% MAPE across short, medium, and long Sri Lanka corridors."""
    import statistics
    from app.services.component2.transit_timetables.fare_verifier import (
        NTC_NORMAL_TARIFF_EFFECTIVE_DATE,
        estimate_ntc_bus_fare,
    )

    ref_corridors = [
        # Short
        ("Colombo -> Negombo", 38.0, 115.0),
        # Medium
        ("Colombo -> Kurunegala", 94.0, 240.0),
        ("Colombo -> Kandy", 115.0, 290.0),
        ("Colombo -> Galle", 116.4, 295.0),
        ("Colombo -> Matara", 160.0, 410.0),
        # Long
        ("Colombo -> Anuradhapura", 205.0, 520.0),
        ("Colombo -> Badulla", 230.0, 580.0),
        ("Colombo -> Trincomalee", 265.0, 660.0),
        ("Colombo -> Batticaloa", 314.0, 780.0),
        ("Colombo -> Jaffna", 395.0, 980.0),
    ]
    pct_errs = []
    for _name, dist_km, ref_lkr in ref_corridors:
        est = estimate_ntc_bus_fare(dist_km, service_type="normal")
        assert est["fare_status"] == "ESTIMATED_FALLBACK"
        assert est["is_estimated_fallback"] is True
        assert est["is_confirmed_price"] is False
        assert est["fare_effective_date"] == NTC_NORMAL_TARIFF_EFFECTIVE_DATE
        assert est["fare_source"] == "NTC_STAGE_DISTANCE_FALLBACK_MODEL"
        pct_errs.append(100.0 * abs(est["fare_lkr"] - ref_lkr) / ref_lkr)

    mape = statistics.mean(pct_errs)
    assert mape < 5.0, f"Expected calibrated NTC fallback MAPE < 5.0%, got {mape:.2f}%"


def test_improvement_b_fare_verifier_never_labels_fallback_as_confirmed():
    """Improvement B: Fallback bus estimates must be tagged ESTIMATED_FALLBACK with verified=False and effective date."""
    from app.services.component2.transit_timetables.fare_verifier import (
        FareVerifier,
        classify_fare_provenance,
    )

    fv = FareVerifier(api_key="")  # deterministic offline verification path
    res = fv.verify_fares(
        origin="Colombo",
        destination="Kandy",
        distance_km=115.0,
        train_fares={"3rd_class_rs": 240.0, "2nd_class_rs": 500.0},
        bus_fare=305.30,
        bus_is_fallback_estimate=True,
    )
    assert res["status"] == "ESTIMATED_FALLBACK"
    assert res["fare_status"] == "ESTIMATED_FALLBACK"
    assert res["is_estimated_fallback"] is True
    assert res["verified"] is False
    assert res["fare_effective_date"] == "2024-07-01"
    assert "not a confirmed" in res["analysis_text"].lower()

    p_ver = classify_fare_provenance(521.0, source_dataset="bus_fares_clean", is_estimated_fallback=False, mode="bus")
    assert p_ver["fare_status"] == "VERIFIED_OFFICIAL_TABLE"
    assert p_ver["is_confirmed_price"] is True

    p_est = classify_fare_provenance(305.30, source_dataset="NTC_STAGE_DISTANCE_FALLBACK_MODEL", is_estimated_fallback=True, mode="bus")
    assert p_est["fare_status"] == "ESTIMATED_FALLBACK"
    assert p_est["is_confirmed_price"] is False

    p_unavail = classify_fare_provenance(None, mode="bus")
    assert p_unavail["fare_status"] == "UNAVAILABLE"
    assert p_unavail["is_confirmed_price"] is False


def test_improvement_c_bus_graph_loads_verified_rural_ocr_hubs_with_fare_provenance():
    """Improvement C: BusGraphLoader resolves verified Sinhala OCR rural towns from bus_fares_clean.csv with fare metadata."""
    from app.services.graph import MultimodalGraph
    from app.services.component2.transit_timetables.bus_graph_loader import BusGraphLoader

    g = MultimodalGraph()
    loader = BusGraphLoader()
    edge_count = loader.load_into_graph(g)
    assert edge_count > 100

    node_ids = set(g.nodes.keys())
    # Verified rural hubs present in NTC bus_fares_clean.csv must now be represented in the bus graph
    for expected_hub in ("bus_ratnapura", "bus_monaragala", "bus_hatton", "bus_buttala", "bus_mannar", "bus_kalmunai"):
        assert expected_hub in node_ids, f"Expected verified rural NTC hub {expected_hub} in bus graph"

    # Every loaded bus edge must carry explicit fare provenance and effective date
    checked = 0
    for nid in list(g.nodes.keys())[:40]:
        for edge in g.get_all_edges_from(nid):
            attrs = edge.attributes
            assert attrs.get("fare_status") in ("VERIFIED_OFFICIAL_TABLE", "ESTIMATED_FALLBACK")
            assert attrs.get("fare_effective_date") == "2024-07-01"
            assert "is_estimated_fallback" in attrs
            checked += 1
            if checked >= 50:
                break
        if checked >= 50:
            break
    assert checked >= 50


def test_followup_1_repricer_uses_calibrated_ntc_and_preserves_verified_vs_fallback():
    """Follow-Up 1: reprice_transit_segments_with_official_tariffs uses estimate_ntc_bus_fare for fallback segments while preserving VERIFIED_OFFICIAL_TABLE segments."""
    from app.services.component2.transit_timetables.fare_verifier import estimate_ntc_bus_fare
    from app.services.component2.transit_timetables.rail_graph_loader import (
        reprice_transit_segments_with_official_tariffs,
    )

    # 1. Fallback bus segment -> calibrated post-2024 NTC estimate, tagged ESTIMATED_FALLBACK (not confirmed)
    fb_seg = {"mode": "bus", "distance_km": 115.0, "fare_lkr": 521.0}
    fares_fb, total_fb = reprice_transit_segments_with_official_tariffs([fb_seg])
    expected_fb = float(estimate_ntc_bus_fare(115.0, service_type="normal")["fare_lkr"])
    assert fares_fb == [expected_fb]
    assert total_fb == expected_fb
    assert fb_seg["fare_status"] == "ESTIMATED_FALLBACK"
    assert fb_seg["is_estimated_fallback"] is True
    assert fb_seg["is_confirmed_price"] is False
    assert fb_seg["fare_effective_date"] == "2024-07-01"

    # 2. Verified official table bus segment -> preserved intact without overwriting
    ver_seg = {
        "mode": "bus",
        "distance_km": 115.0,
        "fare_lkr": 290.0,
        "fare_status": "VERIFIED_OFFICIAL_TABLE",
        "is_estimated_fallback": False,
    }
    fares_ver, total_ver = reprice_transit_segments_with_official_tariffs([ver_seg])
    assert fares_ver == [290.0]
    assert total_ver == 290.0
    assert ver_seg["fare_status"] == "VERIFIED_OFFICIAL_TABLE"
    assert ver_seg["is_confirmed_price"] is True


def test_followup_2_talaimannar_and_mannar_remain_geographically_distinct():
    """Follow-Up 2: Talaimannar OCR aliases resolve to Talaimannar (not Mannar), keeping both hubs distinct (~23.6 km apart)."""
    from app.services.graph import MultimodalGraph
    from app.services.spatial import haversine_km
    from app.services.component2.transit_timetables.bus_graph_loader import (
        BusGraphLoader,
        _normalize_sl_ocr_name,
    )

    assert _normalize_sl_ocr_name("Mannaarama") == "manar"
    assert _normalize_sl_ocr_name("Thaleyimannaarama") == "talaimanar"
    assert _normalize_sl_ocr_name("Talaimannar") == "talaimanar"

    g = MultimodalGraph()
    BusGraphLoader().load_into_graph(g)
    assert "bus_mannar" in g.nodes
    assert "bus_talaimannar" in g.nodes

    n_m = g.nodes["bus_mannar"]
    n_t = g.nodes["bus_talaimannar"]
    sep_km = haversine_km(n_m.lat, n_m.lon, n_t.lat, n_t.lon)
    assert 20.0 <= sep_km <= 30.0, f"Expected Mannar and Talaimannar ~23.6 km apart, got {sep_km:.2f} km"
    assert len(g.get_all_edges_from("bus_mannar")) > 0
    assert len(g.get_all_edges_from("bus_talaimannar")) > 0


def test_live_best_select_preserves_verified_official_bus_fare_provenance():
    """Live POST /api/routes/best-select on Colombo -> Kandy (114.4 km bus) preserves official bus_fares_clean.csv fare and VERIFIED_OFFICIAL_TABLE metadata."""
    from fastapi.testclient import TestClient
    from scripts.run_swagger import app

    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.post(
            "/api/routes/best-select",
            json={
                "origin": {"name": "Colombo", "lat": 6.93886, "lon": 79.85420},
                "destination": {"name": "Kandy", "lat": 7.29312, "lon": 80.63504},
                "travel_date": "2027-01-10",
                "travellers_count": 1,
                "allowed_modes": ["bus", "walking"],
                "optimization_preference": "cheapest",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        rec = body["recommended_route"]
        bus_segs = [s for s in (rec.get("segments") or []) if str(s.get("mode", "")).lower() == "bus"]
        assert bus_segs, "Expected at least one bus segment"
        for seg in bus_segs:
            assert seg["fare_status"] in ("VERIFIED_OFFICIAL_TABLE", "ESTIMATED_FALLBACK")
            assert seg["fare_effective_date"] == "2024-07-01"
            assert seg["fare_source"] in ("NTC_BUS_FARES_CLEAN_CSV", "NTC_STAGE_DISTANCE_FALLBACK_MODEL")
            if seg["fare_status"] == "VERIFIED_OFFICIAL_TABLE":
                assert seg["is_confirmed_price"] is True
                assert seg["is_estimated_fallback"] is False
            else:
                assert seg["is_confirmed_price"] is False
                assert seg["is_estimated_fallback"] is True

        # Colombo -> Kandy bus edge comes from official bus_fares_clean.csv -> must be VERIFIED_OFFICIAL_TABLE
        assert bus_segs[0]["fare_status"] == "VERIFIED_OFFICIAL_TABLE"
        assert rec["data_quality"]["cost_status"] == "VERIFIED_OFFICIAL_TABLE"


def test_live_best_select_estimated_fallback_bus_fare_matches_estimator_and_never_confirmed():
    """Live POST /api/routes/best-select on a fallback bus edge uses estimate_ntc_bus_fare(), sets ESTIMATED_FALLBACK, is_confirmed_price=False, and route cost_status=ESTIMATED_FALLBACK."""
    from fastapi.testclient import TestClient
    import scripts.run_swagger as sw
    from app.services.component2.transit_timetables.fare_verifier import estimate_ntc_bus_fare

    with TestClient(sw.app, raise_server_exceptions=False) as client:
        # Temporarily mark Colombo -> Kandy bus edge(s) as fallback to test full live API serialization
        g = sw.get_graph()
        patched = []
        for e in g.get_all_edges_from("bus_colombo"):
            if e.to_node == "bus_kandy" and str(e.mode.value if hasattr(e.mode, "value") else e.mode).lower() == "bus":
                patched.append((e, dict(e.attributes)))
                e.attributes["fare_status"] = "ESTIMATED_FALLBACK"
                e.attributes["is_estimated_fallback"] = True
        assert patched, "Expected bus_colombo -> bus_kandy edge in graph"
        try:
            resp = client.post(
                "/api/routes/best-select",
                json={
                    "origin": {"name": "Colombo", "lat": 6.93886, "lon": 79.85420},
                    "destination": {"name": "Kandy", "lat": 7.29312, "lon": 80.63504},
                    "travel_date": "2027-01-10",
                    "travellers_count": 1,
                    "allowed_modes": ["bus", "walking"],
                    "optimization_preference": "cheapest",
                },
            )
            assert resp.status_code == 200
            rec = resp.json()["recommended_route"]
            bus_segs = [s for s in (rec.get("segments") or []) if str(s.get("mode", "")).lower() == "bus"]
            assert bus_segs
            total_bus_km = sum(float(s["distance_km"]) for s in bus_segs)
            expected_fare = float(estimate_ntc_bus_fare(total_bus_km, service_type="normal")["fare_lkr"])
            assert abs(float(rec["total_cost_lkr"]) - expected_fare) <= 0.05
            for seg in bus_segs:
                assert seg["fare_status"] == "ESTIMATED_FALLBACK"
                assert seg["is_estimated_fallback"] is True
                assert seg["is_confirmed_price"] is False
                assert seg["fare_source"] == "NTC_STAGE_DISTANCE_FALLBACK_MODEL"
                assert seg["fare_effective_date"] == "2024-07-01"
            assert rec["data_quality"]["cost_status"] == "ESTIMATED_FALLBACK"
        finally:
            for e, orig_attrs in patched:
                e.attributes.clear()
                e.attributes.update(orig_attrs)


# ---------------------------------------------------------------------------
# D1, D3, D4 Targeted Remediation Regression Tests
# ---------------------------------------------------------------------------


def test_d1_talaimannar_and_mannar_district_boundary_detection():
    """D1: Talaimannar (9.105524, 79.730743) and Mannar (8.98129, 79.904394) both map to Mannar without overlapping adjacent districts."""
    from app.services.component2.environmental_risk.warning_service import OfficialWarningService

    ws = OfficialWarningService()
    d_mannar = ws.match_corridor_to_districts([(8.98129, 79.904394)])
    d_talai = ws.match_corridor_to_districts([(9.105524, 79.730743)])
    d_corridor = ws.match_corridor_to_districts([(6.93886, 79.85420), (9.105524, 79.730743)])

    assert d_mannar == ["mannar"]
    assert d_talai == ["mannar"]
    assert "puttalam" not in d_talai
    assert "jaffna" not in d_talai
    assert "colombo" in d_corridor
    assert "mannar" in d_corridor


def test_d3_travel_time_quality_distinguishes_exact_timetable_from_estimated_headway():
    """D3: Bus/rail legs without an exact timetable match are tagged ESTIMATED_HEADWAY (route ESTIMATED_WITH_HEADWAY), never SCHEDULED."""
    from app.services.component2.routing_optimization.best_route_selector import (
        BestRouteSelector,
        RouteSelectionPreferences,
    )
    from app.services import metro_bus_service as mbs_mod

    selector = BestRouteSelector()
    prefs = RouteSelectionPreferences(
        optimization_preference="best_balanced",
        allowed_modes=["bus", "walking"],
    )
    cand = {
        "route_id": "d3_test_bus",
        "route_name": "Colombo to Talaimannar Bus",
        "source_algorithm": "DIJKSTRA",
        "segments": [
            {
                "from_node": "origin", "to_node": "bus_colombo", "from_name": "Colombo", "to_name": "Colombo Bus Stand",
                "mode": "walking", "distance_km": 0.0, "travel_time_min": 0.0, "fare_lkr": 0.0,
                "coords": [[6.9389, 79.8542], [6.9389, 79.8542]],
            },
            {
                "from_node": "bus_colombo", "to_node": "bus_talaimannar", "from_name": "Colombo Bus Stand", "to_name": "Talaimannar Bus Stand",
                "mode": "bus", "distance_km": 301.55, "travel_time_min": 444.1, "fare_lkr": 1458.0,
                "coords": [[6.9389, 79.8542], [9.1055, 79.7307]],
            },
        ],
    }

    # Case 1: No exact timetable match -> ESTIMATED_HEADWAY + route ESTIMATED_WITH_HEADWAY
    ev_est = selector.evaluate_candidate_route(
        cand["route_id"], cand["route_name"], cand["source_algorithm"],
        cand["segments"], ["origin", "bus_colombo", "bus_talaimannar"], prefs,
    )
    bus_seg_est = [s for s in ev_est["segments"] if s["mode"] == "bus"][0]
    assert bus_seg_est["travel_time_data_quality"] == "ESTIMATED_HEADWAY"
    assert ev_est["data_quality"]["travel_time_status"] == "ESTIMATED_WITH_HEADWAY"
    assert "SCHEDULED" not in ev_est["data_quality"]["travel_time_status"]

    # Case 2: Exact timetable match -> SCHEDULED_TIMETABLE + route MIXED_SCHEDULED_AND_ESTIMATED
    orig_fn = mbs_mod.metro_bus_service.compute_waiting_minutes
    mbs_mod.metro_bus_service.compute_waiting_minutes = lambda o, d, t: {"waiting_minutes": 12.0}
    try:
        ev_sched = selector.evaluate_candidate_route(
            cand["route_id"], cand["route_name"], cand["source_algorithm"],
            cand["segments"], ["origin", "bus_colombo", "bus_talaimannar"], prefs,
        )
        bus_seg_sched = [s for s in ev_sched["segments"] if s["mode"] == "bus"][0]
        assert bus_seg_sched["travel_time_data_quality"] == "SCHEDULED_TIMETABLE"
        assert ev_sched["data_quality"]["travel_time_status"] == "MIXED_SCHEDULED_AND_ESTIMATED"
    finally:
        mbs_mod.metro_bus_service.compute_waiting_minutes = orig_fn


def test_d4_distance_weighted_flood_coverage_excludes_zero_distance_connectors():
    """D4: Zero-distance access connectors must not inflate corridor flood coverage; 0% usable distance yields None flood risk (never 0.0)."""
    from app.services.component2.routing_optimization.best_route_selector import BestRouteSelector

    eval_segs = [
        {
            "from_name": "Colombo", "to_name": "Colombo Bus Stand", "mode": "walking",
            "distance_km": 0.0, "coords": [[6.9389, 79.8542], [6.9389, 79.8542]],
            "landslide_risk": 0.0, "lhzm_covered": False,
            "f_flood_risk": 11.52, "flood_warning_level": "NONE", "flood_source": "GLOFAS_LIVE",
            "w_weather_trigger": 3.12, "weather_available": True, "weather_provider": "open_meteo",
            "segment_risk": 4.97, "safety_score": 95.03,
        },
        {
            "from_name": "Colombo Bus Stand", "to_name": "Talaimannar Bus Stand", "mode": "bus",
            "distance_km": 301.55, "coords": [[6.9389, 79.8542], [9.1055, 79.7307]],
            "landslide_risk": 0.0, "lhzm_covered": False,
            "f_flood_risk": None, "flood_warning_level": "UNKNOWN", "flood_source": "Not reached",
            "flood_telemetry_state": "SOURCE_UNAVAILABLE",
            "w_weather_trigger": 1.17, "weather_available": True, "weather_provider": "open_meteo",
            "segment_risk": 1.17, "safety_score": 98.83,
        },
        {
            "from_name": "Talaimannar Bus Stand", "to_name": "Talaimannar", "mode": "walking",
            "distance_km": 0.0, "coords": [[9.1055, 79.7307], [9.1055, 79.7307]],
            "landslide_risk": 0.0, "lhzm_covered": False,
            "f_flood_risk": None, "flood_warning_level": "UNKNOWN", "flood_source": "Not reached",
            "flood_telemetry_state": "SOURCE_UNAVAILABLE",
            "w_weather_trigger": 1.17, "weather_available": True, "weather_provider": "open_meteo",
            "segment_risk": 1.17, "safety_score": 98.83,
        },
    ]
    agg = {"route_risk_score": 1.17, "safety_score": 98.83, "data_coverage_pct": 75.0, "missing_data_pct": 25.0, "risk_confidence": "HIGH"}

    prof = BestRouteSelector._build_route_risk_profile(
        evaluated_segments=eval_segs,
        agg=agg,
        highest_flood_lvl="NONE",
        flood_srcs=["GLOFAS_LIVE"],
        stops=["Colombo", "Talaimannar"],
        coordinates=[(6.9389, 79.8542), (9.1055, 79.7307)],
    )
    fl = prof["flood"]
    assert fl["flood_coverage_pct"] == 0.0
    assert fl["flood_data_available"] is False
    assert fl["score_0_100"] is None
    assert fl["peak_segment_score"] is None
    assert fl["flood_data_status"] == "UNAVAILABLE"

    # Separate coverage fields present while preserving overall data_coverage_pct
    assert prof["data_coverage_pct"] == 75.0
    assert prof["weather"]["weather_coverage_pct"] == 100.0
    assert prof["landslide"]["lhzm_coverage_pct"] == 0.0
    cb = prof["coverage_breakdown"]
    assert cb["overall_data_coverage_pct"] == 75.0
    assert cb["flood_coverage_pct"] == 0.0
    assert cb["weather_coverage_pct"] == 100.0
    assert cb["landslide_lhzm_coverage_pct"] == 0.0
    assert "Mannar" in prof["corridor_districts"]
    assert "Colombo" in prof["corridor_districts"]
