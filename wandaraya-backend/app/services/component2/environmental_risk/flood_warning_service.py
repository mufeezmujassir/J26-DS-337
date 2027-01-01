"""
Hydrological Flood Warning & Flood Risk Scoring Service for WANDARAYA Component 2.
================================================================================
Retrieves real-time flood advisories and hydrological river-discharge telemetry for
any coordinate along a Sri Lankan candidate route and converts them into a calibrated
0–100 Flood Hazard Risk Score (F_i).

Source Hierarchy (Strict No-Fabrication Policy):
1. Google Flood Hub Forecasting API (`floodforecasting.googleapis.com/v1`)
   - Queried only when `GOOGLE_FLOOD_API_KEY` is explicitly configured in `.env`.
   - Never simulates Google Flood Hub results if key is absent or returns 400/403.
2. Live Open-Meteo GloFAS v4 Hydrological Flood API (`flood-api.open-meteo.com/v1/flood`)
   - Free public Copernicus/GloFAS daily river discharge (`m^3/s`), seasonal mean,
     75th percentile (`p75`), and peak discharge across any Sri Lankan coordinate.
3. GDACS Global Flood Alerts Feed (`gdacs.org` filtered for Sri Lanka `LKA`).

All responses disclose exact source used, availability, Google Flood Hub credential status,
and raw hydrological measurements.
"""

from __future__ import annotations

import logging
import math
import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

FLOOD_CACHE_TTL_SECONDS = 3600.0
FLOOD_FAILURE_CACHE_TTL_SECONDS = 45.0
HTTP_TIMEOUT_SECONDS = 2.5
GLOFAS_TIMEOUT = httpx.Timeout(connect=2.0, read=2.5, write=2.0, pool=2.0)
GDACS_TIMEOUT = httpx.Timeout(connect=1.5, read=2.0, write=1.5, pool=1.5)
GOOGLE_FLOOD_TIMEOUT = httpx.Timeout(connect=1.5, read=2.0, write=1.5, pool=1.5)

# Standardized hydrological telemetry states (strict separation of assessed zero vs unavailable/failed)
FLOOD_STATE_ASSESSED_ZERO = "ASSESSED_ZERO_RISK"
FLOOD_STATE_ASSESSED = "ASSESSED"
FLOOD_STATE_INSUFFICIENT = "INSUFFICIENT_DATA"
FLOOD_STATE_TIMEOUT = "SOURCE_TIMEOUT"
FLOOD_STATE_FAILED = "SOURCE_FAILED"
FLOOD_STATE_UNAVAILABLE = "SOURCE_UNAVAILABLE"


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r_km = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return r_km * (2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a))))


@dataclass
class FloodPointAssessment:
    latitude: float
    longitude: float
    travel_date: date
    available: bool
    flood_warning_level: str  # "NONE" | "FLOOD_WATCH" | "FLOOD_WARNING" | "SEVERE_FLOOD_WARNING" | "UNKNOWN"
    flood_risk_score: Optional[float]  # 0.0 to 100.0 when available, strictly None when unavailable/failed/timed-out
    river_discharge_m3s: Optional[float] = None
    river_discharge_mean_m3s: Optional[float] = None
    river_discharge_max_m3s: Optional[float] = None
    river_discharge_p75_m3s: Optional[float] = None
    discharge_anomaly_ratio: Optional[float] = None
    source: str = "UNAVAILABLE"  # "GOOGLE_FLOOD_HUB" | "GLOFAS_LIVE" | "GDACS_ALERT" | "UNAVAILABLE"
    google_flood_hub_status: str = "UNCONFIGURED"
    telemetry_state: str = FLOOD_STATE_UNAVAILABLE
    headline: Optional[str] = None
    fetched_at: float = field(default_factory=time.time)
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "latitude": round(self.latitude, 5),
            "longitude": round(self.longitude, 5),
            "travel_date": self.travel_date.isoformat(),
            "available": self.available,
            "flood_warning_level": self.flood_warning_level,
            "flood_risk_score": round(self.flood_risk_score, 2) if (self.available and self.flood_risk_score is not None) else None,
            "river_discharge_m3s": round(self.river_discharge_m3s, 2) if self.river_discharge_m3s is not None else None,
            "river_discharge_mean_m3s": round(self.river_discharge_mean_m3s, 2) if self.river_discharge_mean_m3s is not None else None,
            "river_discharge_max_m3s": round(self.river_discharge_max_m3s, 2) if self.river_discharge_max_m3s is not None else None,
            "river_discharge_p75_m3s": round(self.river_discharge_p75_m3s, 2) if self.river_discharge_p75_m3s is not None else None,
            "discharge_anomaly_ratio": round(self.discharge_anomaly_ratio, 2) if self.discharge_anomaly_ratio is not None else None,
            "source": self.source,
            "google_flood_hub_status": self.google_flood_hub_status,
            "telemetry_state": self.telemetry_state,
            "headline": self.headline,
            "error_message": self.error_message,
        }


