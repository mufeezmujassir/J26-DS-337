"""
Validation suite for WANDARAYA Guided Travel Route Chatbot (Component 2).
Tests multi-turn guided Q&A slot collection, one-shot NL trip extraction,
bare-number budget capture, conversational refinement, and real end-to-end
integration with BestRouteSelector via POST /api/routes/chat.
"""

from datetime import date
import pytest

from app.services.route_chat_service import RouteChatbotService
from app.schemas.route import RouteChatRequest, RouteResult


def _run_coro_sync(coro):
    """Runs an async coroutine cleanly with an active event loop (required by asyncio.to_thread)."""
    import asyncio
    return asyncio.run(coro)


def test_guided_multi_turn_qa_slot_flow():
    bot = RouteChatbotService()
    sid = "unit-guided-flow"

    # Turn 0: initial greeting asks origin
    t0 = bot.process_message(sid, "", reset=True)
    assert t0["current_step"] == "ASK_ORIGIN"
    assert t0["ready_for_optimization"] is False

    # Turn 1: provide origin -> asks destination
    t1 = bot.process_message(sid, "Colombo")
    assert t1["collected_inputs"]["origin"] == "Colombo"
    assert t1["current_step"] == "ASK_DESTINATION"

    # Turn 2: provide destination -> asks transport modes
    t2 = bot.process_message(sid, "Nuwara Eliya")
    assert t2["collected_inputs"]["destination"] == "Nuwara Eliya"
    assert t2["current_step"] == "ASK_MODES"
    assert len(t2["quick_replies"]) >= 2

    # Turn 3: select public transit only -> asks optimization preference
    t3 = bot.process_message(sid, "Public Transit (Bus & Train)")
    assert set(t3["collected_inputs"]["allowed_modes"]) == {"bus", "train", "walking"}
    assert "car" in t3["collected_inputs"]["excluded_modes"]
    assert t3["current_step"] == "ASK_PREFERENCE"

    # Turn 4: select safest -> asks constraints (does not hard-block corridors unless user asks)
    t4 = bot.process_message(sid, "Safest route (Lowest Landslide/Weather Risk)")
    assert t4["collected_inputs"]["optimization_preference"] == "safest"
    assert t4["collected_inputs"]["avoid_high_susceptibility"] is False
    assert t4["current_step"] == "ASK_CONSTRAINTS"

    # Turn 5: answer with bare-number budget -> ready for optimization
    t5 = bot.process_message(sid, "2000")
    assert t5["collected_inputs"]["max_budget_lkr"] == 2000.0
    assert t5["ready_for_optimization"] is True
    assert t5["current_step"] == "COMPLETED"
    payload = t5["best_select_request"]
    assert payload["origin"]["name"] == "Colombo"
    assert payload["destination"]["name"] == "Nuwara Eliya"
    assert payload["max_budget_lkr"] == 2000.0
    assert payload["optimization_preference"] == "safest"


def test_one_shot_natural_language_extraction_and_refinement():
    bot = RouteChatbotService()
    sid = "unit-oneshot"

    t1 = bot.process_message(
        sid,
        "I want to travel from Kandy to Ella by train and bus, safest route under 2500 LKR for 2 people on 2026-12-14",
        reset=True,
    )
    c = t1["collected_inputs"]
    assert c["origin"] == "Kandy"
    assert c["destination"] == "Ella"
    assert set(c["allowed_modes"]) == {"bus", "train", "walking"}
    assert c["optimization_preference"] == "safest"
    assert c["max_budget_lkr"] == 2500.0
    assert c["num_travellers"] == 2
    assert c["travel_date"] == "2026-12-14"
    assert t1["ready_for_optimization"] is True

    # Conversational refinement on same session
    t2 = bot.process_message(sid, "Switch to cheapest")
    assert t2["collected_inputs"]["optimization_preference"] == "cheapest"
    assert t2["ready_for_optimization"] is True


