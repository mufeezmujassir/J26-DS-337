"""GPS location monitor for disruption detection."""

from __future__ import annotations

import logging
import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.replanning.disruption_detection.utils import (
    haversine_distance,
    load_config,
)

LOGGER = logging.getLogger(__name__)

#: Status vocabulary (additive to the boolean signal fields).
STATUS_OK = "ok"
STATUS_NO_FIX = "no_fix"
STATUS_DEGRADED = "degraded"

#: Default max GPS accuracy (metres) above which the fix is distrusted.
DEFAULT_MAX_ACCURACY_M = 100.0

#: Default stale-fix threshold (seconds).
DEFAULT_STALE_FIX_SECONDS = 300.0

#: Mode -> deviation threshold (km) overrides; falls back to config default.
DEFAULT_MODE_DEVIATION_KM: Dict[str, float] = {
    "walking": 1.0,
    "car": 5.0,
    "train": 10.0,
}

#: Accepted datetime formats (seconds optional).
_TIME_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%dT%H:%M",
    "%H:%M:%S",
    "%H:%M",
)


class GpsMonitor:
    """Tracks deviation from the planned route and schedule."""

    def __init__(self, config: Optional[dict] = None) -> None:
        self.config = config or load_config("config.yaml")
        gps_config = self.config.get("gps", {})
        self.deviation_threshold_km = gps_config.get(
            "deviation_threshold_km", 5
        )
        self.delay_threshold_minutes = gps_config.get(
            "delay_threshold_minutes", 60
        )
        self.max_accuracy_m = gps_config.get(
            "max_accuracy_m", DEFAULT_MAX_ACCURACY_M
        )
        self.stale_fix_seconds = gps_config.get(
            "stale_fix_seconds", DEFAULT_STALE_FIX_SECONDS
        )
        mode_thresholds = gps_config.get("mode_deviation_km") or {}
        self.mode_deviation_km: Dict[str, float] = {
            **DEFAULT_MODE_DEVIATION_KM,
            **{str(k).lower(): float(v) for k, v in mode_thresholds.items()},
        }

        self.stats: Dict[str, int] = {
            "fix_missing": 0,
            "off_route_hits": 0,
            "late_hits": 0,
            "parse_errors": 0,
            "degraded": 0,
            "stale_fix": 0,
        }

    def monitor(
        self,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
        scheduled_at: Optional[str] = None,
        actual_at: Optional[str] = None,
        planned_waypoints: Optional[List[Dict[str, float]]] = None,
        tz_offset_minutes: Optional[int] = None,
        accuracy_m: Optional[float] = None,
        speed_kmh: Optional[float] = None,
        mode: Optional[str] = None,
        fix_timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Reduce the GPS fix and itinerary into a signal dict.

        Optional inputs: ``tz_offset_minutes`` (naive-time stamping),
        ``accuracy_m`` (metres), ``speed_kmh``, ``mode`` (walking/car/train),
        ``fix_timestamp`` (when the fix was captured).
        """
        signal = self._empty_signal()
        status = STATUS_OK

        if latitude is None or longitude is None:
            LOGGER.debug("GPS monitor: no fix available, neutral signal")
            self.stats["fix_missing"] += 1
            signal["status"] = STATUS_NO_FIX
            return signal
        if not self._valid_coordinates(latitude, longitude):
            LOGGER.warning(
                "GPS monitor: invalid coordinates (%r, %r)", latitude, longitude
            )
            self.stats["fix_missing"] += 1
            signal["status"] = STATUS_NO_FIX
            return signal

        # Stale fix check.
        if fix_timestamp is not None:
            stale = self._is_stale_fix(fix_timestamp, tz_offset_minutes)
            signal["stale_fix"] = stale
            if stale:
                self.stats["stale_fix"] += 1
                status = STATUS_DEGRADED

        # Mode-aware deviation threshold.
        threshold_km = self.deviation_threshold_km
        if mode:
            signal["mode"] = str(mode).lower()
            threshold_km = self.mode_deviation_km.get(
                str(mode).lower(), self.deviation_threshold_km
            )
        signal["deviation_threshold_km"] = threshold_km

        # Accuracy check.
        if accuracy_m is not None:
            try:
                acc = float(accuracy_m)
            except (TypeError, ValueError):
                acc = None
            if acc is not None and acc > self.max_accuracy_m:
                LOGGER.warning(
                    "GPS monitor: fix accuracy %.1fm exceeds %.1fm; "
                    "deviation untrusted",
                    acc,
                    self.max_accuracy_m,
                )
                signal["status"] = STATUS_DEGRADED
                signal["deviation_known"] = False
                self.stats["degraded"] += 1
                self._apply_delay(
                    signal, scheduled_at, actual_at, tz_offset_minutes
                )
                return signal

        waypoints = self._valid_waypoints(planned_waypoints)
        if planned_waypoints is not None and len(waypoints) < len(
            planned_waypoints
        ):
            LOGGER.warning(
                "GPS monitor: %d malformed waypoint(s) skipped",
                len(planned_waypoints) - len(waypoints),
            )
            status = STATUS_DEGRADED

        deviation = self._segment_deviation(
            float(latitude), float(longitude), waypoints
        )
        signal["gps_deviation_km"] = deviation
        signal["deviation_known"] = True
        signal["off_route"] = deviation > threshold_km
        if signal["off_route"]:
            self.stats["off_route_hits"] += 1

        # Progress / remaining distance.
        progress = self._route_progress(
            float(latitude), float(longitude), waypoints
        )
        signal["progress_pct"] = progress["progress_pct"]
        signal["remaining_km"] = progress["remaining_km"]

        # Speed.
        if speed_kmh is not None:
            try:
                signal["speed_kmh"] = round(float(speed_kmh), 1)
            except (TypeError, ValueError):
                signal["speed_kmh"] = None

        self._apply_delay(signal, scheduled_at, actual_at, tz_offset_minutes)
        if (scheduled_at or actual_at) and not signal["delay_known"]:
            status = STATUS_DEGRADED
        if signal["running_late"]:
            self.stats["late_hits"] += 1

        if status == STATUS_DEGRADED:
            self.stats["degraded"] += 1

        signal["status"] = status

        LOGGER.info(
            "GPS signal: lat=%.4f lon=%.4f waypoints=%d deviation=%.2fkm "
            "off_route=%s delay=%dmin running_late=%s progress=%.1f%% "
            "remaining=%.2fkm status=%s",
            float(latitude),
            float(longitude),
            len(waypoints),
            deviation,
            signal["off_route"],
            signal["time_delay_minutes"],
            signal["running_late"],
            signal["progress_pct"],
            signal["remaining_km"],
            status,
        )
        return signal

    # ------------------------------------------------------------------
    # Stale fix
    # ------------------------------------------------------------------
    def _is_stale_fix(
        self,
        fix_timestamp: str,
        tz_offset_minutes: Optional[int],
    ) -> bool:
        try:
            fix_dt = self._parse_time(fix_timestamp, tz_offset_minutes)
        except ValueError:
            return False
        now = datetime.now(timezone.utc)
        if fix_dt.tzinfo is None:
            fix_dt = fix_dt.replace(tzinfo=timezone.utc)
        age = (now - fix_dt).total_seconds()
        return age > self.stale_fix_seconds

    # ------------------------------------------------------------------
    # Delay computation
    # ------------------------------------------------------------------
    def _apply_delay(
        self,
        signal: Dict[str, Any],
        scheduled_at: Optional[str],
        actual_at: Optional[str],
        tz_offset_minutes: Optional[int],
    ) -> None:
        if not scheduled_at or not actual_at:
            return
        try:
            delay = self._time_diff_minutes(
                scheduled_at, actual_at, tz_offset_minutes
            )
        except ValueError as exc:
            LOGGER.warning("GPS monitor: cannot compare times: %s", exc)
            self.stats["parse_errors"] += 1
            signal["time_delay_minutes"] = 0
            signal["delay_known"] = False
            signal["running_late"] = False
            return
        signal["time_delay_minutes"] = delay
        signal["delay_known"] = True
        signal["running_late"] = delay > self.delay_threshold_minutes

    @staticmethod
    def _parse_time(
        value: Any, tz_offset_minutes: Optional[int]
    ) -> datetime:
        if isinstance(value, datetime):
            parsed = value
        else:
            text = str(value).strip()
            parsed = None
            try:
                parsed = datetime.fromisoformat(text)
            except ValueError:
                parsed = None
            if parsed is None:
                for fmt in _TIME_FORMATS:
                    try:
                        parsed = datetime.strptime(text, fmt)
                        break
                    except ValueError:
                        continue
            if parsed is None:
                raise ValueError(f"Unrecognised time value: {value!r}")

        if parsed.tzinfo is None:
            if tz_offset_minutes is not None:
                tz = timezone(timedelta(minutes=tz_offset_minutes))
                parsed = parsed.replace(tzinfo=tz)
            else:
                parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed

    def _time_diff_minutes(
        self,
        start: Any,
        end: Any,
        tz_offset_minutes: Optional[int],
    ) -> int:
        delta = self._parse_time(end, tz_offset_minutes) - self._parse_time(
            start, tz_offset_minutes
        )
        return int(delta.total_seconds() // 60)

    # ------------------------------------------------------------------
    # Coordinates & waypoints
    # ------------------------------------------------------------------
    @staticmethod
    def _valid_coordinates(latitude: float, longitude: float) -> bool:
        try:
            lat = float(latitude)
            lon = float(longitude)
        except (TypeError, ValueError):
            return False
        if math.isnan(lat) or math.isnan(lon):
            return False
        return -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0

    @staticmethod
    def _valid_waypoints(
        waypoints: Optional[List[Dict[str, float]]],
    ) -> List[Tuple[float, float]]:
        valid: List[Tuple[float, float]] = []
        for wp in waypoints or []:
            if not isinstance(wp, dict):
                continue
            try:
                lat = float(wp["lat"])
                lon = float(wp["lon"])
            except (KeyError, TypeError, ValueError):
                continue
            if math.isnan(lat) or math.isnan(lon):
                continue
            if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
                continue
            valid.append((lat, lon))
        return valid

    # ------------------------------------------------------------------
    # Segment deviation (planar projection + haversine)
    # ------------------------------------------------------------------
    def _segment_deviation(
        self,
        latitude: float,
        longitude: float,
        waypoints: List[Tuple[float, float]],
    ) -> float:
        if not waypoints:
            return 0.0
        if len(waypoints) == 1:
            lat, lon = waypoints[0]
            return haversine_distance(latitude, longitude, lat, lon)

        best = float("inf")
        for (lat1, lon1), (lat2, lon2) in zip(waypoints, waypoints[1:]):
            d = self._point_to_segment_distance(
                latitude, longitude, lat1, lon1, lat2, lon2
            )
            if d < best:
                best = d
        return round(best, 3)

    @staticmethod
    def _point_to_segment_distance(
        plat: float,
        plon: float,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float,
    ) -> float:
        ax, ay = lon1, lat1
        bx, by = lon2, lat2
        px, py = plon, plat
        dx = bx - ax
        dy = by - ay
        if dx == 0.0 and dy == 0.0:
            return haversine_distance(plat, plon, lat1, lon1)
        t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
        t = max(0.0, min(1.0, t))
        proj_lon = ax + t * dx
        proj_lat = ay + t * dy
        return haversine_distance(plat, plon, proj_lat, proj_lon)

    # ------------------------------------------------------------------
    # Route progress & remaining distance
    # ------------------------------------------------------------------
    def _route_progress(
        self,
        latitude: float,
        longitude: float,
        waypoints: List[Tuple[float, float]],
    ) -> Dict[str, float]:
        """Estimate progress along the polyline and remaining distance."""
        if not waypoints:
            return {"progress_pct": 0.0, "remaining_km": 0.0}
        if len(waypoints) == 1:
            lat, lon = waypoints[0]
            remaining = haversine_distance(latitude, longitude, lat, lon)
            return {"progress_pct": 100.0, "remaining_km": round(remaining, 3)}

        # Cumulative distances along the polyline.
        cumulative = [0.0]
        for (lat1, lon1), (lat2, lon2) in zip(waypoints, waypoints[1:]):
            cumulative.append(
                cumulative[-1] + haversine_distance(lat1, lon1, lat2, lon2)
            )
        total = cumulative[-1]
        if total <= 0.0:
            return {"progress_pct": 100.0, "remaining_km": 0.0}

        # Find nearest segment and projection factor t.
        best_dist = float("inf")
        best_progress_km = 0.0
        for index, ((lat1, lon1), (lat2, lon2)) in enumerate(
            zip(waypoints, waypoints[1:])
        ):
            ax, ay = lon1, lat1
            bx, by = lon2, lat2
            px, py = longitude, latitude
            dx = bx - ax
            dy = by - ay
            seg_len = math.hypot(dx, dy)
            if seg_len == 0.0:
                t = 0.0
            else:
                t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
                t = max(0.0, min(1.0, t))
            proj_lon = ax + t * dx
            proj_lat = ay + t * dy
            dist = haversine_distance(latitude, longitude, proj_lat, proj_lon)
            if dist < best_dist:
                best_dist = dist
                seg_km = haversine_distance(lat1, lon1, lat2, lon2)
                best_progress_km = cumulative[index] + t * seg_km

        progress_pct = max(0.0, min(100.0, (best_progress_km / total) * 100.0))
        remaining_km = max(0.0, total - best_progress_km)
        return {
            "progress_pct": round(progress_pct, 1),
            "remaining_km": round(remaining_km, 3),
        }

    @staticmethod
    def _empty_signal() -> Dict[str, Any]:
        return {
            "gps_deviation_km": 0.0,
            "time_delay_minutes": 0,
            "off_route": False,
            "running_late": False,
            "deviation_known": False,
            "delay_known": False,
            "status": STATUS_NO_FIX,
            "progress_pct": 0.0,
            "remaining_km": 0.0,
            "speed_kmh": None,
            "mode": None,
            "stale_fix": False,
            "deviation_threshold_km": None,
        }