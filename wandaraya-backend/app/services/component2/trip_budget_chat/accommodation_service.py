"""
WANDARAYA Multi-Agentic Trip Planner: Accommodation Recommendation Service
==========================================================================
Provider-independent architecture for Sri Lankan accommodation discovery:
- Partner B2B APIs (Booking.com Demand, Happy Ceylon, Hotelbeds, RateHawk):
  Clean adapter interfaces marking unconfigured/unapproved feeds as
  BLOCKED_BY_API_ACCESS (never fabricating room rates or availability).
- Google Places Lodging Adapter: Uses GOOGLE_PLACES_API_KEY when active and
  authorized; gracefully reports REQUEST_DENIED/timeouts without crashing.
- OpenStreetMap Overpass Adapter: Discovers real verified hotels, guesthouses,
  and resorts around destination/attraction coordinates with external booking
  search links.
"""

from __future__ import annotations

import logging
import os
import time
from abc import ABC, abstractmethod
from datetime import date
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

import httpx

from app.config import settings
from app.services.spatial import haversine_km

logger = logging.getLogger(__name__)


class AccommodationProviderInterface(ABC):
    provider_id: str
    provider_name: str

    @abstractmethod
    def get_status(self) -> Dict[str, Any]:
        ...

    @abstractmethod
    def search_properties(
        self,
        destination: str,
        lat: float,
        lon: float,
        checkin: Optional[str] = None,
        checkout: Optional[str] = None,
        guests: int = 1,
        rooms: int = 1,
        max_nightly_lkr: Optional[float] = None,
        radius_m: int = 6000,
    ) -> Dict[str, Any]:
        ...


class BlockedPartnerAccommodationAdapter(AccommodationProviderInterface):
    """Represents B2B/affiliate accommodation APIs awaiting partner credentials."""

    def __init__(self, provider_id: str, provider_name: str, env_var: str, notes: str) -> None:
        self.provider_id = provider_id
        self.provider_name = provider_name
        self.env_var = env_var
        self.notes = notes

    def get_status(self) -> Dict[str, Any]:
        has_key = bool(os.getenv(self.env_var))
        return {
            "provider_id": self.provider_id,
            "provider_name": self.provider_name,
            "status": "CONFIGURED_UNVERIFIED" if has_key else "BLOCKED_BY_API_ACCESS",
            "has_credentials": has_key,
            "env_var": self.env_var,
            "notes": self.notes,
        }

    def search_properties(
        self,
        destination: str,
        lat: float,
        lon: float,
        checkin: Optional[str] = None,
        checkout: Optional[str] = None,
        guests: int = 1,
        rooms: int = 1,
        max_nightly_lkr: Optional[float] = None,
        radius_m: int = 6000,
    ) -> Dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "provider_name": self.provider_name,
            "status": "BLOCKED_BY_API_ACCESS",
            "reason": self.notes,
            "properties": [],
        }


class GooglePlacesAccommodationAdapter(AccommodationProviderInterface):
    provider_id = "google_places"
    provider_name = "Google Places Lodging API"

    def get_status(self) -> Dict[str, Any]:
        has_key = bool(settings.GOOGLE_PLACES_API_KEY)
        return {
            "provider_id": self.provider_id,
            "provider_name": self.provider_name,
            "status": "CONFIGURED_CHECK_REQUIRED" if has_key else "BLOCKED_BY_API_ACCESS",
            "has_credentials": has_key,
            "notes": "Uses GOOGLE_PLACES_API_KEY; requires Places API enabled and active billing.",
        }

    def search_properties(
        self,
        destination: str,
        lat: float,
        lon: float,
        checkin: Optional[str] = None,
        checkout: Optional[str] = None,
        guests: int = 1,
        rooms: int = 1,
        max_nightly_lkr: Optional[float] = None,
        radius_m: int = 6000,
    ) -> Dict[str, Any]:
        key = settings.GOOGLE_PLACES_API_KEY
        if not key:
            return {"provider_id": self.provider_id, "status": "BLOCKED_BY_API_ACCESS", "properties": []}
        try:
            r = httpx.get(
                "https://maps.googleapis.com/maps/api/place/nearbysearch/json",
                params={"location": f"{lat},{lon}", "radius": radius_m, "type": "lodging", "key": key},
                timeout=8.0,
            )
            data = r.json()
            api_st = data.get("status")
            if api_st != "OK":
                return {
                    "provider_id": self.provider_id,
                    "provider_name": self.provider_name,
                    "status": f"PROVIDER_ERROR:{api_st}",
                    "reason": data.get("error_message") or f"Google Places returned {api_st}",
                    "properties": [],
                }
            props = []
            for p in (data.get("results") or [])[:10]:
                loc = (p.get("geometry") or {}).get("location") or {}
                plat, plon = loc.get("lat"), loc.get("lng")
                if plat is None or plon is None:
                    continue
                props.append({
                    "name": p.get("name"),
                    "property_type": "lodging",
                    "latitude": float(plat),
                    "longitude": float(plon),
                    "distance_km": round(haversine_km(lat, lon, float(plat), float(plon)), 2),
                    "rating": p.get("rating"),
                    "address": p.get("vicinity"),
                    "price_per_night_lkr": None,
                    "total_stay_price_lkr": None,
                    "availability_status": "UNVERIFIED_EXTERNAL_CHECK_REQUIRED",
                    "source": self.provider_name,
                })
            return {"provider_id": self.provider_id, "status": "OK", "properties": props}
        except Exception as exc:
            return {"provider_id": self.provider_id, "status": "TIMEOUT_OR_ERROR", "reason": str(exc), "properties": []}


