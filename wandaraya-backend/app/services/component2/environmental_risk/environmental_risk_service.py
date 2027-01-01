"""
Unified Environmental Risk Assessment Engine for WANDARAYA Component 2.
======================================================================
Synthesizes NBRO historical landslide inventory data, OpenWeatherMap
meteorological forecasts, and future DMC (Disaster Management Centre)
flood warning adapter into a rigorous route-risk assessment.

Distinguishes the 5 required system statuses:
- RISK_DETECTED: Active weather alert or route corridor near documented landslide zone.
- NO_RISK_DETECTED: Data sources queried successfully, no threshold-exceeding hazards detected.
- RISK_ASSESSMENT_PARTIAL: Partial source availability or missing route segment telemetry.
- RISK_DATA_UNAVAILABLE: Neither landslide nor weather data could be obtained.
- DATA_STALE: Meteorological data is older than configured freshness limit.

Maintains strict separation between physical routing metrics (distance, time, fare)
and environmental hazard evaluations.
"""

from __future__ import annotations

import csv
import logging
import os
import threading
from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

_TELEMETRY_POOL = ThreadPoolExecutor(max_workers=6, thread_name_prefix="c2_telemetry")
_CACHE_LOCK = threading.RLock()
from datetime import date, datetime, timezone
import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.spatial import cKDTree

from app.services.landslide_service import LandslideService, landslide_service, haversine_distance_m
from app.services.weather_risk_service import WeatherRiskService, weather_risk_service
from app.services.flood_warning_service import FloodWarningService, flood_warning_service
from app.services.elevation_service import ElevationService, elevation_service
from app.services.warning_service import (
    OfficialWarningService,
    warning_service,
    STATUS_ACTIVE,
    STATUS_NONE_FOUND,
    STATUS_UNKNOWN,
)

logger = logging.getLogger(__name__)


# ============================================================================
# Section 8: DMC (Disaster Management Centre) Future Integration Architecture
# ============================================================================

class DMCWarningAdapterInterface(ABC):
    """
    Abstract contract for future Disaster Management Centre (DMC) flood warning integration.
    """

    @abstractmethod
    def get_status(self) -> Dict[str, Any]:
        """Returns the integration and availability status of the DMC adapter."""
        pass

    @abstractmethod
    def fetch_active_warnings(
        self,
        route_coordinates: List[Tuple[float, float]]
    ) -> List[Dict[str, Any]]:
        """Queries active flood warnings intersecting route coordinates."""
        pass


class DMCFutureAdapter(DMCWarningAdapterInterface):
    """
    Production-grade stub for DMC integration. Explicitly reflects NOT_INTEGRATED status.
    Never fabricates live flood warnings or simulates fake API responses.
    """

    STATUS = "NOT_INTEGRATED"

    def get_status(self) -> Dict[str, Any]:
        return {
            "status": self.STATUS,
            "connected": False,
            "provider": "Disaster Management Centre (DMC) Sri Lanka",
            "reason": (
                "Disaster Management Centre (DMC) real-time flood warning feed is not currently integrated. "
                "Interface is prepared awaiting institutional CAP/REST API endpoints and basin polygon telemetry."
            ),
            "blocked_prerequisites": [
                "Official DMC Common Alerting Protocol (CAP-AU / CAP-LK) endpoint",
                "Automated river gauge telemetry feed from Sri Lanka Irrigation Department",
                "Machine-readable spatial boundary definitions for active flood warning zones",
            ],
            "schema_contract": {
                "expected_fields": [
                    "warning_id",
                    "hazard_type",
                    "severity_level",
                    "river_basin",
                    "affected_ds_divisions",
                    "geometry_wkt",
                    "effective_from_utc",
                    "expires_at_utc",
                ]
            },
        }

    def fetch_active_warnings(
        self,
        route_coordinates: List[Tuple[float, float]]
    ) -> List[Dict[str, Any]]:
        return []


# ============================================================================
# Section 5: Unified Environmental-Risk Assessment Engine
# ============================================================================

@dataclass
class EnvironmentalRiskAssessment:
    route_id: Optional[str]
    status: str  # RISK_DETECTED | NO_RISK_DETECTED | RISK_ASSESSMENT_PARTIAL | RISK_DATA_UNAVAILABLE | DATA_STALE
    environmental_risk_score: int  # 0 to 100
    risk_rating: str  # "LOW", "MODERATE", "ELEVATED", "HIGH", "UNKNOWN"
    assessed_at_utc: str
    detected_risks: List[str]
    landslide_summary: Dict[str, Any]
    weather_summary: Dict[str, Any]
    dmc_status: Dict[str, Any]
    evidence_and_limitations: str
    risk_score_breakdown: Dict[str, Any] = field(default_factory=dict)
    current_landslide_warning: Dict[str, Any] = field(default_factory=dict)
    realtime_weather_risk: Dict[str, Any] = field(default_factory=dict)
    environmental_safety_indicator: float = 100.0
    research_risk_metrics: Dict[str, Any] = field(default_factory=dict)
    model_risk_category: str = "Low model-estimated risk"
    official_warning_status: str = STATUS_UNKNOWN
    official_warnings: List[Dict[str, Any]] = field(default_factory=list)
    verified_closures: List[Dict[str, Any]] = field(default_factory=list)
    time_spent_in_elevated_risk_min: float = 0.0
    highest_risk_segment: Dict[str, Any] = field(default_factory=dict)
    route_risk_aggregation: Dict[str, Any] = field(default_factory=dict)
    data_freshness_seconds: float = 0.0
    confidence_status: str = "CONFIRMED_DATA"
    fairness_context: Dict[str, Any] = field(default_factory=dict)
    scope_and_assumptions: Dict[str, Any] = field(default_factory=dict)
    flood_summary: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "route_id": self.route_id,
            "status": self.status,
            "environmental_risk_score": self.environmental_risk_score,
            "environmental_safety_indicator": self.environmental_safety_indicator,
            "risk_rating": self.risk_rating,
            "model_risk_category": self.model_risk_category,
            "official_warning_status": self.official_warning_status,
            "official_warnings": self.official_warnings,
            "verified_closures": self.verified_closures,
            "time_spent_in_elevated_risk_min": self.time_spent_in_elevated_risk_min,
            "highest_risk_segment": self.highest_risk_segment,
            "route_risk_aggregation": self.route_risk_aggregation,
            "risk_score_breakdown": self.risk_score_breakdown,
            "research_risk_metrics": self.research_risk_metrics,
            "current_landslide_warning": self.current_landslide_warning,
            "realtime_weather_risk": self.realtime_weather_risk,
            "data_freshness_seconds": self.data_freshness_seconds,
            "confidence_status": self.confidence_status,
            "fairness_context": self.fairness_context,
            "scope_and_assumptions": self.scope_and_assumptions,
            "assessed_at_utc": self.assessed_at_utc,
            "detected_risks": self.detected_risks,
            "landslide_assessment": self.landslide_summary,
            "weather_assessment": self.weather_summary,
            "flood_assessment": self.flood_summary,
            "nbro_database_status": self.landslide_summary.get("database_status", {}),
            "dmc_flood_warning_integration": self.dmc_status,
            "evidence_and_limitations": self.evidence_and_limitations,
        }


_CLIM_STATE: Dict[str, Any] = {"loaded": False, "tree": None, "stations": [], "monthly_mm": {}}


def _get_climatological_baseline_risk(lat: float, lon: float, req_month: int) -> Tuple[float, Optional[float], Optional[str]]:
    """
    Computes dynamic seasonal risk baseline from Sri Lanka Meteorological Station
    historical monthly rainfall (`data/weather/processed/rainfall_monthly.csv`)
    when live OpenWeatherMap telemetry is unavailable. Never returns zero risk.
    """
    if not _CLIM_STATE["loaded"]:
        _CLIM_STATE["loaded"] = True
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
        rain_csv = os.path.join(base_dir, "data", "weather", "processed", "rainfall_monthly.csv")
        if os.path.exists(rain_csv):
            st_coords: Dict[str, Tuple[float, float]] = {}
            acc: Dict[Tuple[str, int], List[float]] = {}
            try:
                with open(rain_csv, mode="r", encoding="utf-8", errors="ignore") as f:
                    for row in csv.DictReader(f):
                        st = str(row.get("station_name") or "").strip()
                        try:
                            la = float(row.get("latitude"))
                            lo = float(row.get("longitude"))
                            mo = int(float(row.get("month")))
                            mm = float(row.get("rainfall_mm"))
                        except (TypeError, ValueError):
                            continue
                        if st and math.isfinite(mm) and mm >= 0.0:
                            st_coords[st] = (la, lo)
                            acc.setdefault((st, mo), []).append(mm)
                stations = sorted(st_coords.keys())
                if stations:
                    coords_arr = np.radians(np.array([st_coords[s] for s in stations]))
                    _CLIM_STATE["stations"] = stations
                    _CLIM_STATE["tree"] = cKDTree(coords_arr)
                    _CLIM_STATE["monthly_mm"] = {k: sum(v) / len(v) for k, v in acc.items() if v}
            except Exception as e:
                logger.debug(f"Monthly rainfall climatology load failed: {e}")

    tree = _CLIM_STATE.get("tree")
    if tree is not None and _CLIM_STATE["stations"]:
        _, idx = tree.query(np.radians([[float(lat), float(lon)]]), k=1)
        st_name = _CLIM_STATE["stations"][int(idx[0])]
        mean_mm = _CLIM_STATE["monthly_mm"].get((st_name, int(req_month)))
        if mean_mm is None:
            vals = [v for (s, _), v in _CLIM_STATE["monthly_mm"].items() if s == st_name]
            mean_mm = sum(vals) / len(vals) if vals else None
        if mean_mm is not None:
            # Seasonal baseline scaled against 300mm/month monsoon threshold + 15.0 missing telemetry penalty
            dyn_risk = round(min(100.0, min(50.0, (mean_mm / 300.0) * 35.0) + 15.0), 2)
            return dyn_risk, round(mean_mm, 1), st_name
    return 25.0, None, None


