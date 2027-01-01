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