class FloodWarningService:
    """
    Live hydrological and flood warning evaluator supporting Google Flood Hub (when licensed),
    Open-Meteo GloFAS v4 river discharge, and GDACS Sri Lanka bulletins.
    """

    GLOFAS_URL = "https://flood-api.open-meteo.com/v1/flood"
    GDACS_URL = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH?eventlist=FL&country=LKA"
    GOOGLE_FLOOD_STATUS_URL = "https://floodforecasting.googleapis.com/v1/floodStatus:searchLatestFloodStatusByLocation"

    def __init__(self) -> None:
        self._cache_lock = threading.RLock()
        self._gdacs_lock = threading.Lock()
        self._point_cache: Dict[Tuple[float, float, str], FloodPointAssessment] = {}
        self._gdacs_cache: Tuple[float, List[Dict[str, Any]], str] = (0.0, [], "NOT_CHECKED")

    @staticmethod
    def score_river_discharge(
        discharge: Optional[float],
        mean_discharge: Optional[float],
        max_discharge: Optional[float],
        p75_discharge: Optional[float],
    ) -> Tuple[float, str, Optional[float]]:
        """
        Converts hydrological discharge telemetry into calibrated (F_i [0-100], warning_level, ratio).
        Never assumes floods from low coastal baseflow unless ratio surges above seasonal baselines.
        """
        if discharge is None or not math.isfinite(float(discharge)):
            return 0.0, "UNKNOWN", None

        q_val = max(0.0, float(discharge))
        q_max = max(q_val, float(max_discharge)) if max_discharge is not None and math.isfinite(float(max_discharge)) else q_val
        baseline = float(mean_discharge) if mean_discharge is not None and math.isfinite(float(mean_discharge)) else q_val
        p75_val = float(p75_discharge) if p75_discharge is not None and math.isfinite(float(p75_discharge)) else baseline

        # Guard tiny ephemeral creeks where baseline < 15 m3/s against noisy ratio spikes
        effective_base = max(baseline, p75_val, 15.0)
        ratio = q_val / effective_base
        peak_ratio = q_max / effective_base
        significant_river_flow = (q_max >= 25.0 or q_val >= 20.0)

        # Map hydrological surge into 0-100 risk score (require real river volume for flood alerts)
        if significant_river_flow and (peak_ratio >= 3.25 or ratio >= 2.75):
            score = min(100.0, 85.0 + (peak_ratio - 3.25) * 8.0)
            level = "SEVERE_FLOOD_WARNING"
        elif significant_river_flow and (peak_ratio >= 2.00 or ratio >= 1.75):
            score = min(84.0, 60.0 + (max(ratio, peak_ratio) - 1.75) * 16.0)
            level = "FLOOD_WARNING"
        elif significant_river_flow and (peak_ratio >= 1.35 or ratio >= 1.25):
            score = min(59.0, 35.0 + (max(ratio, peak_ratio) - 1.25) * 30.0)
            level = "FLOOD_WATCH"
        else:
            # Normal flow or minor stream: monotonic 0-18 baseflow score, NO active flood watch
            vol_term = min(8.0, (q_val / 250.0) * 6.0)
            ratio_term = min(10.0, min(ratio, 1.25) * 8.0)
            score = round(vol_term + ratio_term, 2)
            level = "NONE"

        return round(min(100.0, max(0.0, score)), 2), level, round(ratio, 3)

    @staticmethod
    def map_google_severity_to_risk(severity: str) -> Tuple[float, str]:
        sev = (severity or "").strip().upper()
        if sev in ("EXTREME", "SEVERE", "DANGER"):
            return 90.0, "SEVERE_FLOOD_WARNING"
        if sev in ("WARNING", "MAJOR", "HIGH"):
            return 72.0, "FLOOD_WARNING"
        if sev in ("WATCH", "ADVISORY", "NO_FLOODING"):
            return (8.0, "NONE") if sev == "NO_FLOODING" else (45.0, "FLOOD_WATCH")
        return 15.0, "NONE"

    def _query_google_flood_hub(self, lat: float, lon: float) -> Tuple[Optional[Dict[str, Any]], str]:
        api_key = (getattr(settings, "GOOGLE_FLOOD_API_KEY", "") or "").strip()
        if not api_key:
            return None, "UNCONFIGURED"
        try:
            body = {
                "location": {"latitude": float(lat), "longitude": float(lon)},
                "includeNonQualityVerified": False,
            }
            with httpx.Client(timeout=GOOGLE_FLOOD_TIMEOUT) as client:
                resp = client.post(
                    f"{self.GOOGLE_FLOOD_STATUS_URL}?key={api_key}",
                    json=body,
                )
            if resp.status_code == 200:
                data = resp.json()
                statuses = data.get("floodStatuses") or []
                if statuses:
                    return statuses[0], "VERIFIED_LIVE"
                return {}, "VERIFIED_LIVE_NO_ALERT"
            if resp.status_code in (400, 401, 403):
                return None, f"UNAVAILABLE_HTTP_{resp.status_code}"
            return None, f"ERROR_HTTP_{resp.status_code}"
        except httpx.TimeoutException as e:
            logger.debug(f"Google Flood Hub request timed out: {e}")
            return None, "TIMEOUT"
        except Exception as e:
            logger.debug(f"Google Flood Hub request failed: {e}")
            return None, "UNAVAILABLE_NETWORK"

    def _fetch_gdacs_lka_events(self) -> Tuple[List[Dict[str, Any]], str]:
        now = time.time()
        ts, cached_events, cached_status = self._gdacs_cache
        ttl = FLOOD_FAILURE_CACHE_TTL_SECONDS if cached_status == "UNAVAILABLE" else FLOOD_CACHE_TTL_SECONDS
        if now - ts < ttl and cached_status != "NOT_CHECKED":
            return cached_events, cached_status
        with self._gdacs_lock:
            now_l = time.time()
            ts_l, cached_events_l, cached_status_l = self._gdacs_cache
            ttl_l = FLOOD_FAILURE_CACHE_TTL_SECONDS if cached_status_l == "UNAVAILABLE" else FLOOD_CACHE_TTL_SECONDS
            if now_l - ts_l < ttl_l and cached_status_l != "NOT_CHECKED":
                return cached_events_l, cached_status_l
            try:
                with httpx.Client(timeout=GDACS_TIMEOUT) as client:
                    resp = client.get(self.GDACS_URL)
                if resp.status_code == 204:
                    self._gdacs_cache = (now_l, [], "NO_ACTIVE_ALERTS")
                    return [], "NO_ACTIVE_ALERTS"
                if resp.status_code == 200:
                    data = resp.json()
                    feats = data.get("features") or []
                    events: List[Dict[str, Any]] = []
                    for f in feats:
                        props = f.get("properties") or {}
                        geom = f.get("geometry") or {}
                        coords = geom.get("coordinates")
                        if isinstance(coords, list) and len(coords) >= 2 and isinstance(coords[0], (int, float)):
                            events.append({
                                "event_id": props.get("eventid"),
                                "alert_level": str(props.get("alertlevel") or "Green").upper(),
                                "name": str(props.get("eventname") or props.get("name") or "Sri Lanka Flood Alert"),
                                "lon": float(coords[0]),
                                "lat": float(coords[1]),
                            })
                    self._gdacs_cache = (now_l, events, "VERIFIED_LIVE")
                    return events, "VERIFIED_LIVE"
            except Exception as e:
                logger.debug(f"GDACS flood check skipped: {e}")
            self._gdacs_cache = (now_l, [], "UNAVAILABLE")
            return [], "UNAVAILABLE"

    def _query_glofas(self, lat: float, lon: float, req_date: date) -> Optional[Dict[str, Any]]:
        params = {
            "latitude": round(float(lat), 4),
            "longitude": round(float(lon), 4),
            "daily": "river_discharge,river_discharge_mean,river_discharge_max,river_discharge_p75",
            "forecast_days": 5,
        }
        try:
            with httpx.Client(timeout=GLOFAS_TIMEOUT) as client:
                resp = client.get(self.GLOFAS_URL, params=params)
            if resp.status_code != 200:
                return {
                    "_failure_state": FLOOD_STATE_FAILED,
                    "_error": f"Open-Meteo GloFAS HTTP {resp.status_code}",
                }
            payload = resp.json()
            daily = payload.get("daily") or {}
            times = daily.get("time") or []
            if not times:
                return {
                    "_failure_state": FLOOD_STATE_INSUFFICIENT,
                    "_error": "Open-Meteo GloFAS returned empty daily time series for coordinate.",
                }
            target_iso = req_date.isoformat()
            idx = times.index(target_iso) if target_iso in times else 0
            def _pick(field_name: str) -> Optional[float]:
                arr = daily.get(field_name) or []
                if idx < len(arr) and arr[idx] is not None:
                    val = float(arr[idx])
                    return val if math.isfinite(val) else None
                return None
            discharge = _pick("river_discharge")
            if discharge is None:
                return {
                    "_failure_state": FLOOD_STATE_INSUFFICIENT,
                    "_error": "Open-Meteo GloFAS returned null/non-finite river_discharge for coordinate.",
                }
            return {
                "discharge": discharge,
                "mean": _pick("river_discharge_mean"),
                "max": _pick("river_discharge_max"),
                "p75": _pick("river_discharge_p75"),
            }
        except httpx.TimeoutException as e:
            logger.debug(f"Open-Meteo GloFAS flood query timed out for ({lat}, {lon}): {e}")
            return {
                "_failure_state": FLOOD_STATE_TIMEOUT,
                "_error": f"Open-Meteo GloFAS timed out after bounded timeout: {e}",
            }
        except Exception as e:
            logger.debug(f"Open-Meteo GloFAS flood query failed for ({lat}, {lon}): {e}")
            return {
                "_failure_state": FLOOD_STATE_FAILED,
                "_error": f"Open-Meteo GloFAS query failed: {e}",
            }

    def assess_point_flood(
        self,
        lat: float,
        lon: float,
        travel_date: Optional[date] = None,
        force_fresh: bool = False,
    ) -> FloodPointAssessment:
        req_date = travel_date or date.today()
        # GloFAS operates at ~5-11km basin resolution; 0.1-deg caching prevents redundant per-segment HTTP calls
        cache_key = (round(float(lat), 1), round(float(lon), 1), req_date.isoformat())
        if not force_fresh:
            with self._cache_lock:
                cached = self._point_cache.get(cache_key)
                if cached is not None:
                    ttl = FLOOD_CACHE_TTL_SECONDS if cached.available else FLOOD_FAILURE_CACHE_TTL_SECONDS
                    if time.time() - cached.fetched_at < ttl:
                        return cached

        # 1. Optional Google Flood Hub check (never mocked if unconfigured/unauthorized)
        g_status_obj, g_hub_state = self._query_google_flood_hub(lat, lon)
        if g_status_obj:
            sev = str(g_status_obj.get("severity") or "UNKNOWN")
            g_score, g_level = self.map_google_severity_to_risk(sev)
            t_state = FLOOD_STATE_ASSESSED_ZERO if (g_score == 0.0 and g_level == "NONE") else FLOOD_STATE_ASSESSED
            res = FloodPointAssessment(
                latitude=float(lat),
                longitude=float(lon),
                travel_date=req_date,
                available=True,
                flood_warning_level=g_level,
                flood_risk_score=g_score,
                source="GOOGLE_FLOOD_HUB",
                google_flood_hub_status=g_hub_state,
                telemetry_state=t_state,
                headline=f"Google Flood Hub ({sev}) alert near route coordinates.",
            )
            with self._cache_lock:
                self._point_cache[cache_key] = res
            return res

        # 2. Primary free live hydrological source: Open-Meteo GloFAS + GDACS alerts
        glofas = self._query_glofas(lat, lon, req_date)
        gdacs_events, _ = self._fetch_gdacs_lka_events()

        gdacs_hit: Optional[Dict[str, Any]] = None
        for ev in gdacs_events:
            if _haversine_km(lat, lon, ev["lat"], ev["lon"]) <= 60.0:
                gdacs_hit = ev
                break

        if glofas and glofas.get("discharge") is not None:
            f_score, f_level, ratio = self.score_river_discharge(
                glofas.get("discharge"),
                glofas.get("mean"),
                glofas.get("max"),
                glofas.get("p75"),
            )
            src = "GLOFAS_LIVE"
            headline = (
                f"GloFAS river discharge {glofas['discharge']:.1f} m3/s "
                f"(seasonal mean {glofas['mean'] or glofas['discharge']:.1f} m3/s, "
                f"peak forecast {glofas['max'] or glofas['discharge']:.1f} m3/s)."
            )
            if gdacs_hit:
                lvl = gdacs_hit["alert_level"]
                gd_score = 88.0 if lvl == "RED" else (70.0 if lvl == "ORANGE" else 42.0)
                if gd_score > f_score:
                    f_score = gd_score
                    f_level = "SEVERE_FLOOD_WARNING" if lvl == "RED" else ("FLOOD_WARNING" if lvl == "ORANGE" else "FLOOD_WATCH")
                src = "GLOFAS_AND_GDACS"
                headline = f"{gdacs_hit['name']} ({lvl}) + {headline}"

            t_state = FLOOD_STATE_ASSESSED_ZERO if (f_score == 0.0 and f_level == "NONE") else FLOOD_STATE_ASSESSED
            res = FloodPointAssessment(
                latitude=float(lat),
                longitude=float(lon),
                travel_date=req_date,
                available=True,
                flood_warning_level=f_level,
                flood_risk_score=f_score,
                river_discharge_m3s=glofas.get("discharge"),
                river_discharge_mean_m3s=glofas.get("mean"),
                river_discharge_max_m3s=glofas.get("max"),
                river_discharge_p75_m3s=glofas.get("p75"),
                discharge_anomaly_ratio=ratio,
                source=src,
                google_flood_hub_status=g_hub_state,
                telemetry_state=t_state,
                headline=headline,
            )
            with self._cache_lock:
                self._point_cache[cache_key] = res
            return res

        if gdacs_hit:
            lvl = gdacs_hit["alert_level"]
            gd_score = 88.0 if lvl == "RED" else (70.0 if lvl == "ORANGE" else 42.0)
            res = FloodPointAssessment(
                latitude=float(lat),
                longitude=float(lon),
                travel_date=req_date,
                available=True,
                flood_warning_level="SEVERE_FLOOD_WARNING" if lvl == "RED" else ("FLOOD_WARNING" if lvl == "ORANGE" else "FLOOD_WATCH"),
                flood_risk_score=gd_score,
                source="GDACS_ALERT",
                google_flood_hub_status=g_hub_state,
                telemetry_state=FLOOD_STATE_ASSESSED,
                headline=f"{gdacs_hit['name']} ({lvl})",
            )
            with self._cache_lock:
                self._point_cache[cache_key] = res
            return res

        # 3. Unavailable / timed-out / failed / insufficient fallback (NEVER returns 0.0 or fabricated safety)
        fail_state = FLOOD_STATE_UNAVAILABLE
        fail_err = "Live GloFAS / Google Flood Hub telemetry unreachable in current environment."
        if isinstance(glofas, dict) and glofas.get("_failure_state"):
            fail_state = str(glofas["_failure_state"])
            fail_err = str(glofas.get("_error") or fail_err)
        elif g_hub_state == "TIMEOUT":
            fail_state = FLOOD_STATE_TIMEOUT
            fail_err = "External flood hydrological APIs timed out."

        res = FloodPointAssessment(
            latitude=float(lat),
            longitude=float(lon),
            travel_date=req_date,
            available=False,
            flood_warning_level="UNKNOWN",
            flood_risk_score=None,
            source="UNAVAILABLE",
            google_flood_hub_status=g_hub_state,
            telemetry_state=fail_state,
            error_message=fail_err,
        )
        with self._cache_lock:
            self._point_cache[cache_key] = res
        return res

    def assess_route_flood(
        self,
        route_coordinates: List[Tuple[float, float]],
        travel_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Samples corridor coordinates concurrently and summarizes route-level flood exposure."""
        if not route_coordinates:
            return {
                "available": False,
                "status": "FLOOD_DATA_UNAVAILABLE",
                "telemetry_state": FLOOD_STATE_INSUFFICIENT,
                "highest_warning_level": "UNKNOWN",
                "max_flood_risk_score": None,
                "mean_flood_risk_score": None,
                "flood_coverage_pct": 0.0,
                "assessed_points_count": 0,
                "total_points_count": 0,
                "river_discharge_peak_m3s": None,
                "sources_checked": [],
                "google_flood_hub_status": "UNCONFIGURED",
                "flood_points": [],
                "warnings": [],
                "summary": "No route coordinates supplied for flood check (insufficient data — not assumed zero risk).",
            }

        n = len(route_coordinates)
        if n <= 4:
            sampled = list(route_coordinates)
        else:
            idxs = sorted({0, n // 4, n // 2, (3 * n) // 4, n - 1})
            sampled = [route_coordinates[i] for i in idxs]

        # Query sampled points concurrently with bounded timeout (preserves every check without sequential blocking)
        req_date = travel_date or date.today()
        points: List[FloodPointAssessment] = []
        if len(sampled) == 1:
            points = [self.assess_point_flood(sampled[0][0], sampled[0][1], travel_date=travel_date)]
        else:
            with ThreadPoolExecutor(max_workers=min(5, len(sampled)), thread_name_prefix="c2_flood") as pool:
                futs = [pool.submit(self.assess_point_flood, la, lo, travel_date) for la, lo in sampled]
                for (la, lo), fut in zip(sampled, futs):
                    try:
                        points.append(fut.result(timeout=4.5))
                    except FuturesTimeoutError:
                        points.append(
                            FloodPointAssessment(
                                latitude=float(la),
                                longitude=float(lo),
                                travel_date=req_date,
                                available=False,
                                flood_warning_level="UNKNOWN",
                                flood_risk_score=None,
                                source="UNAVAILABLE",
                                telemetry_state=FLOOD_STATE_TIMEOUT,
                                error_message="Corridor flood telemetry timed out after 4.5s.",
                            )
                        )
                    except Exception as exc:
                        points.append(
                            FloodPointAssessment(
                                latitude=float(la),
                                longitude=float(lo),
                                travel_date=req_date,
                                available=False,
                                flood_warning_level="UNKNOWN",
                                flood_risk_score=None,
                                source="UNAVAILABLE",
                                telemetry_state=FLOOD_STATE_FAILED,
                                error_message=f"Corridor flood telemetry failed: {exc}",
                            )
                        )

        avail_pts = [p for p in points if p.available and p.flood_risk_score is not None]
        g_hub_statuses = {p.google_flood_hub_status for p in points}
        g_hub_status = next(iter(g_hub_statuses)) if g_hub_statuses else "UNCONFIGURED"
        cov_pct = round(100.0 * len(avail_pts) / max(1, len(points)), 1)

        if not avail_pts:
            fail_states = {p.telemetry_state for p in points}
            if FLOOD_STATE_TIMEOUT in fail_states:
                agg_state = FLOOD_STATE_TIMEOUT
                summary_msg = "Live flood warning sources timed out (flood risk UNKNOWN — NOT assumed zero risk)."
            elif FLOOD_STATE_FAILED in fail_states:
                agg_state = FLOOD_STATE_FAILED
                summary_msg = "Live flood warning sources failed to respond (flood risk UNKNOWN — NOT assumed zero risk)."
            elif FLOOD_STATE_INSUFFICIENT in fail_states:
                agg_state = FLOOD_STATE_INSUFFICIENT
                summary_msg = "Insufficient hydrological discharge data along route corridor (flood risk UNKNOWN — NOT assumed zero risk)."
            else:
                agg_state = FLOOD_STATE_UNAVAILABLE
                summary_msg = "Live flood warning sources could not be reached (flood risk UNKNOWN — NOT assumed zero risk)."
            return {
                "available": False,
                "status": "FLOOD_DATA_UNAVAILABLE",
                "telemetry_state": agg_state,
                "highest_warning_level": "UNKNOWN",
                "max_flood_risk_score": None,
                "mean_flood_risk_score": None,
                "flood_coverage_pct": 0.0,
                "assessed_points_count": 0,
                "total_points_count": len(points),
                "river_discharge_peak_m3s": None,
                "sources_checked": [],
                "google_flood_hub_status": g_hub_status,
                "flood_points": [p.to_dict() for p in points],
                "warnings": [],
                "summary": summary_msg,
            }

        level_rank = {
            "UNKNOWN": -1,
            "NONE": 0,
            "FLOOD_WATCH": 1,
            "FLOOD_WARNING": 2,
            "SEVERE_FLOOD_WARNING": 3,
        }
        highest_pt = max(avail_pts, key=lambda p: (level_rank.get(p.flood_warning_level, 0), float(p.flood_risk_score or 0.0)))
        max_score = round(max(float(p.flood_risk_score or 0.0) for p in avail_pts), 2)
        mean_score = round(sum(float(p.flood_risk_score or 0.0) for p in avail_pts) / len(avail_pts), 2)
        peaks = [p.river_discharge_max_m3s or p.river_discharge_m3s for p in avail_pts if (p.river_discharge_max_m3s or p.river_discharge_m3s) is not None]
        peak_q = round(max(peaks), 2) if peaks else None

        active_warnings = [
            p.to_dict()
            for p in avail_pts
            if p.flood_warning_level in ("FLOOD_WATCH", "FLOOD_WARNING", "SEVERE_FLOOD_WARNING")
        ]
        if highest_pt.flood_warning_level in ("FLOOD_WARNING", "SEVERE_FLOOD_WARNING"):
            status = "ACTIVE_FLOOD_WARNING"
        elif highest_pt.flood_warning_level == "FLOOD_WATCH":
            status = "FLOOD_WATCH"
        else:
            status = "NO_ACTIVE_FLOOD_WARNING"

        if len(avail_pts) < len(points):
            agg_state = FLOOD_STATE_INSUFFICIENT
        elif max_score == 0.0 and highest_pt.flood_warning_level == "NONE":
            agg_state = FLOOD_STATE_ASSESSED_ZERO
        else:
            agg_state = FLOOD_STATE_ASSESSED

        sources_used = sorted({p.source for p in avail_pts if p.source and p.source != "UNAVAILABLE"})
        base_summary = highest_pt.headline or f"Checked {len(avail_pts)}/{len(points)} corridor points via {', '.join(sources_used)}."
        if len(avail_pts) < len(points):
            base_summary = f"{base_summary} (Partial coverage: {len(avail_pts)}/{len(points)} points assessed; remaining points unavailable — NOT assumed zero risk.)"
        return {
            "available": True,
            "status": status,
            "telemetry_state": agg_state,
            "highest_warning_level": highest_pt.flood_warning_level,
            "max_flood_risk_score": max_score,
            "mean_flood_risk_score": mean_score,
            "flood_coverage_pct": cov_pct,
            "assessed_points_count": len(avail_pts),
            "total_points_count": len(points),
            "river_discharge_peak_m3s": peak_q,
            "sources_checked": sources_used,
            "google_flood_hub_status": g_hub_status,
            "flood_points": [p.to_dict() for p in points],
            "warnings": active_warnings,
            "summary": base_summary,
        }


flood_warning_service = FloodWarningService()
