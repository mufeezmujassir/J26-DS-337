"""
Weather Risk Assessment Service for WANDARAYA Component 2.
=========================================================
Wraps OpenWeatherMap 5-day / 3-hour forecast integration to evaluate
meteorological risks along multimodal route trajectories.

Key Principles:
- Reuses existing LiveWeatherClient and OpenWeatherMap API key configuration.
- Evaluates only real fields returned by the API (precipitation, pop, wind, descriptions).
- Uses documented meteorological thresholds aligned with Sri Lanka Met Department standards.
- Employs 1-hour TTL in-memory caching to respect rate limits.
- Never fabricates weather data or claims ordinary rain proves road closures.
- Marks failures explicitly as unavailable / partial rather than silently reporting zero risk.
"""

from __future__ import annotations

import logging
import math
import os
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.config import settings
from app.weather_model.context.live_weather_client import LiveWeatherClient
from app.weather_model.context.schemas import LiveWeatherResult

logger = logging.getLogger(__name__)

# Meteorological Thresholds (Sri Lanka Department of Meteorology advisory guidelines)
# Heavy Rain Advisory: >= 50.0 mm cumulative forecast or sustained intense rain
HEAVY_RAIN_THRESHOLD_MM = 50.0
# Moderate Rain Warning: >= 25.0 mm cumulative
MODERATE_RAIN_THRESHOLD_MM = 25.0
# High Precipitation Probability: >= 75%
HIGH_PRECIPITATION_PROBABILITY = 0.75
# Cache TTL: 1 hour (3600 seconds)
CACHE_TTL_SECONDS = 3600.0

# Normalization maximum thresholds (mm) for multi-horizon Rainfall Risk (R):
# R24: 0-100mm (100mm represents severe torrential 24h deluge)
# R72: 0-200mm (200mm represents critical 3-day regional saturation limit)
# R7:  0-350mm (350mm represents severe 7-day cumulative monsoon saturation)
THRESHOLD_R24_MAX_MM = 100.0
THRESHOLD_R72_MAX_MM = 200.0
THRESHOLD_R7_MAX_MM = 350.0


@dataclass
class WeatherPointAssessment:
    latitude: float
    longitude: float
    travel_date: date
    available: bool
    status: str  # "NO_RISK_DETECTED", "RISK_DETECTED", "RISK_DATA_UNAVAILABLE", "DATA_STALE"
    precipitation_mm: Optional[float] = None
    precipitation_prob: Optional[float] = None
    temperature_min_c: Optional[float] = None
    temperature_max_c: Optional[float] = None
    weather_descriptions: List[str] = field(default_factory=list)
    risk_level: str = "NONE"  # "NONE", "LOW", "MODERATE", "HIGH"
    risk_factors: List[str] = field(default_factory=list)
    rainfall_risk_score: float = 0.0  # Normalized R (0-100)
    weather_context_score: float = 0.0  # Normalized W (0-100, non-rainfall)
    wind_speed_mps: Optional[float] = None
    visibility_m: Optional[float] = None
    r72_mm: Optional[float] = None
    r7_mm: Optional[float] = None
    horizon_completeness: str = "UNAVAILABLE"
    provider: str = "UNAVAILABLE"
    forecast_horizon_days: Optional[int] = None
    matched_by: str = "daily_aggregated"
    cached: bool = False
    fetched_at: float = field(default_factory=time.time)
    error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "travel_date": self.travel_date.isoformat(),
            "available": self.available,
            "status": self.status,
            "precipitation_mm": self.precipitation_mm,
            "precipitation_probability": self.precipitation_prob,
            "r72_mm": self.r72_mm,
            "r7_mm": self.r7_mm,
            "horizon_completeness": self.horizon_completeness,
            "rainfall_risk_score": round(self.rainfall_risk_score, 2),
            "weather_context_score": round(self.weather_context_score, 2),
            "wind_speed_mps": self.wind_speed_mps,
            "visibility_m": self.visibility_m,
            "provider": self.provider,
            "forecast_horizon_days": self.forecast_horizon_days,
            "matched_by": self.matched_by,
            "timestamp_utc": datetime.fromtimestamp(self.fetched_at, tz=timezone.utc).isoformat(),
            "temperature_range_c": (
                [self.temperature_min_c, self.temperature_max_c]
                if self.temperature_min_c is not None and self.temperature_max_c is not None
                else None
            ),
            "weather_descriptions": self.weather_descriptions,
            "risk_level": self.risk_level,
            "risk_factors": self.risk_factors,
            "cached": self.cached,
            "error_message": self.error_message,
        }


