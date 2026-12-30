"""OpenWeather weather monitor for disruption detection."""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, Optional, Tuple

import requests

from app.replanning.disruption_detection.utils import (
    get_env_api_key,
    load_config,
)

LOGGER = logging.getLogger(__name__)

WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"

STORM_TERMS = frozenset({"thunderstorm", "storm", "extreme", "tornado"})
HEAVY_TERMS = frozenset({"heavy"})
LIGHT_TERMS = frozenset({"light", "drizzle", "shower", "damp"})

#: Default rainfall volume thresholds (mm) used to classify intensity.
#: Overridable via config.yaml under weather.volume_*.
VOLUME_LIGHT_MAX = 2.5
VOLUME_HEAVY_MIN = 7.6

#: Heuristic rain duration (hours) per intensity class.
RAIN_DURATION_HOURS = {
    "none": 0.0,
    "light": 1.0,
    "heavy": 3.5,   # was 2.5; >3h so heavy rain fires rain_3h_outdoor
    "storm": 4.0,
}

#: Default cache TTL (seconds) for per-grid-cell weather signals.
DEFAULT_CACHE_TTL_SECONDS = 300

#: Coordinate rounding precision for cache keys (~1.1 km grid).
CACHE_KEY_PRECISION = 2


class WeatherMonitor:
    """Polls OpenWeather current conditions for a given location."""

    def __init__(self, config: Optional[dict] = None) -> None:
        self.config = config or load_config("config.yaml")
        weather_config = self.config.get("weather", {})
        self.api_key_env = weather_config.get(
            "api_key_env", "OPENWEATHER_API_KEY"
        )
        self.units = weather_config.get("units", "metric")
        self.timeout = weather_config.get("timeout_seconds", 10)
        self.heat_threshold_celsius = weather_config.get(
            "heat_threshold_celsius", 35
        )
        self.volume_light_max = weather_config.get(
            "volume_light_max_mm", VOLUME_LIGHT_MAX
        )
        self.volume_heavy_min = weather_config.get(
            "volume_heavy_min_mm", VOLUME_HEAVY_MIN
        )
        self.max_retries = weather_config.get("max_retries", 1)
        self.cache_ttl_seconds = weather_config.get(
            "cache_ttl_seconds", DEFAULT_CACHE_TTL_SECONDS
        )

        # In-process cache: key -> (expires_at, signal)
        self._cache: Dict[
            Tuple[float, float], Tuple[float, Dict[str, Any]]
        ] = {}

        # Lightweight counters (meaningful once polled repeatedly).
        self.stats: Dict[str, int] = {
            "requests": 0,
            "cache_hits": 0,
            "api_errors": 0,
            "neutral_returns": 0,
        }

    def monitor(
        self,
        latitude: Optional[float],
        longitude: Optional[float],
    ) -> Dict[str, Any]:
        """Fetch and reduce weather conditions to a signal dict."""
        signal = self._empty_signal()
        api_key = get_env_api_key(self.api_key_env)

        if not api_key:
            # get_env_api_key already logged a warning; avoid duplicate noise.
            LOGGER.debug("Weather monitor skipped: API key unavailable")
            return signal
        if latitude is None or longitude is None:
            LOGGER.warning("Weather monitor skipped: no location provided")
            return signal
        if not self._valid_coordinates(latitude, longitude):
            LOGGER.warning(
                "Weather monitor skipped: invalid coordinates (%r, %r)",
                latitude,
                longitude,
            )
            return signal

        cache_key = self._cache_key(latitude, longitude)
        cached = self._cache_get(cache_key)
        if cached is not None:
            self.stats["cache_hits"] += 1
            LOGGER.debug(
                "Weather cache hit for %s,%s", cache_key[0], cache_key[1]
            )
            return cached

        params = {
            "lat": latitude,
            "lon": longitude,
            "appid": api_key,
            "units": self.units,
        }

        started = time.perf_counter()
        payload = self._request_with_retry(params)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        if payload is None:
            self.stats["api_errors"] += 1
            self.stats["neutral_returns"] += 1
            return signal

        parsed = self._parse(payload)
        self._cache_set(cache_key, parsed)

        LOGGER.info(
            "Weather signal: lat=%.4f lon=%.4f intensity=%s duration=%.1fh "
            "temp=%.1fC heat=%s elapsed_ms=%.1f",
            float(latitude),
            float(longitude),
            parsed["rain_intensity"],
            parsed["rain_duration_hours"],
            parsed["temperature_celsius"],
            parsed["heat_warning"],
            elapsed_ms,
        )
        return parsed

    def _request_with_retry(
        self, params: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """GET the weather endpoint, retrying once on transient failures."""
        self.stats["requests"] += 1
        attempts = 1 + max(0, int(self.max_retries))
        for attempt in range(1, attempts + 1):
            try:
                response = requests.get(
                    WEATHER_URL, params=params, timeout=self.timeout
                )
                response.raise_for_status()
                return response.json()
            except (requests.RequestException, ValueError) as exc:
                if attempt >= attempts:
                    LOGGER.error(
                        "Weather API request failed after %d attempt(s): %s",
                        attempt,
                        exc,
                    )
                    return None
                LOGGER.warning(
                    "Weather API attempt %d failed (%s); retrying",
                    attempt,
                    exc,
                )
        return None

    @staticmethod
    def _valid_coordinates(latitude: float, longitude: float) -> bool:
        """Return True if the coordinates are numeric and within range."""
        try:
            lat = float(latitude)
            lon = float(longitude)
        except (TypeError, ValueError):
            return False
        return -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0

    @staticmethod
    def _cache_key(latitude: float, longitude: float) -> Tuple[float, float]:
        """Round coordinates to a coarse grid for cache keys."""
        return (
            round(float(latitude), CACHE_KEY_PRECISION),
            round(float(longitude), CACHE_KEY_PRECISION),
        )

    def _cache_get(
        self, key: Tuple[float, float]
    ) -> Optional[Dict[str, Any]]:
        """Return a cached signal if still within TTL."""
        entry = self._cache.get(key)
        if not entry:
            return None
        expires_at, value = entry
        if time.monotonic() >= expires_at:
            self._cache.pop(key, None)
            return None
        return value

    def _cache_set(
        self, key: Tuple[float, float], value: Dict[str, Any]
    ) -> None:
        """Store a signal in the cache with the configured TTL."""
        if self.cache_ttl_seconds <= 0:
            return
        self._cache[key] = (
            time.monotonic() + float(self.cache_ttl_seconds),
            value,
        )

    def _parse(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Reduce an OpenWeather payload into the module signal contract."""
        descriptions = payload.get("weather") or [{}]
        description = str(descriptions[0].get("description", "")).lower()

        rain = payload.get("rain") or {}
        volume = float(rain.get("3h", rain.get("1h", 0.0)) or 0.0)

        intensity = self._classify_intensity(description, volume)
        temperature = float(
            (payload.get("main") or {}).get("temp", 0.0) or 0.0
        )
        heat_warning = temperature >= self.heat_threshold_celsius

        return {
            "rain_duration_hours": RAIN_DURATION_HOURS[intensity],
            "rain_intensity": intensity,
            "temperature_celsius": round(temperature, 1),
            "heat_warning": heat_warning,
        }

    def _classify_intensity(self, description: str, volume: float) -> str:
        """Classify rain intensity from the description and mm volume."""
        if volume >= self.volume_heavy_min or any(
            term in description for term in STORM_TERMS
        ):
            return "storm"
        if volume > self.volume_light_max or any(
            term in description for term in HEAVY_TERMS
        ):
            return "heavy"
        if volume > 0.0 or any(term in description for term in LIGHT_TERMS):
            return "light"
        return "none"

    @staticmethod
    def _empty_signal() -> Dict[str, Any]:
        """Degraded signal returned when the API cannot be reached."""
        return {
            "rain_duration_hours": RAIN_DURATION_HOURS["none"],
            "rain_intensity": "none",
            "temperature_celsius": 0.0,
            "heat_warning": False,
        }