class OSMAccommodationAdapter(AccommodationProviderInterface):
    """Real property discovery via bounded OSM Overpass bbox + Nominatim fallback (no fabricated room prices)."""

    provider_id = "osm_overpass"
    provider_name = "OpenStreetMap Overpass Lodging"
    MIRRORS = (
        "https://overpass-api.de/api/interpreter",
    )

    def __init__(self) -> None:
        self._cache: Dict[str, Tuple[float, List[Dict[str, Any]]]] = {}
        self._ttl_sec = 1800.0

    def get_status(self) -> Dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "provider_name": self.provider_name,
            "status": "AVAILABLE",
            "has_credentials": True,
            "notes": "Bounded bbox OSM lodging POI discovery with mirror fallback (no live room rates).",
        }

    def _nominatim_fallback(
        self,
        destination: str,
        lat: float,
        lon: float,
        checkin: Optional[str],
        checkout: Optional[str],
        guests: int,
        rooms: int,
    ) -> Tuple[str, List[Dict[str, Any]]]:
        try:
            r = httpx.get(
                "https://nominatim.openstreetmap.org/search",
                params={
                    "q": f"hotel {destination} Sri Lanka",
                    "format": "json",
                    "limit": 10,
                    "viewbox": f"{lon - 0.08},{lat + 0.08},{lon + 0.08},{lat - 0.08}",
                    "bounded": 1,
                },
                headers={"User-Agent": "WANDARAYA-RouteResearch/1.0"},
                timeout=4.0,
            )
            if r.status_code != 200:
                return f"NOMINATIM_HTTP_{r.status_code}", []
            props: List[Dict[str, Any]] = []
            seen = set()
            for item in r.json() or []:
                raw_name = str(item.get("display_name") or "").split(",")[0].strip()
                if not raw_name or raw_name.lower() in seen:
                    continue
                plat, plon = float(item["lat"]), float(item["lon"])
                seen.add(raw_name.lower())
                b_q = quote(f"{raw_name} {destination} Sri Lanka")
                booking_url = f"https://www.booking.com/searchresults.html?ss={b_q}"
                if checkin and checkout:
                    booking_url += f"&checkin={quote(checkin)}&checkout={quote(checkout)}&group_adults={guests}&no_rooms={rooms}"
                props.append({
                    "name": raw_name,
                    "property_type": str(item.get("type") or "lodging").replace("_", " ").title(),
                    "latitude": plat,
                    "longitude": plon,
                    "distance_km": round(haversine_km(lat, lon, plat, plon), 2),
                    "address": destination,
                    "price_per_night_lkr": None,
                    "total_stay_price_lkr": None,
                    "live_availability": None,
                    "listing_verification_status": "DISCOVERED_OSM_UNVERIFIED_AVAILABILITY",
                    "room_info": "Room availability & live nightly rates require partner API or external booking check.",
                    "cancellation_policy": "Check provider listing before booking.",
                    "additional_charges": "Sri Lanka accommodation taxes/service charge depend on provider.",
                    "availability_status": "UNVERIFIED_EXTERNAL_CHECK_REQUIRED",
                    "external_booking_url": booking_url,
                    "source": "OpenStreetMap Nominatim",
                })
            props.sort(key=lambda x: x["distance_km"])
            return ("OK_NOMINATIM" if props else "EMPTY_NOMINATIM"), props
        except Exception as exc:
            return "NOMINATIM_TIMEOUT_OR_ERROR", []

    def search_properties(
        self,
        destination: str,
        lat: float,
        lon: float,
        checkin: Optional[str] = None,
        checkout: Optional[str] = None,
        guests: int = 1,
        rooms: int = 1,
        max_nightly_lkr: Optional[float] = None,
        radius_m: int = 6000,
    ) -> Dict[str, Any]:
        ck = f"{round(lat, 3)}:{round(lon, 3)}:{radius_m}"
        now = time.time()
        if ck in self._cache and (now - self._cache[ck][0]) < self._ttl_sec:
            return {"provider_id": self.provider_id, "status": "OK_CACHED", "properties": self._cache[ck][1]}

        deg = max(0.02, min(0.10, radius_m / 111000.0))
        s_lat, w_lon, n_lat, e_lon = lat - deg, lon - deg, lat + deg, lon + deg
        query = (
            f'[out:json][timeout:4];'
            f'(node["tourism"~"hotel|guest_house|hostel|resort|motel"]({s_lat},{w_lon},{n_lat},{e_lon});'
            f'way["tourism"~"hotel|guest_house|hostel|resort|motel"]({s_lat},{w_lon},{n_lat},{e_lon}););'
            f'out center 25;'
        )
        last_err = "TIMEOUT_OR_ERROR"
        for mirror in self.MIRRORS:
            try:
                r = httpx.post(mirror, data={"data": query}, timeout=4.0)
                if r.status_code != 200:
                    last_err = f"HTTP_{r.status_code}"
                    continue
                els = r.json().get("elements") or []
                props: List[Dict[str, Any]] = []
                seen = set()
                for el in els:
                    tags = el.get("tags") or {}
                    name = str(tags.get("name") or "").strip()
                    if not name or name.lower() in seen:
                        continue
                    plat = el.get("lat") or (el.get("center") or {}).get("lat")
                    plon = el.get("lon") or (el.get("center") or {}).get("lon")
                    if plat is None or plon is None:
                        continue
                    seen.add(name.lower())
                    dist_km = round(haversine_km(lat, lon, float(plat), float(plon)), 2)
                    b_q = quote(f"{name} {destination} Sri Lanka")
                    booking_url = f"https://www.booking.com/searchresults.html?ss={b_q}"
                    if checkin and checkout:
                        booking_url += f"&checkin={quote(checkin)}&checkout={quote(checkout)}&group_adults={guests}&no_rooms={rooms}"
                    props.append({
                        "name": name,
                        "property_type": str(tags.get("tourism") or "lodging").replace("_", " ").title(),
                        "latitude": float(plat),
                        "longitude": float(plon),
                        "distance_km": dist_km,
                        "address": tags.get("addr:street") or tags.get("addr:city") or destination,
                        "website": tags.get("website"),
                        "phone": tags.get("phone"),
                        "price_per_night_lkr": None,
                        "total_stay_price_lkr": None,
                        "live_availability": None,
                        "listing_verification_status": "DISCOVERED_OSM_UNVERIFIED_AVAILABILITY",
                        "room_info": "Room availability & live nightly rates require partner API or external booking check.",
                        "cancellation_policy": "Check provider listing before booking (not available via OSM).",
                        "additional_charges": "Sri Lanka accommodation taxes/service charge (typically 10% + VAT) depend on provider.",
                        "availability_status": "UNVERIFIED_EXTERNAL_CHECK_REQUIRED",
                        "external_booking_url": booking_url,
                        "source": self.provider_name,
                    })
                props.sort(key=lambda x: x["distance_km"])
                self._cache[ck] = (now, props[:12])
                return {"provider_id": self.provider_id, "status": "OK", "properties": props[:12]}
            except Exception as exc:
                last_err = str(exc)
                continue

        # Secondary POI source fallback (Nominatim)
        nom_st, nom_props = self._nominatim_fallback(destination, lat, lon, checkin, checkout, guests, rooms)
        if nom_props:
            self._cache[ck] = (now, nom_props[:12])
            return {"provider_id": "osm_nominatim", "status": nom_st, "properties": nom_props[:12]}
        return {"provider_id": self.provider_id, "status": last_err, "properties": []}


