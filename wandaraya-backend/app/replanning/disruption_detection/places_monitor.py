"""Google Places monitor for disruption detection."""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional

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
    "regular_opening_hours,rating,user_ratings_total"
)

CLOSED_STATUSES = frozenset(
    {"CLOSED_TEMPORARILY", "CLOSED_PERMANENTLY"}
)

#: Default review-volume thresholds for the crowd popularity proxy.
#: Overridable via config.yaml under places.crowd_*.
CROWD_HIGH_MIN = 1500
CROWD_MEDIUM_MIN = 150

#: Open-status vocabulary (additive to the boolean ``is_open``).
OPEN_STATUS_OPEN = "open"
OPEN_STATUS_CLOSED = "closed"
OPEN_STATUS_UNKNOWN = "unknown"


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

    def monitor(
        self,
        place_name: str = "",
        place_id: str = "",
        time_slot: Optional[str] = None,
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

        try:
            resolved_id = place_id or self._find_place_id(place_name, api_key)
            if not resolved_id:
                LOGGER.warning(
                    "Places monitor: no place id resolved for %r", place_name
                )
                return signal
            payload = self._fetch_details(resolved_id, api_key)
        except (requests.RequestException, ValueError) as exc:
            LOGGER.error("Places API request failed: %s", exc)
            return signal

        LOGGER.debug("Places API returned details for place id %s", resolved_id)
        return self._parse(payload, time_slot=time_slot)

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
        response = requests.get(FIND_URL, params=params, timeout=self.timeout)
        response.raise_for_status()
        payload = response.json()

        candidates = payload.get("candidates") or []
        if not candidates:
            return ""

        # prefer an exact normalized name match before candidates[0].
        target = self._normalize_name(place_name)
        for candidate in candidates:
            candidate_name = candidate.get("name", "")
            if self._normalize_name(candidate_name) == target:
                return str(candidate.get("place_id", ""))

        if len(candidates) > 1:
            LOGGER.warning(
                "Places monitor: %d candidates for %r, none exact; "
                "using first (%r)",
                len(candidates),
                place_name,
                candidates[0].get("name", ""),
            )
        return str(candidates[0].get("place_id", ""))

    @staticmethod
    def _normalize_name(name: str) -> str:
        """Lowercase and strip non-alphanumerics for name comparison."""
        return re.sub(r"[^a-z0-9]+", " ", str(name).lower()).strip()

    def _fetch_details(self, place_id: str, api_key: str) -> Dict[str, Any]:
        """Fetch the Places Details payload for a place_id."""
        params = {
            "place_id": place_id,
            "fields": FIELDS,
            "key": api_key,
        }
        response = requests.get(
            DETAILS_URL, params=params, timeout=self.timeout
        )
        response.raise_for_status()
        return response.json().get("result", {})

    # ------------------------------------------------------------------
    # Signal construction
    # ------------------------------------------------------------------
    def _parse(
        self,
        result: Dict[str, Any],
        time_slot: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Reduce a Places Details result into the signal contract."""
        business_status = result.get("business_status", "OPERATIONAL")

        is_open, closure_flag, open_status = self._resolve_open_status(
            result, time_slot
        )

        if business_status in CLOSED_STATUSES:
            # Definite closure always wins.
            is_open, closure_flag, open_status = (
                False,
                True,
                OPEN_STATUS_CLOSED,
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

        LOGGER.info(
            "Places signal: open=%s open_status=%s closure=%s crowd=%s "
            "capacity_issue=%s",
            is_open,
            open_status,
            closure_flag,
            crowd_level,
            capacity_issue,
        )

        return {
            "is_open": is_open,
            "open_status": open_status,
            "closure_flag": closure_flag,
            "capacity_issue": capacity_issue,
            "crowd_level": crowd_level,
        }

    def _resolve_open_status(
        self,
        result: Dict[str, Any],
        time_slot: Optional[str],
    ) -> tuple[bool, bool, str]:
        """Determine (is_open, closure_flag, open_status) from Places data.
        """
        hours = result.get("current_opening_hours") or {}

        # 1. Time-slot evaluation via regular_opening_hours.
        if time_slot:
            slot_open = self._open_at_time_slot(
                result.get("regular_opening_hours"), time_slot
            )
            if slot_open is not None:
                if slot_open:
                    return True, False, OPEN_STATUS_OPEN
                return False, True, OPEN_STATUS_CLOSED

        # 2. Explicit current open_now (key present and boolean).
        if "open_now" in hours:
            open_now = bool(hours.get("open_now"))
            if open_now:
                return True, False, OPEN_STATUS_OPEN
            return False, True, OPEN_STATUS_CLOSED

        # 3. Unknown — don't fabricate a closure.
        return True, False, OPEN_STATUS_UNKNOWN

    def _open_at_time_slot(
        self,
        regular_hours: Optional[Dict[str, Any]],
        time_slot: str,
    ) -> Optional[bool]:
        """Evaluate regular opening hours for a ``HH:MM-HH:MM`` slot.

        Returns True/False if evaluable, None if data is insufficient.
        """
        if not regular_hours:
            return None
        periods = regular_hours.get("periods") or []
        if not periods:
            return None

        window = self._parse_time_slot(time_slot)
        if window is None:
            return None
        start_min, end_min = window


        for period in periods:
            open_p = (period.get("open") or {}).get("time")
            close_p = (period.get("close") or {}).get("time")
            if not open_p or not close_p:
                continue
            try:
                o = self._hhmm_to_minutes(open_p)
                c = self._hhmm_to_minutes(close_p)
            except (TypeError, ValueError):
                continue
            if o <= start_min and end_min <= c:
                return True
        return False

    @staticmethod
    def _parse_time_slot(time_slot: str) -> Optional[tuple[int, int]]:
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
        }