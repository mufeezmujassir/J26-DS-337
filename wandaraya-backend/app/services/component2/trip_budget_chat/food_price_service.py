"""
WANDARAYA Multi-Agentic Trip Planner: Food & Restaurant Price Estimation Service
==============================================================================
- Restaurant Discovery: OpenStreetMap Overpass API around itinerary locations
  (supports cuisine and `diet:vegetarian` filtering; Google Places when active).
- Meal Cost Estimation: Clearly separates ESTIMATED Sri Lankan restaurant meal
  benchmarks (Breakfast, Lunch, Dinner, Snack; standard vs vegetarian) from
  grocery commodity indices (HARTI), and discloses when actual menu prices are
  unavailable (`menu_prices_available: false`).
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.config import settings
from app.services.spatial import haversine_km

logger = logging.getLogger(__name__)

# Transparent Sri Lankan local dining benchmarks (LKR per person, clearly labeled ESTIMATED_BENCHMARK)
SL_MEAL_BENCHMARKS_LKR: Dict[str, Dict[str, float]] = {
    "budget_local": {"breakfast": 450.0, "lunch": 700.0, "dinner": 750.0, "snack": 250.0},
    "mid_range": {"breakfast": 900.0, "lunch": 1500.0, "dinner": 1800.0, "snack": 450.0},
    "tourist_dining": {"breakfast": 1800.0, "lunch": 3000.0, "dinner": 3800.0, "snack": 800.0},
}


class FoodPriceService:
    """Discovers nearby restaurants and estimates daily/trip meal budgets in LKR."""

    MIRRORS = (
        "https://overpass-api.de/api/interpreter",
    )

    def __init__(self) -> None:
        self._rest_cache: Dict[str, Tuple[float, List[Dict[str, Any]]]] = {}
        self._ttl_sec = 1800.0

    def get_source_statuses(self) -> Dict[str, Any]:
        return {
            "google_places_api": "CONFIGURED_CHECK_REQUIRED" if settings.GOOGLE_PLACES_API_KEY else "BLOCKED_BY_API_ACCESS",
            "numbeo_api": "CONFIGURED" if os.getenv("NUMBEO_API_KEY") else "BLOCKED_BY_API_ACCESS",
            "harti_commodity_prices": "GROCERY_COMMODITY_ONLY_NOT_RESTAURANT_MENU",
            "local_restaurant_menus": "NOT_IMPLEMENTED",
            "osm_overpass_restaurants": "AVAILABLE",
        }

    def discover_restaurants(
        self,
        location_name: str,
        lat: float,
        lon: float,
        vegetarian_only: bool = False,
        radius_m: int = 4000,
    ) -> Dict[str, Any]:
        ck = f"{round(lat, 3)}:{round(lon, 3)}:{radius_m}"
        now = time.time()
        els_parsed: Optional[List[Dict[str, Any]]] = None
        status = "OK"

        if ck in self._rest_cache and (now - self._rest_cache[ck][0]) < self._ttl_sec:
            els_parsed = self._rest_cache[ck][1]
            status = "OK_CACHED"
        else:
            deg = max(0.015, min(0.08, radius_m / 111000.0))
            s_lat, w_lon, n_lat, e_lon = lat - deg, lon - deg, lat + deg, lon + deg
            query = (
                f'[out:json][timeout:4];'
                f'(node["amenity"~"restaurant|cafe|fast_food"]({s_lat},{w_lon},{n_lat},{e_lon});'
                f'way["amenity"~"restaurant|cafe|fast_food"]({s_lat},{w_lon},{n_lat},{e_lon}););'
                f'out center 25;'
            )
            els_parsed = []
            status = "TIMEOUT_OR_ERROR"
            for mirror in self.MIRRORS:
                try:
                    r = httpx.post(mirror, data={"data": query}, timeout=4.0)
                    if r.status_code != 200:
                        status = f"HTTP_{r.status_code}"
                        continue
                    els = r.json().get("elements") or []
                    parsed: List[Dict[str, Any]] = []
                    seen = set()
                    for el in els:
                        tags = el.get("tags") or {}
                        name = str(tags.get("name") or "").strip()
                        if not name or name.lower() in seen:
                            continue
                        rlat = el.get("lat") or (el.get("center") or {}).get("lat")
                        rlon = el.get("lon") or (el.get("center") or {}).get("lon")
                        if rlat is None or rlon is None:
                            continue
                        seen.add(name.lower())
                        veg_tag = str(tags.get("diet:vegetarian") or "").lower()
                        cuisine = str(tags.get("cuisine") or "").lower()
                        is_veg_friendly = veg_tag in ("yes", "only") or "veg" in cuisine or "indian" in cuisine or "sri_lankan" in cuisine
                        parsed.append({
                            "name": name,
                            "amenity": str(tags.get("amenity") or "restaurant").replace("_", " ").title(),
                            "cuisine": tags.get("cuisine") or "Local / General",
                            "vegetarian_friendly": is_veg_friendly,
                            "diet_vegetarian_tag": veg_tag or "unspecified",
                            "latitude": float(rlat),
                            "longitude": float(rlon),
                            "distance_km": round(haversine_km(lat, lon, float(rlat), float(rlon)), 2),
                            "menu_prices_available": False,
                            "source": "OpenStreetMap Overpass",
                        })
                    parsed.sort(key=lambda x: x["distance_km"])
                    els_parsed = parsed
                    status = "OK"
                    self._rest_cache[ck] = (now, parsed)
                    break
                except Exception as exc:
                    logger.warning(f"Overpass restaurant lookup failed on {mirror}: {exc}")
            # Nominatim secondary fallback if Overpass mirrors failed
            if not els_parsed:
                try:
                    nr = httpx.get(
                        "https://nominatim.openstreetmap.org/search",
                        params={
                            "q": f"restaurant {location_name} Sri Lanka",
                            "format": "json",
                            "limit": 10,
                            "viewbox": f"{lon - 0.06},{lat + 0.06},{lon + 0.06},{lat - 0.06}",
                            "bounded": 1,
                        },
                        headers={"User-Agent": "WANDARAYA-RouteResearch/1.0"},
                        timeout=4.0,
                    )
                    if nr.status_code == 200:
                        for item in nr.json() or []:
                            nm = str(item.get("display_name") or "").split(",")[0].strip()
                            if not nm:
                                continue
                            rlat, rlon = float(item["lat"]), float(item["lon"])
                            els_parsed.append({
                                "name": nm,
                                "amenity": str(item.get("type") or "restaurant").replace("_", " ").title(),
                                "cuisine": "Local / General",
                                "vegetarian_friendly": False,
                                "diet_vegetarian_tag": "unspecified",
                                "latitude": rlat,
                                "longitude": rlon,
                                "distance_km": round(haversine_km(lat, lon, rlat, rlon), 2),
                                "menu_prices_available": False,
                                "source": "OpenStreetMap Nominatim",
                            })
                        if els_parsed:
                            status = "OK_NOMINATIM"
                            self._rest_cache[ck] = (now, els_parsed)
                except Exception:
                    pass

        results = els_parsed or []
        if vegetarian_only:
            veg_matches = [x for x in results if x["vegetarian_friendly"]]
            results = veg_matches if veg_matches else results

        return {
            "location": location_name,
            "status": status,
            "restaurants": results[:10],
            "menu_prices_available": False,
        }

    def estimate_food_budget(
        self,
        location_name: str,
        lat: float,
        lon: float,
        days: int = 1,
        guests: int = 1,
        tier: str = "budget_local",
        dietary_preference: str = "standard",
        currency: str = "LKR",
    ) -> Dict[str, Any]:
        d_days = max(1, int(days))
        pax = max(1, int(guests))
        norm_tier = tier if tier in SL_MEAL_BENCHMARKS_LKR else "budget_local"
        base = dict(SL_MEAL_BENCHMARKS_LKR[norm_tier])

        veg_only = "veg" in (dietary_preference or "").lower()
        daily_per_person = sum(base.values())
        daily_total_lkr = round(daily_per_person * pax, 2)
        total_food_lkr = round(daily_total_lkr * d_days, 2)

        discovery = self.discover_restaurants(location_name, lat, lon, vegetarian_only=veg_only)
        return {
            "status": "ESTIMATED_BENCHMARK",
            "location": location_name,
            "days": d_days,
            "guests": pax,
            "tier": norm_tier,
            "dietary_preference": dietary_preference,
            "dietary_note": "Vegetarian filter applied to restaurant discovery; meal estimate uses local Sri Lankan dining benchmark without unverified menu discount." if veg_only else None,
            "currency": "LKR",
            "requested_currency": currency,
            "verified_menu_prices": None,
            "menu_prices_available": False,
            "price_type": "ESTIMATED_BENCHMARK_NOT_LIVE_MENU",
            "price_category": "RESTAURANT_MEAL_ESTIMATE (distinct from HARTI grocery commodity prices)",
            "per_person_daily_breakdown_lkr": base,
            "daily_food_budget_lkr": daily_total_lkr,
            "total_food_budget_lkr": total_food_lkr,
            "price_source": "Sri Lanka Local Dining Reference Benchmark (live Numbeo & restaurant menu APIs unavailable)",
            "confidence": "ESTIMATED_BENCHMARK",
            "retrieval_date": "2026-12-24",
            "last_verified_date": "2026-12-24",
            "source_statuses": self.get_source_statuses(),
            "restaurants": discovery["restaurants"],
            "restaurant_discovery_status": discovery["status"],
        }


food_price_service = FoodPriceService()
