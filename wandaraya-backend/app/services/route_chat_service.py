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
                "optimization_preference": "best_balanced",
                "num_travellers": 1,
                "max_budget_lkr": None,
                "max_duration_min": None,
                "max_transfers": None,
                "travel_date": None,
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
            "optimization_preference": session.get("optimization_preference"),
            "num_travellers": session.get("num_travellers"),
            "max_budget_lkr": session.get("max_budget_lkr"),
            "max_duration_min": session.get("max_duration_min"),
            "max_transfers": session.get("max_transfers"),
            "travel_date": session.get("travel_date"),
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
                lat1, lon1, lbl1 = self.geocoder.resolve(o_txt, allow_network=False)
                lat2, lon2, lbl2 = self.geocoder.resolve(d_txt, allow_network=False)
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
            lat1, lon1, lbl1 = self.geocoder.resolve(user_text, allow_network=False)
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
            lat2, lon2, lbl2 = self.geocoder.resolve(user_text, allow_network=False)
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
            session["step"] = STEP_ASK_PREFERENCE
            return self._prompt_preference(session)

        if session["step"] == STEP_ASK_PREFERENCE:
            self._apply_preference_answer(session, user_text)
            session["step"] = STEP_ASK_CONSTRAINTS
            return self._prompt_constraints(session)

        if session["step"] == STEP_ASK_CONSTRAINTS:
            self._apply_constraints_answer(session, user_text)
            session["step"] = STEP_COMPLETED
            return self._ready_response(session)

        # STEP_COMPLETED: conversational follow-up refinement ("switch to cheapest", "avoid car", "budget 1500", "2 travellers")
        if session["step"] == STEP_COMPLETED:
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
                "You can refine this route by saying e.g. `'switch to safest'`, `'only train and bus'`, `'budget 1500 LKR'`, `'2 travellers'`, or click **Plan New Trip**.",
                STEP_COMPLETED,
                [
                    "Switch to Safest",
                    "Switch to Cheapest",
                    "Switch to Fastest",
                    "Only Train & Bus",
                    "Plan New Trip",
                ],
            )

        return self._prompt_origin(session)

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
        if not turn.get("ready_for_optimization") or optimizer_fn is None:
            return turn

        payload = turn["best_select_request"]
        opt_res = await optimizer_fn(payload)
        session = self.get_or_create_session(session_id)
        session["last_result"] = opt_res

        formatted_msg, itinerary, map_links = self.build_itinerary_and_reply(session, opt_res)
        session["history"].append({"sender": "bot", "text": formatted_msg})

        turn["bot_message"] = formatted_msg
        turn["is_completed"] = True
        turn["optimization_result"] = opt_res
        turn["itinerary"] = itinerary
        turn["map_links"] = map_links
        turn["route_risk_profile"] = (opt_res.get("recommended_route") or {}).get("route_risk_profile")
        turn["quick_replies"] = [
            "Switch to Safest",
            "Switch to Cheapest",
            "Switch to Fastest",
            "Only Train & Bus",
            "Plan New Trip",
        ]
        return turn

    @staticmethod
    def build_itinerary_and_reply(
        session: Dict[str, Any],
        opt_res: Dict[str, Any],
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
            reasons = diag.get("rejection_reasons") or {}
            reason_txt = ", ".join(f"{k} ({v})" for k, v in reasons.items()) if reasons else "constraints could not be met"
            sugg_txt = "\n".join(f"• {s}" for s in suggs) if suggs else "• Try relaxing budget, duration, transfers, or allowed modes."
            msg = (
                f"⚠️ **No Feasible Route Found for {origin} → {dest}**\n\n"
                f"Checked {diag.get('total_candidates_evaluated', 0)} candidate routes under your hard constraints ({reason_txt}).\n\n"
                f"**Suggestions:**\n{sugg_txt}"
            )
            return msg, None, None

        rec = opt_res["recommended_route"]
        segments = rec.get("segments") or []

        # Collapse consecutive hops that share the exact same mode and service line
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

        itinerary = {
            "title": f"{origin} to {dest} — {rec.get('route_name')}",
            "origin": origin,
            "destination": dest,
            "travel_date": session.get("travel_date"),
            "num_travellers": int(session.get("num_travellers") or 1),
            "optimization_preference": pref,
            "total_distance_km": rec.get("distance_km"),
            "total_time_formatted": rec.get("travel_time_formatted") or f"{rec.get('travel_time_min')} min",
            "total_cost_lkr": rec.get("total_cost_lkr"),
            "route_risk": rec.get("route_risk"),
            "safety_score": rec.get("safety_score"),
            "transfers": rec.get("transfers", 0),
            "steps": steps,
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
        interactive_map_path = "/?" + "&".join(query_parts)

        map_links: Dict[str, str] = {
            "interactive_map_path": interactive_map_path,
            "interactive_map_url": f"http://127.0.0.1:8000{interactive_map_path}",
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
            reasons = diag.get("rejection_reasons") or {}
            reason_txt = ", ".join(f"{k} ({v})" for k, v in reasons.items()) if reasons else "constraints could not be met"
            sugg_txt = "\n".join(f"• {s}" for s in suggs) if suggs else "• Try relaxing budget, duration, transfers, or allowed modes."
            return (
                f"⚠️ **No Feasible Route Found for {origin} → {dest}**\n\n"
                f"Checked {diag.get('total_candidates_evaluated', 0)} candidate routes under your hard constraints ({reason_txt}).\n\n"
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
        itin_lines = []
        for st in (itinerary or {}).get("steps", []):
            em = mode_emoji.get(st["mode"], "📍")
            t_str = f"{st['travel_time_min']:.0f} min" if st.get("travel_time_min") is not None else "Time N/A"
            c_str = f"LKR {st['cost_lkr']:,.0f}" if st.get("cost_lkr") is not None else "Cost N/A"
            r_str = f"Risk {st['segment_risk']:.1f}/100" if st.get("segment_risk") is not None else "Risk N/A"
            stops_note = f" ({len(st['stops'])} stops)" if len(st.get("stops", [])) > 2 else ""
            itin_lines.append(
                f"{st['step_number']}. {em} **{st['mode'].upper()}**: {st['from_location']} → {st['to_location']}{stops_note} "
                f"— {st['distance_km']} km • {t_str} • {c_str} • {r_str} [{st['data_quality']}]"
            )
        itin_block = ("\n\n**Step-by-Step Travel Itinerary:**\n" + "\n".join(itin_lines)) if itin_lines else ""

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
            route_risk_block = (
                f"\n\n**Current Route Hazard & Safety Check (This Route Only{dist_note}):**\n"
                f"• 🌊 **Flood Risk & Warning:** {'⚠️ YES' if fl_info.get('has_risk') else '✓ NO ACTIVE RISK'}{fl_where} — Score **{fl_info.get('score_0_100', 0)}/100** (Peak {fl_info.get('peak_segment_score', 0)}/100, Hydrology: `{fl_info.get('warning_level', flood_lvl)}`, Official DMC/Irrig: `{fl_w_st}`, Sources: {flood_srcs})\n"
                f"• ⛰️ **Landslide Risk & Warning:** {'⚠️ YES' if ls_info.get('has_risk') else '✓ NO ACTIVE RISK'}{ls_where} — Score **{ls_info.get('score_0_100', 0)}/100** (Peak {ls_info.get('peak_segment_score', 0)}/100, Official NBRO/DMC: `{ls_w_st}`)\n"
                f"• 🌧️ **Weather Risk & Advisory:** {'⚠️ YES' if wx_info.get('has_risk') else '✓ NORMAL WEATHER'}{wx_where} — Score **{wx_info.get('score_0_100', 0)}/100** (Peak {wx_info.get('peak_segment_score', 0)}/100, Official Met Dept: `{wx_w_st}`)"
                f"{bulletin_line}\n"
                f"• 🛡️ **Total Route Risk & Safety:** Total Risk **{risk_str}** • Safety Score **{safety_str}** • Coverage **{cov}% ({conf})**"
            )
        else:
            flood_line = (
                f"\n• **Flood Hazard Check:** **{flood_lvl}** (Peak Flood Risk {float(flood_risk):.1f}/100 • Sources: {flood_srcs})"
                if flood_risk is not None else ""
            )
            route_risk_block = (
                f"\n• **Geo Risk & Safety:** Risk **{risk_str}** • Safety **{safety_str}** • Coverage **{cov}% ({conf})**{flood_line}"
            )

        date_line = f" • Date: {session['travel_date']}" if session.get("travel_date") else ""
        return (
            f"🎯 **Best Recommended Route ({pref.replace('_', ' ').title()}): {origin} → {dest}{date_line}**\n\n"
            f"• **Selected Option:** {rec.get('route_name')} (`{modes}`)\n"
            f"• **Distance & Time:** {dist} km • {dur_fmt} ({trf} transfer{'s' if trf != 1 else ''})\n"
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
        # Clean up "X from Y [rest]" (Sinhala/Tamil postpositional order) -> "from X to Y [rest]"
        # Only rewrite when the text does NOT already contain an English "from ... to ..." clause
        if not re.search(r"\bfrom\s+.+?\s+(?:to|->|→)\s+", out, flags=re.I):
            m_post = re.match(r"^\s*([A-Za-z][A-Za-z\s]*?)\s+from\s+([A-Za-z]+(?:\s+Eliya|\s+Pedro|\s+Fort)?)\b(.*)$", out, flags=re.I)
            if m_post:
                out = f"from {m_post.group(1).strip()} to {m_post.group(2).strip()}{m_post.group(3)}"
        return re.sub(r"\s+", " ", out).strip()

    @staticmethod
    def _parse_location_pair(text: str) -> Tuple[Optional[str], Optional[str]]:
        stripped = text.strip()
        # First check explicit "from <origin> to <destination>" before splitting on trailing clauses/punctuation
        m_explicit = re.search(
            r"\bfrom\s+([A-Za-z0-9\s\-']+?)\s+(?:to|->|→)\s+([A-Za-z0-9\s\-']+?)(?=\s*(?:\.|,|;|\n|$|\b(?:my preferences|preferences|transport|priority|budget|travel date|departure|avoid|by|via|using|for|with|under|within|on\s+20\d{2}|safest|cheapest|fastest|shortest|balanced)\b))",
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
        return bool(re.search(r"\b(train|rail|bus|car|driving|bike|bicycle|walk|walking|multimodal|no car|exclude)\b", text, re.I))

    @staticmethod
    def _mentions_preference(text: str) -> bool:
        return bool(re.search(r"\b(balance|balanced|safe|safest|fast|fastest|cheap|cheapest|short|shortest|transfer|transfers)\b", text, re.I))

    @staticmethod
    def _mentions_constraint(text: str) -> bool:
        return bool(re.search(r"\b(\d+|lkr|rs|budget|min|minute|hour|hr|traveller|traveler|person|people|hazard|landslide|susceptib|no limit|skip)\b", text, re.I))

    def _apply_mode_answer(self, session: Dict[str, Any], text: str) -> None:
        t = text.lower()
        if "no car" in t or "exclude car" in t or "public" in t or ("train" in t and "bus" in t):
            session["allowed_modes"] = ["bus", "train", "walking"]
            session["excluded_modes"] = ["car", "bike"]
            return
        if "all" in t or "multimodal" in t or "any" in t:
            session["allowed_modes"] = list(ALL_MODES)
            session["excluded_modes"] = []
            return
        chosen: List[str] = []
        if re.search(r"\b(train|rail|railway)\b", t):
            chosen.append("train")
        if re.search(r"\bbus\b", t):
            chosen.append("bus")
        if re.search(r"\b(car|drive|driving|taxi|cab)\b", t):
            chosen.append("car")
        if re.search(r"\b(bike|bicycle|cycling)\b", t):
            chosen.append("bike")
        if re.search(r"\b(walk|walking)\b", t):
            chosen.append("walking")
        if chosen:
            if any(m in chosen for m in ("train", "bus")) and "walking" not in chosen:
                chosen.append("walking")
            session["allowed_modes"] = chosen
            session["excluded_modes"] = [m for m in ALL_MODES if m not in chosen]
        else:
            session["allowed_modes"] = list(ALL_MODES)
            session["excluded_modes"] = []

    def _apply_preference_answer(self, session: Dict[str, Any], text: str) -> None:
        t = text.lower()
        if "safe" in t or "risk" in t or "hazard" in t:
            session["optimization_preference"] = "safest"
        elif "fast" in t or "quick" in t or "time" in t:
            session["optimization_preference"] = "fastest"
        elif "cheap" in t or "cost" in t or "low fare" in t:
            session["optimization_preference"] = "cheapest"
        elif "short" in t or "dist" in t:
            session["optimization_preference"] = "shortest"
        elif "transfer" in t:
            session["optimization_preference"] = "min_transfer"
        else:
            session["optimization_preference"] = "best_balanced"

    def _apply_constraints_answer(self, session: Dict[str, Any], text: str) -> None:
        t = text.lower().replace(",", "")
        if any(w in t for w in ("no limit", "skip", "default", "optimize now")):
            return
        # Budget (LKR / under X / budget X, or bare number on constraints step)
        m_bud = re.search(r"(?:budget|under|max budget|lkr|rs\.?)\s*[:=]?\s*(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*(?:lkr|rs\.?)", t)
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
        # Max duration
        m_dur = re.search(r"(?:max|under)?\s*(\d+(?:\.\d+)?)\s*(?:min|mins|minute|minutes)", t)
        if m_dur:
            session["max_duration_min"] = float(m_dur.group(1))
        m_hr = re.search(r"(?:max|under)?\s*(\d+(?:\.\d+)?)\s*(?:hr|hrs|hour|hours)", t)
        if m_hr:
            session["max_duration_min"] = float(m_hr.group(1)) * 60.0
        # Max transfers
        m_trf = re.search(r"(?:max)?\s*(\d+)\s*(?:transfer|transfers|change)", t)
        if m_trf:
            session["max_transfers"] = int(m_trf.group(1))
        # Travel date YYYY-MM-DD
        m_dt = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", t)
        if m_dt:
            session["travel_date"] = m_dt.group(1)
        # Safety preferences
        if any(w in t for w in ("avoid high", "avoid risk", "avoid landslide", "avoid hazard", "susceptib")):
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