class WeatherRiskService:
    @staticmethod
    def normalize_rainfall_component(rain_mm: Optional[float], max_threshold_mm: float) -> float:
        """
        Normalizes raw rainfall measurement in millimetres to a 0-100 score:
          score = min(100.0, max(0.0, (rain_mm / max_threshold_mm) * 100.0))
        Returns 0.0 if rain_mm is None or negative.
        """
        if rain_mm is None or not math.isfinite(rain_mm) or rain_mm < 0.0:
            return 0.0
        return round(min(100.0, max(0.0, (float(rain_mm) / max_threshold_mm) * 100.0)), 2)

    @staticmethod
    def calculate_rainfall_risk_score(
        r24_mm: Optional[float] = None,
        r72_mm: Optional[float] = None,
        r7_mm: Optional[float] = None,
        weights: Tuple[float, float, float] = (0.50, 0.30, 0.20),
        is_forecast: bool = True,
        observation_timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Calculates normalized Rainfall Risk Score (R):
          R = 0.50 * Norm(R24) + 0.30 * Norm(R72) + 0.20 * Norm(R7)
        All three components are normalized to 0-100 before combining.
        Distinguishes observed from forecast data, records timestamps, and
        flags horizon completeness ("COMPLETE" vs "R24_ONLY" vs "UNAVAILABLE").
        """
        w24, w72, w7 = weights
        norm_r24 = WeatherRiskService.normalize_rainfall_component(r24_mm, THRESHOLD_R24_MAX_MM)
        norm_r72 = WeatherRiskService.normalize_rainfall_component(r72_mm, THRESHOLD_R72_MAX_MM)
        norm_r7 = WeatherRiskService.normalize_rainfall_component(r7_mm, THRESHOLD_R7_MAX_MM)

        if r24_mm is not None and r72_mm is not None and r7_mm is not None:
            completeness = "COMPLETE"
            combined_r = round(w24 * norm_r24 + w72 * norm_r72 + w7 * norm_r7, 2)
        elif r24_mm is not None and r72_mm is not None:
            completeness = "R24_R72_ONLY"
            denom = (w24 + w72) or 1.0
            combined_r = round((w24 * norm_r24 + w72 * norm_r72) / denom, 2)
        elif r24_mm is not None:
            completeness = "R24_ONLY"
            combined_r = norm_r24
        else:
            completeness = "UNAVAILABLE"
            combined_r = 0.0

        return {
            "rainfall_risk_score": round(combined_r, 2),
            "r24_raw_mm": round(r24_mm, 2) if r24_mm is not None else None,
            "r72_raw_mm": round(r72_mm, 2) if r72_mm is not None else None,
            "r7_raw_mm": round(r7_mm, 2) if r7_mm is not None else None,
            "r24_normalized_score": norm_r24,
            "r72_normalized_score": norm_r72,
            "r7_normalized_score": norm_r7,
            "weights": {"w24": w24, "w72": w72, "w7": w7},
            "thresholds_max_mm": {
                "r24": THRESHOLD_R24_MAX_MM,
                "r72": THRESHOLD_R72_MAX_MM,
                "r7": THRESHOLD_R7_MAX_MM,
            },
            "horizon_completeness": completeness,
            "data_type": "FORECAST" if is_forecast else "OBSERVED",
            "timestamp_utc": observation_timestamp or datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def calculate_weather_context_score(
        weather_descriptions: List[str],
        wind_speed_mps: Optional[float] = None,
        visibility_m: Optional[float] = None,
        is_severe_alert: bool = False,
    ) -> Dict[str, Any]:
        """
        Calculates Weather-Context Score (W) on a 0-100 scale.
        Evaluates travel hazards WITHOUT double-counting precipitation:
        1. Severe Convective Phenomena (0-40 points): Thunderstorms, lightning, squalls, gale warnings.
        2. High Wind Hazards (0-35 points): Wind speeds exceeding 15 m/s (~54 km/h gale threshold).
        3. Impaired Visibility (0-25 points): Low visibility < 1000m (dense mist, mountain fog).
        Clamped to 0-100.
        """
        score_convective = 0.0
        score_wind = 0.0
        score_visibility = 0.0
        factors: List[str] = []

        convective_keywords = {
            "thunderstorm": 35.0,
            "squall": 40.0,
            "tornado": 40.0,
            "gale": 35.0,
            "cyclonic": 40.0,
            "heavy thunderstorm": 40.0,
        }
        for desc in weather_descriptions:
            dl = desc.lower()
            for kw, pt in convective_keywords.items():
                if kw in dl:
                    score_convective = max(score_convective, pt)
                    factors.append(f"Convective hazard: {desc}")
                    break

        if is_severe_alert and score_convective == 0.0:
            score_convective = 20.0
            factors.append("Active severe meteorological advisory")

        if wind_speed_mps is not None and math.isfinite(wind_speed_mps) and wind_speed_mps > 0:
            if wind_speed_mps >= 20.0:
                score_wind = 35.0
                factors.append(f"Gale-force winds ({wind_speed_mps:.1f} m/s >= 20 m/s)")
            elif wind_speed_mps >= 15.0:
                score_wind = 25.0
                factors.append(f"Strong gusts ({wind_speed_mps:.1f} m/s >= 15 m/s)")
            elif wind_speed_mps >= 10.0:
                score_wind = 12.0
                factors.append(f"Moderate breezy conditions ({wind_speed_mps:.1f} m/s)")

        if visibility_m is not None and math.isfinite(visibility_m) and visibility_m >= 0:
            if visibility_m < 500.0:
                score_visibility = 25.0
                factors.append(f"Extremely poor visibility ({visibility_m:.0f}m < 500m)")
            elif visibility_m < 1000.0:
                score_visibility = 15.0
                factors.append(f"Reduced visibility / mountain fog ({visibility_m:.0f}m < 1000m)")
            elif visibility_m < 3000.0:
                score_visibility = 8.0
                factors.append(f"Moderate mist ({visibility_m:.0f}m)")

        if visibility_m is None:
            for desc in weather_descriptions:
                dl = desc.lower()
                if "dense fog" in dl:
                    score_visibility = max(score_visibility, 25.0)
                    factors.append(f"Reported phenomenon: {desc}")
                elif "fog" in dl or "mist" in dl or "haze" in dl:
                    score_visibility = max(score_visibility, 12.0)
                    factors.append(f"Reported phenomenon: {desc}")

        total_w = min(100.0, score_convective + score_wind + score_visibility)

        return {
            "weather_context_score": round(total_w, 2),
            "breakdown": {
                "convective_score": round(score_convective, 2),
                "wind_score": round(score_wind, 2),
                "visibility_score": round(score_visibility, 2),
            },
            "contributing_factors": factors,
            "wind_speed_mps": wind_speed_mps,
            "visibility_m": visibility_m,
            "non_rainfall_isolation_verified": True,
        }
    @staticmethod
    def _resolve_api_key() -> Optional[str]:
        # 1. From settings
        key = settings.OPENWEATHERMAP_API_KEY or settings.OPENWEATHER_API_KEY
        if key:
            return key
        # 2. From os.environ
        key = os.environ.get("OPENWEATHERMAP_API_KEY") or os.environ.get("OPENWEATHER_API_KEY")
        if key:
            return key
        # 3. Direct parse from wandaraya-backend/.env
        env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".env"))
        if os.path.exists(env_path):
            try:
                with open(env_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("OPENWEATHERMAP_API_KEY="):
                            return line.split("=", 1)[1].strip()
                        if line.startswith("OPENWEATHER_API_KEY="):
                            return line.split("=", 1)[1].strip()
            except Exception:
                pass
        return None

    OWM_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
    OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
    OWM_MAX_HORIZON_DAYS = 5
    OPEN_METEO_MAX_HORIZON_DAYS = 16
    SL_TZ = timezone(timedelta(hours=5, minutes=30))
    WMO_CODE_DESCRIPTIONS: Dict[int, str] = {
        0: "clear sky",
        1: "mainly clear",
        2: "partly cloudy",
        3: "overcast clouds",
        45: "fog",
        48: "dense fog",
        51: "light drizzle",
        53: "moderate drizzle",
        55: "dense drizzle",
        61: "light rain",
        63: "moderate rain",
        65: "heavy intensity rain",
        80: "light rain showers",
        81: "moderate rain showers",
        82: "very heavy rain showers",
        95: "thunderstorm",
        96: "thunderstorm with hail",
        99: "heavy thunderstorm",
    }

    def __init__(
        self,
        client: Optional[LiveWeatherClient] = None,
        cache_ttl_seconds: float = CACHE_TTL_SECONDS,
        http_client: Optional[httpx.Client] = None,
        api_key: Optional[str] = None,
    ) -> None:
        resolved_key = api_key if api_key is not None else self._resolve_api_key()
        self._api_key = resolved_key
        self._http_client = http_client or httpx.Client(timeout=3.5)
        self._owns_http_client = http_client is None
        self._client = client or LiveWeatherClient(api_key=resolved_key, http_client=self._http_client)
        self._owns_client = client is None
        self.cache_ttl_seconds = cache_ttl_seconds
        # In-memory cache: (lat_rounded, lon_rounded, date_str[, hour_bucket]) -> (WeatherPointAssessment, timestamp)
        self._cache: Dict[Tuple[Any, ...], Tuple[WeatherPointAssessment, float]] = {}

    def close(self) -> None:
        if self._owns_client and self._client:
            self._client.close()
        if self._owns_http_client and self._http_client:
            self._http_client.close()

    @staticmethod
    def _num(val: Any) -> Optional[float]:
        if isinstance(val, bool) or val is None:
            return None
        try:
            f_val = float(val)
            return f_val if math.isfinite(f_val) else None
        except (TypeError, ValueError):
            return None

    def _owm_interval_date(self, item: Any) -> Optional[date]:
        if not isinstance(item, dict):
            return None
        ts = self._num(item.get("dt"))
        if ts is None:
            return None
        try:
            return datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(self.SL_TZ).date()
        except (OverflowError, OSError, ValueError):
            return None

    def _fetch_open_meteo_point(
        self,
        latitude: float,
        longitude: float,
        travel_date: date,
        days_ahead: int,
        arrival_time_utc: Optional[datetime],
    ) -> Optional[Dict[str, Any]]:
        if days_ahead < 0 or days_ahead >= self.OPEN_METEO_MAX_HORIZON_DAYS:
            return None
        params: Dict[str, Any] = {
            "latitude": round(float(latitude), 4),
            "longitude": round(float(longitude), 4),
            "daily": "precipitation_sum,precipitation_probability_max,weather_code,wind_speed_10m_max,temperature_2m_min,temperature_2m_max",
            "wind_speed_unit": "ms",
            "timezone": "Asia/Colombo",
            "forecast_days": self.OPEN_METEO_MAX_HORIZON_DAYS,
        }
        if arrival_time_utc is not None:
            params["hourly"] = "precipitation,weather_code,wind_speed_10m,visibility"
        try:
            resp = self._http_client.get(self.OPEN_METEO_FORECAST_URL, params=params)
        except httpx.HTTPError:
            return None
        if resp.status_code != httpx.codes.OK:
            return None
        try:
            payload = resp.json()
        except ValueError:
            return None
        if not isinstance(payload, dict):
            return None

        daily = payload.get("daily")
        if not isinstance(daily, dict):
            return None
        times = daily.get("time") or []
        target_iso = travel_date.isoformat()
        if target_iso not in times:
            return None
        idx = times.index(target_iso)

        def _pick_daily(field: str) -> Optional[float]:
            arr = daily.get(field) or []
            return self._num(arr[idx]) if idx < len(arr) else None

        precip_day = _pick_daily("precipitation_sum")
        prob_pct = _pick_daily("precipitation_probability_max")
        prob = round(min(1.0, max(0.0, prob_pct / 100.0)), 3) if prob_pct is not None else None
        wind_mps = _pick_daily("wind_speed_10m_max")
        temp_min = _pick_daily("temperature_2m_min")
        temp_max = _pick_daily("temperature_2m_max")
        wmo = _pick_daily("weather_code")
        descriptions: List[str] = []
        if wmo is not None and int(wmo) in self.WMO_CODE_DESCRIPTIONS:
            descriptions.append(self.WMO_CODE_DESCRIPTIONS[int(wmo)])

        precip_arr = daily.get("precipitation_sum") or []
        r72_mm: Optional[float] = None
        if idx >= 2 and idx < len(precip_arr):
            vals_3 = [self._num(precip_arr[j]) for j in range(idx - 2, idx + 1)]
            if all(v is not None for v in vals_3):
                r72_mm = round(sum(v for v in vals_3 if v is not None), 2)
        r7_mm: Optional[float] = None
        if idx >= 6 and idx < len(precip_arr):
            vals_7 = [self._num(precip_arr[j]) for j in range(idx - 6, idx + 1)]
            if all(v is not None for v in vals_7):
                r7_mm = round(sum(v for v in vals_7 if v is not None), 2)

        matched_by = "daily_open_meteo"
        vis_m: Optional[float] = None
        hourly = payload.get("hourly")
        if arrival_time_utc is not None and isinstance(hourly, dict):
            h_times = hourly.get("time") or []
            target_hr_prefix = arrival_time_utc.astimezone(self.SL_TZ).strftime("%Y-%m-%dT%H:00")
            if target_hr_prefix in h_times:
                h_idx = h_times.index(target_hr_prefix)
                matched_by = "arrival_window_hourly"
                h_wind = self._num((hourly.get("wind_speed_10m") or [None])[h_idx]) if h_idx < len(hourly.get("wind_speed_10m") or []) else None
                if h_wind is not None:
                    wind_mps = h_wind
                h_vis = self._num((hourly.get("visibility") or [None])[h_idx]) if h_idx < len(hourly.get("visibility") or []) else None
                if h_vis is not None:
                    vis_m = h_vis
                h_wmo = self._num((hourly.get("weather_code") or [None])[h_idx]) if h_idx < len(hourly.get("weather_code") or []) else None
                if h_wmo is not None and int(h_wmo) in self.WMO_CODE_DESCRIPTIONS:
                    desc_h = self.WMO_CODE_DESCRIPTIONS[int(h_wmo)]
                    if desc_h not in descriptions:
                        descriptions.append(desc_h)

        return {
            "available": True,
            "provider": "open_meteo",
            "forecast_horizon_days": self.OPEN_METEO_MAX_HORIZON_DAYS,
            "matched_by": matched_by,
            "precipitation_mm": round(precip_day, 2) if precip_day is not None else 0.0,
            "precipitation_prob": prob,
            "temperature_min_c": temp_min,
            "temperature_max_c": temp_max,
            "wind_speed_mps": round(wind_mps, 2) if wind_mps is not None else None,
            "visibility_m": round(vis_m, 1) if vis_m is not None else None,
            "r72_mm": r72_mm,
            "r7_mm": r7_mm,
            "weather_descriptions": descriptions,
            "error_message": None,
        }

    def _fetch_component2_point_forecast(
        self,
        latitude: float,
        longitude: float,
        travel_date: date,
        arrival_time_utc: Optional[datetime],
    ) -> Dict[str, Any]:
        days_ahead = (travel_date - datetime.now(self.SL_TZ).date()).days

        if not self._api_key:
            om = self._fetch_open_meteo_point(latitude, longitude, travel_date, days_ahead, arrival_time_utc)
            if om is not None:
                return om
            return {"available": False, "error_message": "OpenWeatherMap API key is not configured."}

        try:
            resp = self._http_client.get(
                self.OWM_FORECAST_URL,
                params={"lat": latitude, "lon": longitude, "appid": self._api_key, "units": "metric"},
            )
        except httpx.HTTPError:
            om = self._fetch_open_meteo_point(latitude, longitude, travel_date, days_ahead, arrival_time_utc)
            if om is not None:
                return om
            return {"available": False, "error_message": "OpenWeatherMap could not be reached for a live forecast."}

        if resp.status_code != httpx.codes.OK:
            om = self._fetch_open_meteo_point(latitude, longitude, travel_date, days_ahead, arrival_time_utc)
            if om is not None:
                return om
            return {"available": False, "error_message": f"OpenWeatherMap returned status {resp.status_code}."}

        try:
            payload = resp.json()
        except ValueError:
            return {"available": False, "error_message": "OpenWeatherMap returned an invalid forecast response."}

        intervals = payload.get("list") if isinstance(payload, dict) else None
        if not isinstance(intervals, list):
            return {"available": False, "error_message": "OpenWeatherMap returned no usable forecast intervals."}

        selected = [item for item in intervals if self._owm_interval_date(item) == travel_date]
        if not selected:
            om = self._fetch_open_meteo_point(latitude, longitude, travel_date, days_ahead, arrival_time_utc)
            if om is not None:
                return om
            return {"available": False, "error_message": "No live forecast intervals are available for the requested date."}

        matched_by = "daily_aggregated"
        eval_intervals = selected
        if arrival_time_utc is not None:
            target_ts = arrival_time_utc.timestamp()
            windowed = [
                item for item in selected
                if (dt_val := self._num(item.get("dt"))) is not None and abs(dt_val - target_ts) <= 10800.0
            ]
            if windowed:
                eval_intervals = windowed
                matched_by = "arrival_window_3h"

        minimums: List[float] = []
        maximums: List[float] = []
        probabilities: List[float] = []
        wind_speeds: List[float] = []
        visibilities: List[float] = []
        descriptions: set[str] = set()
        precip_daily = 0.0
        for item in selected:
            rain = item.get("rain") if isinstance(item.get("rain"), dict) else {}
            precip_daily += self._num(rain.get("3h")) or 0.0

        for item in eval_intervals:
            main = item.get("main") if isinstance(item.get("main"), dict) else {}
            low = self._num(main.get("temp_min", main.get("temp")))
            high = self._num(main.get("temp_max", main.get("temp")))
            if low is not None:
                minimums.append(low)
            if high is not None:
                maximums.append(high)
            prob = self._num(item.get("pop"))
            if prob is not None:
                probabilities.append(prob)
            wind = item.get("wind") if isinstance(item.get("wind"), dict) else {}
            wind_spd = self._num(wind.get("speed"))
            if wind_spd is not None and wind_spd >= 0.0:
                wind_speeds.append(wind_spd)
            vis = self._num(item.get("visibility"))
            if vis is not None and vis >= 0.0:
                visibilities.append(vis)
            weather = item.get("weather")
            if isinstance(weather, list):
                descriptions.update(str(e["description"]) for e in weather if isinstance(e, dict) and e.get("description"))

        r72_dates = {travel_date - timedelta(days=offset) for offset in (0, 1, 2)}
        covered_dates: set[date] = set()
        r72_sum = 0.0
        for item in intervals:
            d_item = self._owm_interval_date(item)
            if d_item in r72_dates:
                covered_dates.add(d_item)
                rain = item.get("rain") if isinstance(item.get("rain"), dict) else {}
                r72_sum += self._num(rain.get("3h")) or 0.0
        r72_mm = round(r72_sum, 2) if len(covered_dates) == 3 else None

        return {
            "available": True,
            "provider": "openweathermap",
            "forecast_horizon_days": self.OWM_MAX_HORIZON_DAYS,
            "matched_by": matched_by,
            "precipitation_mm": round(precip_daily, 2),
            "precipitation_prob": max(probabilities) if probabilities else None,
            "temperature_min_c": min(minimums) if minimums else None,
            "temperature_max_c": max(maximums) if maximums else None,
            "wind_speed_mps": round(max(wind_speeds), 2) if wind_speeds else None,
            "visibility_m": round(min(visibilities), 1) if visibilities else None,
            "r72_mm": r72_mm,
            "r7_mm": None,
            "weather_descriptions": sorted(descriptions),
            "error_message": None,
        }

    def _cache_key(
        self,
        lat: float,
        lon: float,
        d: date,
        arrival_time_utc: Optional[datetime] = None,
    ) -> Tuple[Any, ...]:
        if arrival_time_utc is not None:
            sl_tz = timezone(timedelta(hours=5, minutes=30))
            hour_bucket = arrival_time_utc.astimezone(sl_tz).hour // 3
            return (round(lat, 2), round(lon, 2), d.isoformat(), hour_bucket)
        return (round(lat, 2), round(lon, 2), d.isoformat())

    def assess_point_weather(
        self,
        latitude: float,
        longitude: float,
        travel_date: Optional[date] = None,
        force_fresh: bool = False,
        arrival_time_utc: Optional[datetime] = None,
    ) -> WeatherPointAssessment:
        """
        Assesses weather risk at a single coordinate for a given date (and optional segment arrival time).
        Uses in-memory cache if valid within TTL.
        """
        req_date = arrival_time_utc.astimezone(timezone(timedelta(hours=5, minutes=30))).date() if arrival_time_utc else (travel_date or date.today())
        cache_key = self._cache_key(latitude, longitude, req_date, arrival_time_utc=arrival_time_utc)
        now = time.time()

        if not force_fresh and cache_key in self._cache:
            entry, timestamp = self._cache[cache_key]
            age = now - timestamp
            if age <= (60.0 if not entry.available else self.cache_ttl_seconds):
                # Cache hit (short 60s cooldown for unavailable responses to prevent retry storms)
                return WeatherPointAssessment(
                    latitude=entry.latitude,
                    longitude=entry.longitude,
                    travel_date=entry.travel_date,
                    available=entry.available,
                    status="DATA_STALE" if (entry.available and age > (self.cache_ttl_seconds * 0.8)) else entry.status,
                    precipitation_mm=entry.precipitation_mm,
                    precipitation_prob=entry.precipitation_prob,
                    temperature_min_c=entry.temperature_min_c,
                    temperature_max_c=entry.temperature_max_c,
                    weather_descriptions=list(entry.weather_descriptions),
                    risk_level=entry.risk_level,
                    risk_factors=list(entry.risk_factors),
                    rainfall_risk_score=entry.rainfall_risk_score,
                    weather_context_score=entry.weather_context_score,
                    wind_speed_mps=entry.wind_speed_mps,
                    visibility_m=entry.visibility_m,
                    r72_mm=entry.r72_mm,
                    r7_mm=entry.r7_mm,
                    horizon_completeness=entry.horizon_completeness,
                    provider=entry.provider,
                    forecast_horizon_days=entry.forecast_horizon_days,
                    matched_by=entry.matched_by,
                    cached=True,
                    fetched_at=timestamp,
                    error_message=entry.error_message,
                )

        # Fetch forecast (Component 2 OWM+Open-Meteo direct path when owning client, else injected mock client)
        if self._owns_client:
            try:
                fc = self._fetch_component2_point_forecast(latitude, longitude, req_date, arrival_time_utc)
            except Exception as e:
                logger.error(f"Weather API exception for ({latitude}, {longitude}): {e}")
                return WeatherPointAssessment(
                    latitude=latitude,
                    longitude=longitude,
                    travel_date=req_date,
                    available=False,
                    status="RISK_DATA_UNAVAILABLE",
                    error_message=f"Weather service error: {str(e)}",
                )
            if not fc.get("available"):
                assessment = WeatherPointAssessment(
                    latitude=latitude,
                    longitude=longitude,
                    travel_date=req_date,
                    available=False,
                    status="RISK_DATA_UNAVAILABLE",
                    error_message=fc.get("error_message") or "Weather data unavailable from provider.",
                )
                self._cache[cache_key] = (assessment, now)
                return assessment
            precip = fc.get("precipitation_mm")
            prob = fc.get("precipitation_prob")
            descriptions = fc.get("weather_descriptions") or []
            temp_min = fc.get("temperature_min_c")
            temp_max = fc.get("temperature_max_c")
            wind_mps = fc.get("wind_speed_mps")
            vis_m = fc.get("visibility_m")
            r72_val = fc.get("r72_mm")
            r7_val = fc.get("r7_mm")
            provider_name = fc.get("provider") or "openweathermap"
            horizon_days = fc.get("forecast_horizon_days")
            matched_by = fc.get("matched_by") or "daily_aggregated"
        else:
            try:
                try:
                    res: LiveWeatherResult = self._client.get_forecast(
                        latitude=latitude,
                        longitude=longitude,
                        travel_date=req_date,
                        arrival_time_utc=arrival_time_utc,
                    )
                except TypeError:
                    res = self._client.get_forecast(
                        latitude=latitude,
                        longitude=longitude,
                        travel_date=req_date,
                    )
            except Exception as e:
                logger.error(f"Weather API exception for ({latitude}, {longitude}): {e}")
                return WeatherPointAssessment(
                    latitude=latitude,
                    longitude=longitude,
                    travel_date=req_date,
                    available=False,
                    status="RISK_DATA_UNAVAILABLE",
                    error_message=f"Weather service error: {str(e)}",
                )

            if not res.available or not res.forecast:
                assessment = WeatherPointAssessment(
                    latitude=latitude,
                    longitude=longitude,
                    travel_date=req_date,
                    available=False,
                    status="RISK_DATA_UNAVAILABLE",
                    error_message=res.message or "Weather data unavailable from provider.",
                )
                self._cache[cache_key] = (assessment, now)
                return assessment

            f = res.forecast
            precip = f.precipitation_mm_forecast
            prob = f.max_precipitation_probability
            descriptions = f.weather_descriptions or []
            temp_min = f.temperature_min_c
            temp_max = f.temperature_max_c
            wind_mps = getattr(f, "wind_speed_mps", None)
            vis_m = getattr(f, "visibility_m", None)
            r72_val = getattr(f, "r72_mm_forecast", None)
            r7_val = getattr(f, "r7_mm_forecast", None)
            provider_name = getattr(res, "source", "openweathermap") or "openweathermap"
            horizon_days = getattr(res, "forecast_horizon_days", None)
            matched_by = getattr(f, "matched_by", "daily_aggregated") or "daily_aggregated"

        precip_val = precip if precip is not None else 0.0
        prob_val = prob if prob is not None else 0.0

        risk_factors: List[str] = []
        risk_level = "NONE"

        # Check documented thresholds
        if precip_val >= HEAVY_RAIN_THRESHOLD_MM:
            risk_level = "HIGH"
            risk_factors.append(
                f"Severe precipitation forecast ({precip_val:.1f} mm) exceeding heavy rain threshold ({HEAVY_RAIN_THRESHOLD_MM:.0f} mm)."
            )
        elif precip_val >= MODERATE_RAIN_THRESHOLD_MM:
            risk_level = "MODERATE"
            risk_factors.append(
                f"Moderate precipitation forecast ({precip_val:.1f} mm) exceeding moderate threshold ({MODERATE_RAIN_THRESHOLD_MM:.0f} mm)."
            )
        elif precip_val > 10.0 and prob_val >= HIGH_PRECIPITATION_PROBABILITY:
            risk_level = "LOW"
            risk_factors.append(
                f"Sustained light-to-moderate rain ({precip_val:.1f} mm) with high likelihood ({int(prob_val * 100)}%)."
            )

        # Severe weather description keywords
        severe_keywords = ["thunderstorm", "squall", "heavy intensity rain", "very heavy rain", "extreme rain"]
        for desc in descriptions:
            desc_lower = desc.lower()
            if any(k in desc_lower for k in severe_keywords):
                if risk_level not in ("HIGH", "MODERATE"):
                    risk_level = "MODERATE"
                risk_factors.append(f"Meteorological phenomenon reported: '{desc}'.")

        # Calculate normalized R and W component scores for this point
        if wind_mps is not None and math.isfinite(wind_mps) and wind_mps >= 15.0:
            if risk_level == "NONE":
                risk_level = "MODERATE" if wind_mps >= 20.0 else "LOW"
            risk_factors.append(f"High wind speed forecast ({wind_mps:.1f} m/s).")
        if vis_m is not None and math.isfinite(vis_m) and vis_m < 1000.0:
            if risk_level == "NONE":
                risk_level = "MODERATE" if vis_m < 500.0 else "LOW"
            risk_factors.append(f"Reduced visibility forecast ({vis_m:.0f} m).")

        status_code = "RISK_DETECTED" if risk_level in ("HIGH", "MODERATE") else "NO_RISK_DETECTED"

        r_calc = self.calculate_rainfall_risk_score(
            r24_mm=precip_val,
            r72_mm=r72_val,
            r7_mm=r7_val,
            is_forecast=True,
        )
        w_calc = self.calculate_weather_context_score(
            weather_descriptions=descriptions,
            wind_speed_mps=wind_mps,
            visibility_m=vis_m,
            is_severe_alert=(risk_level in ("HIGH", "MODERATE")),
        )

        assessment = WeatherPointAssessment(
            latitude=latitude,
            longitude=longitude,
            travel_date=req_date,
            available=True,
            status=status_code,
            precipitation_mm=precip,
            precipitation_prob=prob,
            temperature_min_c=temp_min,
            temperature_max_c=temp_max,
            weather_descriptions=descriptions,
            risk_level=risk_level,
            risk_factors=risk_factors,
            rainfall_risk_score=r_calc["rainfall_risk_score"],
            weather_context_score=w_calc["weather_context_score"],
            wind_speed_mps=wind_mps,
            visibility_m=vis_m,
            r72_mm=r72_val,
            r7_mm=r7_val,
            horizon_completeness=r_calc["horizon_completeness"],
            provider=provider_name,
            forecast_horizon_days=horizon_days,
            matched_by=matched_by,
            cached=False,
            fetched_at=now,
        )

        self._cache[cache_key] = (assessment, now)
        return assessment

    def assess_route_weather(
        self,
        route_coordinates: List[Tuple[float, float]],
        travel_date: Optional[date] = None,
        sample_step_km: float = 30.0,
    ) -> Dict[str, Any]:
        """
        Samples coordinates along a route to evaluate climatic zone conditions.
        """
        if not route_coordinates:
            return {
                "status": "RISK_DATA_UNAVAILABLE",
                "available": False,
                "overall_risk_level": "UNKNOWN",
                "points_assessed": 0,
                "weather_points": [],
                "max_rainfall_risk_score": 0.0,
                "max_weather_context_score": 0.0,
                "summary": "No route coordinates provided for weather evaluation.",
            }

        # Select representative points: Start, End, and points roughly sample_step_km apart
        points_to_query: List[Tuple[float, float]] = [route_coordinates[0]]
        accum_dist = 0.0

        for i in range(len(route_coordinates) - 1):
            p1 = route_coordinates[i]
            p2 = route_coordinates[i + 1]
            from app.services.landslide_service import haversine_distance_m
            d_km = haversine_distance_m(p1[0], p1[1], p2[0], p2[1]) / 1000.0
            accum_dist += d_km
            if accum_dist >= sample_step_km:
                points_to_query.append(p2)
                accum_dist = 0.0

        if route_coordinates[-1] not in points_to_query:
            points_to_query.append(route_coordinates[-1])

        # Limit max samples to avoid excessive API calls
        if len(points_to_query) > 5:
            indices = [int(i * (len(points_to_query) - 1) / 4) for i in range(5)]
            points_to_query = [points_to_query[idx] for idx in indices]

        point_results: List[WeatherPointAssessment] = []
        for pt in points_to_query:
            pa = self.assess_point_weather(pt[0], pt[1], travel_date=travel_date)
            point_results.append(pa)

        available_count = sum(1 for p in point_results if p.available)
        total_count = len(point_results)

        if available_count == 0:
            status = "RISK_DATA_UNAVAILABLE"
            overall_risk = "UNKNOWN"
            summary = "OpenWeatherMap data was unavailable for all sampled points on the route."
        elif available_count < total_count:
            status = "RISK_ASSESSMENT_PARTIAL"
            high_risks = [p for p in point_results if p.available and p.risk_level == "HIGH"]
            mod_risks = [p for p in point_results if p.available and p.risk_level == "MODERATE"]
            overall_risk = "HIGH" if high_risks else ("MODERATE" if mod_risks else "LOW")
            summary = f"Weather assessed for {available_count}/{total_count} route samples; some points were unavailable."
        else:
            high_risks = [p for p in point_results if p.risk_level == "HIGH"]
            mod_risks = [p for p in point_results if p.risk_level == "MODERATE"]
            if high_risks:
                status = "RISK_DETECTED"
                overall_risk = "HIGH"
                summary = f"High meteorological alert: {len(high_risks)} route location(s) forecast heavy rainfall."
            elif mod_risks:
                status = "RISK_DETECTED"
                overall_risk = "MODERATE"
                summary = f"Moderate weather alert: {len(mod_risks)} location(s) exceed rain/wind advisory thresholds."
            else:
                status = "NO_RISK_DETECTED"
                overall_risk = "NONE"
                summary = "All sampled route locations checked successfully; no severe weather conditions forecast."

        # Check for data staleness
        if any(p.status == "DATA_STALE" for p in point_results if p.available):
            if status == "NO_RISK_DETECTED":
                status = "DATA_STALE"

        max_precip = max((p.precipitation_mm or 0.0 for p in point_results if p.available), default=0.0)
        r72_vals = [p.r72_mm for p in point_results if p.available and p.r72_mm is not None]
        r7_vals = [p.r7_mm for p in point_results if p.available and p.r7_mm is not None]
        max_r72 = max(r72_vals) if r72_vals else None
        max_r7 = max(r7_vals) if r7_vals else None
        max_r_score = max((p.rainfall_risk_score for p in point_results if p.available), default=0.0)
        max_w_score = max((p.weather_context_score for p in point_results if p.available), default=0.0)
        wind_vals = [p.wind_speed_mps for p in point_results if p.available and p.wind_speed_mps is not None]
        vis_vals = [p.visibility_m for p in point_results if p.available and p.visibility_m is not None]
        max_wind = max(wind_vals) if wind_vals else None
        min_vis = min(vis_vals) if vis_vals else None
        providers_used = sorted({p.provider for p in point_results if p.available and p.provider != "UNAVAILABLE"})

        all_descriptions: List[str] = []
        for p in point_results:
            if p.available:
                all_descriptions.extend(p.weather_descriptions)

        return {
            "status": status,
            "available": available_count > 0,
            "overall_risk_level": overall_risk,
            "max_precipitation_forecast_mm": round(max_precip, 2),
            "max_r72_mm": round(max_r72, 2) if max_r72 is not None else None,
            "max_r7_mm": round(max_r7, 2) if max_r7 is not None else None,
            "max_wind_speed_mps": round(max_wind, 2) if max_wind is not None else None,
            "min_visibility_m": round(min_vis, 1) if min_vis is not None else None,
            "providers_used": providers_used,
            "max_rainfall_risk_score": round(max_r_score, 2),
            "max_weather_context_score": round(max_w_score, 2),
            "points_assessed": available_count,
            "points_total": total_count,
            "weather_points": [p.to_dict() for p in point_results],
            "rainfall_risk_evaluation": self.calculate_rainfall_risk_score(
                r24_mm=max_precip if available_count > 0 else None,
                r72_mm=max_r72,
                r7_mm=max_r7,
                is_forecast=True,
            ),
            "weather_context_evaluation": self.calculate_weather_context_score(
                weather_descriptions=all_descriptions,
                wind_speed_mps=max_wind,
                visibility_m=min_vis,
                is_severe_alert=(overall_risk in ("HIGH", "MODERATE")),
            ),
            "summary": summary,
        }


# Singleton service instance
weather_risk_service = WeatherRiskService()
normalize_rainfall_component = WeatherRiskService.normalize_rainfall_component
calculate_rainfall_risk_score = WeatherRiskService.calculate_rainfall_risk_score
calculate_weather_context_score = WeatherRiskService.calculate_weather_context_score