class EnvironmentalRiskService:
    @staticmethod
    def get_model_risk_category(score: float) -> str:
        """
        Maps a 0-100 environmental risk score to research model display categories:
          0-24.9:  Low model-estimated risk
          25-49.9: Moderate model-estimated risk
          50-74.9: Elevated model-estimated risk
          75-100:  High model-estimated risk
        Explicitly marked as research-model estimates, NOT official NBRO/DMC warning levels.
        """
        val = float(score)
        if val < 25.0:
            return "Low model-estimated risk"
        elif val < 50.0:
            return "Moderate model-estimated risk"
        elif val < 75.0:
            return "Elevated model-estimated risk"
        else:
            return "High model-estimated risk"

    @staticmethod
    def calculate_research_formula(
        landslide_susceptibility: float,
        r24: float,
        r72: float = 0.0,
        r7: float = 0.0,
        weather_score: float = 0.0,
        w_ls: float = 0.60,
        w_weather: float = 0.40,
        w_L: float = 0.60,
        w_R: float = 0.40,
    ) -> Dict[str, Any]:
        """
        Component 2 Research Hypothesis Risk Formula (Phase 7):
          rainfall_score (R) = 0.50 * R24 + 0.30 * R72 + 0.20 * R7
          dynamic_landslide_score = w_L * landslide_susceptibility (L) + w_R * rainfall_score (R)
          environmental_risk_score = w_ls * dynamic_landslide_score + w_weather * weather_score (W)
          environmental_safety_indicator = 100.0 - environmental_risk_score

        These weights (w_L=0.60, w_R=0.40, w_ls=0.60, w_weather=0.40) represent
        initial research parameters for comparative sensitivity analysis, not
        scientifically validated ground truth. The safety indicator represents
        an inverse relative hazard score, not an absolute statistical survival probability.
        """
        import math
        for name, val in [
            ("landslide_susceptibility", landslide_susceptibility),
            ("r24", r24),
            ("r72", r72),
            ("r7", r7),
            ("weather_score", weather_score)
        ]:
            if val is None or not isinstance(val, (int, float)) or isinstance(val, bool) or not math.isfinite(val) or val < 0.0:
                raise ValueError(f"Invalid input '{name}': must be a finite, non-negative numeric value.")

        ls_val = min(100.0, max(0.0, float(landslide_susceptibility)))
        r24_val = min(100.0, max(0.0, float(r24)))
        r72_val = min(100.0, max(0.0, float(r72)))
        r7_val = min(100.0, max(0.0, float(r7)))
        w_val = min(100.0, max(0.0, float(weather_score)))

        rainfall_score = round(0.50 * r24_val + 0.30 * r72_val + 0.20 * r7_val, 2)
        dynamic_landslide_score = round(w_L * ls_val + w_R * rainfall_score, 2)
        env_risk_score = round(w_ls * dynamic_landslide_score + w_weather * w_val, 2)
        safety_indicator = round(100.0 - env_risk_score, 2)

        return {
            "landslide_susceptibility": ls_val,
            "r24": r24_val,
            "r72": r72_val,
            "r7": r7_val,
            "rainfall_score": rainfall_score,
            "dynamic_landslide_score": dynamic_landslide_score,
            "weather_score": w_val,
            "weights": {
                "dynamic_landslide_weight": w_ls,
                "weather_weight": w_weather,
                "geological_susceptibility_weight": w_L,
                "rainfall_weight": w_R,
            },
            "environmental_risk_score": env_risk_score,
            "environmental_safety_indicator": safety_indicator,
            "model_risk_category": EnvironmentalRiskService.get_model_risk_category(env_risk_score),
            "scientific_disclaimer": "Safety indicator is an inverse hazard metric, not an absolute guarantee of route safety.",
        }

    @staticmethod
    def calculate_route_risk_aggregation(
        segments: List[Dict[str, Any]],
        weighting: str = "time",
        elevated_risk_threshold: float = 50.0,
    ) -> Dict[str, Any]:
        """
        Route-level environmental risk aggregation:
          AverageRisk = sum(segment_risk * segment_travel_time) / sum(segment_travel_time)
        Also evaluates:
        - Maximum segment risk
        - Time spent in elevated-risk segments (segment_risk >= 50.0)
        - Highest-risk segment and its transport mode
        - Detour and distance attributes
        """
        import math
        if not segments:
            return {
                "route_average_risk": 0.0,
                "environmental_safety_indicator": 100.0,
                "max_segment_risk": 0.0,
                "time_spent_in_elevated_risk_min": 0.0,
                "distance_in_elevated_risk_km": 0.0,
                "elevated_risk_time_ratio_pct": 0.0,
                "highest_risk_segment": None,
                "high_risk_segment_identifiers": [],
                "total_route_travel_time_min": 0.0,
                "total_route_distance_km": 0.0,
                "data_coverage_percentage": 0.0,
                "weighting_method": "none",
            }

        valid_segments = []
        for idx, s in enumerate(segments):
            risk = s.get("segment_risk")
            if risk is not None and isinstance(risk, (int, float)) and not isinstance(risk, bool) and math.isfinite(risk) and risk >= 0.0:
                valid_segments.append((idx, s, float(risk)))

        if not valid_segments:
            return {
                "route_average_risk": 0.0,
                "environmental_safety_indicator": 100.0,
                "max_segment_risk": 0.0,
                "time_spent_in_elevated_risk_min": 0.0,
                "distance_in_elevated_risk_km": 0.0,
                "elevated_risk_time_ratio_pct": 0.0,
                "highest_risk_segment": None,
                "high_risk_segment_identifiers": [],
                "total_route_travel_time_min": 0.0,
                "total_route_distance_km": 0.0,
                "data_coverage_percentage": 0.0,
                "weighting_method": "missing_data",
            }

        coverage_pct = round((len(valid_segments) / len(segments)) * 100.0, 1)
        max_risk = max(r for _, _, r in valid_segments)

        highest_seg_item = None
        for idx, s, r in valid_segments:
            if r == max_risk:
                highest_seg_item = {
                    "segment_id": str(s.get("segment_id", f"{s.get('from_node', 'u')}->{s.get('to_node', 'v')}")),
                    "from_node": s.get("from_node"),
                    "to_node": s.get("to_node"),
                    "mode": s.get("mode", "road"),
                    "segment_risk": round(r, 2),
                    "travel_time_min": float(s.get("travel_time_min", 0.0) or 0.0),
                    "distance_km": float(s.get("distance_km", 0.0) or 0.0),
                }
                break

        high_risk_ids = [
            str(s.get("segment_id", f"{s.get('from_node', 'u')}->{s.get('to_node', 'v')}"))
            for idx, s, r in valid_segments
            if r >= elevated_risk_threshold
        ]

        total_time = sum(float(s.get("travel_time_min", 0.0) or 0.0) for _, s, _ in valid_segments)
        total_dist = sum(float(s.get("distance_km", 0.0) or 0.0) for _, s, _ in valid_segments)

        elevated_time = sum(
            float(s.get("travel_time_min", 0.0) or 0.0)
            for _, s, r in valid_segments
            if r >= elevated_risk_threshold
        )
        elevated_dist = sum(
            float(s.get("distance_km", 0.0) or 0.0)
            for _, s, r in valid_segments
            if r >= elevated_risk_threshold
        )
        elevated_ratio = round((elevated_time / total_time * 100.0), 1) if total_time > 0 else 0.0

        if weighting == "time" and total_time > 0.0:
            weighted_sum = sum(r * float(s.get("travel_time_min", 0.0) or 0.0) for _, s, r in valid_segments)
            route_avg = round(weighted_sum / total_time, 2)
            used_method = "travel_time_weighted"
        else:
            if total_dist > 0.0:
                weighted_sum = sum(r * float(s.get("distance_km", 0.0) or 0.0) for _, s, r in valid_segments)
                route_avg = round(weighted_sum / total_dist, 2)
                used_method = "distance_weighted"
            else:
                route_avg = round(sum(r for _, _, r in valid_segments) / len(valid_segments), 2)
                used_method = "unweighted_mean"

        return {
            "route_average_risk": route_avg,
            "environmental_safety_indicator": round(100.0 - route_avg, 2),
            "max_segment_risk": round(max_risk, 2),
            "time_spent_in_elevated_risk_min": round(elevated_time, 1),
            "distance_in_elevated_risk_km": round(elevated_dist, 2),
            "elevated_risk_time_ratio_pct": elevated_ratio,
            "highest_risk_segment": highest_seg_item,
            "high_risk_segment_identifiers": high_risk_ids,
            "total_route_travel_time_min": round(total_time, 1),
            "total_route_distance_km": round(total_dist, 2),
            "data_coverage_percentage": coverage_pct,
            "weighting_method": used_method,
        }

    @staticmethod
    def compare_scoring_methods(
        landslide_susceptibility: float,
        r24: float,
        r72: float = 0.0,
        r7: float = 0.0,
        weather_score: float = 0.0,
    ) -> Dict[str, float]:
        """
        Phase 10: Compare alternative scoring formulations under identical inputs:
        - Weather-only
        - Landslide-only
        - Equal-weight combination (50/50)
        - Current implemented scoring
        - Proposed research formula
        """
        r_score = 0.50 * r24 + 0.30 * r72 + 0.20 * r7
        dyn_ls = 0.60 * landslide_susceptibility + 0.40 * r_score
        return {
            "method_a_weather_only": round(float(weather_score), 2),
            "method_b_landslide_only": round(float(landslide_susceptibility), 2),
            "method_c_equal_weight_50_50": round(0.50 * dyn_ls + 0.50 * weather_score, 2),
            "method_d_current_heuristic": round(min(100.0, 0.40 * landslide_susceptibility + 0.30 * weather_score + 0.30 * (r24 / 75.0 * 30.0 if r24 > 0 else 0)), 2),
            "method_e_proposed_research": round(0.60 * dyn_ls + 0.40 * weather_score, 2),
        }

    @staticmethod
    def get_methodology_and_justification() -> Dict[str, Any]:
        """
        Priority 2 Scientific Documentation:
        Documents each risk factor, 0-100 normalization methodology, weight justification,
        freshness/confidence policy, and non-guarantee status semantics.
        """
        return {
            "segment_formula": "R_i = f(H_i, L_i, W_i, F_i, Q_i) scaled to [0, 100]",
            "route_aggregation": "R_route = sum(d_i * R_i) / sum(d_i), with max_segment_risk retained separately",
            "factors": {
                "H_i": {
                    "name": "NBRO Hazard Susceptibility (h_susceptibility)",
                    "sources": ["NBRO 1:50,000 LHZM grid", "NBRO Dithawa HR1/HR2/HR3 inspections"],
                    "scale": "0-100",
                    "description": "Static geological slope susceptibility; max(h_lhzm, 0.90 * h_insp) + 5.0 confirmation boost when both >= thresholds.",
                },
                "L_i": {
                    "name": "Historical Landslide Evidence (e_historical_evidence)",
                    "sources": ["NBRO Historical Incidents (2011-2026)", "NBRO Hazard Footprint Polygons"],
                    "scale": "0-100",
                    "description": "Recency-decayed incident proximity/density (0-75) combined with polygon intersection/buffer severity (up to 85).",
                },
                "W_i": {
                    "name": "Weather / Rainfall Trigger (w_weather_trigger)",
                    "sources": ["OpenWeatherMap 5-day forecast / live telemetry", "Station monthly climatology fallback"],
                    "scale": "0-100",
                    "description": "0.65 * w_rain_trigger (normalized against 100mm threshold) + 0.35 * w_weather_context (wind, visibility, severe alerts).",
                },
                "F_i": {
                    "name": "Flood Evidence (f_flood_risk)",
                    "sources": ["GloFAS / GDACS river discharge & flood alerts", "Google Flood Hub interface"],
                    "scale": "0-100",
                    "description": "Blended into R_i via dominant-hazard coupling when flood watch/warning is active or in lowland plains.",
                },
                "Q_i": {
                    "name": "Data Quality, Freshness & Coverage (q_coverage_pct, q_confidence)",
                    "scale": "0-100% coverage",
                    "description": "Tracks source availability (100% live geo+weather, 80% stale, 75% plain live weather, 55% geo-only, 20% neither) and applies +15.0 missing / +6.0 stale uncertainty penalty.",
                },
            },
            "normalization_methodology": (
                "All sub-indicators are bounded to [0.0, 100.0] using domain thresholds "
                "(e.g., 100 mm rainfall = 100.0 w_rain; NBRO LHZM classes mapped to 0-90; "
                "Dithawa HR1/HR2/HR3 mapped to 90/70/50). Missing data is never treated as 0 risk; "
                "safety_score = 100 - R_route is withheld (None) whenever data coverage < 50%."
            ),
            "weight_justification": {
                "geotechnical_regime": (
                    "geo_base = 0.62 * H_i + 0.38 * L_i prioritizes mapped NBRO zonation over sparse point history; "
                    "rain_amp = 0.38 + 0.42 * min(1, w_rain / 75) anchors rainfall amplification to NBRO's 75mm/24h watch threshold; "
                    "0.68 * dyn_geo + 0.32 * w_ctx weights slope-rainfall coupling above wind/visibility."
                ),
                "hydro_meteorological_plain_regime": (
                    "0.65 * w_rain + 0.35 * w_ctx (+10 storm boost when rain>=50 & ctx>=25) scores lowland corridors "
                    "on the full 0-100 scale without requiring hill-country landslide polygons; active flood warnings blend at 0.55 weight."
                ),
                "mode_exposure_factors": "rail=0.70 (dedicated grade/ballast), road/car=0.88, bus/walking=1.00.",
            },
            "status_semantics": {
                "RISK_DETECTED": "Active weather/flood alert or corridor proximity to documented NBRO hazard zones.",
                "NO_RISK_DETECTED": "No risk was detected by the available assessment; does NOT imply the area is guaranteed safe.",
                "RISK_ASSESSMENT_PARTIAL": "Partial data source availability or incomplete segment telemetry.",
                "RISK_DATA_UNAVAILABLE": "Neither landslide nor meteorological telemetry could be obtained.",
                "DATA_STALE": "Meteorological data exceeded the configured freshness threshold.",
            },
        }

    # Stage 2: Region-Specific E-D Power-Law Thresholds E = alpha * D^gamma
    REGIONAL_ED_PARAMETERS: Dict[str, Dict[str, Any]] = {
        "CENTRAL_HIGHLANDS": {"alpha": 16.5, "gamma": 0.42, "exceedance_pct": 5, "districts": ["kandy", "nuwara eliya", "matale"]},
        "SABARAGAMUWA_WET_ZONE": {"alpha": 18.0, "gamma": 0.40, "exceedance_pct": 5, "districts": ["ratnapura", "kegalle", "kalutara"]},
        "UVA_AND_SOUTHERN_HILLS": {"alpha": 15.0, "gamma": 0.44, "exceedance_pct": 5, "districts": ["badulla", "monaragala", "galle", "matara", "hambantota"]},
        "GENERAL_SLOPE": {"alpha": 16.0, "gamma": 0.42, "exceedance_pct": 10, "districts": []},
    }

    @classmethod
    def evaluate_ed_threshold(
        cls,
        cum_rainfall_mm: float,
        duration_hours: float,
        region_key: str = "GENERAL_SLOPE",
    ) -> Dict[str, Any]:
        """
        Stage 2 (CTRL-T / E-D Curve): Evaluates cumulated event rainfall E (mm)
        against duration D (hours) using power-law E_thresh = alpha * (D ** gamma).
        Detects prolonged-rain slope saturation even before a single-day 75mm spike.
        """
        params = cls.REGIONAL_ED_PARAMETERS.get(region_key, cls.REGIONAL_ED_PARAMETERS["GENERAL_SLOPE"])
        d_hrs = max(1.0, float(duration_hours))
        e_mm = max(0.0, float(cum_rainfall_mm))
        alpha = float(params["alpha"])
        gamma = float(params["gamma"])
        e_thresh = round(alpha * (d_hrs ** gamma), 2)
        ratio = round(e_mm / e_thresh, 3) if e_thresh > 0 else 0.0
        exceeded = e_mm >= e_thresh
        return {
            "region": region_key,
            "formula": "E = alpha * D^gamma",
            "alpha": alpha,
            "gamma": gamma,
            "exceedance_probability_pct": params["exceedance_pct"],
            "duration_hours": round(d_hrs, 1),
            "cumulated_rainfall_mm": round(e_mm, 2),
            "ed_threshold_mm": e_thresh,
            "exceedance_ratio": ratio,
            "ed_threshold_exceeded": exceeded,
        }

    def evaluate_three_stage_landslide_pipeline(
        self,
        segment_coordinates: List[Tuple[float, float]],
        rain_1h_mm: float = 0.0,
        rain_24h_mm: float = 0.0,
        cum_event_rain_mm: Optional[float] = None,
        event_duration_hours: float = 72.0,
        forecast_24h_mm: Optional[float] = None,
        region_key: str = "GENERAL_SLOPE",
    ) -> Dict[str, Any]:
        """
        Three-stage landslide pipeline coupled with NBRO spatial shapes (LHZM & polygons):
          Stage 1: Real-Time Operational Trigger (NBRO 75/100/150mm 24h & 75mm 1h)
          Stage 2: Region-Specific Probabilistic E-D Curve (E = alpha * D^gamma)
          Stage 3: 24-Hour Predictive Lead Time (forecast rainfall + honest WRF/DEM status)
        """
        geo = self.landslide_service.evaluate_segment_hazard_evidence(segment_coordinates)
        mid_pt = segment_coordinates[len(segment_coordinates) // 2] if segment_coordinates else (0.0, 0.0)
        terrain = self.elevation_service.assess_point_terrain(mid_pt[0], mid_pt[1]) if segment_coordinates else None
        is_dem_steep = bool(terrain and terrain.available and terrain.is_mountain_terrain)
        has_slope_exposure = bool(geo["lhzm_covered"] or geo["polygon_count"] > 0 or geo["incident_count"] > 0 or is_dem_steep)

        # Stage 1: Operational NBRO Rule Engine
        s1_level = "NONE"
        if has_slope_exposure:
            if rain_24h_mm >= 150.0 or rain_1h_mm >= 75.0:
                s1_level = "LEVEL_3_EVACUATION"
            elif rain_24h_mm >= 100.0:
                s1_level = "LEVEL_2_ALERT"
            elif rain_24h_mm >= 75.0:
                s1_level = "LEVEL_1_WATCH"

        # Stage 2: CTRL-T / E-D Power-Law Curve
        e_val = cum_event_rain_mm if cum_event_rain_mm is not None else rain_24h_mm
        s2 = self.evaluate_ed_threshold(e_val, event_duration_hours, region_key=region_key)
        s2_triggered = bool(has_slope_exposure and s2["ed_threshold_exceeded"])

        # Stage 3: 24-Hour Predictive Lead Time
        f24 = forecast_24h_mm
        if f24 is None and hasattr(self.weather_service, "assess_route_weather"):
            try:
                w_res = self.weather_service.assess_route_weather(segment_coordinates)
                f24 = float(w_res.get("max_precipitation_forecast_mm", 0.0) or 0.0) if w_res.get("available") else None
            except Exception:
                f24 = None
        s3_forecast_level = "UNKNOWN"
        if f24 is not None:
            if not has_slope_exposure:
                s3_forecast_level = "NO_SLOPE_EXPOSURE"
            elif f24 >= 150.0:
                s3_forecast_level = "LEVEL_3_EVACUATION_FORECAST"
            elif f24 >= 100.0:
                s3_forecast_level = "LEVEL_2_ALERT_FORECAST"
            elif f24 >= 75.0:
                s3_forecast_level = "LEVEL_1_WATCH_FORECAST"
            else:
                s3_forecast_level = "BELOW_THRESHOLD"

        return {
            "spatial_shape_exposure": {
                "has_slope_exposure": has_slope_exposure,
                "h_susceptibility": geo["h_susceptibility"],
                "e_historical_evidence": geo["e_historical_evidence"],
                "polygon_count": geo["polygon_count"],
                "closest_polygon_m": geo["closest_polygon_m"],
                "lhzm_covered": geo["lhzm_covered"],
                "dem_elevation_m": round(terrain.elevation_m, 1) if (terrain and terrain.elevation_m is not None) else None,
                "dem_slope_degrees": round(terrain.slope_degrees, 2) if (terrain and terrain.slope_degrees is not None) else None,
                "dem_terrain_class": terrain.terrain_class if terrain else "UNKNOWN",
                "dem_source": terrain.dem_source if terrain else "UNAVAILABLE",
            },
            "stage_1_operational_nbro": {
                "level": s1_level,
                "rain_1h_mm": round(float(rain_1h_mm), 2),
                "rain_24h_mm": round(float(rain_24h_mm), 2),
                "gpm_imerg_satellite_feed": "NOT_INTEGRATED",
            },
            "stage_2_probabilistic_ed_curve": {
                **s2,
                "triggered": s2_triggered,
            },
            "stage_3_predictive_24h": {
                "forecast_24h_mm": round(float(f24), 2) if f24 is not None else None,
                "predicted_level": s3_forecast_level,
                "orographic_cnn_500m_dem_downscaling": "NOT_INTEGRATED",
            },
        }

    def run_rainfall_sensitivity_analysis(
        self,
        segment_coordinates: List[Tuple[float, float]],
        rainfall_levels_mm: Optional[List[float]] = None,
        mode: str = "road",
        distance_km: float = 10.0,
        travel_date: Optional[date] = None,
    ) -> List[Dict[str, Any]]:
        """
        Sensitivity test: varies forecast/observed rainfall (mm) while holding all static
        geographical characteristics (H_i, L_i) and flood state fixed.
        """
        levels = rainfall_levels_mm or [0.0, 25.0, 50.0, 75.0, 100.0, 125.0]
        results: List[Dict[str, Any]] = []
        for rain_mm in levels:
            w_snap = {
                "available": True,
                "status": "LIVE",
                "precipitation_mm": float(rain_mm),
                "wind_speed_mps": 3.0,
                "visibility_m": 10000.0,
                "weather_descriptions": ["rain" if rain_mm > 0 else "clear sky"],
                "risk_level": "HIGH" if rain_mm >= 75.0 else ("MODERATE" if rain_mm >= 40.0 else "NONE"),
            }
            f_snap = {"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE"}
            res = self.evaluate_segment_risk(
                segment_coordinates=segment_coordinates,
                mode=mode,
                distance_km=distance_km,
                travel_date=travel_date,
                weather_snapshot=w_snap,
                flood_snapshot=f_snap,
            )
            results.append({
                "rainfall_mm": float(rain_mm),
                "h_susceptibility": res["h_susceptibility"],
                "e_historical_evidence": res["e_historical_evidence"],
                "w_rain_trigger": res["w_rain_trigger"],
                "segment_risk": res["segment_risk"],
                "regional_regime": res["regional_regime"],
            })
        return results

    @staticmethod
    def conduct_sensitivity_analysis(
        dynamic_landslide_score: float,
        weather_score: float,
    ) -> Dict[str, float]:
        """
        Phase 10: Tests sensitivity across alternative combination weights:
        - 50% landslide / 50% weather
        - 60% landslide / 40% weather (standard)
        - 70% landslide / 30% weather
        """
        return {
            "weights_50_50": round(0.50 * dynamic_landslide_score + 0.50 * weather_score, 2),
            "weights_60_40_standard": round(0.60 * dynamic_landslide_score + 0.40 * weather_score, 2),
            "weights_70_30": round(0.70 * dynamic_landslide_score + 0.30 * weather_score, 2),
        }

    def __init__(
        self,
        landslide_svc: Optional[LandslideService] = None,
        weather_svc: Optional[WeatherRiskService] = None,
        dmc_adapter: Optional[DMCWarningAdapterInterface] = None,
        warning_svc: Optional[OfficialWarningService] = None,
        flood_svc: Optional[FloodWarningService] = None,
        elevation_svc: Optional[ElevationService] = None,
    ) -> None:
        self.landslide_service = landslide_svc or landslide_service
        self.weather_service = weather_svc or weather_risk_service
        self.dmc_adapter = dmc_adapter or DMCFutureAdapter()
        self.warning_service = warning_svc or warning_service
        self.flood_service = flood_svc or flood_warning_service
        self.elevation_service = elevation_svc or elevation_service
        self._segment_risk_cache: Dict[Tuple[Any, ...], Dict[str, Any]] = {}

    @staticmethod
    def get_scope_and_assumptions() -> Dict[str, Any]:
        """Documents explicit optimization scope, boundaries, assumptions, and live dataset metrics."""
        try:
            ds_meta = landslide_service.get_dataset_inventory_metadata()
        except Exception:
            ds_meta = {}
        try:
            from app.services.road_distance_service import road_distance_service
            road_pairs = road_distance_service.get_pair_count()
            road_cities = road_distance_service.get_city_count()
        except Exception:
            road_pairs, road_cities = 0, 0
        lhzm_n = ds_meta.get("lhzm_1_50000_grid_points", 0)
        inc_n = ds_meta.get("historical_incidents_valid_records", 0)
        inc_span = ds_meta.get("historical_incidents_years_span", "2008-2026")
        dist_n = ds_meta.get("historical_incidents_districts_count", 0)
        insp_n = ds_meta.get("dithawa_inspections_count", 0)
        poly_n = ds_meta.get("hazard_footprint_polygons_count", 0)
        return {
            "in_scope": [
                f"Island-wide Sri Lankan multimodal route planning using {road_pairs:,} road city-pairs ({road_cities} hubs), SLR rail, and NTC bus stage CSVs",
                "Multi-objective optimization across risk, travel time, cost, distance, and transfers",
                f"Coordinate-based segment geo risk from NBRO LHZM ({lhzm_n:,} points), historical incidents ({inc_n:,} across {inc_span} in {dist_n} districts), Dithawa inspections ({insp_n:,}), polygons ({poly_n:,}), live weather & monthly station climatology",
                "Region-fair risk calibration (Hill-Country Geotechnical vs. Lowland Hydro-Meteorological)",
                "Regulated NTC bus and SLR train ticket fares vs. Ceypetco private car fuel estimation",
            ],
            "out_of_scope": [
                "Live probe-based micro-traffic congestion and traffic-signal delays",
                "Real-time GPS tracking of all buses or trains",
                "Deterministic landslide prediction or guaranteed absolute travel safety",
                "Authoritative road-closure declarations without official NBRO/DMC/RDA feeds",
                "River-basin hydraulic flood-inundation modeling (DMC feed currently NOT_INTEGRATED)",
            ],
            "assumptions": [
                "Link travel times use empirical inter-city road matrix (`sri_lanka_island_wide_distances.csv`), OpenRouteService when reachable, and rail/bus corridor speeds plus fixed transfer delays.",
                "Origin/destination snapping connects to nearest valid transit access nodes within 35 km.",
                "Practical safety detours are bounded to <= 130% of baseline feasible route distance.",
                f"Historical landslide records ({inc_span}) indicate geological vulnerability, NOT confirmed active road closures or guaranteed future predictions.",
                "When live weather is unavailable, seasonal monthly station climatology + conservative uncertainty penalty (+15.0) is applied rather than zero risk.",
            ],
            "dataset_inventory": ds_meta,
        }

    def evaluate_segment_risk(
        self,
        segment_coordinates: List[Tuple[float, float]],
        mode: str = "road",
        distance_km: float = 0.0,
        travel_date: Optional[date] = None,
        weather_snapshot: Optional[Dict[str, Any]] = None,
        buffer_meters: float = 1000.0,
        flood_snapshot: Optional[Dict[str, Any]] = None,
        arrival_time_utc: Optional[datetime] = None,
        mode_factors: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Any]:
        """
        Coordinate-based Segment-Level Risk Function: R_i = f(H_i, E_i, W_i, Q_i).
        Deterministic for identical (segment_coordinates, mode, travel_date, weather_snapshot)
        to guarantee geographical consistency across different journeys.
        """
        if not segment_coordinates:
            return {
                "h_susceptibility": 0.0,
                "e_historical_evidence": 0.0,
                "w_weather_trigger": 0.0,
                "w_rain_trigger": 0.0,
                "w_weather_context": 0.0,
                "q_coverage_pct": 0.0,
                "q_missing_pct": 100.0,
                "q_confidence": "LOW",
                "data_status": "UNKNOWN",
                "regional_regime": "UNKNOWN",
                "segment_risk": 25.0,
                "safety_score": None,
                "lhzm_covered": False,
                "weather_available": False,
                "evidence": {},
            }

        req_date = travel_date or date.today()
        rounded_pts = tuple((round(float(lat), 4), round(float(lon), 4)) for lat, lon in segment_coordinates)
        w_snap_key = None
        if weather_snapshot is not None:
            w_snap_key = (
                round(float(weather_snapshot.get("precipitation_mm", 0.0) or 0.0), 1),
                round(float(weather_snapshot.get("wind_speed_mps", 0.0) or 0.0), 1),
                round(float(weather_snapshot.get("visibility_m", 10000.0) or 10000.0), 0),
                bool(weather_snapshot.get("available", True)),
                str(weather_snapshot.get("status", "LIVE")),
            )
        f_snap_key = None
        if flood_snapshot is not None:
            _fs_raw = flood_snapshot.get("flood_risk_score")
            f_snap_key = (
                round(float(_fs_raw), 1) if _fs_raw is not None else None,
                str(flood_snapshot.get("flood_warning_level", "NONE")),
                bool(flood_snapshot.get("available", True)),
                str(flood_snapshot.get("telemetry_state") or ""),
                str(flood_snapshot.get("source") or ""),
            )
        arr_bucket = (
            arrival_time_utc.hour // 3
            if (arrival_time_utc is not None and weather_snapshot is None)
            else None
        )
        mf_key = tuple(sorted((str(k).lower(), round(float(v), 3)) for k, v in mode_factors.items())) if mode_factors else None
        cache_key = (rounded_pts, mode.lower(), req_date.isoformat(), w_snap_key, f_snap_key, round(buffer_meters, 0), arr_bucket, mf_key)
        with _CACHE_LOCK:
            if cache_key in self._segment_risk_cache:
                return dict(self._segment_risk_cache[cache_key])

        # 1. H_i & E_i from LandslideService (handling MagicMock gracefully)
        ev = None
        if hasattr(self.landslide_service, "evaluate_segment_hazard_evidence"):
            raw_ev = self.landslide_service.evaluate_segment_hazard_evidence(
                list(segment_coordinates),
                buffer_meters=buffer_meters,
            )
            if isinstance(raw_ev, dict) and "h_susceptibility" in raw_ev:
                ev = raw_ev

        if ev is None:
            # Fallback if mocked in tests
            ev = {
                "h_susceptibility": 0.0,
                "e_historical_evidence": 0.0,
                "lhzm_covered": False,
                "lhzm_coverage_ratio": 0.0,
                "dominant_hazard_class": "UNKNOWN",
                "inspection_count": 0,
                "highest_inspection_level": None,
                "incident_count": 0,
                "polygon_count": 0,
                "closest_incident_m": None,
                "closest_polygon_m": None,
                "max_temporal_weight": 0.0,
                "data_sources_used": [],
            }

        h_i = float(ev.get("h_susceptibility", 0.0) or 0.0)
        e_i = float(ev.get("e_historical_evidence", 0.0) or 0.0)
        lhzm_covered = bool(ev.get("lhzm_covered", False))

        # 2. Concurrent live telemetry fetch (weather + flood + DEM) when snapshots are omitted
        mid_pt = segment_coordinates[len(segment_coordinates) // 2]
        fut_w = fut_f = fut_d = None
        need_w = (weather_snapshot is None) and hasattr(self.weather_service, "assess_point_weather")
        need_f = (flood_snapshot is None) and hasattr(self.flood_service, "assess_point_flood")
        need_d = hasattr(self.elevation_service, "assess_point_terrain")
        if need_w or need_f or need_d:
            if need_w:
                def _call_weather(lat=mid_pt[0], lon=mid_pt[1], d=req_date, arr=arrival_time_utc):
                    try:
                        return self.weather_service.assess_point_weather(lat, lon, d, arrival_time_utc=arr)
                    except TypeError:
                        return self.weather_service.assess_point_weather(lat, lon, d)
                fut_w = _TELEMETRY_POOL.submit(_call_weather)
            if need_f:
                fut_f = _TELEMETRY_POOL.submit(self.flood_service.assess_point_flood, mid_pt[0], mid_pt[1], req_date)
            if need_d:
                fut_d = _TELEMETRY_POOL.submit(self.elevation_service.assess_point_terrain, mid_pt[0], mid_pt[1])

        # 2a. W_i from WeatherRiskService or supplied snapshot (midpoint)
        weather_available = False
        weather_status = "UNKNOWN"
        rain_mm = 0.0
        wind_mps: Optional[float] = None
        vis_m: Optional[float] = None
        descs: List[str] = []
        is_severe_w = False
        weather_provider = "UNAVAILABLE"
        weather_ts_utc: Optional[str] = None
        weather_horizon_days: Optional[int] = None

        if weather_snapshot is not None:
            weather_available = bool(weather_snapshot.get("available", True))
            st = str(weather_snapshot.get("status", "LIVE")).upper()
            weather_status = "STALE" if "STALE" in st else ("LIVE" if weather_available else "UNKNOWN")
            rain_mm = float(weather_snapshot.get("precipitation_mm", 0.0) or 0.0)
            wind_mps = weather_snapshot.get("wind_speed_mps")
            vis_m = weather_snapshot.get("visibility_m")
            descs = list(weather_snapshot.get("weather_descriptions", []) or [])
            is_severe_w = str(weather_snapshot.get("risk_level", "NONE")).upper() in ("MODERATE", "HIGH")
            weather_provider = str(weather_snapshot.get("provider") or ("SNAPSHOT" if weather_available else "UNAVAILABLE"))
            weather_ts_utc = weather_snapshot.get("timestamp_utc")
            if weather_ts_utc is None and weather_snapshot.get("fetched_at") is not None:
                try:
                    weather_ts_utc = datetime.fromtimestamp(float(weather_snapshot["fetched_at"]), tz=timezone.utc).isoformat()
                except Exception:
                    weather_ts_utc = None
            weather_horizon_days = weather_snapshot.get("forecast_horizon_days")
        elif fut_w is not None:
            try:
                wp = fut_w.result()
                if hasattr(wp, "available"):
                    weather_available = bool(wp.available)
                    if wp.status == "DATA_STALE":
                        weather_status = "STALE"
                    elif weather_available:
                        weather_status = "LIVE"
                    else:
                        weather_status = "UNKNOWN"
                    rain_mm = float(wp.precipitation_mm or 0.0)
                    wind_mps = wp.wind_speed_mps
                    vis_m = wp.visibility_m
                    descs = list(wp.weather_descriptions or [])
                    is_severe_w = wp.risk_level in ("MODERATE", "HIGH")
                    weather_provider = str(getattr(wp, "provider", "UNAVAILABLE") or "UNAVAILABLE")
                    weather_horizon_days = getattr(wp, "forecast_horizon_days", None)
                    fetched_at = getattr(wp, "fetched_at", None)
                    if fetched_at is not None:
                        try:
                            weather_ts_utc = datetime.fromtimestamp(float(fetched_at), tz=timezone.utc).isoformat()
                        except Exception:
                            weather_ts_utc = None
            except Exception:
                weather_available = False
                weather_status = "UNKNOWN"

        w_rain = WeatherRiskService.normalize_rainfall_component(rain_mm, 100.0) if weather_available else 0.0
        w_ctx_info = WeatherRiskService.calculate_weather_context_score(
            weather_descriptions=descs,
            wind_speed_mps=wind_mps,
            visibility_m=vis_m,
            is_severe_alert=is_severe_w,
        ) if weather_available else {"weather_context_score": 0.0}
        w_ctx = float(w_ctx_info.get("weather_context_score", 0.0) or 0.0)
        w_i = round(min(100.0, 0.65 * w_rain + 0.35 * w_ctx), 2)

        # 2b. F_i from FloodWarningService (Google Flood Hub when licensed, else live GloFAS / GDACS)
        flood_available = False
        f_i: Optional[float] = None
        flood_level = "UNKNOWN"
        flood_q_m3s: Optional[float] = None
        flood_source = "UNAVAILABLE"
        g_flood_hub_status = "UNCONFIGURED"
        flood_telemetry_state = "SOURCE_UNAVAILABLE"
        flood_error: Optional[str] = None
        if flood_snapshot is not None:
            flood_available = bool(flood_snapshot.get("available", True))
            raw_f_score = flood_snapshot.get("flood_risk_score")
            flood_level = str(flood_snapshot.get("flood_warning_level", "NONE" if flood_available else "UNKNOWN"))
            flood_q_m3s = flood_snapshot.get("river_discharge_m3s")
            raw_f_src = str(flood_snapshot.get("source", "SNAPSHOT" if flood_available else "UNAVAILABLE"))
            g_flood_hub_status = str(flood_snapshot.get("google_flood_hub_status", "UNCONFIGURED"))
            flood_error = flood_snapshot.get("error_message")
            if flood_available and flood_level != "UNKNOWN" and raw_f_score is not None:
                f_i = float(raw_f_score)
                flood_source = raw_f_src if raw_f_src not in ("UNAVAILABLE", "TIMEOUT", "FAILED", "ERROR", "") else "SNAPSHOT"
                flood_telemetry_state = str(
                    flood_snapshot.get("telemetry_state")
                    or ("ASSESSED_ZERO_RISK" if (f_i == 0.0 and flood_level == "NONE") else "ASSESSED")
                )
            else:
                flood_available = False
                f_i = None
                flood_level = "UNKNOWN"
                flood_source = "UNAVAILABLE"
                explicit_st = str(flood_snapshot.get("telemetry_state") or "").upper()
                if explicit_st in ("SOURCE_TIMEOUT", "SOURCE_FAILED", "INSUFFICIENT_DATA", "SOURCE_UNAVAILABLE"):
                    flood_telemetry_state = explicit_st
                elif raw_f_src.upper() == "TIMEOUT":
                    flood_telemetry_state = "SOURCE_TIMEOUT"
                elif raw_f_src.upper() in ("FAILED", "ERROR"):
                    flood_telemetry_state = "SOURCE_FAILED"
                else:
                    flood_telemetry_state = "SOURCE_UNAVAILABLE"
        elif fut_f is not None:
            try:
                fp = fut_f.result()
                if hasattr(fp, "available"):
                    flood_available = bool(fp.available)
                    raw_f_score = getattr(fp, "flood_risk_score", None)
                    flood_level = str(fp.flood_warning_level or ("NONE" if flood_available else "UNKNOWN"))
                    flood_q_m3s = fp.river_discharge_m3s
                    g_flood_hub_status = str(fp.google_flood_hub_status or "UNCONFIGURED")
                    flood_error = getattr(fp, "error_message", None)
                    if flood_available and flood_level != "UNKNOWN" and raw_f_score is not None:
                        f_i = float(raw_f_score)
                        flood_source = str(fp.source or "GLOFAS_LIVE")
                        flood_telemetry_state = str(
                            getattr(fp, "telemetry_state", None)
                            or ("ASSESSED_ZERO_RISK" if (f_i == 0.0 and flood_level == "NONE") else "ASSESSED")
                        )
                    else:
                        flood_available = False
                        f_i = None
                        flood_level = "UNKNOWN"
                        flood_source = "UNAVAILABLE"
                        flood_telemetry_state = str(getattr(fp, "telemetry_state", None) or "SOURCE_UNAVAILABLE")
            except Exception as exc:
                flood_available = False
                f_i = None
                flood_level = "UNKNOWN"
                flood_source = "UNAVAILABLE"
                flood_telemetry_state = "SOURCE_FAILED"
                flood_error = str(exc)

        # 2c. DEM Elevation & Slope (Copernicus/SRTM 90m)
        try:
            terrain_info = fut_d.result() if fut_d is not None else None
        except Exception:
            terrain_info = None
        dem_available = bool(terrain_info and terrain_info.available)
        dem_elev_m = terrain_info.elevation_m if dem_available else None
        dem_slope_deg = terrain_info.slope_degrees if dem_available else None
        dem_terrain_cls = terrain_info.terrain_class if terrain_info else "UNKNOWN"
        dem_is_mountain = bool(terrain_info and terrain_info.is_mountain_terrain)

        # 3. Q_i: Data quality & coverage (never equate missing data with zero risk)
        # Account for flood telemetry availability when flood checks are enabled so
        # overall_data_coverage_pct never claims 100% / 0% unknown when flood data is unavailable.
        has_geo_data = lhzm_covered or (ev.get("inspection_count", 0) > 0) or (ev.get("incident_count", 0) > 0) or (ev.get("polygon_count", 0) > 0)
        flood_missing = not flood_available
        if has_geo_data and weather_available:
            if flood_missing:
                cov_pct = 75.0 if weather_status == "LIVE" else 65.0
                conf = "MODERATE"
            else:
                cov_pct = 100.0 if weather_status == "LIVE" else 80.0
                conf = "HIGH" if weather_status == "LIVE" else "MODERATE"
        elif weather_available:
            # Outside NBRO 1:50k LHZM (flat/coastal/North-East), weather is live
            if flood_missing:
                cov_pct = 55.0 if weather_status == "LIVE" else 50.0
            else:
                cov_pct = 75.0 if weather_status == "LIVE" else 60.0
            conf = "MODERATE"
        elif has_geo_data:
            cov_pct = 45.0 if flood_missing else 55.0
            conf = "LOW" if flood_missing else "MODERATE"
        else:
            cov_pct = 20.0
            conf = "LOW"
        miss_pct = round(100.0 - cov_pct, 1)

        uncertainty_penalty = 0.0
        if not weather_available:
            uncertainty_penalty = 15.0
        elif weather_status == "STALE":
            uncertainty_penalty = 6.0

        # 4. Region-Fair Calibration: R_i = f(H_i, E_i, W_i, Q_i)
        # Neutral mode factor (1.00) by default: no empirically calibrated mode-specific multiplier
        # exists for Sri Lanka rail vs road vs bus; optional mode_factors allows sensitivity testing.
        m_str = mode.lower()
        mode_factor = float(mode_factors.get(m_str, 1.00)) if mode_factors else 1.00

        if has_geo_data:
            regime = "GEOTECHNICAL_AND_WEATHER"
            # Separate geological baseline from event evidence (no double counting)
            geo_base = min(100.0, 0.62 * h_i + 0.38 * e_i)
            # Rainfall acts as a trigger amplifier, not proof of failure
            rain_amp = 0.38 + 0.42 * min(1.0, w_rain / 75.0)
            dyn_geo = min(100.0, geo_base * rain_amp + 0.35 * w_rain)
            raw_r = 0.68 * dyn_geo + 0.32 * w_ctx + uncertainty_penalty
            if flood_available and flood_level in ("FLOOD_WATCH", "FLOOD_WARNING", "SEVERE_FLOOD_WARNING"):
                raw_r = min(100.0, max(raw_r, 0.72 * raw_r + 0.35 * f_i))
            if dem_is_mountain and dem_slope_deg is not None and dem_slope_deg >= 25.0 and w_rain >= 30.0:
                raw_r = min(100.0, raw_r + min(15.0, (dem_slope_deg - 20.0) * 0.6))
        else:
            regime = "HYDRO_METEOROLOGICAL_PLAIN"
            # Full 0-100 scale for coastal/lowland/dry-zone flood, wind & visibility hazards
            if weather_available:
                storm_boost = 10.0 if (w_rain >= 50.0 and w_ctx >= 25.0) else 0.0
                dem_slope_boost = min(15.0, (dem_slope_deg - 15.0) * 0.6) if (dem_is_mountain and dem_slope_deg and dem_slope_deg >= 20.0 and w_rain >= 30.0) else 0.0
                hydro_weather = min(100.0, 0.65 * w_rain + 0.35 * w_ctx + storm_boost + dem_slope_boost + uncertainty_penalty)
                if flood_available and flood_level in ("FLOOD_WATCH", "FLOOD_WARNING", "SEVERE_FLOOD_WARNING"):
                    raw_r = min(100.0, max(hydro_weather, 0.45 * hydro_weather + 0.55 * f_i))
                elif flood_available:
                    raw_r = min(100.0, 0.78 * hydro_weather + 0.22 * f_i)
                else:
                    raw_r = hydro_weather
            else:
                # Dynamic seasonal climatological baseline from Sri Lanka station archive + uncertainty
                raw_r, _, _ = _get_climatological_baseline_risk(mid_pt[0], mid_pt[1], req_date.month)
                if flood_available and flood_level in ("FLOOD_WATCH", "FLOOD_WARNING", "SEVERE_FLOOD_WARNING"):
                    raw_r = min(100.0, max(raw_r, f_i * 0.85))

        seg_risk = round(min(100.0, max(0.0, raw_r * mode_factor)), 2)
        safety_sc = round(100.0 - seg_risk, 2) if cov_pct >= 50.0 else None

        if weather_status == "STALE":
            data_status = "STALE"
        elif weather_available and has_geo_data:
            data_status = "LIVE"
        elif weather_available:
            data_status = "LIVE"
        elif has_geo_data:
            data_status = "VERIFIED"
        else:
            data_status = "UNKNOWN"

        out = {
            "h_susceptibility": round(h_i, 2),
            "e_historical_evidence": round(e_i, 2),
            "w_weather_trigger": round(w_i, 2),
            "w_rain_trigger": round(w_rain, 2),
            "w_weather_context": round(w_ctx, 2),
            "f_flood_risk": round(f_i, 2) if (flood_available and f_i is not None and flood_level != "UNKNOWN") else None,
            "flood_warning_level": flood_level,
            "river_discharge_m3s": round(flood_q_m3s, 2) if flood_q_m3s is not None else None,
            "flood_source": flood_source,
            "google_flood_hub_status": g_flood_hub_status,
            "flood_available": flood_available,
            "flood_telemetry_state": flood_telemetry_state,
            "flood_error": flood_error,
            "q_coverage_pct": round(cov_pct, 1),
            "q_missing_pct": miss_pct,
            "q_confidence": conf,
            "data_status": data_status,
            "regional_regime": regime,
            "segment_risk": seg_risk,
            "safety_score": safety_sc,
            "lhzm_covered": lhzm_covered,
            "weather_available": weather_available,
            "weather_provider": weather_provider,
            "weather_timestamp_utc": weather_ts_utc,
            "weather_visibility_m": round(float(vis_m), 1) if vis_m is not None else None,
            "weather_forecast_horizon_days": weather_horizon_days,
            "mode_factor_applied": round(mode_factor, 3),
            "dem_elevation_m": round(dem_elev_m, 1) if dem_elev_m is not None else None,
            "dem_slope_degrees": round(dem_slope_deg, 2) if dem_slope_deg is not None else None,
            "dem_terrain_class": dem_terrain_cls,
            "is_mountain_terrain": dem_is_mountain,
            "dem_source": terrain_info.dem_source if terrain_info else "UNAVAILABLE",
            "distance_km": round(float(distance_km or 0.0), 3),
            "evidence": ev,
        }
        self._segment_risk_cache[cache_key] = dict(out)
        return out

    @staticmethod
    def aggregate_route_risk_by_length(
        segments: List[Dict[str, Any]],
        elevated_risk_threshold: float = 50.0,
    ) -> Dict[str, Any]:
        """
        Length-weighted route-level geographical risk aggregation:
          RouteRisk = sum(SegmentLength_i * SegmentRisk_i) / sum(SegmentLength_i)
        Explicitly preserves peak segment exposure, coverage %, missing-data %, and confidence.
        SafetyScore = 100 - RouteRisk is only returned when data coverage >= 50%.
        """
        if not segments:
            return {
                "route_risk_score": None,
                "safety_score": None,
                "peak_aware_risk_score": None,
                "peak_aware_safety_score": None,
                "max_segment_risk": None,
                "highest_risk_segment": None,
                "elevated_hazard_length_km": 0.0,
                "elevated_hazard_length_pct": 0.0,
                "data_coverage_pct": 0.0,
                "missing_data_pct": 100.0,
                "risk_confidence": "INSUFFICIENT_DATA",
                "total_distance_km": 0.0,
                "regional_regimes": [],
                "weighting_method": "length_weighted",
            }

        valid_segs: List[Tuple[Dict[str, Any], float, float, float]] = []
        all_cov_segs: List[Tuple[float, float]] = []
        total_len_all = 0.0
        for s in segments:
            seg_len = float(s.get("distance_km") or 0.0)
            if not math.isfinite(seg_len) or seg_len < 0.0:
                seg_len = 0.0
            total_len_all += seg_len
            r = s.get("segment_risk")
            if r is None:
                r = s.get("environmental_risk_score")
            has_r = r is not None and isinstance(r, (int, float)) and not isinstance(r, bool) and math.isfinite(float(r))
            cov = float(s.get("q_coverage_pct", 100.0 if has_r else 0.0) or 0.0) if has_r else 0.0
            w_l = max(seg_len, 0.05)
            all_cov_segs.append((w_l, cov))
            if has_r:
                valid_segs.append((s, w_l, float(r), cov))

        if not valid_segs:
            return {
                "route_risk_score": None,
                "safety_score": None,
                "peak_aware_risk_score": None,
                "peak_aware_safety_score": None,
                "max_segment_risk": None,
                "highest_risk_segment": None,
                "elevated_hazard_length_km": 0.0,
                "elevated_hazard_length_pct": 0.0,
                "data_coverage_pct": 0.0,
                "missing_data_pct": 100.0,
                "risk_confidence": "INSUFFICIENT_DATA",
                "total_distance_km": round(total_len_all, 2),
                "regional_regimes": [],
                "weighting_method": "length_weighted",
            }

        sum_w_len = sum(w_len for _, w_len, _, _ in valid_segs)
        # Zero-distance point connectors must not distort length-weighted route risk when real segments exist
        if total_len_all > 0.0:
            real_segs = [(s, float(s.get("distance_km") or 0.0), r, cov) for s, _, r, cov in valid_segs if float(s.get("distance_km") or 0.0) > 0.0]
            if real_segs:
                sum_real_len = sum(l_km for _, l_km, _, _ in real_segs)
                route_risk = round(sum(l_km * r for _, l_km, r, _ in real_segs) / sum_real_len, 2)
            else:
                route_risk = round(sum(w_len * r for _, w_len, r, _ in valid_segs) / sum_w_len, 2)
        else:
            route_risk = round(sum(w_len * r for _, w_len, r, _ in valid_segs) / sum_w_len, 2)
        sum_cov_len = sum(w_l for w_l, _ in all_cov_segs) or sum_w_len
        cov_pct = round(sum(w_l * cov for w_l, cov in all_cov_segs) / sum_cov_len, 1)
        miss_pct = round(max(0.0, 100.0 - cov_pct), 1)

        max_risk = max(r for _, _, r, _ in valid_segs)
        highest_seg = None
        for s, _, r, _ in valid_segs:
            if r == max_risk:
                highest_seg = {
                    "segment_id": str(s.get("segment_id", f"{s.get('from_node', 'u')}->{s.get('to_node', 'v')}")),
                    "from_name": s.get("from_name", s.get("from_node")),
                    "to_name": s.get("to_name", s.get("to_node")),
                    "mode": s.get("mode", "road"),
                    "segment_risk": round(r, 2),
                    "distance_km": round(float(s.get("distance_km") or 0.0), 2),
                    "regional_regime": s.get("regional_regime", "UNKNOWN"),
                }
                break

        elevated_len = sum(float(s.get("distance_km") or 0.0) for s, _, r, _ in valid_segs if r >= elevated_risk_threshold)
        denom_len = total_len_all if total_len_all > 0 else sum_w_len
        elevated_pct = round((elevated_len / denom_len) * 100.0, 1) if denom_len > 0 else 0.0

        regimes = sorted({str(s.get("regional_regime")) for s, _, _, _ in valid_segs if s.get("regional_regime")})
        if cov_pct >= 80.0:
            conf = "HIGH"
        elif cov_pct >= 50.0:
            conf = "MODERATE"
        elif cov_pct > 0.0:
            conf = "LOW"
        else:
            conf = "INSUFFICIENT_DATA"

        safety_sc = round(100.0 - route_risk, 2) if cov_pct >= 50.0 else None
        peak_aware_risk = round(0.70 * route_risk + 0.30 * max_risk, 2)
        peak_aware_safety = round(100.0 - peak_aware_risk, 2) if cov_pct >= 50.0 else None

        return {
            "route_risk_score": route_risk,
            "safety_score": safety_sc,
            "peak_aware_risk_score": peak_aware_risk,
            "peak_aware_safety_score": peak_aware_safety,
            "max_segment_risk": round(max_risk, 2),
            "highest_risk_segment": highest_seg,
            "elevated_hazard_length_km": round(elevated_len, 2),
            "elevated_hazard_length_pct": elevated_pct,
            "data_coverage_pct": cov_pct,
            "missing_data_pct": miss_pct,
            "risk_confidence": conf,
            "total_distance_km": round(total_len_all, 2),
            "regional_regimes": regimes,
            "weighting_method": "length_weighted",
        }

    def assess_route(
        self,
        route_coordinates: List[Tuple[float, float]],
        route_id: Optional[str] = None,
        travel_date: Optional[date] = None,
        landslide_buffer_m: float = 1000.0,
        segments: Optional[List[Dict[str, Any]]] = None,
    ) -> EnvironmentalRiskAssessment:
        """
        Executes unified environmental risk assessment across landslide and weather domains.
        Compares historical landslide trigger rainfall with live meteorological forecasts
        to determine research-model trigger risk and calculate a unified 0-100 risk score.
        Queries official warning adapter separately so research estimates are never conflated
        with official NBRO or DMC warnings.
        """
        assessed_at = datetime.now(timezone.utc).isoformat()
        detected_risks: List[str] = []

        if not route_coordinates:
            official_res = self.warning_service.check_official_landslide_warnings(route_coordinates)
            official_status = official_res.warning_status
            official_active_records = [w.to_dict() for w in official_res.active_warnings]
            return EnvironmentalRiskAssessment(
                route_id=route_id,
                status="RISK_DATA_UNAVAILABLE",
                environmental_risk_score=0,
                risk_rating="UNKNOWN",
                assessed_at_utc=assessed_at,
                detected_risks=[],
                landslide_summary={"status": "RISK_DATA_UNAVAILABLE", "hazards": []},
                weather_summary={"status": "RISK_DATA_UNAVAILABLE", "weather_points": []},
                dmc_status=self.dmc_adapter.get_status(),
                evidence_and_limitations="No route coordinates provided for assessment.",
                risk_score_breakdown={"total_score": 0, "risk_rating": "UNKNOWN", "flood_hazard_score": None, "flood_data_available": False, "flood_telemetry_state": "INSUFFICIENT_DATA"},
                model_risk_category="Low model-estimated risk",
                official_warning_status=official_status,
                official_warnings=official_active_records,
                confidence_status="DATA_UNAVAILABLE",
            )

        # Run official warnings, landslide, weather, and flood evaluations concurrently (zero checks skipped)
        def _eval_flood():
            if hasattr(self.flood_service, "assess_route_flood"):
                try:
                    raw_f = self.flood_service.assess_route_flood(route_coordinates, travel_date=travel_date)
                    if isinstance(raw_f, dict) and ("status" in raw_f or "available" in raw_f):
                        return raw_f
                except Exception as e:
                    logger.debug(f"Route flood assessment skipped: {e}")
            return {
                "available": False,
                "status": "FLOOD_DATA_UNAVAILABLE",
                "telemetry_state": "SOURCE_UNAVAILABLE",
                "highest_warning_level": "UNKNOWN",
                "max_flood_risk_score": None,
                "mean_flood_risk_score": None,
                "flood_coverage_pct": 0.0,
            }

        fut_off = _TELEMETRY_POOL.submit(self.warning_service.check_official_landslide_warnings, route_coordinates)
        fut_ls = _TELEMETRY_POOL.submit(
            self.landslide_service.assess_route_summary,
            route_coordinates,
            buffer_meters=landslide_buffer_m,
        )
        fut_w = _TELEMETRY_POOL.submit(
            self.weather_service.assess_route_weather,
            route_coordinates,
            travel_date=travel_date,
        )
        fut_fl = _TELEMETRY_POOL.submit(_eval_flood)

        official_res = fut_off.result()
        official_status = official_res.warning_status
        official_active_records = [w.to_dict() for w in official_res.active_warnings]

        # 1. Evaluate Landslide Risk
        ls_res = fut_ls.result()
        ls_status = ls_res["status"]

        if ls_status == "RISK_DETECTED":
            h_count = ls_res["hazard_count"]
            closest_m = ls_res["closest_hazard_distance_m"]
            detected_risks.append(
                f"LANDSLIDE_HAZARD_ZONE: Corridor intersects within {closest_m:.0f}m of {h_count} "
                "recorded NBRO historical slope instability point(s)."
            )

        # 2. Evaluate Weather Risk
        w_res = fut_w.result()
        w_status = w_res["status"]

        if w_status == "RISK_DETECTED":
            risk_level = w_res.get("overall_risk_level", "MODERATE")
            max_p = w_res.get("max_precipitation_forecast_mm", 0.0)
            detected_risks.append(
                f"METEOROLOGICAL_ALERT: {risk_level} weather alert along route; max forecast precipitation {max_p:.1f} mm."
            )

        # 2b. Evaluate Flood Warnings (Google Flood Hub when licensed, else GloFAS / GDACS)
        flood_res = fut_fl.result()
        flood_alert_status = str(flood_res.get("status", "NO_ACTIVE_FLOOD_WARNING" if flood_res.get("available") else "FLOOD_DATA_UNAVAILABLE"))
        raw_max_flood = flood_res.get("max_flood_risk_score")
        max_flood_score = float(raw_max_flood) if (flood_res.get("available", False) and raw_max_flood is not None) else None
        if flood_alert_status in ("ACTIVE_FLOOD_WARNING", "FLOOD_WATCH") and max_flood_score is not None:
            detected_risks.append(
                f"FLOOD_HAZARD_ALERT: {flood_res.get('highest_warning_level')} along route "
                f"(peak flood risk {max_flood_score:.1f}/100, source: {', '.join(flood_res.get('sources_checked', [])) or 'GLOFAS'})."
            )

        # 3. Correlate Landslide Hazards with Weather API to Assess Research-Model Trigger Conditions
        weather_points = w_res.get("weather_points", [])
        hazards = ls_res.get("hazards", [])
        active_warnings_count = 0
        warning_level_ranks = {"NONE": 0, "LEVEL_1_WATCH": 1, "LEVEL_2_ALERT": 2, "LEVEL_3_EVACUATION": 3}
        highest_warning_level = "NONE"

        for h in hazards:
            rec = h.get("record", {})
            h_lat = rec.get("latitude")
            h_lon = rec.get("longitude")
            trigger_mm = rec.get("trigger_rainfall_mm", 75.0) or 75.0
            trigger_src = rec.get("trigger_rainfall_source", "NBRO_EMPIRICAL_WATCH_THRESHOLD")
            trig_status = rec.get("trigger_rainfall_status", "AVAILABLE")
            district = rec.get("district", "Hill Country")
            inc_type = rec.get("incident_type", "Landslide")
            event_date = rec.get("event_date")

            # Resolve local forecast rainfall near this hazard
            loc_rain_mm = 0.0
            if weather_points and h_lat is not None and h_lon is not None:
                closest_wp = min(
                    weather_points,
                    key=lambda wp: haversine_distance_m(h_lat, h_lon, wp.get("latitude", 0), wp.get("longitude", 0))
                )
                loc_rain_mm = float(closest_wp.get("precipitation_mm", 0.0) or 0.0)
            elif w_res.get("max_precipitation_forecast_mm") is not None:
                loc_rain_mm = float(w_res.get("max_precipitation_forecast_mm", 0.0))

            ratio = (loc_rain_mm / trigger_mm) if trigger_mm > 0 else 0.0
            pct = round(ratio * 100.0, 1)

            # Model Early Warning Level Assessment
            loc_rain_1h = float(w_res.get("max_precipitation_1h_mm", 0.0) or 0.0)
            if loc_rain_mm >= trigger_mm or loc_rain_mm >= 150.0 or loc_rain_1h >= 75.0:
                w_level = "LEVEL_3_EVACUATION"
                w_title = "Research Model: High Trigger Rainfall Condition"
                w_status = "ACTIVE_LANDSLIDE_WARNING"
                is_active = True
                msg = (
                    f"CRITICAL WARNING (Research Model): Current/forecast rainfall ({loc_rain_mm:.1f} mm) meets or exceeds historical "
                    f"failure trigger ({trigger_mm:.1f} mm) recorded during the {event_date or 'historical'} {inc_type} "
                    f"in {district}. Research model indicates elevated risk of slope reactivation."
                )
            elif loc_rain_mm >= (trigger_mm * 0.75) or loc_rain_mm >= 100.0:
                w_level = "LEVEL_2_ALERT"
                w_title = "Research Model: Amber Alert Condition"
                w_status = "ACTIVE_LANDSLIDE_WARNING"
                is_active = True
                msg = (
                    f"AMBER ALERT (Research Model): Current/forecast rainfall ({loc_rain_mm:.1f} mm) has reached {pct}% of historical failure "
                    f"trigger threshold ({trigger_mm:.1f} mm) in {district}. Slope saturation approaching critical limit."
                )
            elif loc_rain_mm >= (trigger_mm * 0.50) or loc_rain_mm >= 75.0:
                w_level = "LEVEL_1_WATCH"
                w_title = "Research Model: Yellow Watch Condition"
                w_status = "POTENTIAL_RISK_WATCH"
                is_active = True
                msg = (
                    f"YELLOW WATCH (Research Model): Current/forecast rainfall ({loc_rain_mm:.1f} mm) exceeds NBRO 75mm baseline "
                    f"({pct}% of trigger {trigger_mm:.1f} mm) in {district}. Watch for rockfalls and slope seepage."
                )
            else:
                w_level = "NONE"
                w_title = "Normal / Low Landslide Risk"
                w_status = "NO_CURRENT_WARNING"
                is_active = False
                msg = (
                    f"NO ACTIVE WARNING (Research Model): Historical failure occurred under {trigger_mm:.1f} mm rainfall ({trigger_src}). "
                    f"Current forecast is {loc_rain_mm:.1f} mm ({pct}% of trigger). Ground conditions currently below warning thresholds."
                )

            h["historical_trigger_rainfall_mm"] = round(trigger_mm, 1) if trigger_mm is not None else None
            h["trigger_rainfall_source"] = trigger_src
            h["trigger_rainfall_status"] = trig_status
            h["current_forecast_rainfall_mm"] = round(loc_rain_mm, 1)
            h["rainfall_trigger_percentage"] = pct
            h["warning_level"] = w_level
            h["warning_title"] = w_title
            h["warning_status"] = w_status
            h["is_warning_active"] = is_active
            h["warning_message"] = msg
            h["is_official_government_warning"] = False

            if is_active:
                active_warnings_count += 1
                if warning_level_ranks[w_level] > warning_level_ranks[highest_warning_level]:
                    highest_warning_level = w_level
                detected_risks.append(
                    f"ACTIVE_LANDSLIDE_{w_level}: [Research Model] {w_title} in {district} — Forecast rain {loc_rain_mm:.1f}mm vs trigger threshold {trigger_mm:.1f}mm ({pct}%)."
                )

        ls_res["active_warnings_count"] = active_warnings_count
        ls_res["highest_warning_level"] = highest_warning_level

        # 4. Determine Unified Assessment Status
        if ls_status == "RISK_DATA_UNAVAILABLE" and w_status == "RISK_DATA_UNAVAILABLE":
            unified_status = "RISK_DATA_UNAVAILABLE"
        elif ls_status == "RISK_DATA_UNAVAILABLE" or w_status in ("RISK_DATA_UNAVAILABLE", "RISK_ASSESSMENT_PARTIAL"):
            if detected_risks:
                unified_status = "RISK_DETECTED"
            else:
                unified_status = "RISK_ASSESSMENT_PARTIAL"
        elif ls_status == "RISK_DETECTED" or w_status == "RISK_DETECTED" or active_warnings_count > 0:
            unified_status = "RISK_DETECTED"
        elif w_status == "DATA_STALE":
            unified_status = "DATA_STALE"
        else:
            unified_status = "NO_RISK_DETECTED"

        # 5. Calculate Unified Route Environmental Risk Score (0-100)
        # Region-Fair Calibration:
        # When NBRO landslide hazards/zonation apply, combine geological susceptibility + weather + compound triggers.
        # In lowland/coastal/dry-zone plains without NBRO landslide coverage, re-normalize weather/flood-proxy
        # onto the full 0-100 scale so severe coastal storms/floods are not artificially capped at 30/100.
        has_landslide_exposure = ls_res.get("hazard_count", 0) > 0
        lhzm_covered_route = False
        if hasattr(self.landslide_service, "get_susceptibility_detail") and route_coordinates:
            try:
                sample_step = max(1, len(route_coordinates) // 6)
                for pt in route_coordinates[::sample_step]:
                    det = self.landslide_service.get_susceptibility_detail(pt[0], pt[1])
                    if isinstance(det, dict) and det.get("lhzm_covered"):
                        lhzm_covered_route = True
                        break
            except Exception:
                lhzm_covered_route = False

        score_ls = 0
        if has_landslide_exposure:
            closest_m = ls_res.get("closest_hazard_distance_m")
            if closest_m is not None:
                if closest_m <= 250.0:
                    score_ls += 25
                elif closest_m <= 500.0:
                    score_ls += 20
                elif closest_m <= 1000.0:
                    score_ls += 12
                elif closest_m <= 1500.0:
                    score_ls += 6
            score_ls += min(15, ls_res["hazard_count"] * 3)
            score_ls = min(40, score_ls)

        score_w = 0
        w_risk_level = w_res.get("overall_risk_level", "NONE")
        max_p = float(w_res.get("max_precipitation_forecast_mm", 0.0) or 0.0)
        if w_res.get("available", False):
            if w_risk_level == "HIGH":
                score_w = min(30, 22 + int(max_p / 15.0))
            elif w_risk_level == "MODERATE":
                score_w = min(20, 12 + int(max_p / 10.0))
            elif max_p > 0.0:
                score_w = min(10, max(2, int(max_p / 5.0)))
        score_w = min(30, score_w)

        score_compound = 0
        if highest_warning_level == "LEVEL_3_EVACUATION":
            score_compound = 30
        elif highest_warning_level == "LEVEL_2_ALERT":
            score_compound = 20
        elif highest_warning_level == "LEVEL_1_WATCH":
            score_compound = 10

        if has_landslide_exposure or lhzm_covered_route:
            # Geotechnical + Weather regime (dry weather attenuates static historical penalty)
            if max_p < 5.0 and w_risk_level == "NONE" and highest_warning_level == "NONE":
                attenuated_ls = int(round(score_ls * 0.65))
                total_risk_score = min(100, attenuated_ls + score_w)
            else:
                total_risk_score = min(100, score_ls + score_w + score_compound)
            regional_regime = "GEOTECHNICAL_AND_WEATHER"
        else:
            # Lowland / Coastal / Dry-zone Hydro-Meteorological regime (full 0-100 weather/flood-proxy scale)
            regional_regime = "HYDRO_METEOROLOGICAL_PLAIN"
            if w_res.get("available", False):
                rain_norm = min(100.0, (max_p / 100.0) * 100.0)
                if w_risk_level == "HIGH":
                    total_risk_score = int(min(100, max(65, round(0.65 * rain_norm + 35))))
                elif w_risk_level == "MODERATE":
                    total_risk_score = int(min(100, max(38, round(0.65 * rain_norm + 20))))
                else:
                    total_risk_score = int(min(100, round(0.50 * rain_norm + (score_w * 0.5))))
            else:
                # Missing weather data is not zero risk
                total_risk_score = 20

        if not w_res.get("available", False) and unified_status != "RISK_DATA_UNAVAILABLE":
            total_risk_score = max(total_risk_score, 15)

        score_flood: Optional[int] = None
        flood_avail_flag = bool(flood_res.get("available", False)) and max_flood_score is not None
        flood_tstate = str(
            flood_res.get("telemetry_state")
            or (
                "ASSESSED_ZERO_RISK"
                if (flood_avail_flag and max_flood_score == 0.0 and str(flood_res.get("highest_warning_level", "NONE")) == "NONE")
                else ("ASSESSED" if flood_avail_flag else "SOURCE_UNAVAILABLE")
            )
        )
        if flood_avail_flag and max_flood_score is not None:
            score_flood = int(round(max_flood_score))
            if flood_alert_status in ("ACTIVE_FLOOD_WARNING", "FLOOD_WATCH"):
                total_risk_score = int(min(100, max(total_risk_score, round(0.45 * total_risk_score + 0.55 * max_flood_score))))
                if unified_status == "NO_RISK_DETECTED":
                    unified_status = "RISK_DETECTED"
            elif max_flood_score > 0.0 and regional_regime == "HYDRO_METEOROLOGICAL_PLAIN":
                total_risk_score = int(min(100, round(0.82 * total_risk_score + 0.18 * max_flood_score)))
        elif unified_status == "NO_RISK_DETECTED":
            # Do not label an assessment with missing/failed flood telemetry as complete NO_RISK_DETECTED
            unified_status = "RISK_ASSESSMENT_PARTIAL"

        if unified_status == "RISK_DATA_UNAVAILABLE":
            total_risk_score = 0
            risk_rating = "UNKNOWN"
        elif total_risk_score < 25:
            risk_rating = "LOW"
        elif total_risk_score < 50:
            risk_rating = "MODERATE"
        elif total_risk_score < 75:
            risk_rating = "ELEVATED"
        else:
            risk_rating = "HIGH"

        model_category = self.get_model_risk_category(total_risk_score)

        risk_score_breakdown = {
            "landslide_proximity_score": score_ls,
            "weather_severity_score": score_w,
            "compound_trigger_score": score_compound,
            "flood_hazard_score": score_flood,
            "flood_data_available": flood_avail_flag,
            "flood_telemetry_state": flood_tstate,
            "flood_coverage_pct": float(flood_res.get("flood_coverage_pct", 100.0 if flood_avail_flag else 0.0)),
            "flood_warning_level": flood_res.get("highest_warning_level", "UNKNOWN"),
            "google_flood_hub_status": flood_res.get("google_flood_hub_status", "UNCONFIGURED"),
            "total_score": total_risk_score,
            "max_possible_score": 100,
            "active_landslide_warnings_count": active_warnings_count,
            "highest_warning_level": highest_warning_level,
            "risk_rating": risk_rating,
            "model_risk_category": model_category,
        }

        # 6. Formulate Clean Real-Time Landslide Warning & Real-Time Weather Risk Objects
        max_corridor_rain = float(w_res.get("max_precipitation_forecast_mm", 0.0) or 0.0)
        is_warn = (active_warnings_count > 0)
        current_landslide_warning = {
            "is_warning_active": is_warn,
            "warning_level": highest_warning_level,
                    "warning_title": (
                "Research Model: High Trigger Rainfall Condition" if highest_warning_level == "LEVEL_3_EVACUATION" else (
                    "Research Model: Amber Alert Condition" if highest_warning_level == "LEVEL_2_ALERT" else (
                        "Research Model: Yellow Watch Condition" if highest_warning_level == "LEVEL_1_WATCH" else "No Active Model Trigger (Available Assessment)"
                    )
                )
            ),
            "status": "ACTIVE_LANDSLIDE_WARNING" if is_warn else "NO_ACTIVE_WARNING",
            "is_official_government_warning": False,
            "official_warning_status": official_status,
            "disclaimer": "Advisory generated by research environmental risk model; does not constitute an official NBRO/DMC evacuation order.",
            "corridor_forecast_rainfall_mm": round(max_corridor_rain, 1),
            "nbro_threshold_baseline_mm": 75.0,
            "slope_zones_in_corridor": ls_res.get("hazard_count", 0),
            "polygon_zones_in_corridor": ls_res.get("polygon_count", 0),
            "incident_zones_in_corridor": ls_res.get("incident_count", 0),
            "closest_slope_distance_m": ls_res.get("closest_hazard_distance_m"),
            "closest_polygon_distance_m": ls_res.get("closest_polygon_distance_m"),
            "warning_message": (
                f"MODEL ALERT: Forecast rainfall ({max_corridor_rain:.1f} mm) reaches critical slope failure threshold in this corridor. Route diversion advised."
                if highest_warning_level == "LEVEL_3_EVACUATION" else (
                    f"MODEL AMBER: Forecast rainfall ({max_corridor_rain:.1f} mm) approaching critical saturation limit in hill country. Be prepared to divert."
                    if highest_warning_level == "LEVEL_2_ALERT" else (
                        f"MODEL WATCH: Forecast rainfall ({max_corridor_rain:.1f} mm) exceeds NBRO 75mm baseline. Be vigilant for rockfalls."
                        if highest_warning_level == "LEVEL_1_WATCH" else (
                            f"NO ACTIVE MODEL TRIGGER: Real-time rainfall along this route ({max_corridor_rain:.1f} mm) is below the NBRO 75mm baseline threshold."
                            if ls_status == "RISK_DETECTED" else "NO RISK DETECTED BY AVAILABLE ASSESSMENT: Route traverses terrain with no documented slope instability hazards in integrated NBRO datasets (does not guarantee absolute safety)."
                        )
                    )
                )
            ),
        }

        wp_list = w_res.get("weather_points", [])
        primary_wp = wp_list[0] if wp_list else {}
        weather_descriptions = primary_wp.get("weather_descriptions", ["Clear / Normal"]) if primary_wp else ["Clear / Normal"]
        temp_range = primary_wp.get("temperature_range_c", [22.0, 29.0]) if primary_wp else [22.0, 29.0]
        w_overall_risk = w_res.get("overall_risk_level", "NONE")

        realtime_weather_risk = {
            "overall_risk_level": w_overall_risk,
            "max_forecast_precipitation_mm": round(max_corridor_rain, 1),
            "weather_condition": ", ".join(weather_descriptions).title() if weather_descriptions else "Clear / Normal",
            "temperature_range_c": temp_range,
            "is_severe_alert": w_overall_risk in ("MODERATE", "HIGH"),
            "summary": w_res.get("summary", "Real-time weather checked across sampled corridor points."),
        }

        ls_res["current_landslide_warning"] = current_landslide_warning
        w_res["realtime_weather_risk"] = realtime_weather_risk

        # 7. Formulate Transparent Evidence & Limitations Statement
        evidence_parts = []
        if detected_risks:
            evidence_parts.append("Environmental risks identified from official datasets: " + " | ".join(detected_risks))
        else:
            evidence_parts.append("No active meteorological alerts or proximity to historical NBRO landslide records detected.")

        evidence_parts.append(
            "LIMITATIONS: NBRO landslide points represent recorded historical ground truth incidents, NOT active road closures. "
            "Weather evaluations are based on OpenWeatherMap 5-day forecasts. "
            "Absence of detected risk does not guarantee absolute safety against unforeseen localized ground movements. "
            "Disaster Management Centre (DMC) real-time flood warning feeds are NOT currently integrated."
        )

        evidence_text = " ".join(evidence_parts)

        # Research hypothesis formula metrics
        susc_val = min(100.0, float(score_ls * 2.5))
        r24_val = min(100.0, float(max_corridor_rain))
        w_score_val = min(100.0, float(score_w * 3.33))
        research_metrics = self.calculate_research_formula(
            landslide_susceptibility=susc_val,
            r24=r24_val,
            r72=0.0,
            r7=0.0,
            weather_score=w_score_val,
            w_ls=0.60,
            w_weather=0.40,
        )
        safety_indicator = round(100.0 - float(total_risk_score), 1)

        # Route segment aggregation if segments provided
        seg_aggregation = {}
        elevated_time = 0.0
        highest_seg = {}
        if segments:
            seg_aggregation = self.calculate_route_risk_aggregation(segments)
            elevated_time = seg_aggregation.get("time_spent_in_elevated_risk_min", 0.0)
            highest_seg = seg_aggregation.get("highest_risk_segment") or {}

        confidence = (
            "HIGH_CONFIDENCE"
            if unified_status in ("RISK_DETECTED", "NO_RISK_DETECTED")
            else ("DATA_STALE" if unified_status == "DATA_STALE" else "PARTIAL_CONFIDENCE")
        )

        freshness_sec = float(w_res.get("data_age_seconds", w_res.get("freshness_seconds", 0.0)) or 0.0)
        fairness_ctx = {
            "regional_regime": regional_regime,
            "nbro_lhzm_covered": lhzm_covered_route or has_landslide_exposure,
            "weather_telemetry_available": bool(w_res.get("available", False)),
            "status_interpretation": (
                "No risk was detected by the available assessment; this does NOT imply the area is guaranteed safe."
                if unified_status == "NO_RISK_DETECTED"
                else f"Status {unified_status} reflects integrated NBRO, meteorological, and flood evidence."
            ),
            "note": (
                "Evaluated with NBRO geological susceptibility + rainfall triggers + weather severity."
                if (has_landslide_exposure or lhzm_covered_route)
                else "Corridor lies outside NBRO 1:50,000 landslide zonation; evaluated on full 0-100 hydro-meteorological road-weather scale."
            ),
        }

        return EnvironmentalRiskAssessment(
            route_id=route_id,
            status=unified_status,
            environmental_risk_score=total_risk_score,
            risk_rating=risk_rating,
            assessed_at_utc=assessed_at,
            data_freshness_seconds=freshness_sec,
            detected_risks=detected_risks,
            landslide_summary=ls_res,
            weather_summary=w_res,
            dmc_status=self.dmc_adapter.get_status(),
            evidence_and_limitations=evidence_text,
            risk_score_breakdown=risk_score_breakdown,
            current_landslide_warning=current_landslide_warning,
            realtime_weather_risk=realtime_weather_risk,
            environmental_safety_indicator=safety_indicator,
            research_risk_metrics=research_metrics,
            model_risk_category=model_category,
            official_warning_status=official_status,
            official_warnings=official_active_records,
            time_spent_in_elevated_risk_min=elevated_time,
            highest_risk_segment=highest_seg,
            route_risk_aggregation=seg_aggregation,
            confidence_status=confidence,
            fairness_context=fairness_ctx,
            scope_and_assumptions=self.get_scope_and_assumptions(),
            flood_summary=flood_res,
        )


# Singleton instance
environmental_risk_service = EnvironmentalRiskService()
get_model_risk_category = EnvironmentalRiskService.get_model_risk_category
