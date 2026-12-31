"""Google Places monitor for disruption detection."""

from __future__ import annotations

import logging
import re
import time
from datetime import datetime
from difflib import SequenceMatcher
from typing import Any, Dict, Optional, Tuple

import requests

from app.replanning.disruption_detection.utils import (
    get_env_api_key,
    load_config,
)

LOGGER = logging.getLogger(__name__)

FIND_URL = (
    "https://maps.googleapis.com/maps/api/place/findplacefromtext/json"
)
DETAILS_URL = "https://maps.googleapis.com/maps/api/place/details/json"

#: Fields requested from the Places Details endpoint.
FIELDS = (
    "place_id,name,business_status,current_opening_hours,"
    "regular_opening_hours,rating,user_ratings_total,price_level"
)

CLOSED_STATUSES = frozenset(
    {"CLOSED_TEMPORARILY", "CLOSED_PERMANENTLY"}
)

#: Default review-volume thresholds for the crowd popularity proxy.
CROWD_HIGH_MIN = 1500
CROWD_MEDIUM_MIN = 150

#: Open-status vocabulary (additive to the boolean ``is_open``).
OPEN_STATUS_OPEN = "open"
OPEN_STATUS_CLOSED = "closed"
OPEN_STATUS_UNKNOWN = "unknown"

#: Default cache TTL (seconds) for a resolved place's signal.
DEFAULT_CACHE_TTL_SECONDS = 600

#: Minimum name similarity to accept a resolved place as the intended one.
DEFAULT_NAME_MATCH_THRESHOLD = 0.6


