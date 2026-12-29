import httpx
import logging
import threading
import time
from typing import Optional
from app.config import settings
from app.schemas.route import RouteRequest, RouteResult

logger = logging.getLogger(__name__)

_ORS_COOLDOWN_UNTIL = 0.0
_ORS_LOCK = threading.Lock()

class RouteAPIClient:
    def __init__(self):
        self.base_url = settings.ROUTE_API_BASE_URL.rstrip("/")
        self.api_key = settings.effective_route_api_key if hasattr(settings, "effective_route_api_key") else settings.ROUTE_API_KEY
        # OpenRouteService driving-car endpoint format
        self.endpoint = f"{self.base_url}/v2/directions/driving-car"

    async def _try_osrm(self, request: RouteRequest) -> Optional[RouteResult]:
        """Fallback to public OSRM road-routing service when OpenRouteService is unavailable."""
        osrm_url = (
            f"https://router.project-osrm.org/route/v1/driving/"
            f"{request.origin.longitude},{request.origin.latitude};"
            f"{request.destination.longitude},{request.destination.latitude}"
            f"?overview=full&geometries=polyline"
        )
        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(osrm_url)
                resp.raise_for_status()
                data = resp.json()
                routes = data.get("routes") or []
                if data.get("code") == "Ok" and routes:
                    rt = routes[0]
                    dist_m = rt.get("distance")
                    dur_s = rt.get("duration")
                    return RouteResult(
                        distance=(dist_m / 1000.0) if dist_m is not None else None,
                        duration=dur_s,
                        geometry=rt.get("geometry"),
                        source="route_api",
                    )
        except Exception as exc:
            logger.debug(f"OSRM route fallback failed: {exc}")
        return None

    async def get_route(self, request: RouteRequest) -> RouteResult:
        global _ORS_COOLDOWN_UNTIL
        with _ORS_LOCK:
            cooldown_active = time.time() < _ORS_COOLDOWN_UNTIL
        if not self.api_key or cooldown_active:
            osrm_res = await self._try_osrm(request)
            if osrm_res is not None:
                return osrm_res
            if not self.api_key:
                logger.error("ROUTE_API_KEY is not configured.")
                return RouteResult(source="route_api_unavailable")
            return RouteResult(source="route_api_http_error")

        headers = {
            "Authorization": self.api_key,
            "Content-Type": "application/json"
        }
        
        # ORS expects coordinates in [longitude, latitude] format
        body = {
            "coordinates": [
                [request.origin.longitude, request.origin.latitude],
                [request.destination.longitude, request.destination.latitude]
            ]
        }

        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                logger.info(f"Route API Request Started for ({request.origin.latitude}, {request.origin.longitude}) to ({request.destination.latitude}, {request.destination.longitude})")
                response = await client.post(self.endpoint, headers=headers, json=body)
                response.raise_for_status()
                data = response.json()
                
                logger.info(f"Route API Request Completed. Status: {response.status_code}")
                
                # Parse normalized fields from ORS response
                distance = None
                duration = None
                geometry = None
                
                if "routes" in data and len(data["routes"]) > 0:
                    route = data["routes"][0]
                    distance = route["summary"].get("distance")
                    # Convert distance from meters to km
                    if distance is not None:
                        distance = distance / 1000.0
                    
                    duration = route["summary"].get("duration")
                    geometry = route.get("geometry")
                
                return RouteResult(
                    distance=distance,
                    duration=duration,
                    geometry=geometry,
                    source="route_api"
                )
        
        except httpx.TimeoutException:
            logger.warning("Route API request timed out.")
            osrm_res = await self._try_osrm(request)
            return osrm_res if osrm_res is not None else RouteResult(source="route_api_timeout")
        except httpx.RequestError as exc:
            logger.error(f"Route API connection failure: {exc}")
            osrm_res = await self._try_osrm(request)
            return osrm_res if osrm_res is not None else RouteResult(source="route_api_error")
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (401, 403, 410, 429):
                with _ORS_LOCK:
                    _ORS_COOLDOWN_UNTIL = time.time() + 300.0
            logger.error(f"Route API HTTP error: {exc.response.status_code}")
            osrm_res = await self._try_osrm(request)
            return osrm_res if osrm_res is not None else RouteResult(source="route_api_http_error")
        except Exception as exc:
            logger.error(f"Route API unexpected error: {exc}")
            return RouteResult(source="route_api_invalid_response")
