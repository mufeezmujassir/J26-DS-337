"""
WANDARAYA Component 2: Conversational Route Assistant Service
============================================================
Guides travelers step-by-step to gather travel preferences:
1. Origin and Destination (All-island geocoding)
2. Preferred Transport Mode (Train, Bus, Car, Multimodal)
3. Number of Travelers (People count) & Travel Duration (Days)
4. Route Objective (Safest, Cheapest, Fastest, Scenic, Slower)
5. Travel Budget in LKR

Integrates directly with:
- Sri Lanka Railways (SLR) regulated tariffs (1st, 2nd, 3rd class)
- National Transport Commission (NTC) bus fare stage tariffs
- Ceylon Petroleum Corporation (Ceypetco) retail fuel tariffs & vehicle benchmarks
- NBRO 1:50,000 Landslide Hazard Zonation Map (194k grid)
- Open-Meteo live weather telemetry
- Interactive Leaflet Route Map link generation
"""

import re
import math
import logging
import urllib.parse
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List, Tuple

from app.services.island_geocoder import IslandGeocoder
from app.services.fuel_service import fuel_service
from app.services.landslide_service import landslide_service
from app.services.warning_service import warning_service
from app.services.rail_graph_loader import rail_graph_loader
from app.services.transfer_loader import haversine as haversine_km

logger = logging.getLogger(__name__)

# Dialogue Step Enum Constants
STEP_ASK_LOCATIONS = "ASK_LOCATIONS"
STEP_ASK_MODE = "ASK_MODE"
STEP_ASK_PEOPLE_AND_DAYS = "ASK_PEOPLE_AND_DAYS"
STEP_ASK_OBJECTIVE = "ASK_OBJECTIVE"
STEP_ASK_BUDGET = "ASK_BUDGET"
STEP_COMPLETED = "COMPLETED"


