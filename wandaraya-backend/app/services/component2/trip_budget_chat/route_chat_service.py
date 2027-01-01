"""
WANDARAYA Component 2: Guided Conversational Route Assistant Service
====================================================================
Conducts interactive step-by-step Q&A (or one-shot multi-slot extraction)
to collect a structured traveller journey specification matching the
`BestRouteSelectionRequest` contract, then executes the live multi-objective
optimization engine (`Dijkstra + RAGRO + BestRouteSelector`) — never toy math.

Guided Dialogue Slots:
1. Origin location (validated against Sri Lanka gazetteer / coordinates)
2. Destination location
3. Transport modes & exclusions (`bus`, `train`, `car`, `bike`, `walking`, or multimodal)
4. Optimization preference (`best_balanced`, `safest`, `fastest`, `cheapest`, `shortest`, `min_transfer`)
5. Optional constraints (`travellers`, `max_budget_lkr`, `max_duration_min`, `max_transfers`, `avoid_high_susceptibility`, `travel_date`)
6. Final multi-objective optimization + transparent recommendation & map sync
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple
from urllib.parse import quote

from fastapi import HTTPException
from pydantic import ValidationError

from app.services.island_geocoder import IslandGeocoder

logger = logging.getLogger(__name__)

STEP_ASK_ORIGIN = "ASK_ORIGIN"
STEP_ASK_DESTINATION = "ASK_DESTINATION"
STEP_ASK_MODES = "ASK_MODES"
STEP_ASK_PREFERENCE = "ASK_PREFERENCE"
STEP_ASK_CONSTRAINTS = "ASK_CONSTRAINTS"
STEP_COMPLETED = "COMPLETED"

ALL_MODES = ["train", "bus", "car", "bike", "walking"]


class RouteChatbotService:
    """
    Stateful guided Q&A assistant that gathers traveller preferences and invokes
    Component 2's BestRouteSelector optimization pipeline.
    """

    def __init__(self) -> None:
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.geocoder = IslandGeocoder.get_instance()

    def get_or_create_session(self, session_id: str) -> Dict[str, Any]:
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "session_id": session_id,
                "step": STEP_ASK_ORIGIN,
                "origin": None,
                "origin_coord": None,
                "destination": None,
                "destination_coord": None,
                "allowed_modes": None,
                "excluded_modes": [],
                "public_preferred_fallback": False,
                "is_rental_car": False,
                "optimization_preference": "best_balanced",
                "num_travellers": 1,
                "max_budget_lkr": None,
                "max_duration_min": None,
                "trip_days": None,
                "daily_travel_hours": None,
                "max_transfers": None,
                "travel_date": None,
                "return_date": None,
                "return_mode_policy": "auto",  # "consistent_with_outbound" | "independent" | "auto"
                "return_mode_fallback_note": None,
                "avoid_high_susceptibility": False,
                "avoid_known_hazards": False,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "history": [],
                "last_result": None,
            }
        return self.sessions[session_id]

    def reset_session(self, session_id: str) -> Dict[str, Any]:
        if session_id in self.sessions:
            del self.sessions[session_id]
        return self.get_or_create_session(session_id)

    @staticmethod
    def build_best_select_payload(session: Dict[str, Any]) -> Dict[str, Any]:
        """Produces a canonical BestRouteSelectionRequest-compatible JSON dict."""
        origin_obj: Dict[str, Any] = {"name": session["origin"]}
        if session.get("origin_coord"):
            origin_obj["latitude"] = session["origin_coord"][0]
            origin_obj["longitude"] = session["origin_coord"][1]

        dest_obj: Dict[str, Any] = {"name": session["destination"]}
        if session.get("destination_coord"):
            dest_obj["latitude"] = session["destination_coord"][0]
            dest_obj["longitude"] = session["destination_coord"][1]

        payload: Dict[str, Any] = {
            "origin": origin_obj,
            "destination": dest_obj,
            "num_travellers": int(session.get("num_travellers") or 1),
            "optimization_preference": session.get("optimization_preference") or "best_balanced",
            "safety_preferences": {
                "prioritize_low_risk": True,
                "avoid_high_susceptibility": bool(session.get("avoid_high_susceptibility", False)),
                "avoid_known_hazards": bool(session.get("avoid_known_hazards", False)),
                "prefer_high_risk_coverage": True,
            },
        }
        if session.get("travel_date"):
            payload["travel_date"] = session["travel_date"]
        if session.get("allowed_modes"):
            payload["transport_modes"] = list(session["allowed_modes"])
            payload["allowed_modes"] = list(session["allowed_modes"])
        if session.get("excluded_modes"):
            payload["excluded_modes"] = list(session["excluded_modes"])
        if session.get("max_budget_lkr") is not None:
            payload["maximum_budget"] = float(session["max_budget_lkr"])
            payload["max_budget_lkr"] = float(session["max_budget_lkr"])
        if session.get("max_duration_min") is not None:
            payload["max_duration_min"] = float(session["max_duration_min"])
        if session.get("max_transfers") is not None:
            payload["max_transfers"] = int(session["max_transfers"])
        return payload

    def _collected_summary(self, session: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "origin": session.get("origin"),
            "destination": session.get("destination"),
            "allowed_modes": session.get("allowed_modes"),
            "excluded_modes": session.get("excluded_modes"),
            "public_preferred_fallback": bool(session.get("public_preferred_fallback", False)),
            "is_rental_car": bool(session.get("is_rental_car", False)),
            "optimization_preference": session.get("optimization_preference"),
            "num_travellers": session.get("num_travellers"),
            "max_budget_lkr": session.get("max_budget_lkr"),
            "max_duration_min": session.get("max_duration_min"),
            "trip_days": session.get("trip_days"),
            "daily_travel_hours": session.get("daily_travel_hours"),
            "max_transfers": session.get("max_transfers"),
            "travel_date": session.get("travel_date"),
            "return_date": session.get("return_date"),
            "avoid_high_susceptibility": session.get("avoid_high_susceptibility"),
        }

    def process_message(
        self,
        session_id: str,
        message: str,
        reset: bool = False,
    ) -> Dict[str, Any]:
        """
        Advances the guided Q&A conversation synchronously.
        When all required inputs are gathered (or updated during refinement),
        returns `ready_for_optimization: True` with `best_select_request`.
        """
        if reset:
            session = self.reset_session(session_id)
        else:
            session = self.get_or_create_session(session_id)

        user_text = self._normalize_multilingual_text((message or "").strip())
        low = user_text.lower()

        if not user_text or low in ("__init__", "start", "hi", "hello", "ayubowan") and session["step"] == STEP_ASK_ORIGIN and not session.get("origin"):
            return self._prompt_origin(session, greeting=True)

        if low in ("reset", "restart", "start over", "clear", "new trip", "plan another trip", "plan new trip"):
            session = self.reset_session(session_id)
            return self._prompt_origin(session, prefix="Started a fresh trip consultation.")

        session["history"].append({"sender": "user", "text": user_text})

        # Multi-slot pre-extraction when user writes full sentence (e.g. "Colombo to Kandy by train safest under 2000")
        if session["step"] == STEP_ASK_ORIGIN:
            o_txt, d_txt = self._parse_location_pair(user_text)
            if o_txt and d_txt:
                lat1, lon1, lbl1 = self.geocoder.resolve(o_txt, allow_network=True)
                lat2, lon2, lbl2 = self.geocoder.resolve(d_txt, allow_network=True)
                if lat1 is None or lat2 is None:
                    missing = o_txt if lat1 is None else d_txt
                    return self._response(
                        session,
                        f"I couldn't locate **'{missing}'** in the Sri Lanka gazetteer. Please try a nearby city or station name (e.g. `Colombo`, `Kandy`, `Weligama`, `Nuwara Eliya`).",
                        STEP_ASK_ORIGIN,
                        ["Colombo to Kandy", "Weligama to Nuwara Eliya", "Galle to Matara", "Kandy to Nuwara Eliya"],
                    )
                session["origin"] = lbl1 or o_txt.title()
                session["origin_coord"] = (float(lat1), float(lon1))
                session["destination"] = lbl2 or d_txt.title()
                session["destination_coord"] = (float(lat2), float(lon2))

                # Also extract any inline modes/preference/budget/travellers mentioned
                has_mode_kw = self._extract_inline_slots(session, user_text)
                if has_mode_kw and (session.get("max_budget_lkr") is not None or self._mentions_preference(user_text)):
                    session["step"] = STEP_COMPLETED
                    return self._ready_response(session)
                session["step"] = STEP_ASK_PREFERENCE if has_mode_kw else STEP_ASK_MODES
                return self._prompt_next_step(session)

            # Single origin location
            lat1, lon1, lbl1 = self.geocoder.resolve(user_text, allow_network=True)
            if lat1 is None:
                return self._response(
                    session,
                    f"I couldn't find **'{user_text}'** in Sri Lanka. Where are you departing from?",
                    STEP_ASK_ORIGIN,
                    ["Colombo", "Kandy", "Galle", "Weligama", "Negombo", "Jaffna"],
                )
            session["origin"] = lbl1 or user_text.title()
            session["origin_coord"] = (float(lat1), float(lon1))
            session["step"] = STEP_ASK_DESTINATION
            return self._prompt_destination(session)

        if session["step"] == STEP_ASK_DESTINATION:
            lat2, lon2, lbl2 = self.geocoder.resolve(user_text, allow_network=True)
            if lat2 is None:
                return self._response(
                    session,
                    f"I couldn't recognize destination **'{user_text}'**. Which city, town, or attraction are you heading to?",
                    STEP_ASK_DESTINATION,
                    ["Kandy", "Nuwara Eliya", "Galle", "Ella", "Matara", "Anuradhapura"],
                )
            session["destination"] = lbl2 or user_text.title()
            session["destination_coord"] = (float(lat2), float(lon2))
            session["step"] = STEP_ASK_MODES
            return self._prompt_modes(session)

        if session["step"] == STEP_ASK_MODES:
            self._apply_mode_answer(session, user_text)
            has_pref_now = self._mentions_preference(user_text)
            has_cons_now = self._mentions_constraint(user_text)
            if has_pref_now:
                self._apply_preference_answer(session, user_text)
            if has_cons_now:
                self._apply_constraints_answer(session, user_text)
            has_pref = has_pref_now or bool(session.get("preference_explicitly_set"))
            has_cons = (
                has_cons_now
                or session.get("max_budget_lkr") is not None
                or bool(session.get("travel_date"))
                or int(session.get("num_travellers") or 1) > 1
            )
            if has_pref and has_cons:
                session["step"] = STEP_COMPLETED
                return self._ready_response(session)
            if has_pref:
                session["step"] = STEP_ASK_CONSTRAINTS
                return self._prompt_constraints(session)
            session["step"] = STEP_ASK_PREFERENCE
            return self._prompt_preference(session)

        if session["step"] == STEP_ASK_PREFERENCE:
            self._apply_preference_answer(session, user_text)
            has_cons_now = self._mentions_constraint(user_text)
            if has_cons_now:
                self._apply_constraints_answer(session, user_text)
            if (
                has_cons_now
                or session.get("max_budget_lkr") is not None
                or bool(session.get("travel_date"))
                or int(session.get("num_travellers") or 1) > 1
            ):
                session["step"] = STEP_COMPLETED
                return self._ready_response(session)
            session["step"] = STEP_ASK_CONSTRAINTS
            return self._prompt_constraints(session)

        if session["step"] == STEP_ASK_CONSTRAINTS:
            self._apply_constraints_answer(session, user_text)
            session["step"] = STEP_COMPLETED
            return self._ready_response(session)

        # STEP_COMPLETED: if user enters a brand-new "from X to Y" trip prompt, reset and process as a new trip
        if session["step"] == STEP_COMPLETED:
            o_new, d_new = self._parse_location_pair(user_text)
            if o_new and d_new:
                session = self.reset_session(session_id)
                session["history"].append({"sender": "user", "text": user_text})
                lat1, lon1, lbl1 = self.geocoder.resolve(o_new, allow_network=True)
                lat2, lon2, lbl2 = self.geocoder.resolve(d_new, allow_network=True)
                if lat1 is None or lat2 is None:
                    missing = o_new if lat1 is None else d_new
                    return self._response(
                        session,
                        f"I couldn't locate **'{missing}'** in the Sri Lanka gazetteer. Please try a nearby city or station name (e.g. `Colombo`, `Kandy`, `Weligama`, `Nuwara Eliya`).",
                        STEP_ASK_ORIGIN,
                        ["Colombo to Kandy", "Weligama to Nuwara Eliya", "Galle to Matara", "Kandy to Nuwara Eliya"],
                    )
                session["origin"] = lbl1 or o_new.title()
                session["origin_coord"] = (float(lat1), float(lon1))
                session["destination"] = lbl2 or d_new.title()
                session["destination_coord"] = (float(lat2), float(lon2))
                has_mode_kw = self._extract_inline_slots(session, user_text)
                if has_mode_kw and (session.get("max_budget_lkr") is not None or self._mentions_preference(user_text)):
                    session["step"] = STEP_COMPLETED
                    return self._ready_response(session)
                session["step"] = STEP_ASK_PREFERENCE if has_mode_kw else STEP_ASK_MODES
                return self._prompt_next_step(session)

            t_low = user_text.lower().strip()
            # Quick-action: Return journey swaps origin <-> destination
            if any(k in t_low for k in ("return journey", "plan return", "return trip")) and session.get("origin") and session.get("destination"):
                session["origin"], session["destination"] = session["destination"], session["origin"]
                session["origin_coord"], session["destination_coord"] = session.get("destination_coord"), session.get("origin_coord")
                return self._ready_response(session, refined=True)

            # Quick-action: Explain current route risk without re-running optimization
            if ("what" in t_low and "risk" in t_low) and session.get("last_result"):
                rec = (session["last_result"] or {}).get("recommended_route") or {}
                rr = rec.get("route_risk")
                ss = rec.get("safety_score")
                cov = rec.get("data_coverage_pct")
                conf = rec.get("risk_confidence", "UNKNOWN")
                warn = rec.get("safety_warning") or "No active route-level safety alert."
                risk_msg = (
                    f"**Safety & Risk Summary ({session.get('origin')} → {session.get('destination')}):**\n"
                    f"• Route Risk: **{rr if rr is not None else 'N/A'}/100** • Safety Score: **{ss if ss is not None else 'Withheld'}%**\n"
                    f"• Coverage: **{cov if cov is not None else 0}%** ({conf})\n"
                    f"• Advisory: {warn}"
                )
                return self._response(
                    session,
                    risk_msg,
                    STEP_COMPLETED,
                    ["Show scenic route", "Switch to Safest", "Return journey", "Plan New Trip"],
                )

            changed = False
            if self._mentions_preference(user_text):
                self._apply_preference_answer(session, user_text)
                changed = True
            if self._mentions_mode(user_text):
                self._apply_mode_answer(session, user_text)
                changed = True
            if self._mentions_constraint(user_text):
                self._apply_constraints_answer(session, user_text)
                changed = True
            o_txt, d_txt = self._parse_location_pair(user_text)
            if o_txt and d_txt:
                la1, lo1, lb1 = self.geocoder.resolve(o_txt, allow_network=False)
                la2, lo2, lb2 = self.geocoder.resolve(d_txt, allow_network=False)
                if la1 is not None and la2 is not None:
                    session["origin"] = lb1 or o_txt.title()
                    session["origin_coord"] = (float(la1), float(lo1))
                    session["destination"] = lb2 or d_txt.title()
                    session["destination_coord"] = (float(la2), float(lo2))
                    changed = True

            if changed:
                return self._ready_response(session, refined=True)

            return self._response(
                session,
                "You can refine this route by saying e.g. `'switch to safest'`, `'only train and bus'`, `'budget 1500 LKR'`, `'return journey'`, or click **New Trip**.",
                STEP_COMPLETED,
                [
                    "Show scenic route",
                    "What's the risk?",
                    "Return journey",
                    "Switch to Safest",
                    "Plan New Trip",
                ],
            )

        return self._prompt_origin(session)

    @staticmethod
    def _is_same_origin_and_destination(
        origin_name: Optional[str],
        origin_coord: Optional[Tuple[float, float]],
        dest_name: Optional[str],
        dest_coord: Optional[Tuple[float, float]],
    ) -> bool:
        """Return True when origin and destination resolve to the same place or coordinates."""
        if not origin_name or not dest_name:
            return False
        if origin_name.strip().lower() == dest_name.strip().lower():
            return True
        if (
            origin_coord is not None
            and dest_coord is not None
            and len(origin_coord) >= 2
            and len(dest_coord) >= 2
        ):
            if (
                abs(float(origin_coord[0]) - float(dest_coord[0])) < 1e-4
                and abs(float(origin_coord[1]) - float(dest_coord[1])) < 1e-4
            ):
                return True
        return False

    async def handle_chat_turn(
        self,
        session_id: str,
        message: str,
        reset: bool = False,
        optimizer_fn: Optional[Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]]] = None,
    ) -> Dict[str, Any]:
        """
        Async wrapper used by FastAPI: advances Q&A, and when all slots are collected,
        invokes `optimizer_fn(best_select_payload)` (e.g. `best_select_route`) to compute
        live multi-objective recommendations and formats an evidence-based bot answer.
        """
        turn = self.process_message(session_id=session_id, message=message, reset=reset)
        session = self.get_or_create_session(session_id)

        if self._is_same_origin_and_destination(
            session.get("origin"),
            session.get("origin_coord"),
            session.get("destination"),
            session.get("destination_coord"),
        ):
            same_label = session.get("origin") or session.get("destination") or "selected location"
            session["destination"] = None
            session["destination_coord"] = None
            session["step"] = STEP_ASK_DESTINATION
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Origin and destination must be different (both resolved to '{same_label}'). "
                    "Please enter a different destination city or town."
                ),
            )

        if not turn.get("ready_for_optimization") or optimizer_fn is None:
            return turn

        payload = turn["best_select_request"]
        try:
            opt_res = await optimizer_fn(payload)
        except ValidationError as exc:
            first_msg = exc.errors()[0].get("msg") if exc.errors() else str(exc)
            raise HTTPException(
                status_code=422,
                detail=f"Invalid route request: {first_msg}",
            ) from exc
        if session.get("public_preferred_fallback") and (
            opt_res.get("status") == "NO_FEASIBLE_ROUTE" or not opt_res.get("recommended_route")
        ):
            fb_payload = dict(payload)
            fb_payload["transport_modes"] = list(ALL_MODES)
            fb_payload["allowed_modes"] = list(ALL_MODES)
            fb_payload.pop("excluded_modes", None)
            opt_res = await optimizer_fn(fb_payload)
            session["allowed_modes"] = list(ALL_MODES)
            session["excluded_modes"] = []
            session["fallback_used_note"] = "No feasible public-transport route met constraints; fell back to other available transport modes."
        session["last_result"] = opt_res

        # Independently calculate return journey when trip_days >= 2 (never assume return_fare == outbound_fare)
        # Supports two explicit journey policies:
        # - "consistent_with_outbound": keeps outbound mode (default when outbound is private CAR/BIKE or explicitly requested)
        # - "independent": optimizes reverse direction across all allowed modes
        return_opt_res: Optional[Dict[str, Any]] = None
        session["return_mode_fallback_note"] = None
        if int(session.get("trip_days") or 1) >= 2:
            try:
                ret_payload = dict(payload)
                ret_payload["origin"] = payload["destination"]
                ret_payload["destination"] = payload["origin"]
                if session.get("return_date"):
                    ret_payload["travel_date"] = session["return_date"]

                out_modes = [
                    str(m).lower()
                    for m in ((opt_res.get("recommended_route") or {}).get("modes") or [])
                    if str(m).lower() not in ("walking", "transfer", "")
                ]
                policy = str(session.get("return_mode_policy") or "auto").lower()
                out_is_private = any(m in ("car", "bike") for m in out_modes)
                out_is_public = any(m in ("bus", "rail", "train") for m in out_modes) and not out_is_private
                use_consistent = (
                    policy == "consistent_with_outbound"
                    or (policy == "auto" and out_is_private)
                )
                use_public_return = (policy == "auto" and out_is_public)
                if use_consistent and out_modes:
                    ret_payload["transport_modes"] = list(out_modes)
                    ret_payload["allowed_modes"] = list(out_modes)
                elif use_public_return:
                    base_allowed = list(ret_payload.get("allowed_modes") or ret_payload.get("transport_modes") or ALL_MODES)
                    pub_allowed = [m for m in base_allowed if str(m).lower() not in ("car", "bike")]
                    if not pub_allowed:
                        pub_allowed = ["bus", "train", "walking"]
                    ret_payload["transport_modes"] = list(pub_allowed)
                    ret_payload["allowed_modes"] = list(pub_allowed)
                    excl = set(str(m).lower() for m in (ret_payload.get("excluded_modes") or []))
                    excl.update({"car", "bike"})
                    ret_payload["excluded_modes"] = sorted(excl)

                return_opt_res = await optimizer_fn(ret_payload)
                if (not return_opt_res or return_opt_res.get("status") == "NO_FEASIBLE_ROUTE" or not return_opt_res.get("recommended_route")):
                    if (use_consistent or use_public_return) and out_modes:
                        ret_fb = dict(ret_payload)
                        ret_fb["transport_modes"] = list(ALL_MODES)
                        ret_fb["allowed_modes"] = list(ALL_MODES)
                        ret_fb.pop("excluded_modes", None)
                        return_opt_res = await optimizer_fn(ret_fb)
                        session["return_mode_fallback_note"] = (
                            f"Consistent return mode ({', '.join(m.upper() for m in out_modes)}) was unavailable on the return journey; "
                            "showing the best feasible alternative mode."
                        )
                    elif session.get("public_preferred_fallback"):
                        ret_fb = dict(ret_payload)
                        ret_fb["transport_modes"] = list(ALL_MODES)
                        ret_fb["allowed_modes"] = list(ALL_MODES)
                        ret_fb.pop("excluded_modes", None)
                        return_opt_res = await optimizer_fn(ret_fb)
            except Exception as exc:
                logger.warning(f"Independent return-route calculation failed: {exc}")

        # If rental car requested, compute DB-backed multi-day rental + fuel breakdown
        rental_info: Optional[Dict[str, Any]] = None
        if session.get("is_rental_car"):
            try:
                from app.services.fuel_service import fuel_service
                rec_c = (opt_res.get("recommended_route") or {})
                dist_km = float(rec_c.get("distance_km") or 25.0)
                days = int(session.get("trip_days") or 1)
                rates = fuel_service.get_all_rental_rates(rental_type="SELF_DRIVE")
                if rates:
                    cheapest_car = min(rates, key=lambda r: float(r.get("daily_rate_lkr") or 9e9))
                    rental_info = fuel_service.estimate_rental_and_fuel_budget(
                        vehicle_name=str(cheapest_car["vehicle_name"]),
                        distance_km=dist_km,
                        days=days,
                        rental_type="SELF_DRIVE",
                        passengers=int(session.get("num_travellers") or 1),
                        include_vat=True,
                    )
                    session["last_rental_estimate"] = rental_info
            except Exception as exc:
                logger.warning(f"Rental budget estimation failed: {exc}")

        formatted_msg, itinerary, map_links = self.build_itinerary_and_reply(session, opt_res, return_route_opt=return_opt_res)
        if rental_info and rental_info.get("status") == "ESTIMATED":
            tot_r = float(rental_info["total_trip_budget_lkr"])
            bud = session.get("max_budget_lkr")
            budget_verdict = (
                f"⚠️ **OVER BUDGET by LKR {tot_r - float(bud):,.2f}** (vs LKR {float(bud):,.0f} limit)"
                if (bud is not None and tot_r > float(bud))
                else ("✓ Within budget" if bud is not None else "")
            )
            formatted_msg += (
                f"\n\n🚗 **Self-Drive Rental Car Estimate ({rental_info['vehicle_name']} — {rental_info['provider']}):**\n"
                f"• Base Rental ({rental_info['days']} days): **LKR {rental_info['base_rental_lkr']:,.2f}**\n"
                f"• SSCL + VAT ({rental_info['vat_pct']}%): **LKR {rental_info['tax_lkr']:,.2f}**\n"
                f"• Fuel ({rental_info['distance_km']} km @ {rental_info['est_km_per_litre']} km/L): **LKR {rental_info['fuel_cost_lkr']:,.2f}**\n"
                f"• **Total Non-Refundable Trip Cost (Rental + Tax + Fuel):** **LKR {tot_r:,.2f}** {budget_verdict}\n"
                f"• **Refundable Security Deposit (Separate):** **LKR {rental_info['refundable_deposit_lkr']:,.0f}**\n"
                f"• *Unverified / Excluded Charges:* Parking fees, highway tolls, and optional CDW insurance are not verified in the dataset and are excluded.\n"
                f"• *Provider Disclosure:* Live vehicle availability & booking are NOT integrated."
            )
            if itinerary is not None:
                itinerary["rental_estimate"] = rental_info

        # Enrich with Accommodation discovery, Food estimation, and Complete Trip Budget
        if itinerary is not None:
            try:
                from app.services.accommodation_service import accommodation_service
                from app.services.food_price_service import food_price_service
                from app.services.trip_budget_service import trip_budget_service

                dest_name = str(session.get("destination") or "Colombo")
                d_coord = session.get("destination_coord") or (
                    (opt_res.get("destination") or {}).get("lat"),
                    (opt_res.get("destination") or {}).get("lon"),
                )
                d_lat = float(d_coord[0]) if d_coord[0] is not None else 6.9271
                d_lon = float(d_coord[1]) if d_coord[1] is not None else 79.8612
                days_cnt = int(session.get("trip_days") or 1)
                nights_cnt = max(1, days_cnt - 1) if days_cnt > 1 else 1
                pax_cnt = int(session.get("num_travellers") or 1)

                attr_pts = [
                    (float(st["latitude"]), float(st["longitude"]))
                    for day_item in (itinerary.get("day_by_day_plan") or [])
                    for st in (day_item.get("stops") or [])
                    if st.get("latitude") is not None and st.get("longitude") is not None
                ]

                import asyncio
                accom_res, food_res = await asyncio.gather(
                    asyncio.to_thread(
                        accommodation_service.search_accommodation,
                        destination=dest_name,
                        lat=d_lat,
                        lon=d_lon,
                        checkin=session.get("travel_date"),
                        nights=nights_cnt,
                        guests=pax_cnt,
                        attraction_coords=attr_pts or None,
                    ),
                    asyncio.to_thread(
                        food_price_service.estimate_food_budget,
                        location_name=dest_name,
                        lat=d_lat,
                        lon=d_lon,
                        days=days_cnt,
                        guests=pax_cnt,
                    ),
                )
                rec_obj = opt_res.get("recommended_route") or {}
                ret_obj_budget = (return_opt_res or {}).get("recommended_route") or {}
                rec_cost = float(rec_obj.get("total_cost_lkr") or 0.0)
                uses_car = "car" in [str(m).lower() for m in (rec_obj.get("modes") or [])]
                ret_uses_car = "car" in [str(m).lower() for m in (ret_obj_budget.get("modes") or [])]
                _est_cost_statuses = {"ESTIMATED", "ESTIMATED_FALLBACK", "MIXED_SCHEDULED_AND_ESTIMATED"}
                out_cost_status = str((rec_obj.get("data_quality") or {}).get("cost_status") or "").upper()
                ret_cost_status = str((ret_obj_budget.get("data_quality") or {}).get("cost_status") or "").upper()
                transport_has_estimated = bool(
                    uses_car
                    or ret_uses_car
                    or (out_cost_status in _est_cost_statuses)
                    or (ret_cost_status in _est_cost_statuses)
                    or (rental_info and rental_info.get("status") == "ESTIMATED")
                )
                day_plan_rows = itinerary.get("day_by_day_plan") or []
                if day_plan_rows:
                    rt_dist = round(sum(float(d.get("distance_km") or 0.0) for d in day_plan_rows), 2)
                    rt_min = round(sum(float(d.get("travel_time_min") or 0.0) for d in day_plan_rows), 1)
                    rt_transport = round(sum(float(d.get("daily_transport_lkr") or 0.0) for d in day_plan_rows), 2)
                    itinerary["round_trip_total_distance_km"] = rt_dist
                    itinerary["round_trip_total_time_min"] = rt_min
                    itinerary["round_trip_total_transport_lkr"] = rt_transport
                else:
                    rt_transport = rec_cost
                transport_lkr = float(rental_info["total_trip_budget_lkr"]) if (rental_info and rental_info.get("status") == "ESTIMATED") else rt_transport
                dep_lkr = float(rental_info.get("refundable_deposit_lkr") or 0.0) if rental_info else 0.0
                extra_unverified = (
                    ["Local POI transfers (tuk-tuk/local bus fares around destination are not verified in dataset)"]
                    if (not uses_car and days_cnt > 1) else []
                )
                complete_budget = trip_budget_service.compute_complete_budget(
                    transport_cost_lkr=transport_lkr,
                    accommodation_cost_lkr=None,
                    food_cost_lkr=float(food_res["total_food_budget_lkr"]),
                    daily_food_lkr=float(food_res["daily_food_budget_lkr"]),
                    refundable_deposit_lkr=dep_lkr,
                    max_budget_lkr=session.get("max_budget_lkr"),
                    days=days_cnt,
                    guests=pax_cnt,
                    transport_is_estimated=transport_has_estimated,
                    extra_unverified_items=extra_unverified,
                )
                itinerary["accommodation_recommendations"] = accom_res
                itinerary["food_estimate"] = food_res
                itinerary["complete_trip_budget"] = complete_budget

                accom_names = ", ".join(p["name"] for p in (accom_res.get("properties") or [])[:3]) or "Check external booking links"
                rest_names = ", ".join(r["name"] for r in (food_res.get("restaurants") or [])[:3]) or "Local eateries"
                ret_obj = (return_opt_res or {}).get("recommended_route") or {}
                ret_cost_val = float(ret_obj.get("total_cost_lkr") or rec_cost) if days_cnt > 1 else 0.0
                local_poi_fuel = round(max(0.0, transport_lkr - (rec_cost + ret_cost_val)), 2) if days_cnt > 1 else 0.0
                if days_cnt > 1 and local_poi_fuel >= 0.01:
                    transport_line = (
                        f"🚌 **Round-Trip Transport ({pax_cnt}p):** Outbound LKR {rec_cost:,.2f} + Local Sightseeing Fuel LKR {local_poi_fuel:,.2f} + Return LKR {ret_cost_val:,.2f} = **LKR {transport_lkr:,.2f}**\n"
                    )
                elif days_cnt > 1:
                    transport_line = (
                        f"🚌 **Round-Trip Transport ({pax_cnt}p):** Outbound LKR {rec_cost:,.2f} + Return LKR {ret_cost_val:,.2f} = **LKR {transport_lkr:,.2f}**\n"
                    )
                else:
                    transport_line = f"🚌 **Transport ({pax_cnt}p):** **LKR {transport_lkr:,.2f}**\n"

                known_v = float(complete_budget.get("known_costs_lkr") or 0.0)
                est_v = float(complete_budget.get("estimated_costs_lkr") or 0.0)
                tot_v = float(complete_budget.get("total_estimated_trip_cost_lkr") or 0.0)
                if known_v > 0 and est_v > 0:
                    tot_label = f"Known + Estimated Trip Total (Transport + Food)"
                elif known_v == 0:
                    tot_label = f"Estimated Trip Total (Transport + Food)"
                else:
                    tot_label = f"Known Trip Total (Transport)"
                budget_warn_txt = ""
                if complete_budget.get("budget_exceeded") and complete_budget.get("max_budget_lkr") is not None:
                    over_amt = abs(float(complete_budget.get("budget_remaining_lkr") or 0.0))
                    budget_warn_txt = f" ⚠️ **Exceeds LKR {float(complete_budget['max_budget_lkr']):,.0f} budget by LKR {over_amt:,.2f}!**"

                formatted_msg += (
                    f"\n\n🏨 **Accommodation Nearby ({dest_name}):** {accom_names} *(Live room rates unavailable — B2B APIs BLOCKED_BY_API_ACCESS; external links provided)*\n"
                    f"{transport_line}"
                    f"🍽️ **Estimated Food Budget ({days_cnt}d × {pax_cnt}p):** **LKR {food_res['total_food_budget_lkr']:,.0f}** (LKR {food_res['daily_food_budget_lkr']:,.0f}/day • Nearby: {rest_names})\n"
                    f"💳 **{tot_label}:** **LKR {tot_v:,.2f}** *(Known: LKR {known_v:,.2f} • Estimated: LKR {est_v:,.2f}; excludes unverified accommodation rate & parking/tolls; refundable deposit LKR {dep_lkr:,.0f} separate)*{budget_warn_txt}"
                )
            except Exception as exc:
                logger.warning(f"Accommodation/food enrichment skipped: {exc}")
        session["history"].append({"sender": "bot", "text": formatted_msg})

        turn["bot_message"] = formatted_msg
        turn["is_completed"] = True
        turn["optimization_result"] = opt_res
        turn["itinerary"] = itinerary
        turn["map_links"] = map_links
        turn["route_risk_profile"] = (opt_res.get("recommended_route") or {}).get("route_risk_profile")
        turn["quick_replies"] = [
            "Show scenic route",
            "What's the risk?",
            "Return journey",
            "Switch to Safest",
            "Plan New Trip",
        ]
        return turn

    @staticmethod
    def _merge_route_steps(segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Collapses consecutive hops sharing the same mode and service line while preserving exact 2-decimal fares."""
        steps: List[Dict[str, Any]] = []
        for seg in segments:
            mode = str(seg.get("mode") or "road").lower()
            raw_lbl = str(seg.get("label") or mode.upper()).strip()
            service_key = raw_lbl.split(" (via ")[0].strip()
            from_n = str(seg.get("from_name") or seg.get("from_node") or "Start")
            to_n = str(seg.get("to_name") or seg.get("to_node") or "End")
            dist_v = float(seg.get("distance_km") or 0.0)
            time_v = float(seg["travel_time_min"]) if seg.get("travel_time_min") is not None else None
            cost_v = float(seg["cost_lkr"]) if seg.get("cost_lkr") is not None else None
            risk_v = float(seg["segment_risk"]) if seg.get("segment_risk") is not None else None
            dq_v = str(seg.get("travel_time_data_quality") or "ESTIMATED")

            can_merge = (
                bool(steps)
                and steps[-1]["mode"] == mode
                and mode in ("rail", "car", "road", "bike", "walking")
                and steps[-1]["_service_key"] == service_key
            )
            if can_merge:
                prev = steps[-1]
                prev["to_location"] = to_n
                if to_n not in prev["stops"]:
                    prev["stops"].append(to_n)
                prev["distance_km"] = round(prev["distance_km"] + dist_v, 2)
                if time_v is not None:
                    prev["travel_time_min"] = round((prev["travel_time_min"] or 0.0) + time_v, 1)
                if cost_v is not None:
                    prev["cost_lkr"] = round((prev["cost_lkr"] or 0.0) + cost_v, 2)
                if risk_v is not None:
                    prev["segment_risk"] = round(max(prev["segment_risk"] or 0.0, risk_v), 1)
                prev["hop_count"] += 1
            else:
                steps.append({
                    "step_number": len(steps) + 1,
                    "mode": mode,
                    "from_location": from_n,
                    "to_location": to_n,
                    "service_label": raw_lbl,
                    "_service_key": service_key,
                    "stops": [from_n] if from_n == to_n else [from_n, to_n],
                    "distance_km": round(dist_v, 2),
                    "travel_time_min": round(time_v, 1) if time_v is not None else None,
                    "cost_lkr": round(cost_v, 2) if cost_v is not None else None,
                    "segment_risk": round(risk_v, 1) if risk_v is not None else None,
                    "data_quality": dq_v,
                    "hop_count": 1,
                })

        for idx, st in enumerate(steps, start=1):
            st["step_number"] = idx
            st.pop("_service_key", None)
        return steps

    @staticmethod
    def build_itinerary_and_reply(
        session: Dict[str, Any],
        opt_res: Dict[str, Any],
        return_route_opt: Optional[Dict[str, Any]] = None,
    ) -> Tuple[str, Optional[Dict[str, Any]], Optional[Dict[str, str]]]:
        """
        Builds structured step-by-step Travel Itinerary + clickable Map Links + strictly
        factual summary from BestRouteSelector output. Never fabricates risk scores,
        fares, or unavailable live feeds.
        """
        status = opt_res.get("status", "OPTIMAL")
        origin = session.get("origin") or (opt_res.get("origin") or {}).get("name") or "Origin"
        dest = session.get("destination") or (opt_res.get("destination") or {}).get("name") or "Destination"
        pref = opt_res.get("optimization_preference", session.get("optimization_preference", "best_balanced"))

        if status == "NO_FEASIBLE_ROUTE" or not opt_res.get("recommended_route"):
            diag = opt_res.get("feasibility_diagnostics") or {}
            suggs = diag.get("suggestions") or []
            reasons = diag.get("failed_constraint_summary") or diag.get("rejection_reasons") or {}
            total_chk = diag.get("total_evaluated", diag.get("total_candidates_evaluated", 0))
            reason_txt = ", ".join(f"{k} ({v})" for k, v in reasons.items()) if reasons else "constraints could not be met"
            sugg_txt = "\n".join(f"• {s}" for s in suggs) if suggs else "• Try relaxing budget, duration, transfers, or allowed modes."
            msg = (
                f"⚠️ **No Feasible Route Found for {origin} → {dest}**\n\n"
                f"Checked {total_chk} candidate routes under your hard constraints ({reason_txt}).\n\n"
                f"**Suggestions:**\n{sugg_txt}"
            )
            return msg, None, None

        rec = opt_res["recommended_route"]
        segments = rec.get("segments") or []
        steps = RouteChatbotService._merge_route_steps(segments)

        trip_days = session.get("trip_days")
        daily_hrs = session.get("daily_travel_hours")
        day_by_day_plan: List[Dict[str, Any]] = []
        if trip_days and trip_days >= 1:
            from app.services.scenic_service import scenic_service
            from app.services.spatial import haversine_km

            orig_obj = opt_res.get("origin") or {}
            dest_obj = opt_res.get("destination") or {}
            o_pt = session.get("origin_coord") or (orig_obj.get("lat"), orig_obj.get("lon"))
            d_pt = session.get("destination_coord") or (dest_obj.get("lat"), dest_obj.get("lon"))
            daily_cap_min = (float(daily_hrs) * 60.0) if daily_hrs else 360.0
            rec_coords = rec.get("coordinates") or (
                [[float(o_pt[0]), float(o_pt[1])], [float(d_pt[0]), float(d_pt[1])]]
                if (o_pt[0] is not None and d_pt[0] is not None) else []
            )
            rec_dist_km = float(rec.get("distance_km") or 0.0)
            rec_time_min = float(rec.get("travel_time_min") or 0.0)
            rec_cost_lkr = float(rec.get("total_cost_lkr") or 0.0)

            # Verified POIs near destination (deduplicated, ordered by proximity)
            dest_pois: List[Dict[str, Any]] = []
            if d_pt[0] is not None and d_pt[1] is not None:
                seen_names = set()
                near = []
                for p in scenic_service.places:
                    nm = str(p.get("name") or "").strip()
                    if not nm or nm.lower() in seen_names:
                        continue
                    dk = haversine_km(float(d_pt[0]), float(d_pt[1]), p["latitude"], p["longitude"])
                    if 0.3 <= dk <= 20.0:
                        seen_names.add(nm.lower())
                        near.append((dk, p))
                near.sort(key=lambda x: x[0])
                dest_pois = [x[1] for x in near[:8]]

            rec_modes_list = [str(m).lower() for m in (rec.get("modes") or [])]
            uses_car_route = "car" in rec_modes_list
            poi_idx = 0
            for d in range(1, int(trip_days) + 1):
                day_stops: List[Dict[str, Any]] = []
                day_coords: List[List[float]] = []
                d_dist = 0.0
                d_drive_min = 0.0
                d_fuel = 0.0

                if d == 1:
                    d_dist = rec_dist_km
                    d_drive_min = rec_time_min
                    d_fuel = rec_cost_lkr
                    day_coords = [list(c) for c in rec_coords]
                    day_stops.append({
                        "name": f"{origin} → {dest} ({' + '.join(m.upper() for m in rec_modes_list) or 'TRANSIT'})",
                        "category": "Primary Route",
                        "latitude": d_pt[0],
                        "longitude": d_pt[1],
                        "leg_distance_km": round(rec_dist_km, 2),
                        "leg_drive_min": round(rec_time_min, 1),
                        "opening_hours": "24h corridor",
                    })
                    if poi_idx < len(dest_pois) and d_pt[0] is not None:
                        p = dest_pois[poi_idx]
                        p_dist = haversine_km(float(d_pt[0]), float(d_pt[1]), p["latitude"], p["longitude"]) * 1.35 * 2.0
                        p_min = (p_dist / 30.0) * 60.0
                        if d_drive_min + p_min <= daily_cap_min:
                            poi_idx += 1
                            d_dist += p_dist
                            d_drive_min += p_min
                            if uses_car_route:
                                d_fuel += (p_dist / 15.0) * 394.0
                            day_coords.extend([[p["latitude"], p["longitude"]], [float(d_pt[0]), float(d_pt[1])]])
                            day_stops.append({
                                "name": p["name"],
                                "category": p["category"],
                                "latitude": p["latitude"],
                                "longitude": p["longitude"],
                                "leg_distance_km": round(p_dist, 2),
                                "leg_drive_min": round(p_min, 1),
                                "opening_hours": "Not verified in dataset",
                            })
                else:
                    cur_lat = float(d_pt[0]) if d_pt[0] is not None else 6.973974
                    cur_lon = float(d_pt[1]) if d_pt[1] is not None else 80.766986
                    day_coords.append([cur_lat, cur_lon])
                    max_pois = 3 if d < int(trip_days) else 1
                    taken = 0
                    while poi_idx < len(dest_pois) and taken < max_pois:
                        p = dest_pois[poi_idx]
                        leg_km = haversine_km(cur_lat, cur_lon, p["latitude"], p["longitude"]) * 1.35
                        leg_min = (leg_km / 30.0) * 60.0
                        ret_km = (haversine_km(p["latitude"], p["longitude"], float(o_pt[0]), float(o_pt[1])) * 1.35) if (d == int(trip_days) and o_pt[0] is not None) else (haversine_km(p["latitude"], p["longitude"], float(d_pt[0]), float(d_pt[1])) * 1.35)
                        ret_min = (ret_km / 30.0) * 60.0
                        if d_drive_min + leg_min + ret_min > daily_cap_min:
                            break
                        poi_idx += 1
                        taken += 1
                        d_dist += leg_km
                        d_drive_min += leg_min
                        if uses_car_route:
                            d_fuel += (leg_km / 15.0) * 394.0
                        cur_lat, cur_lon = p["latitude"], p["longitude"]
                        day_coords.append([cur_lat, cur_lon])
                        day_stops.append({
                            "name": p["name"],
                            "category": p["category"],
                            "latitude": p["latitude"],
                            "longitude": p["longitude"],
                            "leg_distance_km": round(leg_km, 2),
                            "leg_drive_min": round(leg_min, 1),
                            "opening_hours": "Not verified in dataset",
                        })
                    if d == int(trip_days) and o_pt[0] is not None:
                        ret_rec = (return_route_opt or {}).get("recommended_route")
                        if ret_rec:
                            ret_km = float(ret_rec.get("distance_km") or rec_dist_km)
                            ret_min = float(ret_rec.get("travel_time_min") or rec_time_min)
                            ret_cost_val = float(ret_rec.get("total_cost_lkr") or 0.0)
                            ret_modes_lbl = " + ".join(str(m).upper() for m in (ret_rec.get("modes") or [])) or "TRANSIT"
                            ret_coords_list = ret_rec.get("coordinates") or [[float(o_pt[0]), float(o_pt[1])]]
                        else:
                            ret_km = rec_dist_km if not uses_car_route else haversine_km(cur_lat, cur_lon, float(o_pt[0]), float(o_pt[1])) * 1.35
                            ret_min = rec_time_min if not uses_car_route else (ret_km / 30.0) * 60.0
                            ret_cost_val = (ret_km / 15.0) * 394.0 if uses_car_route else rec_cost_lkr
                            ret_modes_lbl = "CAR" if uses_car_route else "TRANSIT"
                            ret_coords_list = [[float(o_pt[0]), float(o_pt[1])]]
                        d_dist += ret_km
                        d_drive_min += ret_min
                        d_fuel += ret_cost_val
                        day_coords.extend([list(c) for c in ret_coords_list] if ret_rec else [[float(o_pt[0]), float(o_pt[1])]])
                        day_stops.append({
                            "name": f"Return journey to {origin} ({ret_modes_lbl})",
                            "category": "Return Route",
                            "latitude": o_pt[0],
                            "longitude": o_pt[1],
                            "leg_distance_km": round(ret_km, 2),
                            "leg_drive_min": round(ret_min, 1),
                            "fare_lkr": round(ret_cost_val, 2),
                            "opening_hours": "24h corridor",
                        })
                    elif d_pt[0] is not None and (cur_lat != float(d_pt[0]) or cur_lon != float(d_pt[1])):
                        back_km = haversine_km(cur_lat, cur_lon, float(d_pt[0]), float(d_pt[1])) * 1.35
                        back_min = (back_km / 30.0) * 60.0
                        d_dist += back_km
                        d_drive_min += back_min
                        if uses_car_route:
                            d_fuel += (back_km / 15.0) * 394.0
                        day_coords.append([float(d_pt[0]), float(d_pt[1])])
                        day_stops.append({
                            "name": f"Return to {dest} base",
                            "category": "Local Connecting Leg",
                            "latitude": d_pt[0],
                            "longitude": d_pt[1],
                            "leg_distance_km": round(back_km, 2),
                            "leg_drive_min": round(back_min, 1),
                            "opening_hours": "24h local road",
                        })

                stop_names = ", ".join(s["name"] for s in day_stops) if day_stops else f"Local stay in {dest}"
                pax_n = int(session.get("num_travellers") or 1)
                est_daily_food = 2150.0 * pax_n
                overnight_note = (
                    f"Overnight in {dest} ({pax_n} guest{'s' if pax_n > 1 else ''} — room rate unverified; check external booking links)"
                    if d < int(trip_days)
                    else f"Trip concludes at {origin} (no overnight stay needed)"
                )
                day_date = None
                if d == 1:
                    day_date = session.get("travel_date")
                elif d == int(trip_days) and session.get("return_date"):
                    day_date = session.get("return_date")
                elif session.get("travel_date"):
                    try:
                        from datetime import date as _dt_date, timedelta as _td
                        day_date = (_dt_date.fromisoformat(str(session["travel_date"])[:10]) + _td(days=d - 1)).isoformat()
                    except ValueError:
                        day_date = None
                day_by_day_plan.append({
                    "day": d,
                    "date": day_date,
                    "distance_km": round(d_dist, 2),
                    "travel_time_min": round(d_drive_min, 1),
                    "within_daily_limit": d_drive_min <= daily_cap_min,
                    "daily_fuel_lkr": round(d_fuel, 2),
                    "daily_transport_lkr": round(d_fuel, 2),
                    "daily_food_lkr": round(est_daily_food, 2),
                    "daily_total_known_est_lkr": round(d_fuel + est_daily_food, 2),
                    "overnight_stay": overnight_note,
                    "stops": day_stops,
                    "day_coordinates": day_coords,
                    "summary": f"{stop_names} ({round(d_dist, 1)} km, {round(d_drive_min)} min, ~LKR {round(d_fuel + est_daily_food)} known/est.)",
                })

        ret_rec_full = (return_route_opt or {}).get("recommended_route")
        return_summary = None
        if ret_rec_full:
            ret_segs = ret_rec_full.get("segments") or []
            ret_steps = RouteChatbotService._merge_route_steps(ret_segs)
            return_summary = {
                "origin": dest,
                "destination": origin,
                "travel_date": session.get("return_date"),
                "route_id": ret_rec_full.get("route_id"),
                "route_name": ret_rec_full.get("route_name"),
                "route_algorithm": ret_rec_full.get("route_algorithm") or ret_rec_full.get("source_algorithm"),
                "modes": ret_rec_full.get("modes"),
                "distance_km": ret_rec_full.get("distance_km"),
                "travel_time_formatted": ret_rec_full.get("travel_time_formatted"),
                "total_cost_lkr": ret_rec_full.get("total_cost_lkr"),
                "route_risk": ret_rec_full.get("route_risk"),
                "safety_score": ret_rec_full.get("safety_score"),
                "data_coverage_pct": ret_rec_full.get("data_coverage_pct"),
                "missing_data_pct": ret_rec_full.get("missing_data_pct"),
                "risk_confidence": ret_rec_full.get("risk_confidence"),
                "transfers": ret_rec_full.get("transfers", 0),
                "fare_source": (ret_rec_full.get("data_quality") or {}).get("cost_status"),
                "return_mode_policy": session.get("return_mode_policy", "auto"),
                "return_mode_fallback_note": session.get("return_mode_fallback_note"),
                "coordinates_count": len(ret_rec_full.get("coordinates") or []),
                "steps": ret_steps,
                "segments": [
                    {
                        "from_node": s.get("from_node"),
                        "to_node": s.get("to_node"),
                        "from_name": s.get("from_name"),
                        "to_name": s.get("to_name"),
                        "mode": s.get("mode"),
                        "distance_km": s.get("distance_km"),
                        "travel_time_min": s.get("travel_time_min"),
                        "cost_lkr": s.get("cost_lkr"),
                        "segment_risk": s.get("segment_risk"),
                        "travel_time_data_quality": s.get("travel_time_data_quality"),
                    }
                    for s in ret_segs
                ],
            }

        itinerary = {
            "title": f"{origin} to {dest} — {rec.get('route_name')}",
            "origin": origin,
            "destination": dest,
            "travel_date": session.get("travel_date"),
            "return_date": session.get("return_date"),
            "trip_days": trip_days,
            "daily_travel_hours": daily_hrs,
            "num_travellers": int(session.get("num_travellers") or 1),
            "optimization_preference": pref,
            "total_distance_km": rec.get("distance_km"),
            "total_time_formatted": rec.get("travel_time_formatted") or f"{rec.get('travel_time_min')} min",
            "total_cost_lkr": rec.get("total_cost_lkr"),
            "route_risk": rec.get("route_risk"),
            "safety_score": rec.get("safety_score"),
            "transfers": rec.get("transfers", 0),
            "steps": steps,
            "day_by_day_plan": day_by_day_plan,
            "return_summary": return_summary,
        }

        # Build Map Links from exact coordinates + query params
        orig_obj = opt_res.get("origin") or {}
        dest_obj = opt_res.get("destination") or {}
        o_coord = session.get("origin_coord") or (orig_obj.get("lat"), orig_obj.get("lon"))
        d_coord = session.get("destination_coord") or (dest_obj.get("lat"), dest_obj.get("lon"))

        allowed_modes = session.get("allowed_modes") or ALL_MODES
        modes_csv = ",".join(allowed_modes)
        query_parts = [
            "view=map",
            f"origin={quote(str(origin))}",
            f"destination={quote(str(dest))}",
            f"pref={quote(str(pref))}",
            f"modes={quote(modes_csv)}",
            f"travellers={int(session.get('num_travellers') or 1)}",
        ]
        if session.get("max_budget_lkr") is not None:
            query_parts.append(f"budget={session['max_budget_lkr']}")
        if session.get("travel_date"):
            query_parts.append(f"date={quote(str(session['travel_date']))}")
        if session.get("return_date"):
            query_parts.append(f"return_date={quote(str(session['return_date']))}")
        interactive_map_path = "/?" + "&".join(query_parts)

        import os
        public_base = os.getenv("PUBLIC_BASE_URL", "").rstrip("/")
        map_links: Dict[str, str] = {
            "interactive_map_path": interactive_map_path,
            "interactive_map_url": f"{public_base}{interactive_map_path}" if public_base else interactive_map_path,
        }
        if o_coord and d_coord and o_coord[0] is not None and d_coord[0] is not None:
            lat1, lon1 = float(o_coord[0]), float(o_coord[1])
            lat2, lon2 = float(d_coord[0]), float(d_coord[1])
            rec_modes = [str(m).lower() for m in (rec.get("modes") or [])]
            g_mode = "transit" if any(m in ("rail", "bus") for m in rec_modes) else ("walking" if rec_modes == ["walking"] else "driving")
            map_links["google_maps_url"] = (
                f"https://www.google.com/maps/dir/?api=1&origin={lat1:.5f},{lon1:.5f}"
                f"&destination={lat2:.5f},{lon2:.5f}&travelmode={g_mode}"
            )
            map_links["openstreetmap_url"] = (
                f"https://www.openstreetmap.org/directions?route={lat1:.5f}%2C{lon1:.5f}%3B{lat2:.5f}%2C{lon2:.5f}"
            )

        reply = RouteChatbotService.format_optimization_reply(
            session, opt_res, itinerary=itinerary, map_links=map_links
        )
        return reply, itinerary, map_links

    @staticmethod
    def format_optimization_reply(
        session: Dict[str, Any],
        opt_res: Dict[str, Any],
        itinerary: Optional[Dict[str, Any]] = None,
        map_links: Optional[Dict[str, str]] = None,
    ) -> str:
        """
        Builds a strictly factual summary + full itinerary + map links from BestRouteSelector output.
        Never fabricates risk scores, fares, or unavailable live feeds.
        """
        status = opt_res.get("status", "OPTIMAL")
        origin = session.get("origin")
        dest = session.get("destination")
        pref = opt_res.get("optimization_preference", session.get("optimization_preference", "best_balanced"))

        if status == "NO_FEASIBLE_ROUTE" or not opt_res.get("recommended_route"):
            diag = opt_res.get("feasibility_diagnostics") or {}
            suggs = diag.get("suggestions") or []
            reasons = diag.get("failed_constraint_summary") or diag.get("rejection_reasons") or {}
            total_chk = diag.get("total_evaluated", diag.get("total_candidates_evaluated", 0))
            reason_txt = ", ".join(f"{k} ({v})" for k, v in reasons.items()) if reasons else "constraints could not be met"
            sugg_txt = "\n".join(f"• {s}" for s in suggs) if suggs else "• Try relaxing budget, duration, transfers, or allowed modes."
            return (
                f"⚠️ **No Feasible Route Found for {origin} → {dest}**\n\n"
                f"Checked {total_chk} candidate routes under your hard constraints ({reason_txt}).\n\n"
                f"**Suggestions:**\n{sugg_txt}"
            )

        rec = opt_res["recommended_route"]
        modes = " + ".join(m.upper() for m in (rec.get("modes") or [])) or "MULTIMODAL"
        dist = rec.get("distance_km")
        dur_fmt = rec.get("travel_time_formatted") or f"{rec.get('travel_time_min')} min"
        cost = rec.get("total_cost_lkr")
        cost_str = f"LKR {float(cost):,.2f}" if cost is not None else "Unavailable"
        risk = rec.get("route_risk")
        risk_str = f"{float(risk):.1f}/100" if risk is not None else "Unavailable"
        safety = rec.get("safety_score")
        safety_str = f"{float(safety):.1f}%" if safety is not None else "Withheld (<50% coverage)"
        cov = rec.get("data_coverage_pct")
        conf = rec.get("risk_confidence", "UNKNOWN")
        trf = rec.get("transfers", 0)
        expl = rec.get("explanation", "")
        ranked = opt_res.get("ranked_routes") or []
        pareto_n = len(opt_res.get("pareto_front_ids") or [])

        mode_emoji = {
            "rail": "🚆",
            "bus": "🚌",
            "car": "🚗",
            "road": "🛣️",
            "bike": "🚲",
            "walking": "🚶",
            "transfer": "🔄",
        }
        pax_cnt = int(session.get("num_travellers") or 1)
        def _format_step_lines(step_list: List[Dict[str, Any]]) -> List[str]:
            lines: List[str] = []
            for st in step_list:
                em = mode_emoji.get(st["mode"], "📍")
                t_str = f"{st['travel_time_min']:.0f} min" if st.get("travel_time_min") is not None else "Time N/A"
                if st.get("cost_lkr") is not None:
                    c_val = float(st["cost_lkr"])
                    if pax_cnt > 1 and c_val > 0 and st["mode"] in ("rail", "bus"):
                        c_str = f"LKR {c_val:,.2f}/pax"
                    elif pax_cnt > 1 and c_val > 0 and st["mode"] in ("car", "bike"):
                        c_str = f"LKR {c_val:,.2f} (vehicle)"
                    else:
                        c_str = f"LKR {c_val:,.2f}"
                else:
                    c_str = "Cost N/A"
                if st.get("segment_risk") is not None:
                    r_str = (
                        f"Point Risk {st['segment_risk']:.1f}/100"
                        if float(st.get("distance_km") or 0.0) == 0.0
                        else f"Risk {st['segment_risk']:.1f}/100"
                    )
                else:
                    r_str = "Risk N/A"
                stops_note = f" ({len(st['stops'])} stops)" if len(st.get("stops", [])) > 2 else ""
                if st["mode"] == "walking" and float(st.get("distance_km") or 0.0) == 0.0:
                    dist_time_str = "Access distance unmodelled (collocated stop coordinates)"
                else:
                    dist_time_str = f"{st['distance_km']} km • {t_str}"
                lines.append(
                    f"{st['step_number']}. {em} **{st['mode'].upper()}**: {st['from_location']} → {st['to_location']}{stops_note} "
                    f"— {dist_time_str} • {c_str} • {r_str} [{st['data_quality']}]"
                )
            return lines

        itin_lines = _format_step_lines((itinerary or {}).get("steps", []))
        if itin_lines and cost is not None:
            steps_list = (itinerary or {}).get("steps", [])
            transit_terms = [
                f"LKR {float(st['cost_lkr']):,.2f}"
                for st in steps_list
                if float(st.get("cost_lkr") or 0.0) > 0 and st.get("mode") in ("rail", "bus")
            ]
            vehicle_terms = [
                f"LKR {float(st['cost_lkr']):,.2f}"
                for st in steps_list
                if float(st.get("cost_lkr") or 0.0) > 0 and st.get("mode") in ("car", "bike")
            ]
            transit_per_pax = round(sum(float(st.get("cost_lkr") or 0.0) for st in steps_list if st.get("mode") in ("rail", "bus")), 2)
            vehicle_sum = round(sum(float(st.get("cost_lkr") or 0.0) for st in steps_list if st.get("mode") in ("car", "bike")), 2)
            if transit_terms and not vehicle_terms and pax_cnt > 1:
                itin_lines.append(f"• **Outbound Fare Reconciliation:** {' + '.join(transit_terms)} = **LKR {transit_per_pax:,.2f}/traveller** × {pax_cnt} = **LKR {float(cost):,.2f}**")
            elif vehicle_terms and not transit_terms:
                itin_lines.append(f"• **Outbound Cost Reconciliation (Vehicle-Level):** {' + '.join(vehicle_terms)} = **LKR {vehicle_sum:,.2f}** *(shared vehicle estimate for {pax_cnt} traveller{'s' if pax_cnt > 1 else ''}, not multiplied per person)*")
            elif transit_terms and vehicle_terms:
                itin_lines.append(
                    f"• **Outbound Cost Reconciliation:** Transit {' + '.join(transit_terms)} (**LKR {transit_per_pax:,.2f}/pax** × {pax_cnt}) + Vehicle {' + '.join(vehicle_terms)} (**LKR {vehicle_sum:,.2f}**) = **LKR {float(cost):,.2f}**"
                )
        itin_block = ("\n\n**Step-by-Step Travel Itinerary (Outbound):**\n" + "\n".join(itin_lines)) if itin_lines else ""

        ret_sum = (itinerary or {}).get("return_summary") or {}
        ret_steps = ret_sum.get("steps") or []
        if ret_steps:
            ret_lines = _format_step_lines(ret_steps)
            ret_date_txt = f" • Date: {ret_sum['travel_date']}" if ret_sum.get("travel_date") else ""
            ret_modes_txt = " + ".join(str(m).upper() for m in (ret_sum.get("modes") or [])) or "MULTIMODAL"
            ret_cost_v = ret_sum.get("total_cost_lkr")
            ret_risk_v = ret_sum.get("route_risk")
            ret_trf = ret_sum.get("transfers", 0)
            ret_hdr = (
                f"**Step-by-Step Return Itinerary ({dest} → {origin}{ret_date_txt}):**\n"
                f"• **Return Option:** {ret_sum.get('route_name', 'Return Route')} (`{ret_modes_txt}`) — "
                f"{ret_sum.get('distance_km')} km • {ret_sum.get('travel_time_formatted')} ({ret_trf} transfer{'s' if ret_trf != 1 else ''}) • "
                f"LKR {float(ret_cost_v):,.2f} ({pax_cnt}p) • Risk {float(ret_risk_v):.1f}/100"
                if (ret_cost_v is not None and ret_risk_v is not None)
                else f"**Step-by-Step Return Itinerary ({dest} → {origin}{ret_date_txt}):**"
            )
            itin_block += "\n\n" + ret_hdr + "\n" + "\n".join(ret_lines)

        links_lines = []
        if map_links:
            if map_links.get("interactive_map_url"):
                links_lines.append(f"• Interactive Geo-Risk Route Map: {map_links['interactive_map_url']}")
            if map_links.get("google_maps_url"):
                links_lines.append(f"• Google Maps Directions: {map_links['google_maps_url']}")
            if map_links.get("openstreetmap_url"):
                links_lines.append(f"• OpenStreetMap Route: {map_links['openstreetmap_url']}")
        links_block = ("\n\n**Route Map Links:**\n" + "\n".join(links_lines)) if links_lines else ""

        alts_lines = []
        for cand in ranked[:3]:
            if cand.get("route_id") == rec.get("route_id"):
                continue
            cm = " + ".join(m.upper() for m in (cand.get("modes") or []))
            cc = f"LKR {float(cand['total_cost_lkr']):,.0f}" if cand.get("total_cost_lkr") is not None else "N/A"
            cr = f"{float(cand['route_risk']):.1f}/100" if cand.get("route_risk") is not None else "N/A"
            alts_lines.append(
                f"• #{cand.get('rank')} **{cand.get('route_name')}** ({cm}): "
                f"{cand.get('distance_km')} km, {cand.get('travel_time_formatted')}, {cc}, Risk {cr}"
            )
        alts_block = ("\n\n**Other Pareto / Ranked Alternatives:**\n" + "\n".join(alts_lines)) if alts_lines else ""

        flood_lvl = rec.get("flood_warning_level", "UNKNOWN")
        flood_risk = rec.get("max_flood_risk")
        flood_srcs = ", ".join(rec.get("flood_sources") or []) or "Not reached"
        rr_prof = rec.get("route_risk_profile") or {}
        if rr_prof:
            ls_info = rr_prof.get("landslide") or {}
            fl_info = rr_prof.get("flood") or {}
            wx_info = rr_prof.get("weather") or {}
            ow_info = rr_prof.get("official_warnings") or {}
            ls_where = f" (near {', '.join(ls_info['affected_places'][:3])})" if ls_info.get("affected_places") else ""
            fl_where = f" (near {', '.join(fl_info['affected_places'][:3])})" if fl_info.get("affected_places") else ""
            wx_where = f" (near {', '.join(wx_info['affected_places'][:3])})" if wx_info.get("affected_places") else ""
            ls_w_st = ls_info.get("official_warning_status", "WARNING_STATUS_UNKNOWN")
            fl_w_st = fl_info.get("official_warning_status", "WARNING_STATUS_UNKNOWN")
            wx_w_st = wx_info.get("official_warning_status", "WARNING_STATUS_UNKNOWN")
            active_bl = ow_info.get("active_warnings") or []
            bulletin_line = ""
            if active_bl:
                bl_strs = [f"`{b.get('severity_level', '')}` {b.get('headline', '')}" for b in active_bl[:3]]
                bulletin_line = f"\n• 📢 **Active Official Bulletins (This Route):** {'; '.join(bl_strs)}"
            corridor_d = ", ".join(ow_info.get("corridor_districts") or [])
            dist_note = f" [{corridor_d}]" if corridor_d else ""
            miss_pct = rec.get("missing_data_pct") if rec.get("missing_data_pct") is not None else round(100.0 - float(cov or 0.0), 1)
            wx_score_v = wx_info.get("score_0_100")
            wx_avail = wx_info.get("weather_forecast_available", wx_score_v is not None)
            wx_tdate = wx_info.get("travel_date")
            wx_basis_note = ""
            if not wx_avail or wx_score_v is None:
                wx_score_txt = (
                    f"Forecast Unavailable for {wx_tdate or 'requested date'} (outside forecast horizon — NOT assumed zero risk)"
                )
            else:
                wx_prov = wx_info.get("provider")
                prov_tag = f", Provider: `{wx_prov}`" if wx_prov and wx_prov != "UNAVAILABLE" else ""
                wx_vis_note = f" — {wx_info['visibility_disclosure']}" if wx_info.get("visibility_disclosure") else ""
                wx_score_txt = f"Numerical Score **{wx_score_v}/100** (Peak {wx_info.get('peak_segment_score', 0)}/100{prov_tag}"
                wx_basis_note = f"{wx_vis_note}"
            if wx_w_st == "ACTIVE_WARNING" and (wx_score_v is None or float(wx_score_v or 0.0) == 0.0):
                wx_valid_td = wx_info.get("valid_for_travel_date", False)
                if not wx_valid_td and wx_tdate:
                    wx_basis_note = f" — Current live bulletin separate from {wx_tdate} travel date"
            def _exp_tag(info_d: Dict[str, Any]) -> str:
                b_st = str(info_d.get("bulletin_state") or "").upper()
                is_exp_flag = bool(info_d.get("latest_bulletin_is_expired")) or b_st == "EXPIRED"
                if is_exp_flag:
                    exp_h = info_d.get("expired_hours_ago")
                    if exp_h is None and isinstance(info_d.get("latest_bulletin_info"), dict):
                        exp_h = info_d["latest_bulletin_info"].get("expired_hours_ago")
                    return f" [latest bulletin EXPIRED {float(exp_h):.0f}h ago]" if exp_h is not None else " [latest bulletin EXPIRED]"
                if b_st == "UNAVAILABLE":
                    return " [feed UNAVAILABLE — does not confirm safety]"
                return ""

            ls_exp_tag = _exp_tag(ls_info)
            fl_exp_tag = _exp_tag(fl_info)
            wx_exp_tag = _exp_tag(wx_info)
            future_horizon_disc = ow_info.get("future_date_applicability_disclosure")
            future_warn_line = (
                f"\n• ⏳ **Official Warning Horizon:** {future_horizon_disc}"
                if future_horizon_disc else ""
            )

            fl_score_v = fl_info.get("score_0_100")
            fl_peak_v = fl_info.get("peak_segment_score")
            fl_lvl_disp = fl_info.get("warning_level", flood_lvl)
            fl_tstate = str(fl_info.get("telemetry_state") or "").upper()
            fl_cov_v = fl_info.get("flood_coverage_pct")
            fl_avail = fl_info.get(
                "flood_data_available",
                fl_score_v is not None and str(fl_lvl_disp or "UNKNOWN") != "UNKNOWN",
            )
            fl_srcs_disp = fl_info.get("sources_display") or (
                ", ".join(fl_info.get("sources") or []) or flood_srcs
            )

            if fl_info.get("has_risk"):
                fl_badge = "⚠️ YES"
                if fl_avail and fl_score_v is not None:
                    fl_part_note = (
                        f" ({fl_cov_v}% assessed; {round(100.0 - float(fl_cov_v), 1)}% unavailable — NOT assumed safe)"
                        if (fl_cov_v is not None and float(fl_cov_v) < 99.9)
                        else ""
                    )
                    fl_line_body = (
                        f"Score **{fl_score_v}/100** (Peak {fl_peak_v}/100{fl_part_note}, "
                        f"Hydrology: `{fl_lvl_disp}`, Official DMC/Irrig: `{fl_w_st}`{fl_exp_tag}, Sources: {fl_srcs_disp})"
                    )
                else:
                    fl_line_body = (
                        f"**Official Flood Warning ACTIVE** (Hydrology `{fl_tstate or 'SOURCE_UNAVAILABLE'}` — NOT assumed zero risk; "
                        f"Official DMC/Irrig: `{fl_w_st}`{fl_exp_tag}, Sources: {fl_srcs_disp})"
                    )
            elif not fl_avail or fl_score_v is None:
                fl_badge = "❓ HYDROLOGY UNAVAILABLE"
                if fl_tstate == "SOURCE_TIMEOUT":
                    fl_reason = "Hydrology Timed Out (GloFAS/Flood Hub timed out — NOT assumed zero flood risk)"
                elif fl_tstate == "SOURCE_FAILED":
                    fl_reason = "Hydrology Source Failed (external flood feed error — NOT assumed zero flood risk)"
                elif fl_tstate == "INSUFFICIENT_DATA":
                    fl_reason = "Insufficient Hydrological Data (river discharge unavailable for corridor — NOT assumed zero flood risk)"
                else:
                    fl_reason = "Hydrology Unavailable (flood source not reached — NOT assumed zero flood risk)"
                fl_line_body = (
                    f"**{fl_reason}** • Hydrology: `{fl_lvl_disp}`, Official DMC/Irrig: `{fl_w_st}`{fl_exp_tag}, Sources: {fl_srcs_disp}"
                )
            elif fl_cov_v is not None and float(fl_cov_v) < 99.9:
                fl_badge = f"⚠️ PARTIAL HYDROLOGY ({fl_cov_v}% assessed)"
                fl_line_body = (
                    f"Score **{fl_score_v}/100** (Peak {fl_peak_v}/100 across {fl_cov_v}% assessed segments; "
                    f"{round(100.0 - float(fl_cov_v), 1)}% unavailable — NOT assumed zero flood risk; "
                    f"Hydrology: `{fl_lvl_disp}`, Official DMC/Irrig: `{fl_w_st}`{fl_exp_tag}, Sources: {fl_srcs_disp})"
                )
            elif fl_tstate == "ASSESSED_ZERO_RISK" or (float(fl_score_v) == 0.0 and str(fl_lvl_disp) == "NONE"):
                fl_badge = "✓ ASSESSED ZERO RISK"
                fl_line_body = (
                    f"Score **{fl_score_v}/100** (Peak {fl_peak_v}/100, Verified Normal Flow, "
                    f"Hydrology: `{fl_lvl_disp}`, Official DMC/Irrig: `{fl_w_st}`{fl_exp_tag}, Sources: {fl_srcs_disp})"
                )
            else:
                fl_badge = "✓ NO ACTIVE RISK"
                fl_line_body = (
                    f"Score **{fl_score_v}/100** (Peak {fl_peak_v}/100, "
                    f"Hydrology: `{fl_lvl_disp}`, Official DMC/Irrig: `{fl_w_st}`{fl_exp_tag}, Sources: {fl_srcs_disp})"
                )

            wx_line_body = (
                f"{wx_score_txt}, Official Met Dept: `{wx_w_st}`{wx_exp_tag}{wx_basis_note})"
                if (wx_avail and wx_score_v is not None)
                else f"**{wx_score_txt}** • Official Met Dept: `{wx_w_st}`{wx_exp_tag}{wx_basis_note}"
            )
            route_risk_block = (
                f"\n\n**Current Route Hazard & Safety Check (This Route Only{dist_note}):**\n"
                f"• 🌊 **Flood Risk & Warning:** {fl_badge}{fl_where} — {fl_line_body}\n"
                f"• ⛰️ **Landslide Risk & Warning:** {'⚠️ YES' if ls_info.get('has_risk') else '✓ NO ACTIVE RISK'}{ls_where} — Score **{ls_info.get('score_0_100', 0)}/100** (Peak {ls_info.get('peak_segment_score', 0)}/100, Official NBRO/DMC: `{ls_w_st}`{ls_exp_tag})\n"
                f"• 🌧️ **Weather Risk & Advisory:** {'⚠️ YES' if wx_info.get('has_risk') else ('❓ FORECAST UNAVAILABLE' if not wx_avail else '✓ NORMAL WEATHER')}{wx_where} — {wx_line_body}"
                f"{bulletin_line}{future_warn_line}\n"
                f"• 🛡️ **Total Route Risk & Safety:** Length-Weighted Risk **{risk_str}** • Safety Score **{safety_str}** • Assessed Coverage **{cov}% ({conf})** • **{miss_pct}% Unknown/Unavailable (NOT assumed safe)** *(Note: Weighted route risk averages all segments, whereas corridor/peak environmental risk reflects localized highland landslide exposure; 100% coverage does not guarantee absolute safety; DMC/Irrigation HTML flood bulletins are integrated while DMC CAP XML feed is NOT_INTEGRATED)*"
            )
        else:
            flood_line = (
                f"\n• **Flood Hazard Check:** **{flood_lvl}** (Peak Flood Risk {float(flood_risk):.1f}/100 • Sources: {flood_srcs})"
                if flood_risk is not None
                else f"\n• **Flood Hazard Check:** **HYDROLOGY UNAVAILABLE** (Sources: {flood_srcs} — NOT assumed zero flood risk)"
            )
            route_risk_block = (
                f"\n• **Geo Risk & Safety:** Risk **{risk_str}** • Safety **{safety_str}** • Coverage **{cov}% ({conf})**{flood_line}"
            )

        date_line = f" • Date: {session['travel_date']}" if session.get("travel_date") else ""
        trip_days = session.get("trip_days")
        daily_hrs = session.get("daily_travel_hours")
        trip_line = ""
        if trip_days:
            hrs_txt = f" ({daily_hrs:g} hrs/day limit)" if daily_hrs else ""
            trip_line = f"\n• **Trip Duration:** {trip_days} Day{'s' if trip_days != 1 else ''}{hrs_txt}"
        elif daily_hrs:
            trip_line = f"\n• **Daily Travel Limit:** {daily_hrs:g} hrs/day"
        walk_warn = rec.get("walking_warning")
        walk_warn_line = f"\n• 🚶 **Walking Advisory:** ⚠️ {walk_warn}" if walk_warn else ""
        return (
            f"🎯 **Best Recommended Route ({pref.replace('_', ' ').title()}): {origin} → {dest}{date_line}**\n\n"
            f"• **Selected Option:** {rec.get('route_name')} (`{modes}`)\n"
            f"• **Distance & Time:** {dist} km • {dur_fmt} ({trf} transfer{'s' if trf != 1 else ''}){trip_line}{walk_warn_line}\n"
            f"• **Estimated Cost:** {cost_str} (for {session.get('num_travellers', 1)} traveller{'s' if session.get('num_travellers', 1) > 1 else ''})\n"
            f"• **Evaluated Set:** {len(ranked)} feasible routes ({pareto_n} Pareto-optimal)"
            f"{route_risk_block}"
            f"{itin_block}"
            f"{links_block}\n\n"
            f"**Why This Route Won:**\n{expl}"
            f"{alts_block}"
        )

    # ------------------------------------------------------------------
    # Prompt Builders
    # ------------------------------------------------------------------
    def _response(
        self,
        session: Dict[str, Any],
        bot_message: str,
        step: str,
        quick_replies: List[str],
        ready: bool = False,
    ) -> Dict[str, Any]:
        return {
            "session_id": session["session_id"],
            "bot_message": bot_message,
            "current_step": step,
            "quick_replies": quick_replies,
            "collected_inputs": self._collected_summary(session),
            "is_completed": False,
            "ready_for_optimization": ready,
            "best_select_request": self.build_best_select_payload(session) if ready else None,
            "optimization_result": None,
            "itinerary": None,
            "map_links": None,
            "route_risk_profile": None,
        }

    def _prompt_origin(self, session: Dict[str, Any], greeting: bool = False, prefix: str = "") -> Dict[str, Any]:
        head = "Ayubowan! Welcome to **WANDARAYA Route Assistant**.\n\n" if greeting else (f"{prefix}\n\n" if prefix else "")
        msg = (
            f"{head}Tell me your **travel route (origin → destination) and preferences** "
            "(transport mode, safest/fastest/cheapest, budget, or date) in **any language** (English, Sinhala, or Tamil). "
            "If anything is missing, I will ask only for the missing details before optimizing."
        )
        return self._response(
            session,
            msg,
            STEP_ASK_ORIGIN,
            ["Colombo to Kandy by train safest", "Weligama to Ella", "Kandy to Nuwara Eliya", "Colombo to Galle cheapest"],
        )

    def _prompt_destination(self, session: Dict[str, Any]) -> Dict[str, Any]:
        msg = (
            f"✅ Origin set to **{session['origin']}**.\n\n"
            "**Question 2 of 5 — Destination:**\n"
            "Where in Sri Lanka would you like to travel to?"
        )
        return self._response(
            session,
            msg,
            STEP_ASK_DESTINATION,
            ["Kandy", "Nuwara Eliya", "Galle", "Matara", "Ella", "Anuradhapura", "Jaffna"],
        )

    def _prompt_modes(self, session: Dict[str, Any]) -> Dict[str, Any]:
        msg = (
            f"✅ Route: **{session['origin']} → {session['destination']}**.\n\n"
            "**Question 3 of 5 — Transport Modes:**\n"
            "Which transport modes do you want to include or avoid?\n"
            "• **All Multimodal** (Train, Bus, Car, Bike, Walking)\n"
            "• **Public Transit Only** (Train, Bus, Walking — no private car)\n"
            "• **Train Only** / **Bus Only** / **Private Car**"
        )
        return self._response(
            session,
            msg,
            STEP_ASK_MODES,
            ["All Multimodal", "Train & Bus Only (No Car)", "Train Only", "Bus Only", "Private Car"],
        )

    def _prompt_preference(self, session: Dict[str, Any]) -> Dict[str, Any]:
        modes_lbl = ", ".join(session.get("allowed_modes") or ALL_MODES)
        msg = (
            f"✅ Allowed modes: **{modes_lbl}**.\n\n"
            "**Question 4 of 5 — Optimization Priority:**\n"
            "How should I rank and choose your best route?"
        )
        return self._response(
            session,
            msg,
            STEP_ASK_PREFERENCE,
            [
                "Best Balanced (Risk 40% / Time 35%)",
                "Safest Route (Lowest Geo Risk)",
                "Fastest Route",
                "Cheapest Route",
                "Shortest Distance",
                "Minimum Transfers",
            ],
        )

    def _prompt_constraints(self, session: Dict[str, Any]) -> Dict[str, Any]:
        pref_lbl = (session.get("optimization_preference") or "best_balanced").replace("_", " ").title()
        msg = (
            f"✅ Optimization profile: **{pref_lbl}**.\n\n"
            "**Question 5 of 5 — Budget, Travellers & Safety Constraints:**\n"
            "Any maximum budget (LKR), traveller count, max time, or hazard avoidance rules?\n"
            "*Examples: `'2 travellers, budget 2000 LKR, avoid high risk'`, `'budget 1500'`, or `'No limits (Optimize now)'`*"
        )
        return self._response(
            session,
            msg,
            STEP_ASK_CONSTRAINTS,
            [
                "No limits (Optimize now)",
                "Budget 2000 LKR, 1 traveller",
                "Budget 1000 LKR, avoid high risk",
                "2 travellers, avoid high risk",
                "Max 180 mins, max 1 transfer",
            ],
        )

    def _prompt_next_step(self, session: Dict[str, Any]) -> Dict[str, Any]:
        missing = []
        if not session.get("origin"):
            missing.append("origin")
        if not session.get("destination"):
            missing.append("destination")
        if not session.get("allowed_modes"):
            missing.append("transport modes")
        missing_note = f"Missing details: {', '.join(missing)}. " if missing else ""

        step = session["step"]
        if step == STEP_ASK_DESTINATION:
            res = self._prompt_destination(session)
        elif step == STEP_ASK_MODES:
            res = self._prompt_modes(session)
        elif step == STEP_ASK_PREFERENCE:
            res = self._prompt_preference(session)
        elif step == STEP_ASK_CONSTRAINTS:
            res = self._prompt_constraints(session)
        else:
            return self._ready_response(session)
        if missing_note and "bot_message" in res:
            res["bot_message"] = f"{missing_note}{res['bot_message']}"
        return res

    def _ready_response(self, session: Dict[str, Any], refined: bool = False) -> Dict[str, Any]:
        msg = (
            "Updating optimization with your refined preferences..."
            if refined else
            "Running multi-objective optimization (Dijkstra + RAGRO + NBRO Geo Risk + Live Weather)..."
        )
        return self._response(session, msg, STEP_COMPLETED, [], ready=True)

    # ------------------------------------------------------------------
    # Slot Parsers
    # ------------------------------------------------------------------
    @staticmethod
    def _normalize_multilingual_text(text: str) -> str:
        """
        Normalizes Sinhala, Tamil, and Romanized travel phrases into canonical English tokens
        so travellers can enter route details in any language.
        """
        if not text:
            return text
        text = re.sub(r"[\u200b\u200c\u200d\ufeff]", "", text).replace("\xa0", " ")
        replacements = [
            # Connectors (Sinhala / Tamil / Romanized)
            ("සිට", " from "), ("දක්වා", " to "), ("ට", " to "),
            ("இருந்து", " from "), ("முதல்", " from "), ("வரை", " to "), ("க்கு", " to "),
            # Major Cities (Sinhala & Tamil)
            ("කොළඹ", "Colombo"), ("මහනුවර", "Kandy"), ("නුවරඑළිය", "Nuwara Eliya"),
            ("ගාල්ල", "Galle"), ("මාතර", "Matara"), ("යාපනය", "Jaffna"),
            ("බදුල්ල", "Badulla"), ("ඇල්ල", "Ella"), ("අනුරාධපුරය", "Anuradhapura"),
            ("පොළොන්නරුව", "Polonnaruwa"), ("මඩකලපුව", "Batticaloa"), ("ත්‍රිකුණාමලය", "Trincomalee"),
            ("රත්නපුර", "Ratnapura"), ("කෑගල්ල", "Kegalle"), ("කුරුණෑගල", "Kurunegala"),
            ("கொழும்பு", "Colombo"), ("கண்டி", "Kandy"), ("நுவரெலியா", "Nuwara Eliya"),
            ("காலி", "Galle"), ("மாத்தறை", "Matara"), ("யாழ்ப்பாணம்", "Jaffna"),
            ("பதுளை", "Badulla"), ("எல்ல", "Ella"), ("அனுராதபுரம்", "Anuradhapura"),
            ("பொலன்னறுவை", "Polonnaruwa"), ("மட்டக்களப்பு", "Batticaloa"), ("திருகோணமலை", "Trincomalee"),
            ("இரத்தினபுரி", "Ratnapura"), ("கேகாலை", "Kegalle"), ("குருநாகல்", "Kurunegala"),
            # Transport Modes (Sinhala / Tamil / Romanized)
            ("දුම්රිය", " train "), ("කෝච්චිය", " train "), ("ரயில்", " train "),
            ("බස්", " bus "), ("பஸ்", " bus "), ("பேருந்து", " bus "),
            ("කාර්", " car "), ("கார்", " car "),
            ("පයින්", " walking "), ("நடந்து", " walking "),
            ("dumriya", " train "), ("kochchi", " train "),
            # Preferences (Sinhala / Tamil / Romanized)
            ("ආරක්ෂිතම", " safest "), ("ආරක්ෂිත", " safest "), ("பாதுகாப்பான", " safest "), ("surakshitha", " safest "),
            ("වේගවත්ම", " fastest "), ("ඉක්මන්", " fastest "), ("வேகமான", " fastest "), ("ikman", " fastest "),
            ("ලාභම", " cheapest "), ("අඩුම මිල", " cheapest "), ("மலிவான", " cheapest "), ("laabama", " cheapest "),
            ("කෙටිම", " shortest "), ("குறுகிய", " shortest "),
            ("සමතුලිත", " balanced "), ("சமநிலையான", " balanced "),
        ]
        out = text
        for src, dst in replacements:
            if src in out:
                out = out.replace(src, dst)
        # Clean up "X from Y to [rest]" (Sinhala/Tamil postpositional order) -> "from X to Y [rest]"
        # Only rewrite when the text does NOT already start with English "from ..." or contain an English clause before "from"
        m_post = re.match(r"^\s*([A-Za-z][A-Za-z\s]*?)\s+from\s+([A-Za-z]+(?:\s+Eliya|\s+Pedro|\s+Fort)?)\s+to\b(.*)$", out, flags=re.I)
        if m_post and not re.match(r"^\s*(?:plan|find|i\s+want|travel|journey|trip|from|assess|route)\b", m_post.group(1), flags=re.I):
            out = f"from {m_post.group(1).strip()} to {m_post.group(2).strip()}{m_post.group(3)}"
        elif not re.search(r"\bfrom\s+.+?\s+(?:to|->|→)\s+[A-Za-z]", out, flags=re.I):
            m_post2 = re.match(r"^\s*([A-Za-z][A-Za-z\s]*?)\s+from\s+([A-Za-z]+(?:\s+Eliya|\s+Pedro|\s+Fort)?)\b(.*)$", out, flags=re.I)
            if m_post2:
                tail = re.sub(r"^\s*to\b", "", m_post2.group(3), flags=re.I)
                out = f"from {m_post2.group(1).strip()} to {m_post2.group(2).strip()}{tail}"
        return re.sub(r"\s+", " ", out).strip()

    @staticmethod
    def _parse_location_pair(text: str) -> Tuple[Optional[str], Optional[str]]:
        stripped = text.strip()
        # Check structured "Origin: X ... Destination: Y" format
        m_struct = re.search(
            r"\borigin\s*[:=]\s*([A-Za-z0-9\s\-']+?)(?:,\s*Sri\s*Lanka)?\s*(?:\.|,|;|\n|\s)+\s*destination\s*[:=]\s*([A-Za-z0-9\s\-']+?)(?:,\s*Sri\s*Lanka)?(?=\s*(?:\.|,|;|\n|$|\b(?:trip|total|budget|transport|optimization|max|for|\d+\s*days)\b))",
            stripped,
            flags=re.IGNORECASE,
        )
        if m_struct:
            return m_struct.group(1).strip(), m_struct.group(2).strip()
        # First check explicit "from <origin> to <destination>" before splitting on trailing clauses/punctuation
        m_explicit = re.search(
            r"\bfrom\s+([A-Za-z0-9\s\-']+?)\s+(?:to|->|→)\s+([A-Za-z0-9\s\-']+?)(?=\s*(?:\.|,|;|\n|$|\b(?:my preferences|preferences|transport|priority|budget|travel date|departure|avoid|by|via|using|for|with|under|within|on\s+20\d{2}|train|bus|car|rail|safest|cheapest|fastest|shortest|balanced)\b))",
            stripped,
            flags=re.IGNORECASE,
        )
        if m_explicit:
            return m_explicit.group(1).strip(), m_explicit.group(2).strip()
        # Strip trailing mode/budget/date/preference clauses before matching endpoints
        clean_locs = re.split(
            r"\s*(?:\.|,|;|\n|\s+(?:my preferences|by|via|using|for|with|under|within|on\s+20\d{2}|safest|cheapest|fastest|shortest|balanced|budget)\b)",
            stripped,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0].strip()
        m_from_to = re.search(r"\bfrom\s+(.+?)\s+(?:to|->|→)\s+(.+)$", clean_locs, flags=re.IGNORECASE)
        if m_from_to:
            return m_from_to.group(1).strip(), m_from_to.group(2).strip()
        clean = re.sub(
            r"^(?:(?:hi|hello|please|can you|i want to|i would like to|i'd like to|want to|need to|let's|help me)\s+)*(?:(?:travel|go|trip|plan|route|journey)\s+)*(?:from\s+)?",
            "",
            clean_locs,
            flags=re.IGNORECASE,
        ).strip()
        if " to " in clean.lower():
            parts = re.split(r"\s+to\s+", clean, maxsplit=1, flags=re.IGNORECASE)
            return parts[0].strip(), parts[1].strip()
        if "->" in clean or "→" in clean:
            parts = re.split(r"\s*(?:->|→)\s*", clean, maxsplit=1)
            return parts[0].strip(), parts[1].strip()
        return None, None

    @staticmethod
    def _mentions_mode(text: str) -> bool:
        return bool(
            re.search(
                r"\b(trains?|rail|railway|bus(?:es)?|cars?|driving|bikes?|bicycle|walk|walking|multimodal|public\s+transport(?:ation)?|no\s+car|exclude|do\s+not\s+include|don't\s+include)\b",
                text,
                re.I,
            )
        )

    @staticmethod
    def _mentions_preference(text: str) -> bool:
        return bool(
            re.search(
                r"\b(balance|balanced|best[- ]balanced|best\s+overall|safe|safest|safety|fast|fastest|quickest|minimum\s+(?:journey|travel)\s+time|cheap|cheapest|lowest\s+(?:transport\s+)?cost|short|shortest|scenic|transfer|transfers)\b",
                text,
                re.I,
            )
        )

    @staticmethod
    def _mentions_constraint(text: str) -> bool:
        return bool(re.search(r"\b(\d+|lkr|rs|budget|min|minute|hour|hr|traveller|traveler|person|people|avoid\s+high|avoid\s+risk|avoid\s+landslide|avoid\s+hazard|no limit|skip)\b", text, re.I))

    @staticmethod
    def _extract_mode_tokens(fragment: str) -> List[str]:
        found: List[str] = []
        if re.search(r"\b(trains?|rail|railway)\b", fragment):
            found.append("train")
        if re.search(r"\bbus(?:es)?\b", fragment):
            found.append("bus")
        if re.search(r"\b(cars?|drive|driving|taxi|cab|rental)\b", fragment):
            found.append("car")
        if re.search(r"\b(bikes?|bicycles?|cycling)\b", fragment):
            found.append("bike")
        if re.search(r"\b(walk|walking)\b", fragment):
            found.append("walking")
        return found

    def _apply_mode_answer(self, session: Dict[str, Any], text: str) -> None:
        t = text.lower()
        has_conditional_fallback = any(
            k in t for k in ("only if necessary", "only when necessary", "if necessary", "if needed", "if no public")
        )

        # 1. Parse explicit exclusion / negation clauses FIRST and strip them from positive text
        #    so excluded modes (e.g. "Exclude buses and trains", "Do not include train, private car or bicycle")
        #    can NEVER be matched positively.
        neg_pattern = re.compile(
            r"\b(?:exclude|excluding|without|no|avoid|don'?t\s+(?:use|include|want|allow)|do\s+not\s+(?:use|include|want|allow)|not\s+including|except(?:\s+for)?)\s+([^.;!\n]+)",
            re.I,
        )
        explicit_excluded: set[str] = set()
        for m in neg_pattern.finditer(t):
            clause = m.group(1)
            # Only treat as a transport-mode exclusion if the clause actually names a transport mode
            # (so "avoid high landslide risk" or "no limit" is NOT treated as mode exclusion).
            clause_modes = self._extract_mode_tokens(clause)
            if "public transport" in clause or "public transit" in clause:
                clause_modes.extend(["bus", "train"])
            if clause_modes:
                explicit_excluded.update(clause_modes)

        def _strip_mode_neg_clause(match: re.Match) -> str:
            clause = match.group(1)
            if self._extract_mode_tokens(clause) or "public transport" in clause or "public transit" in clause:
                return " "
            return match.group(0)

        t_pos = neg_pattern.sub(_strip_mode_neg_clause, t)

        if re.search(r"\b(rental\s*car|rent\s*a\s*car|self[- ]drive)\b", t_pos):
            session["is_rental_car"] = True

        # 2. Check explicit strict "<mode>-only" / "only <mode>" requests on positive text
        if re.search(r"\b(?:private\s+car\s+only|car[- ]only|only\s+(?:by\s+)?(?:private\s+)?car)\b", t_pos):
            chosen = ["car"]
            if re.search(r"\b(walk|walking)\b", t_pos) and "walking" not in explicit_excluded:
                chosen.append("walking")
            session["allowed_modes"] = [m for m in chosen if m not in explicit_excluded] or ["car"]
            session["excluded_modes"] = [m for m in ALL_MODES if m not in session["allowed_modes"]]
            session["public_preferred_fallback"] = False
            return
        if re.search(r"\b(?:bus[- ]only|only\s+(?:by\s+)?bus(?:es)?)\b", t_pos):
            chosen = ["bus"] + ([] if "walking" in explicit_excluded else ["walking"])
            session["allowed_modes"] = [m for m in chosen if m not in explicit_excluded] or ["bus"]
            session["excluded_modes"] = [m for m in ALL_MODES if m not in session["allowed_modes"]]
            session["public_preferred_fallback"] = False
            return
        if re.search(r"\b(?:train[- ]only|rail[- ]only|only\s+(?:by\s+)?(?:train|rail|railway))\b", t_pos):
            chosen = ["train"] + ([] if "walking" in explicit_excluded else ["walking"])
            session["allowed_modes"] = [m for m in chosen if m not in explicit_excluded] or ["train"]
            session["excluded_modes"] = [m for m in ALL_MODES if m not in session["allowed_modes"]]
            session["public_preferred_fallback"] = False
            return

        # 3. Check explicit "no car" / "exclude car" (when no other positive restriction overrides it)
        if explicit_excluded == {"car"} and not re.search(r"\b(bus(?:es)?|trains?|rail|railway|bikes?|bicycle)\b", t_pos):
            session["allowed_modes"] = ["bus", "train", "walking"]
            session["excluded_modes"] = ["car", "bike"]
            session["public_preferred_fallback"] = False
            return

        has_car_kw = bool(re.search(r"\b(cars?|drive|driving|taxi|cab|rental)\b", t_pos)) and "car" not in explicit_excluded
        if (
            "public" in t_pos
            or (re.search(r"\btrains?\b", t_pos) and re.search(r"\bbus(?:es)?\b", t_pos) and not has_car_kw)
        ) and (has_conditional_fallback or ("prefer" in t_pos and not has_car_kw)):
            chosen = [m for m in ("bus", "train", "walking") if m not in explicit_excluded]
            session["allowed_modes"] = chosen or ["bus", "train", "walking"]
            session["excluded_modes"] = [m for m in ALL_MODES if m not in session["allowed_modes"]]
            session["public_preferred_fallback"] = has_conditional_fallback
            return

        if (
            re.search(r"\b(all\s+modes|all\s+transport\s+modes|multimodal|any\s+mode|any\s+transport\s+mode)\b", t_pos)
            or "include other transport" in t_pos
            or "other transport modes" in t_pos
        ) and not explicit_excluded:
            session["allowed_modes"] = list(ALL_MODES)
            session["excluded_modes"] = []
            session["public_preferred_fallback"] = False
            return

        if ("public" in t_pos or (re.search(r"\btrains?\b", t_pos) and re.search(r"\bbus(?:es)?\b", t_pos) and not has_car_kw)) and not (
            "car" in self._extract_mode_tokens(t_pos)
        ):
            chosen = [m for m in ("bus", "train", "walking") if m not in explicit_excluded]
            session["allowed_modes"] = chosen or ["bus", "train", "walking"]
            session["excluded_modes"] = [m for m in ALL_MODES if m not in session["allowed_modes"]]
            session["public_preferred_fallback"] = False
            return

        chosen = [m for m in self._extract_mode_tokens(t_pos) if m not in explicit_excluded]
        if chosen:
            if any(m in chosen for m in ("train", "bus")) and "walking" not in chosen and "walking" not in explicit_excluded:
                chosen.append("walking")
            session["allowed_modes"] = chosen
            session["excluded_modes"] = [m for m in ALL_MODES if m not in chosen]
            session["public_preferred_fallback"] = False
        elif explicit_excluded:
            chosen = [m for m in ALL_MODES if m not in explicit_excluded]
            session["allowed_modes"] = chosen
            session["excluded_modes"] = [m for m in ALL_MODES if m not in chosen]
            session["public_preferred_fallback"] = False
        else:
            session["allowed_modes"] = list(ALL_MODES)
            session["excluded_modes"] = []
            session["public_preferred_fallback"] = False

    def _apply_preference_answer(self, session: Dict[str, Any], text: str) -> None:
        t = text.lower()
        # Strip secondary "also show ... alternatives" clauses so they never override the primary preference
        t_primary = re.sub(
            r"\b(?:but\s+)?(?:also\s+)?(?:show|include|display|list)\s+(?:the\s+)?[^.;\n]*?\balternatives?\b",
            " ",
            t,
        )
        t = t_primary if t_primary.strip() else t

        def _map_pref_kw(kw: str) -> str:
            if "balanc" in kw or "overall" in kw:
                return "best_balanced"
            if "safe" in kw:
                return "safest"
            if kw.startswith("fast") or kw.startswith("quick") or "time" in kw:
                return "fastest"
            if kw.startswith("cheap") or "low" in kw or "cost" in kw:
                return "cheapest"
            if kw.startswith("short"):
                return "shortest"
            if "scenic" in kw:
                return "scenic"
            if "transfer" in kw:
                return "min_transfer"
            return "best_balanced"

        # 1. Explicit preference/goal/switch phrases take precedence; if conflicting
        #    explicit preferences appear, the last explicit instruction wins.
        explicit_matches = list(re.finditer(
            r"(?:\b(?:priorit(?:ize|ise)|prefer|choose|select|find|want|recommend|show|switch\s+to|goal\s*[:=]?|preference\s*[:=]?)\s+(?:the\s+|a\s+)?)"
            r"(best[- ]balanced|balanced|best\s+overall|safest|safe|(?:environmental\s+)?safety|fastest|fast|quickest|minimum\s+(?:journey|travel)\s+time|cheapest|cheap|lowest[- ]cost|lowest\s+(?:transport\s+)?cost|shortest|short|scenic|min[- ]transfers?|minimum[- ]transfers?|fewest[- ]transfers?)\b"
            r"|\b(best[- ]balanced|balanced|best\s+overall|safest|fastest|cheapest|shortest|scenic|min[- ]transfers?|minimum[- ]transfers?|fewest[- ]transfers?)\s+(?:feasible\s+)?(?:route|option|way|path|journey)\b",
            t,
        ))
        if explicit_matches:
            last_m = explicit_matches[-1]
            kw = last_m.group(1) or last_m.group(2)
            session["optimization_preference"] = _map_pref_kw(kw)
            session["preference_explicitly_set"] = True
            return

        # 2. Standalone word-boundary preference keywords (never match generic factor
        #    nouns like "landslide risk", "travel time", or "transport cost" as preferences).
        standalone_matches = list(re.finditer(
            r"\b(best[- ]balanced|balanced|best\s+overall|safest|safety|fastest|quickest|cheapest|lowest[- ]cost|shortest|scenic|min[- ]transfers?|minimum[- ]transfers?|fewest[- ]transfers?)\b",
            t,
        ))
        if standalone_matches:
            # Prefer explicit balanced if both balanced and generic "safety" factor appear
            # without an explicit "safest" keyword.
            kws = [m.group(1) for m in standalone_matches]
            if any("balanc" in k or "overall" in k for k in kws) and not any(k == "safest" for k in kws):
                session["optimization_preference"] = "best_balanced"
                session["preference_explicitly_set"] = True
                return
            session["optimization_preference"] = _map_pref_kw(kws[-1])
            session["preference_explicitly_set"] = True
            return

        session["optimization_preference"] = session.get("optimization_preference") or "best_balanced"

    def _apply_constraints_answer(self, session: Dict[str, Any], text: str) -> None:
        t = text.lower().replace(",", "")
        if any(w in t for w in ("no limit", "skip", "default", "optimize now")):
            return
        # Budget (LKR / under X / budget X, or bare number on constraints step; strip ISO dates first so "travellers, 2027-02-20" never matches "rs 2027")
        t_no_dates = re.sub(r"\b20\d{2}-\d{2}-\d{2}\b", " ", t)
        m_bud = re.search(
            r"\b(?:budget(?:\s+is)?(?:\s+(?:lkr|rs\.?))?|under|max(?:imum)?\s+budget(?:\s+(?:is|lkr|rs\.?))?|lkr|rs\.?)\s*[:=]?\s*(\d+(?:\.\d+)?)|\b(\d+(?:\.\d+)?)\s*(?:lkr|rs\.?)\b",
            t_no_dates,
        )
        if m_bud:
            val = float(m_bud.group(1) or m_bud.group(2))
            session["max_budget_lkr"] = val if val > 0 else None
        elif re.fullmatch(r"\s*\d+(?:\.\d+)?\s*", t):
            val = float(t.strip())
            session["max_budget_lkr"] = val if val > 0 else None
        # Travellers
        m_trv = re.search(r"(\d+)\s*(?:traveller|traveler|people|person|pax|adult)", t)
        if m_trv:
            session["num_travellers"] = max(1, min(50, int(m_trv.group(1))))
        # Trip days (e.g. "for 3 days", "3-day trip", "දින 3", "3 நாட்கள்")
        m_days = re.search(r"(?:for\s+)?(\d+)\s*(?:-?\s*days?)\b(?!\s*(?:per|/))", t)
        if m_days:
            d_val = max(1, min(30, int(m_days.group(1))))
            session["trip_days"] = d_val
        # Max duration / daily travel hours (require explicit limit keyword so "75 min walk" or "10 min headway" is never misread)
        m_dur = re.search(
            r"\b(?:max(?:imum)?\s*(?:duration|travel\s*time)?|under|within|less\s+than|up\s+to|duration\s*[:=]?)\s*(\d+(?:\.\d+)?)\s*(?:min|mins|minute|minutes)\b(?!\s*(?:walk|walking|headway))",
            t,
        )
        if m_dur:
            session["max_duration_min"] = float(m_dur.group(1))
        m_hr = re.search(r"(?:max|under)?\s*(\d+(?:\.\d+)?)\s*(?:hours|hour|hrs|hr)(?:\s*(?:per\s+day|/\s*day|a\s+day|daily))?", t)
        if m_hr:
            hrs_val = float(m_hr.group(1))
            if any(k in m_hr.group(0) for k in ("per day", "/day", "a day", "daily")):
                session["daily_travel_hours"] = hrs_val
                days_mult = int(session.get("trip_days") or 1)
                session["max_duration_min"] = hrs_val * 60.0 * days_mult
            else:
                session["max_duration_min"] = hrs_val * 60.0
        elif session.get("trip_days") and session.get("daily_travel_hours"):
            session["max_duration_min"] = float(session["daily_travel_hours"]) * 60.0 * int(session["trip_days"])
        # Max transfers
        m_trf = re.search(r"(?:max)?\s*(\d+)\s*(?:transfer|transfers|change)", t)
        if m_trf:
            session["max_transfers"] = int(m_trf.group(1))
        # Travel & return dates (ISO YYYY-MM-DD or natural language like "15 January 2027")
        month_map = {
            "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3,
            "april": 4, "apr": 4, "may": 5, "june": 6, "jun": 6, "july": 7, "jul": 7,
            "august": 8, "aug": 8, "september": 9, "sep": 9, "sept": 9,
            "october": 10, "oct": 10, "november": 11, "nov": 11, "december": 12, "dec": 12,
        }
        parsed_dates: List[tuple[int, str]] = []
        for m in re.finditer(r"\b(20\d{2}-\d{2}-\d{2})\b", t):
            parsed_dates.append((m.start(), m.group(1)))
        for m in re.finditer(
            r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|august|aug|september|sep|sept|october|oct|november|nov|december|dec)\s+(20\d{2})\b",
            t,
        ):
            day_i, mon_i, yr_i = int(m.group(1)), month_map[m.group(2)], int(m.group(3))
            if 1 <= day_i <= 31:
                parsed_dates.append((m.start(), f"{yr_i:04d}-{mon_i:02d}-{day_i:02d}"))
        for m in re.finditer(
            r"\b(january|jan|february|feb|march|mar|april|apr|may|june|jun|july|jul|august|aug|september|sep|sept|october|oct|november|nov|december|dec)\s+(\d{1,2})(?:st|nd|rd|th)?\s+(20\d{2})\b",
            t,
        ):
            mon_i, day_i, yr_i = month_map[m.group(1)], int(m.group(2)), int(m.group(3))
            if 1 <= day_i <= 31:
                parsed_dates.append((m.start(), f"{yr_i:04d}-{mon_i:02d}-{day_i:02d}"))
        parsed_dates.sort(key=lambda item: item[0])
        if parsed_dates:
            session["travel_date"] = parsed_dates[0][1]
            if len(parsed_dates) >= 2:
                session["return_date"] = parsed_dates[1][1]
                if session.get("trip_days") is None:
                    try:
                        from datetime import date as _d_cls
                        d1 = _d_cls.fromisoformat(session["travel_date"])
                        d2 = _d_cls.fromisoformat(session["return_date"])
                        if d2 >= d1:
                            session["trip_days"] = max(1, min(30, (d2 - d1).days + 1))
                    except Exception:
                        pass
        # Safety preferences (only trigger strict hazard exclusion on explicit avoid/exclude requests, not "considering susceptibility")
        if any(w in t for w in ("avoid high", "avoid risk", "avoid landslide", "avoid hazard", "avoid susceptibility", "exclude hazard", "strict hazard")):
            session["avoid_high_susceptibility"] = True
            session["avoid_known_hazards"] = True

    def _extract_inline_slots(self, session: Dict[str, Any], text: str) -> bool:
        has_mode = self._mentions_mode(text)
        if has_mode:
            self._apply_mode_answer(session, text)
        if self._mentions_preference(text):
            self._apply_preference_answer(session, text)
        self._apply_constraints_answer(session, text)
        return has_mode


route_chat_service = RouteChatbotService()