class PlacesMonitor:
    """Polls Google Places for the status of a planned attraction."""

    def __init__(self, config: Optional[dict] = None) -> None:
        self.config = config or load_config("config.yaml")
        places_config = self.config.get("places", {})
        self.api_key_env = places_config.get(
            "api_key_env", "GOOGLE_PLACES_API_KEY"
        )
        self.timeout = places_config.get("timeout_seconds", 10)
        self.crowd_high_min = places_config.get(
            "crowd_high_min", CROWD_HIGH_MIN
        )
        self.crowd_medium_min = places_config.get(
            "crowd_medium_min", CROWD_MEDIUM_MIN
        )
        self.max_retries = places_config.get("max_retries", 1)
        self.cache_ttl_seconds = places_config.get(
            "cache_ttl_seconds", DEFAULT_CACHE_TTL_SECONDS
        )
        self.name_match_threshold = places_config.get(
            "name_match_threshold", DEFAULT_NAME_MATCH_THRESHOLD
        )

        self._cache: Dict[
            Tuple[str, Optional[str]], Tuple[float, Dict[str, Any]]
        ] = {}
        self.stats: Dict[str, int] = {
            "requests": 0,
            "cache_hits": 0,
            "api_errors": 0,
            "neutral_returns": 0,
        }

    def monitor(
        self,
        place_name: str = "",
        place_id: str = "",
        time_slot: Optional[str] = None,
        day: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Fetch and reduce attraction status into a signal dict.
        """
        signal = self._empty_signal()
        api_key = get_env_api_key(self.api_key_env)

        if not api_key:
            LOGGER.debug("Places monitor skipped: API key unavailable")
            return signal
        if not place_id and not place_name:
            LOGGER.warning("Places monitor skipped: no place name or id")
            return signal

        cache_key = (place_id or place_name, f"{day}|{time_slot}")
        cached = self._cache_get(cache_key)
        if cached is not None:
            self.stats["cache_hits"] += 1
            LOGGER.debug(
                "Places cache hit for %r (day=%r slot=%r)",
                cache_key[0], day, time_slot,
            )
            return cached

        started = time.perf_counter()
        try:
            resolved_id = place_id or self._find_place_id(place_name, api_key)
            if not resolved_id:
                self.stats["neutral_returns"] += 1
                LOGGER.warning(
                    "Places monitor: no place id resolved for %r", place_name
                )
                return signal
            payload = self._fetch_details(resolved_id, api_key)
        except (requests.RequestException, ValueError) as exc:
            self.stats["api_errors"] += 1
            self.stats["neutral_returns"] += 1
            LOGGER.error("Places API request failed: %s", exc)
            return signal
        elapsed_ms = (time.perf_counter() - started) * 1000.0

        name_mismatch = False
        if place_name:
            resolved_name = str(payload.get("name", ""))
            if not self._names_match(place_name, resolved_name):
                name_mismatch = True
                LOGGER.warning(
                    "Places monitor: name mismatch for %r -> %r",
                    place_name, resolved_name,
                )

        parsed = self._parse(
            payload, time_slot=time_slot, day=day, name_mismatch=name_mismatch
        )
        self._cache_set(cache_key, parsed)

        LOGGER.info(
            "Places signal: place_id=%s day=%r slot=%r open=%s "
            "open_status=%s closure=%s crowd=%s capacity_issue=%s "
            "name_mismatch=%s elapsed_ms=%.1f",
            resolved_id, day, time_slot,
            parsed["is_open"], parsed["open_status"],
            parsed["closure_flag"], parsed["crowd_level"],
            parsed["capacity_issue"], parsed["name_mismatch"], elapsed_ms,
        )
        return parsed

    # ------------------------------------------------------------------
    # Place resolution
    # ------------------------------------------------------------------
    def _find_place_id(self, place_name: str, api_key: str) -> str:
        """Resolve a free-text attraction name to a Google place_id."""
        params = {
            "input": place_name,
            "inputtype": "textquery",
            "fields": "place_id,name",
            "key": api_key,
        }
        payload = self._request_with_retry(FIND_URL, params)
        if payload is None:
            raise requests.RequestException("find-place request failed")

        candidates = payload.get("candidates") or []
        if not candidates:
            return ""

        target = self._normalize_name(place_name)
        for candidate in candidates:
            candidate_name = candidate.get("name", "")
            if self._normalize_name(candidate_name) == target:
                return str(candidate.get("place_id", ""))

        if len(candidates) > 1:
            LOGGER.warning(
                "Places monitor: %d candidates for %r, none exact; using first (%r)",
                len(candidates), place_name, candidates[0].get("name", ""),
            )
        return str(candidates[0].get("place_id", ""))

    @staticmethod
    def _normalize_name(name: str) -> str:
        """Lowercase and strip non-alphanumerics for name comparison."""
        return re.sub(r"[^a-z0-9]+", " ", str(name).lower()).strip()

    def _names_match(self, expected: str, actual: str) -> bool:
        """Fuzzy name comparison to validate place resolution."""
        exp = self._normalize_name(expected)
        act = self._normalize_name(actual)
        if not exp or not act:
            return False
        return SequenceMatcher(None, exp, act).ratio() >= self.name_match_threshold

    def _fetch_details(self, place_id: str, api_key: str) -> Dict[str, Any]:
        """Fetch the Places Details payload for a place_id."""
        params = {"place_id": place_id, "fields": FIELDS, "key": api_key}
        payload = self._request_with_retry(DETAILS_URL, params)
        if payload is None:
            raise requests.RequestException("details request failed")
        return payload.get("result", {})

    def _request_with_retry(
        self, url: str, params: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """GET a Places endpoint, retrying on transient failures."""
        self.stats["requests"] += 1
        attempts = 1 + max(0, int(self.max_retries))
        for attempt in range(1, attempts + 1):
            try:
                response = requests.get(url, params=params, timeout=self.timeout)
                response.raise_for_status()
                return response.json()
            except (requests.RequestException, ValueError) as exc:
                if attempt >= attempts:
                    LOGGER.error(
                        "Places API request to %s failed after %d attempt(s): %s",
                        url, attempt, exc,
                    )
                    return None
                LOGGER.warning(
                    "Places API attempt %d failed (%s); retrying", attempt, exc
                )
        return None

    # ------------------------------------------------------------------
    # Cache
    # ------------------------------------------------------------------
    def _cache_get(
        self, key: Tuple[str, Optional[str]]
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
        self, key: Tuple[str, Optional[str]], value: Dict[str, Any]
    ) -> None:
        """Store a signal in the cache with the configured TTL."""
        if self.cache_ttl_seconds <= 0:
            return
        self._cache[key] = (
            time.monotonic() + float(self.cache_ttl_seconds), value
        )

    # ------------------------------------------------------------------
    # Signal construction
    # ------------------------------------------------------------------
    def _parse(
        self,
        result: Dict[str, Any],
        time_slot: Optional[str] = None,
        day: Optional[str] = None,
        name_mismatch: bool = False,
    ) -> Dict[str, Any]:
        """Reduce a Places Details result into the signal contract."""
        business_status = result.get("business_status", "OPERATIONAL")

        is_open, closure_flag, open_status = self._resolve_open_status(
            result, time_slot, day
        )

        if business_status in CLOSED_STATUSES:
            is_open, closure_flag, open_status = (
                False, True, OPEN_STATUS_CLOSED,
            )

        total_ratings = int(result.get("user_ratings_total", 0) or 0)
        if total_ratings >= self.crowd_high_min:
            crowd_level = "high"
        elif total_ratings >= self.crowd_medium_min:
            crowd_level = "medium"
        else:
            crowd_level = "low"

        if not is_open:
            crowd_level = "low"
            capacity_issue = False
        else:
            capacity_issue = crowd_level == "high"

        return {
            "is_open": is_open,
            "open_status": open_status,
            "closure_flag": closure_flag,
            "capacity_issue": capacity_issue,
            "crowd_level": crowd_level,
            "price_level": result.get("price_level"),
            "rating": result.get("rating"),
            "name_mismatch": bool(name_mismatch),
        }

    def _resolve_open_status(
        self,
        result: Dict[str, Any],
        time_slot: Optional[str],
        day: Optional[str],
    ) -> Tuple[bool, bool, str]:
        """Determine (is_open, closure_flag, open_status) from Places data."""
        hours = result.get("current_opening_hours") or {}

        if time_slot:
            slot_open = self._open_at_time_slot(
                result.get("regular_opening_hours"), time_slot, day
            )
            if slot_open is not None:
                if slot_open:
                    return True, False, OPEN_STATUS_OPEN
                return False, True, OPEN_STATUS_CLOSED

        if "open_now" in hours:
            open_now = bool(hours.get("open_now"))
            if open_now:
                return True, False, OPEN_STATUS_OPEN
            return False, True, OPEN_STATUS_CLOSED

        return True, False, OPEN_STATUS_UNKNOWN

    def _open_at_time_slot(
        self,
        regular_hours: Optional[Dict[str, Any]],
        time_slot: str,
        day: Optional[str] = None,
    ) -> Optional[bool]:
        """Evaluate regular opening hours for a slot, optionally on a day."""
        if not regular_hours:
            return None
        periods = regular_hours.get("periods") or []
        if not periods:
            return None

        window = self._parse_time_slot(time_slot)
        if window is None:
            return None
        start_min, end_min = window

        wanted_dow: Optional[int] = None
        if day:
            wanted_dow = self._day_to_weekday(day)

        for period in periods:
            open_p = period.get("open") or {}
            close_p = period.get("close") or {}
            if wanted_dow is not None:
                day_num = open_p.get("day")
                if day_num is None or int(day_num) != wanted_dow:
                    continue
            open_time = open_p.get("time")
            close_time = close_p.get("time")
            if not open_time or not close_time:
                continue
            try:
                o = self._hhmm_to_minutes(open_time)
                c = self._hhmm_to_minutes(close_time)
            except (TypeError, ValueError):
                continue
            if o <= start_min and end_min <= c:
                return True
        return False

    @staticmethod
    def _day_to_weekday(day: str) -> Optional[int]:
        """Convert a day string to Google's weekday index (0=Sunday)."""
        iso = PlacesMonitor._normalize_day(day)
        if iso is not None:
            d = datetime.strptime(iso, "%Y-%m-%d").date()
            return (d.weekday() + 1) % 7
        mapping = {
            "sunday": 0, "sun": 0, "monday": 1, "mon": 1,
            "tuesday": 2, "tue": 2, "wednesday": 3, "wed": 3,
            "thursday": 4, "thu": 4, "friday": 5, "fri": 5,
            "saturday": 6, "sat": 6,
        }
        return mapping.get(str(day).strip().lower())

    @staticmethod
    def _normalize_day(day: str) -> Optional[str]:
        """Normalize a day string to ISO ``YYYY-MM-DD`` when possible."""
        text = str(day).strip()
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
            try:
                return datetime.strptime(text, fmt).date().isoformat()
            except ValueError:
                continue
        return None

    @staticmethod
    def _parse_time_slot(time_slot: str) -> Optional[Tuple[int, int]]:
        """Parse ``HH:MM-HH:MM`` into (start_min, end_min)."""
        match = re.match(
            r"^\s*(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})\s*$",
            str(time_slot),
        )
        if not match:
            return None
        sh, sm, eh, em = (int(g) for g in match.groups())
        return sh * 60 + sm, eh * 60 + em

    @staticmethod
    def _hhmm_to_minutes(value: str) -> int:
        """Convert Google's ``HHMM`` time string to minutes since midnight."""
        text = str(value).strip()
        if len(text) != 4 or not text.isdigit():
            raise ValueError(f"Unexpected Google time: {value!r}")
        return int(text[:2]) * 60 + int(text[2:])

    @staticmethod
    def _empty_signal() -> Dict[str, Any]:
        """Neutral signal when the API is unreachable; never fabricate a closure."""
        return {
            "is_open": True,
            "open_status": OPEN_STATUS_UNKNOWN,
            "closure_flag": False,
            "capacity_issue": False,
            "crowd_level": "low",
            "price_level": None,
            "rating": None,
            "name_mismatch": False,
        }