def test_chat_endpoint_wired_to_real_best_route_selector(monkeypatch):
    from scripts.run_swagger import app, route_assistant_chat
    from app.services.route_validation import RouteValidationService
    from app.services.fare_verifier import fare_verifier
    from app.services.weather_risk_service import weather_risk_service, WeatherPointAssessment

    # Verify both route paths are registered on FastAPI OpenAPI schema
    openapi_paths = set(app.openapi()["paths"].keys())
    assert "/api/routes/chat" in openapi_paths
    assert "/routes/chat" in openapi_paths

    async def _fast_validate(self, request, local_distance_km=None, local_duration=None):
        return RouteResult(distance=local_distance_km, duration=local_duration, geometry=None, source="local_database_fallback")

    monkeypatch.setattr(RouteValidationService, "validate_route", _fast_validate)
    monkeypatch.setattr(fare_verifier, "verify_fares", lambda **kw: {"source": "rule_fallback", "status": "VERIFIED", "analysis_text": "OK"})
    monkeypatch.setattr(
        weather_risk_service,
        "assess_point_weather",
        lambda lat, lon, travel_date=None, force_fresh=False: WeatherPointAssessment(
            latitude=lat, longitude=lon, travel_date=travel_date or date.today(),
            available=True, status="NO_RISK_DETECTED", precipitation_mm=3.5,
            weather_descriptions=["few clouds"], risk_level="NONE",
        ),
    )

    sid = "e2e-chat-session"
    res1 = _run_coro_sync(route_assistant_chat(RouteChatRequest(session_id=sid, message="Colombo to Negombo", reset=True)))
    assert res1["current_step"] == "ASK_MODES"
    assert res1["optimization_result"] is None

    res2 = _run_coro_sync(route_assistant_chat(RouteChatRequest(session_id=sid, message="Public Transit (Bus & Train)")))
    assert res2["current_step"] == "ASK_PREFERENCE"

    res3 = _run_coro_sync(route_assistant_chat(RouteChatRequest(session_id=sid, message="Best balanced")))
    assert res3["current_step"] == "ASK_CONSTRAINTS"

    res4 = _run_coro_sync(route_assistant_chat(RouteChatRequest(session_id=sid, message="No limits, optimize now")))
    assert res4["is_completed"] is True
    opt = res4["optimization_result"]
    assert opt is not None
    assert opt["status"] == "OPTIMAL"
    rec = opt["recommended_route"]
    assert rec is not None
    assert rec["route_id"] in {r["route_id"] for r in opt["ranked_routes"]}
    assert rec["explanation"]
    assert "car" not in rec["modes"]
    assert rec["route_name"] in res4["bot_message"]
    assert "Step-by-Step Travel Itinerary" in res4["bot_message"]
    assert "Route Map Links" in res4["bot_message"]
    assert res4["itinerary"] is not None
    assert len(res4["itinerary"]["steps"]) >= 1
    assert res4["map_links"] is not None
    assert "view=map" in res4["map_links"]["interactive_map_url"]
    assert "openstreetmap.org" in res4["map_links"]["openstreetmap_url"]
    assert "google.com/maps" in res4["map_links"]["google_maps_url"]
    rrp = res4.get("route_risk_profile") or rec.get("route_risk_profile")
    assert rrp is not None
    assert rrp["scope"] == "CURRENT_ROUTE_CORRIDOR_ONLY"
    assert "flood" in rrp and "landslide" in rrp and "weather" in rrp
    assert "official_warnings" in rrp
    assert "landslide_warning_status" in rrp["official_warnings"]
    assert "flood_warning_status" in rrp["official_warnings"]
    assert "weather_warning_status" in rrp["official_warnings"]
    assert len(rrp["place_breakdown"]) >= 1
    assert "Current Route Hazard & Safety Check" in res4["bot_message"]

    # Hard impossible budget constraint should surface NO_FEASIBLE_ROUTE honestly (never fabricated)
    res5 = _run_coro_sync(route_assistant_chat(RouteChatRequest(session_id=sid, message="max 1 LKR")))
    assert res5["optimization_result"]["status"] == "NO_FEASIBLE_ROUTE"
    assert res5["optimization_result"]["recommended_route"] is None
    assert "no feasible" in res5["bot_message"].lower()


