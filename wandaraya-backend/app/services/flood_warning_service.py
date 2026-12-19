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
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

FLOOD_CACHE_TTL_SECONDS = 3600.0
HTTP_TIMEOUT_SECONDS = 1.2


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
    flood_risk_score: float   # 0.0 to 100.0
    river_discharge_m3s: Optional[float] = None
    river_discharge_mean_m3s: Optional[float] = None
    river_discharge_max_m3s: Optional[float] = None
    river_discharge_p75_m3s: Optional[float] = None
    discharge_anomaly_ratio: Optional[float] = None
    source: str = "UNAVAILABLE"  # "GOOGLE_FLOOD_HUB" | "GLOFAS_LIVE" | "GDACS_ALERT" | "UNAVAILABLE"
    google_flood_hub_status: str = "UNCONFIGURED"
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
            "flood_risk_score": round(self.flood_risk_score, 2),
            "river_discharge_m3s": round(self.river_discharge_m3s, 2) if self.river_discharge_m3s is not None else None,
            "river_discharge_mean_m3s": round(self.river_discharge_mean_m3s, 2) if self.river_discharge_mean_m3s is not None else None,
            "river_discharge_max_m3s": round(self.river_discharge_max_m3s, 2) if self.river_discharge_max_m3s is not None else None,
            "river_discharge_p75_m3s": round(self.river_discharge_p75_m3s, 2) if self.river_discharge_p75_m3s is not None else None,
            "discharge_anomaly_ratio": round(self.discharge_anomaly_ratio, 2) if self.discharge_anomaly_ratio is not None else None,
            "source": self.source,
            "google_flood_hub_status": self.google_flood_hub_status,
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
            with httpx.Client(timeout=HTTP_TIMEOUT_SECONDS) as client:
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
        except Exception as e:
            logger.debug(f"Google Flood Hub request failed: {e}")
            return None, "UNAVAILABLE_NETWORK"

    def _fetch_gdacs_lka_events(self) -> Tuple[List[Dict[str, Any]], str]:
        now = time.time()
        ts, cached_events, cached_status = self._gdacs_cache
        if now - ts < FLOOD_CACHE_TTL_SECONDS and cached_status != "NOT_CHECKED":
            return cached_events, cached_status
        try:
            with httpx.Client(timeout=HTTP_TIMEOUT_SECONDS) as client:
                resp = client.get(self.GDACS_URL)
            if resp.status_code == 204:
                self._gdacs_cache = (now, [], "NO_ACTIVE_ALERTS")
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
                self._gdacs_cache = (now, events, "VERIFIED_LIVE")
                return events, "VERIFIED_LIVE"
        except Exception as e:
            logger.debug(f"GDACS flood check skipped: {e}")
        self._gdacs_cache = (now, [], "UNAVAILABLE")
        return [], "UNAVAILABLE"

    def _query_glofas(self, lat: float, lon: float, req_date: date) -> Optional[Dict[str, Optional[float]]]:
        params = {
            "latitude": round(float(lat), 4),
            "longitude": round(float(lon), 4),
            "daily": "river_discharge,river_discharge_mean,river_discharge_max,river_discharge_p75",
            "forecast_days": 5,
        }
        try:
            with httpx.Client(timeout=HTTP_TIMEOUT_SECONDS) as client:
                resp = client.get(self.GLOFAS_URL, params=params)
            if resp.status_code != 200:
                return None
            payload = resp.json()
            daily = payload.get("daily") or {}
            times = daily.get("time") or []
            target_iso = req_date.isoformat()
            idx = times.index(target_iso) if target_iso in times else 0
            if not times:
                return None
            def _pick(field_name: str) -> Optional[float]:
                arr = daily.get(field_name) or []
                if idx < len(arr) and arr[idx] is not None:
                    return float(arr[idx])
                return None
            return {
                "discharge": _pick("river_discharge"),
                "mean": _pick("river_discharge_mean"),
                "max": _pick("river_discharge_max"),
                "p75": _pick("river_discharge_p75"),
            }
        except Exception as e:
            logger.debug(f"Open-Meteo GloFAS flood query failed for ({lat}, {lon}): {e}")
            return None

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
        if not force_fresh and cache_key in self._point_cache:
            cached = self._point_cache[cache_key]
            if time.time() - cached.fetched_at < FLOOD_CACHE_TTL_SECONDS:
                return cached

        # 1. Optional Google Flood Hub check (never mocked if unconfigured/unauthorized)
        g_status_obj, g_hub_state = self._query_google_flood_hub(lat, lon)
        if g_status_obj:
            sev = str(g_status_obj.get("severity") or "UNKNOWN")
            g_score, g_level = self.map_google_severity_to_risk(sev)
            res = FloodPointAssessment(
                latitude=float(lat),
                longitude=float(lon),
                travel_date=req_date,
                available=True,
                flood_warning_level=g_level,
                flood_risk_score=g_score,
                source="GOOGLE_FLOOD_HUB",
                google_flood_hub_status=g_hub_state,
                headline=f"Google Flood Hub ({sev}) alert near route coordinates.",
            )
            self._point_cache[cache_key] = res
            return res

        # 2. Primary free live hydrological source: Open-Meteo GloFAS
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
                headline=headline,
            )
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
                headline=f"{gdacs_hit['name']} ({lvl})",
            )
            self._point_cache[cache_key] = res
            return res

        # 3. Unavailable offline fallback (never returns fabricated warnings)
        res = FloodPointAssessment(
            latitude=float(lat),
            longitude=float(lon),
            travel_date=req_date,
            available=False,
            flood_warning_level="UNKNOWN",
            flood_risk_score=0.0,
            source="UNAVAILABLE",
            google_flood_hub_status=g_hub_state,
            error_message="Live GloFAS / Google Flood Hub telemetry unreachable in current environment.",
        )
        self._point_cache[cache_key] = res
        return res

    def assess_route_flood(
        self,
        route_coordinates: List[Tuple[float, float]],
        travel_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Samples corridor coordinates and summarizes route-level flood exposure."""
        if not route_coordinates:
            return {
                "available": False,
                "status": "FLOOD_DATA_UNAVAILABLE",
                "highest_warning_level": "UNKNOWN",
                "max_flood_risk_score": 0.0,
                "mean_flood_risk_score": 0.0,
                "river_discharge_peak_m3s": None,
                "sources_checked": [],
                "google_flood_hub_status": "UNCONFIGURED",
                "flood_points": [],
                "warnings": [],
                "summary": "No route coordinates supplied for flood check.",
            }

        n = len(route_coordinates)
        if n <= 4:
            sampled = list(route_coordinates)
        else:
            idxs = sorted({0, n // 4, n // 2, (3 * n) // 4, n - 1})
            sampled = [route_coordinates[i] for i in idxs]

        points = [self.assess_point_flood(la, lo, travel_date=travel_date) for la, lo in sampled]
        avail_pts = [p for p in points if p.available]
        g_hub_statuses = {p.google_flood_hub_status for p in points}
        g_hub_status = next(iter(g_hub_statuses)) if g_hub_statuses else "UNCONFIGURED"

        if not avail_pts:
            return {
                "available": False,
                "status": "FLOOD_DATA_UNAVAILABLE",
                "highest_warning_level": "UNKNOWN",
                "max_flood_risk_score": 0.0,
                "mean_flood_risk_score": 0.0,
                "river_discharge_peak_m3s": None,
                "sources_checked": [],
                "google_flood_hub_status": g_hub_status,
                "flood_points": [p.to_dict() for p in points],
                "warnings": [],
                "summary": "Live flood warning sources could not be reached.",
            }

        level_rank = {
            "UNKNOWN": -1,
            "NONE": 0,
            "FLOOD_WATCH": 1,
            "FLOOD_WARNING": 2,
            "SEVERE_FLOOD_WARNING": 3,
        }
        highest_pt = max(avail_pts, key=lambda p: (level_rank.get(p.flood_warning_level, 0), p.flood_risk_score))
        max_score = round(max(p.flood_risk_score for p in avail_pts), 2)
        mean_score = round(sum(p.flood_risk_score for p in avail_pts) / len(avail_pts), 2)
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

        sources_used = sorted({p.source for p in avail_pts})
        return {
            "available": True,
            "status": status,
            "highest_warning_level": highest_pt.flood_warning_level,
            "max_flood_risk_score": max_score,
            "mean_flood_risk_score": mean_score,
            "river_discharge_peak_m3s": peak_q,
            "sources_checked": sources_used,
            "google_flood_hub_status": g_hub_status,
            "flood_points": [p.to_dict() for p in points],
            "warnings": active_warnings,
            "summary": highest_pt.headline or f"Checked {len(avail_pts)} corridor points via {', '.join(sources_used)}.",
        }


flood_warning_service = FloodWarningService()