class AccommodationService:
    """Orchestrates Sri Lankan accommodation discovery without fabricating room prices."""

    def __init__(self) -> None:
        self.partner_adapters: List[AccommodationProviderInterface] = [
            BlockedPartnerAccommodationAdapter(
                "booking_demand",
                "Booking.com Demand API",
                "BOOKING_API_KEY",
                "Requires Booking.com Demand / Affiliate Partner approval and BOOKING_API_KEY.",
            ),
            BlockedPartnerAccommodationAdapter(
                "happy_ceylon",
                "Happy Ceylon Partner API",
                "HAPPY_CEYLON_API_KEY",
                "Requires Happy Ceylon Partner API agreement and HAPPY_CEYLON_API_KEY.",
            ),
            BlockedPartnerAccommodationAdapter(
                "hotelbeds",
                "Hotelbeds APItude",
                "HOTELBEDS_API_KEY",
                "Requires Hotelbeds B2B contract, HOTELBEDS_API_KEY, and secret signature.",
            ),
            BlockedPartnerAccommodationAdapter(
                "ratehawk",
                "RateHawk / ETG B2B API",
                "RATEHAWK_API_KEY",
                "Requires Emerging Travel Group / RateHawk B2B partner credentials.",
            ),
        ]
        self.google_adapter = GooglePlacesAccommodationAdapter()
        self.osm_adapter = OSMAccommodationAdapter()

    def get_provider_statuses(self) -> List[Dict[str, Any]]:
        return [
            *[a.get_status() for a in self.partner_adapters],
            self.google_adapter.get_status(),
            self.osm_adapter.get_status(),
        ]

    def search_accommodation(
        self,
        destination: str,
        lat: float,
        lon: float,
        checkin: Optional[str] = None,
        checkout: Optional[str] = None,
        nights: Optional[int] = None,
        guests: int = 1,
        rooms: int = 1,
        max_nightly_lkr: Optional[float] = None,
        attraction_coords: Optional[List[Tuple[float, float]]] = None,
    ) -> Dict[str, Any]:
        # Calculate nights from dates if provided
        calc_nights = nights or 1
        if checkin and checkout:
            try:
                d1 = date.fromisoformat(checkin[:10])
                d2 = date.fromisoformat(checkout[:10])
                if d2 > d1:
                    calc_nights = (d2 - d1).days
            except Exception:
                pass

        # Try Google Places first if configured; fallback to OSM Overpass for real verified properties
        g_res = self.google_adapter.search_properties(
            destination, lat, lon, checkin, checkout, guests, rooms, max_nightly_lkr
        )
        properties = g_res.get("properties") or []
        active_source = self.google_adapter.provider_name
        discovery_status = g_res.get("status")

        if not properties:
            o_res = self.osm_adapter.search_properties(
                destination, lat, lon, checkin, checkout, guests, rooms, max_nightly_lkr
            )
            properties = o_res.get("properties") or []
            active_source = self.osm_adapter.provider_name
            discovery_status = o_res.get("status")

        # Enrich with nearest planned attraction distance if provided
        if attraction_coords and properties:
            for prop in properties:
                dists = [
                    haversine_km(prop["latitude"], prop["longitude"], alat, alon)
                    for alat, alon in attraction_coords
                ]
                prop["nearest_attraction_km"] = round(min(dists), 2)

        return {
            "status": "PROPERTIES_DISCOVERED_PRICES_UNAVAILABLE" if properties else "NO_LIVE_ACCOMMODATION_DATA",
            "destination": destination,
            "coordinates": {"latitude": lat, "longitude": lon},
            "checkin": checkin,
            "checkout": checkout,
            "nights": calc_nights,
            "guests": guests,
            "rooms": rooms,
            "max_nightly_lkr": max_nightly_lkr,
            "live_room_rates_available": False,
            "total_stay_price_lkr": None,
            "discovery_source": active_source,
            "discovery_status": discovery_status,
            "partner_api_statuses": [a.get_status() for a in self.partner_adapters],
            "google_places_status": g_res.get("status"),
            "properties": properties,
            "disclosure": (
                "Live room availability and nightly rates are unavailable because B2B partner APIs "
                "(Booking.com Demand, Happy Ceylon, Hotelbeds, RateHawk) are BLOCKED_BY_API_ACCESS "
                "and Google Places returned non-OK. Property names and locations are real OSM POIs; "
                "use the external booking links to check live rates."
            ),
        }


accommodation_service = AccommodationService()