def test_preference_parsing_preserves_balanced_and_all_six_profiles():
    """Priority 2: Ensure explicit balanced preference is never overwritten by hazard/risk factor nouns."""
    from app.services.component2.trip_budget_chat.route_chat_service import route_chat_service
    svc = route_chat_service

    cases = [
        (
            "Plan a 5-day trip from Weligama to Ella for 2 travellers, budget LKR 25,000, prefer public transport, choose a balanced route considering travel time, transport cost, landslide risk, flood risk, and safety.",
            "best_balanced",
        ),
        ("Colombo to Kandy by bus best overall route considering safety", "best_balanced"),
        ("Colombo to Kandy by bus balanced route", "best_balanced"),
        ("Colombo to Kandy by bus prioritize safest route", "safest"),
        ("Colombo to Kandy by bus fastest route", "fastest"),
        ("Colombo to Kandy by bus cheapest route", "cheapest"),
        ("Colombo to Kandy by bus shortest route", "shortest"),
        ("Colombo to Kandy by bus minimum transfers", "min_transfer"),
        # Conflicting explicit instructions: last explicit preference wins
        ("Colombo to Kandy by bus fastest route, actually switch to balanced route", "best_balanced"),
        ("Colombo to Kandy by bus balanced route, actually prefer safest", "safest"),
    ]
    for msg, expected_pref in cases:
        sess = {"optimization_preference": None}
        svc._apply_preference_answer(sess, msg)
        assert sess["optimization_preference"] == expected_pref, f"Failed for: {msg}"


def test_colombo_jaffna_mode_and_preference_preservation():
    """Confirm 'all transport fares' never forces bike, 'Prefer bus, train and car' keeps car, and 'Find cheapest... also show safest/fastest alternatives' stays cheapest."""
    from app.services.component2.trip_budget_chat.route_chat_service import route_chat_service
    svc = route_chat_service

    msg = (
        "I want to travel from Colombo to Jaffna from 20 January 2027 to 24 January 2027 with 2 travellers "
        "and a total budget of LKR 25,000. Compare bus, train and car transport options where available. "
        "Find the cheapest feasible route, but also show the safest and fastest alternatives. "
        "Calculate all transport fares for two travellers."
    )
    sess = {"optimization_preference": None, "allowed_modes": [], "excluded_modes": []}
    svc._apply_mode_answer(sess, msg)
    svc._apply_preference_answer(sess, msg)
    assert set(sess["allowed_modes"]) == {"train", "bus", "car", "walking"}
    assert "bike" not in sess["allowed_modes"]
    assert "bike" in sess["excluded_modes"]
    assert sess["optimization_preference"] == "cheapest"


def test_outbound_return_mode_consistency_and_fallback():
    """Outbound private CAR enforces consistent CAR return, falling back with disclosure if unavailable."""
    import asyncio
    from app.services.component2.trip_budget_chat.route_chat_service import RouteChatbotService

    svc = RouteChatbotService()
    calls = []

    async def _mock_opt(payload):
        calls.append(dict(payload))
        # Outbound (Colombo -> Kandy) returns CAR
        if (payload["origin"].get("name") if isinstance(payload["origin"], dict) else payload["origin"]) == "Colombo":
            return {
                "status": "OPTIMAL",
                "optimization_preference": "safest",
                "recommended_route": {
                    "route_id": "out_car",
                    "route_name": "Safest Recommended Route",
                    "modes": ["car"],
                    "distance_km": 113.0,
                    "travel_time_formatted": "2h 10m",
                    "total_cost_lkr": 3180.0,
                    "transfers": 0,
                    "segments": [],
                },
                "ranked_routes": [],
            }
        # Return (Kandy -> Colombo): reject CAR-only to exercise fallback disclosure
        if payload.get("allowed_modes") == ["car"]:
            return {"status": "NO_FEASIBLE_ROUTE", "recommended_route": None, "ranked_routes": []}
        return {
            "status": "OPTIMAL",
            "optimization_preference": "safest",
            "recommended_route": {
                "route_id": "ret_bus",
                "route_name": "Safest Recommended Route",
                "modes": ["bus"],
                "distance_km": 115.0,
                "travel_time_formatted": "2h 50m",
                "total_cost_lkr": 520.0,
                "transfers": 0,
                "segments": [],
            },
            "ranked_routes": [],
        }

    res = asyncio.run(
        svc.handle_chat_turn(
            session_id="test_return_consistency_fb",
            message="Plan a 2-day trip from Colombo to Kandy for 2 travellers from 2027-01-08 to 2027-01-09 with a budget of LKR 20,000. Compare bus, train and car, safest route.",
            optimizer_fn=_mock_opt,
        )
    )
    assert len(calls) == 3  # outbound + consistent CAR return attempt + ALL_MODES fallback
    assert calls[1]["allowed_modes"] == ["car"]
    ret_sum = res["itinerary"]["return_summary"]
    assert ret_sum["modes"] == ["bus"]
    assert "consistent return mode" in (ret_sum.get("return_mode_fallback_note") or "").lower()