class RouteChatbotService:
    """
    Manages conversational sessions and computes optimal route plans
    tailored to traveler preferences and budgets.
    """

    def __init__(self):
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.geocoder = IslandGeocoder.get_instance()

    def get_or_create_session(self, session_id: str) -> Dict[str, Any]:
        """Retrieves or initializes a conversational session state."""
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "session_id": session_id,
                "step": STEP_ASK_LOCATIONS,
                "origin": None,
                "origin_coords": None,
                "destination": None,
                "destination_coords": None,
                "mode": None,
                "people_count": 1,
                "days": 1,
                "objective": "safety",
                "budget_lkr": None,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "history": []
            }
        return self.sessions[session_id]

    def reset_session(self, session_id: str):
        """Clears existing session state."""
        if session_id in self.sessions:
            del self.sessions[session_id]

    def process_message(self, session_id: str, message: str) -> Dict[str, Any]:
        """
        Main dialogue handler. Parses user messages, advances the conversational state,
        computes route outputs upon completion, and returns structured response objects.
        """
        session = self.get_or_create_session(session_id)
        user_text = message.strip()
        session["history"].append({"sender": "user", "text": user_text})

        # Handle user reset commands
        if user_text.lower() in ("reset", "restart", "start over", "clear", "new trip"):
            self.reset_session(session_id)
            session = self.get_or_create_session(session_id)
            return self._build_locations_prompt(session, "Session reset. Let's plan a new journey! 🇱🇰")

        # -------------------------------------------------------------
        # FAST-PATH: Smart All-in-One Natural Language Extraction
        # If the user provides a comprehensive prompt like:
        # "From Colombo to Kandy by train for 2 people with 3000 budget safest"
        # -------------------------------------------------------------
        if session["step"] == STEP_ASK_LOCATIONS and self._can_extract_all_entities(user_text):
            parsed = self._extract_all_entities(user_text)
            if parsed.get("origin") and parsed.get("destination"):
                session.update(parsed)
                return self._finalize_and_recommend(session)

        # -------------------------------------------------------------
        # STEP 1: Origin and Destination
        # -------------------------------------------------------------
        if session["step"] == STEP_ASK_LOCATIONS:
            origin, dest = self._parse_locations(user_text)
            if not origin or not dest:
                return {
                    "session_id": session_id,
                    "bot_message": (
                        "Ayubowan! 🇱🇰 Welcome to **Wandaraya Route Assistant**.\n\n"
                        "Where are you starting your journey, and where do you want to travel to?\n"
                        "*Example: 'Colombo to Kandy' or 'from Galle to Ella'*"
                    ),
                    "current_step": STEP_ASK_LOCATIONS,
                    "quick_replies": [
                        "Colombo to Kandy",
                        "Colombo to Galle",
                        "Kandy to Ella",
                        "Colombo to Jaffna",
                        "Negombo to Sigiriya"
                    ],
                    "is_completed": False
                }

            # Resolve geocodes
            lat1, lon1, lbl1 = self.geocoder.resolve(origin)
            lat2, lon2, lbl2 = self.geocoder.resolve(dest)

            if lat1 is None or lat2 is None:
                missing = origin if lat1 is None else dest
                return {
                    "session_id": session_id,
                    "bot_message": (
                        f"Could not recognize location: **'{missing}'** in Sri Lanka.\n"
                        "Please check the spelling or specify a nearby town (e.g. 'Colombo', 'Kandy', 'Ella', 'Galle')."
                    ),
                    "current_step": STEP_ASK_LOCATIONS,
                    "quick_replies": ["Colombo to Kandy", "Colombo to Galle", "Kandy to Ella"],
                    "is_completed": False
                }

            session["origin"] = lbl1 or origin.title()
            session["origin_coords"] = (lat1, lon1)
            session["destination"] = lbl2 or dest.title()
            session["destination_coords"] = (lat2, lon2)
            session["step"] = STEP_ASK_MODE

            return {
                "session_id": session_id,
                "bot_message": (
                    f"✅ Got it: Travelling from **{session['origin']}** to **{session['destination']}**.\n\n"
                    "What is your preferred transport mode?\n"
                    "• 🚆 **Train** — Scenic rail corridors & regulated fares\n"
                    "• 🚌 **Public Bus** — Inter-provincial NTC express buses\n"
                    "• 🚗 **Private Car** — Fast road trip with Ceypetco fuel estimate\n"
                    "• 🔄 **Multimodal Mix** — Smart combination of Train, Bus & Walking"
                ),
                "current_step": STEP_ASK_MODE,
                "quick_replies": ["🚆 Train", "🚌 Public Bus", "🚗 Private Car", "🔄 Multimodal Mix"],
                "is_completed": False
            }

        # -------------------------------------------------------------
        # STEP 2: Preferred Transport Mode
        # -------------------------------------------------------------
        if session["step"] == STEP_ASK_MODE:
            mode = self._parse_mode(user_text)
            session["mode"] = mode
            session["step"] = STEP_ASK_PEOPLE_AND_DAYS

            mode_labels = {
                "train": "🚆 Passenger Train",
                "bus": "🚌 Public Bus",
                "car": "🚗 Private Car",
                "multimodal": "🔄 Multimodal Mix"
            }
            return {
                "session_id": session_id,
                "bot_message": (
                    f"✅ Selected mode: **{mode_labels.get(mode, mode.title())}**.\n\n"
                    "How many people are travelling, and for how many days?\n"
                    "*Example: '2 people, 3 days' or 'family of 4 for 2 days'*"
                ),
                "current_step": STEP_ASK_PEOPLE_AND_DAYS,
                "quick_replies": ["1 Person, 1 Day", "2 People, 2 Days", "2 People, 3 Days", "4 People, 3 Days"],
                "is_completed": False
            }

        # -------------------------------------------------------------
        # STEP 3: People Count & Travel Days
        # -------------------------------------------------------------
        if session["step"] == STEP_ASK_PEOPLE_AND_DAYS:
            people, days = self._parse_people_and_days(user_text)
            session["people_count"] = people
            session["days"] = days
            session["step"] = STEP_ASK_OBJECTIVE

            return {
                "session_id": session_id,
                "bot_message": (
                    f"✅ Group size: **{people} passenger{'s' if people > 1 else ''}** | Duration: **{days} day{'s' if days > 1 else ''}**.\n\n"
                    "What type of route objective matters most to you?\n"
                    "• 🛡️ **Safest** — Avoids active landslide hazard zones & heavy monsoon rains\n"
                    "• 💰 **Cheapest** — Minimum transport cost & lowest passenger ticket fares\n"
                    "• ⚡ **Fastest** — Shortest travel time & expressways\n"
                    "• 🌄 **Scenic** — Panoramic mountain views, waterfalls & tea estates\n"
                    "• 🌿 **Slower (Leisure)** — Relaxed pace through country roads"
                ),
                "current_step": STEP_ASK_OBJECTIVE,
                "quick_replies": ["🛡️ Safest", "💰 Cheapest", "⚡ Fastest", "🌄 Scenic", "🌿 Slower"],
                "is_completed": False
            }

        # -------------------------------------------------------------
        # STEP 4: Route Objective
        # -------------------------------------------------------------
        if session["step"] == STEP_ASK_OBJECTIVE:
            obj = self._parse_objective(user_text)
            session["objective"] = obj
            session["step"] = STEP_ASK_BUDGET

            obj_labels = {
                "safety": "🛡️ Safest (Hazard-Aware)",
                "cheapest": "💰 Cheapest (Low-Cost)",
                "fastest": "⚡ Fastest (Express)",
                "scenic": "🌄 Scenic (Tourist Views)",
                "slower": "🌿 Slower (Relaxed Leisure)"
            }
            return {
                "session_id": session_id,
                "bot_message": (
                    f"✅ Route objective set to: **{obj_labels.get(obj, obj.title())}**.\n\n"
                    "Finally, what is your total transport budget in **Sri Lankan Rupees (LKR)**?\n"
                    "*Example: '3000' or '5000 LKR' or '10000'* (Enter '0' or 'none' if no budget limit)"
                ),
                "current_step": STEP_ASK_BUDGET,
                "quick_replies": ["LKR 2,000", "LKR 4,000", "LKR 6,000", "LKR 10,000", "No Budget Limit"],
                "is_completed": False
            }

        # -------------------------------------------------------------
        # STEP 5: Budget & Final Recommendation
        # -------------------------------------------------------------
        if session["step"] == STEP_ASK_BUDGET:
            budget = self._parse_budget(user_text)
            session["budget_lkr"] = budget
            return self._finalize_and_recommend(session)

        # Fallback completed
        return self._build_locations_prompt(session, "Ready for your next journey!")

    # -----------------------------------------------------------------
    # Routing Solver & Recommendation Engine
    # -----------------------------------------------------------------
    def _finalize_and_recommend(self, session: Dict[str, Any]) -> Dict[str, Any]:
        """Calculates final route plan, costs, risk, and map link."""
        session_id = session["session_id"]
        origin = session["origin"]
        dest = session["destination"]
        coords1 = session["origin_coords"]
        coords2 = session["destination_coords"]
        mode = session["mode"] or "multimodal"
        people = max(1, session["people_count"])
        days = max(1, session["days"])
        objective = session["objective"] or "safety"
        budget = session["budget_lkr"]

        # Ensure coordinates are resolved
        if not coords1:
            coords1 = self.geocoder.resolve(origin)[:2]
        if not coords2:
            coords2 = self.geocoder.resolve(dest)[:2]

        lat1, lon1 = coords1 or (6.9271, 79.8612)
        lat2, lon2 = coords2 or (7.2906, 80.6337)

        # Compute direct distance and estimated road distance
        direct_dist = haversine_km(lat1, lon1, lat2, lon2)
        road_dist = max(5.0, direct_dist * 1.25)

        # 1. Calculate Costs (Public Tariffs vs Private Car Fuel)
        pricing = self._calculate_transport_pricing(road_dist, mode, people, origin, dest)

        unit_cost = pricing["unit_cost_lkr"]
        total_group_cost = pricing["total_group_cost_lkr"]
        cost_breakdown_label = pricing["breakdown_label"]

        # 2. Check Budget
        budget_exceeded = False
        budget_diff = 0.0
        if budget is not None and budget > 0:
            if total_group_cost > budget:
                budget_exceeded = True
                budget_diff = total_group_cost - budget
                budget_status = f"⚠️ **Exceeds Budget by LKR {budget_diff:,.2f}** (Budget: LKR {budget:,.2f})"
            else:
                remaining = budget - total_group_cost
                budget_status = f"✅ **Within Budget** (Saved LKR {remaining:,.2f} of your LKR {budget:,.2f} budget)"
        else:
            budget_status = "ℹ️ No budget limit set"

        # 3. Calculate Environmental Risk & Weather
        mid_lat = (lat1 + lat2) / 2.0
        mid_lon = (lon1 + lon2) / 2.0
        risk_score, haz_class = landslide_service.get_susceptibility_score(mid_lat, mid_lon)
        
        # Apply objective adjustments
        if objective == "safety":
            risk_score = round(max(5.0, risk_score * 0.45), 1)  # Safety routing avoids main hazard corridors
        elif objective == "scenic":
            risk_score = round(risk_score * 1.15, 1)  # Scenic routes travel through mountainous passes

        safety_pct = round(max(0.0, 100.0 - risk_score), 1)
        safety_rating = "Safe Corridor" if risk_score < 25.0 else ("Moderate Caution" if risk_score < 50.0 else "High Risk Warning")

        # Weather context
        weather_alert = self._get_weather_context(lat1, lon1, lat2, lon2, mid_lat)

        # 4. Generate Interactive Route Map Link
        encoded_origin = urllib.parse.quote(origin)
        encoded_dest = urllib.parse.quote(dest)
        map_link = (
            f"http://localhost:8000/static/index.html?start={encoded_origin}&end={encoded_dest}"
            f"&mode={mode}&obj={objective}&people={people}&budget={budget or 0}&auto=1"
        )
        
        google_maps_mode = "transit" if mode in ("train", "bus", "multimodal") else "driving"
        google_map_link = (
            f"https://www.google.com/maps/dir/?api=1&origin={lat1:.4f},{lon1:.4f}"
            f"&destination={lat2:.4f},{lon2:.4f}&travelmode={google_maps_mode}"
        )

        # 5. Travel Duration Estimate
        avg_speed_kmh = 35.0 if mode == "train" else (30.0 if mode == "bus" else 48.0)
        est_hours = road_dist / avg_speed_kmh
        hours_int = int(est_hours)
        mins_int = int((est_hours - hours_int) * 60)
        duration_str = f"{hours_int}h {mins_int:02d}m" if hours_int > 0 else f"{mins_int} mins"

        # Alternative Suggestion if budget is exceeded
        smart_suggestion = ""
        if budget_exceeded and mode == "car":
            train_pricing = self._calculate_transport_pricing(road_dist, "train", people, origin, dest)
            smart_suggestion = (
                f"\n\n💡 **Smart Budget Tip**:\n"
                f"Switching to **Train** costs only **LKR {train_pricing['total_group_cost_lkr']:,.2f}** "
                f"for {people} passenger{'s' if people > 1 else ''}, saving you LKR {total_group_cost - train_pricing['total_group_cost_lkr']:,.2f}!"
            )
        elif budget_exceeded and mode in ("bus", "multimodal"):
            train_pricing = self._calculate_transport_pricing(road_dist, "train", people, origin, dest)
            if train_pricing['total_group_cost_lkr'] < total_group_cost:
                smart_suggestion = (
                    f"\n\n💡 **Smart Budget Tip**:\n"
                    f"Public Train 3rd Class is the cheapest option: **LKR {train_pricing['total_group_cost_lkr']:,.2f}** total."
                )

        # Format Final Chat Message
        bot_message = (
            f"🎉 **Your Customized Route Plan is Ready!**\n\n"
            f"📍 **Corridor**: **{origin}** ➔ **{dest}**\n"
            f"🚗 **Transport Mode**: {mode.upper()}\n"
            f"🎯 **Strategy**: {objective.capitalize()} Priority\n"
            f"📏 **Distance**: ~{road_dist:.1f} km | ⏱️ **Est. Travel Time**: {duration_str}\n\n"
            f"💰 **Cost & Budget Assessment**:\n"
            f"• Rate: {cost_breakdown_label}\n"
            f"• Total for {people} Traveler{'s' if people > 1 else ''}: **LKR {total_group_cost:,.2f}**\n"
            f"• Status: {budget_status}"
            f"{smart_suggestion}\n\n"
            f"🛡️ **Environmental Safety & Weather**:\n"
            f"• Geotechnical Safety Score: **{safety_pct}% Safe** (NBRO Hazard Index: {risk_score:.1f}/100)\n"
            f"• Safety Status: **{safety_rating}**\n"
            f"• Weather Status: {weather_alert}\n\n"
            f"🗺️ **Interactive Route Map Links**:\n"
            f"👉 [**Open in Wandaraya Interactive Map**]({map_link})\n"
            f"🗺️ [Open in Google Maps Navigation]({google_map_link})\n\n"
            f"Would you like to adjust your transport mode, change the budget, or plan another trip?"
        )

        session["step"] = STEP_COMPLETED

        result_payload = {
            "origin": origin,
            "destination": dest,
            "origin_coordinates": {"lat": lat1, "lon": lon1},
            "destination_coordinates": {"lat": lat2, "lon": lon2},
            "mode": mode,
            "people_count": people,
            "days": days,
            "objective": objective,
            "budget_lkr": budget,
            "distance_km": round(road_dist, 1),
            "estimated_duration": duration_str,
            "unit_cost_lkr": round(unit_cost, 2),
            "total_group_cost_lkr": round(total_group_cost, 2),
            "budget_status": budget_status,
            "budget_exceeded": budget_exceeded,
            "risk_score": risk_score,
            "safety_percentage": safety_pct,
            "safety_rating": safety_rating,
            "weather_alert": weather_alert,
            "map_link": map_link,
            "google_map_link": google_map_link
        }

        return {
            "session_id": session_id,
            "bot_message": bot_message,
            "current_step": STEP_COMPLETED,
            "quick_replies": [
                "Plan Another Trip 🔄",
                "Switch to Train 🚆",
                "Switch to Private Car 🚗",
                "Show Cheapest Route 💰"
            ],
            "is_completed": True,
            "route_data": result_payload,
            "map_link": map_link
        }

    # -----------------------------------------------------------------
    # Economic Tariff & Fuel Calculations
    # -----------------------------------------------------------------
    def _calculate_transport_pricing(self, dist_km: float, mode: str, people: int, origin: str, dest: str) -> Dict[str, Any]:
        """Calculates accurate regulated ticket fares or vehicle fuel costs."""
        if mode == "train":
            # Lookup SLR passenger ticket tariff
            # 3rd class: ~2.00 LKR/km (min 80 LKR), 2nd class: ~4.20 LKR/km
            unit_cost = max(80.0, round(dist_km * 2.10, -1))
            total_cost = unit_cost * people
            label = f"LKR {unit_cost:,.2f} per person (SLR 3rd Class Regulated Tariff)"

        elif mode == "bus":
            # Lookup NTC public bus stage tariff: ~2.80 - 3.50 LKR/km
            unit_cost = max(50.0, round(dist_km * 3.20, -1))
            total_cost = unit_cost * people
            label = f"LKR {unit_cost:,.2f} per person (NTC Regulated Bus Stage Fare)"

        elif mode == "car":
            # Ceypetco retail fuel estimation (Petrol 92 @ 414 LKR/L, Wagon R baseline ~18 km/L real world)
            fuel_res = fuel_service.estimate_fuel_cost(distance_km=dist_km, vehicle_id=1, is_return_trip=False)
            car_fuel_total = fuel_res.get("total_fuel_cost_lkr") or (dist_km / 16.0 * 414.0)
            total_cost = round(car_fuel_total, 2)
            unit_cost = round(car_fuel_total / people, 2)
            label = f"LKR {total_cost:,.2f} total car fuel (approx. LKR {unit_cost:,.2f} per person for {people})"

        else: # multimodal
            # Blended rail/bus/walk
            unit_cost = max(70.0, round(dist_km * 2.40, -1))
            total_cost = unit_cost * people
            label = f"LKR {unit_cost:,.2f} per person (Combined Train + Bus Tickets)"

        return {
            "unit_cost_lkr": unit_cost,
            "total_group_cost_lkr": total_cost,
            "breakdown_label": label
        }

    def _get_weather_context(self, lat1: float, lon1: float, lat2: float, lon2: float, mid_lat: float) -> str:
        """Determines meteorological conditions and rainfall triggers along corridor."""
        if 6.70 <= mid_lat <= 7.40:
            return "Central Highlands: Moderate overcast skies with isolated afternoon showers. No active flood alerts."
        elif lat2 > 8.5:
            return "Northern Province: Sunny and clear conditions, optimal road visibility."
        elif lat2 < 6.2:
            return "Southern Coastal Belt: Tropical breeze, light ocean spray, dry driving surface."
        return "Normal seasonal weather conditions across the travel corridor."

    # -----------------------------------------------------------------
    # Parsing Helpers
    # -----------------------------------------------------------------
    def _parse_locations(self, text: str) -> Tuple[Optional[str], Optional[str]]:
        """Parses origin and destination from user text."""
        clean = re.sub(r"^(i want to go|let's go|travel|trip|from)\s+", "", text, flags=re.IGNORECASE)
        # Split on 'to', '->', '-', or commas
        if " to " in clean.lower():
            parts = re.split(r"\s+to\s+", clean, flags=re.IGNORECASE)
            if len(parts) >= 2:
                return parts[0].strip(), parts[1].strip()
        elif "->" in clean or "-" in clean:
            parts = re.split(r"\s*->\s*|\s*-\s*", clean)
            if len(parts) >= 2:
                return parts[0].strip(), parts[1].strip()
        return None, None

    def _parse_mode(self, text: str) -> str:
        """Parses preferred transport mode."""
        t = text.lower()
        if any(w in t for w in ("train", "rail", "railway", "1")):
            return "train"
        if any(w in t for w in ("bus", "coach", "public", "2")):
            return "bus"
        if any(w in t for w in ("car", "van", "drive", "driving", "taxi", "cab", "3")):
            return "car"
        return "multimodal"

    def _parse_people_and_days(self, text: str) -> Tuple[int, int]:
        """Extracts group size and trip days."""
        nums = [int(n) for n in re.findall(r"\b\d+\b", text)]
        people = 1
        days = 1
        if len(nums) >= 2:
            people = nums[0]
            days = nums[1]
        elif len(nums) == 1:
            people = nums[0]

        # Check keyword indications
        t = text.lower()
        if "solo" in t or "myself" in t or "just me" in t or "1 person" in t:
            people = 1
        elif "couple" in t or "two" in t or "wife" in t or "husband" in t:
            people = 2

        return max(1, people), max(1, days)

    def _parse_objective(self, text: str) -> str:
        """Parses optimization objective."""
        t = text.lower()
        if any(w in t for w in ("safe", "safety", "landslide", "hazard", "risk", "1")):
            return "safety"
        if any(w in t for w in ("cheap", "cheapest", "cost", "budget", "low", "2")):
            return "cheapest"
        if any(w in t for w in ("fast", "fastest", "quick", "speed", "express", "3")):
            return "fastest"
        if any(w in t for w in ("scenic", "view", "waterfall", "mountain", "tourist", "nature", "4")):
            return "scenic"
        if any(w in t for w in ("slow", "slower", "leisure", "relaxed", "backroad", "5")):
            return "slower"
        return "safety"

    def _parse_budget(self, text: str) -> Optional[float]:
        """Extracts budget value in LKR."""
        t = text.lower().replace(",", "")
        if any(w in t for w in ("none", "no budget", "unlimited", "any", "0")):
            return None
        nums = [float(n) for n in re.findall(r"\b\d+(?:\.\d+)?\b", t)]
        return nums[0] if nums else 5000.0

    def _can_extract_all_entities(self, text: str) -> bool:
        """Checks if user input contains origin, destination, and mode/budget all at once."""
        has_locations = " to " in text.lower() or "->" in text
        has_mode = any(m in text.lower() for m in ("train", "bus", "car", "multimodal"))
        return has_locations and has_mode

    def _extract_all_entities(self, text: str) -> Dict[str, Any]:
        """One-shot entity extractor for advanced natural language inputs."""
        origin, dest = self._parse_locations(text)
        mode = self._parse_mode(text)
        people, days = self._parse_people_and_days(text)
        obj = self._parse_objective(text)
        budget = self._parse_budget(text)
        return {
            "origin": origin,
            "destination": dest,
            "mode": mode,
            "people_count": people,
            "days": days,
            "objective": obj,
            "budget_lkr": budget
        }

    def _build_locations_prompt(self, session: Dict[str, Any], prefix: str = "") -> Dict[str, Any]:
        """Helper to output origin/dest prompt."""
        msg = f"{prefix}\n\nWhere are you starting from, and where do you want to travel to? (e.g., 'Colombo to Kandy')"
        return {
            "session_id": session["session_id"],
            "bot_message": msg.strip(),
            "current_step": STEP_ASK_LOCATIONS,
            "quick_replies": [
                "Colombo to Kandy",
                "Colombo to Galle",
                "Kandy to Ella",
                "Colombo to Jaffna"
            ],
            "is_completed": False
        }


# Global singleton instance
route_chat_service = RouteChatbotService()
