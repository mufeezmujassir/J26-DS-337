"""Tests for the Wandaraya disruption detection module."""

from __future__ import annotations

import ast
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

import pytest
import requests
from unittest import mock

BACKEND_ROOT = Path(__file__).resolve().parents[1]

if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.replanning.disruption_detection import weather_monitor as weather_mod  # noqa: E402
from app.replanning.disruption_detection import places_monitor as places_mod  # noqa: E402
from app.replanning.disruption_detection.complaint_detector import (  # noqa: E402
    ComplaintDetector,
)
from app.replanning.disruption_detection.gps_monitor import GpsMonitor  # noqa: E402
from app.replanning.disruption_detection.places_monitor import (  # noqa: E402
    PlacesMonitor,
)
from app.replanning.disruption_detection.weather_monitor import (  # noqa: E402
    WeatherMonitor,
)
from app.replanning.disruption_detection.severity_classifier import (  # noqa: E402
    SEVERITY_ORDER,
    classify_severity,
    rank as severity_rank,
)
from app.replanning.disruption_detection import trigger_rules as rules_mod  # noqa: E402
from app.replanning.disruption_detection.trigger_rules import (  # noqa: E402
    RULES,
    apply_rules,
    get_rule,
)
from app.replanning.disruption_detection.fusion import (  # noqa: E402
    FusionEngine,
    fuse,
)
from app.replanning.disruption_detection.detector import (  # noqa: E402
    DisruptionDetector,
)
from app.replanning.disruption_detection import utils as dm_utils  # noqa: E402
from app.replanning.disruption_detection import (  # noqa: E402
    AffectedElement,
    Disruption,
    DisruptionBatch,
    DisruptionReason,
)
from app.schemas import disruption as dm_models  # noqa: E402


def make_disruption(**overrides: Any) -> Dict[str, Any]:
    """Build a valid disruption dictionary for model tests."""
    payload: Dict[str, Any] = {
        "disruption_id": "d-001",
        "source": "weather",
        "category": "weather",
        "severity": "step",
        "affected_element": {
            "activity_name": "Sigiriya climb",
            "time_slot": "09:00-11:00",
            "day": "Day 2",
            "location": "Sigiriya",
        },
        "reason": {
            "short": "Heavy rain expected",
            "description": "Rain duration exceeds 3 hour threshold",
            "details": "OpenWeather reports 4.5 rain hours",
        },
        "confidence": 0.82,
        "requires_confirmation": False,
        "detected_at": datetime(2026, 10, 8, 9, 0, tzinfo=timezone.utc),
    }
    payload.update(overrides)
    return payload


class FakeResponse:
    """Minimal stand-in for a ``requests.Response``."""

    def __init__(self, payload: Any = None, ok: bool = True) -> None:
        self._payload = payload
        self._ok = ok

    def raise_for_status(self) -> None:
        if not self._ok:
            raise requests.RequestException("HTTP 500")

    def json(self) -> Any:
        return self._payload


def weather_payload(
    description: str = "clear sky",
    temperature: float = 28.0,
    rain: Dict[str, float] | None = None,
) -> Dict[str, Any]:
    return {
        "weather": [{"description": description}],
        "main": {"temp": temperature},
        "rain": rain or {},
    }


def places_payload(
    business_status: str = "OPERATIONAL",
    open_now: bool = True,
    total_ratings: int = 0,
) -> Dict[str, Any]:
    return {
        "result": {
            "place_id": "ChIJx",
            "name": "Test Place",
            "business_status": business_status,
            "current_opening_hours": {"open_now": open_now},
            "user_ratings_total": total_ratings,
        }
    }


def signals(
    weather: Dict[str, Any] | None = None,
    places: Dict[str, Any] | None = None,
    gps: Dict[str, Any] | None = None,
    complaint: Dict[str, Any] | None = None,
    context: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Build a merged signal dict, overlaying defaults with partials."""
    base: Dict[str, Any] = {
        "weather": {
            "rain_duration_hours": 0.0,
            "rain_intensity": "none",
            "temperature_celsius": 28.0,
            "heat_warning": False,
        },
        "places": {
            "is_open": True,
            "closure_flag": False,
            "capacity_issue": False,
            "crowd_level": "low",
        },
        "gps": {
            "gps_deviation_km": 0.0,
            "time_delay_minutes": 0,
            "off_route": False,
            "running_late": False,
        },
        "complaint": {
            "complaint_score": 0.0,
            "keywords_found": [],
            "category": "other",
            "change_request": False,
        },
        "context": {
            "is_outdoor": False,
            "closures_today": 0,
            "hotel_overbooked": False,
            "city_change_requested": False,
        },
    }
    for key, overlay in (
        ("weather", weather),
        ("places", places),
        ("gps", gps),
        ("complaint", complaint),
        ("context", context),
    ):
        if overlay is not None:
            base[key] = {**base[key], **overlay}
    return base


def fired_names(rule_outputs: list) -> set[str]:
    return {entry["name"] for entry in rule_outputs}


def trip(**overrides: Any) -> Dict[str, Any]:
    """Build a coherent mock trip context for detector tests."""
    base: Dict[str, Any] = {
        "location": {"lat": 6.9271, "lon": 79.8612},
        "place": {"name": "Sigiriya Rock Fortress", "place_id": ""},
        "itinerary": {
            "day": "Day 2",
            "activity_name": "Sigiriya climb",
            "time_slot": "09:00-11:00",
            "location": "Sigiriya",
            "scheduled_at": "09:00",
            "actual_at": "09:05",
            "is_outdoor": True,
        },
        "route_waypoints": [{"lat": 6.9271, "lon": 79.8612}],
        "chat_message": "",
        "planner": {
            "closures_today": 0,
            "hotel_overbooked": False,
            "city_change_requested": False,
        },
    }
    base.update(overrides)
    return base


def without_api_keys(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Isolate the environment so no live API call can ever happen."""
    monkeypatch.setattr(dm_utils, "REPO_ROOT", tmp_path)
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_PLACES_API_KEY", raising=False)


STORM_SIGNAL = {
    "rain_duration_hours": 4.0,
    "rain_intensity": "storm",
    "temperature_celsius": 30.0,
    "heat_warning": False,
}
CLOSED_PLACES_SIGNAL = {
    "is_open": False,
    "closure_flag": True,
    "capacity_issue": False,
    "crowd_level": "low",
}
OFF_ROUTE_GPS_SIGNAL = {
    "gps_deviation_km": 6.0,
    "time_delay_minutes": 0,
    "off_route": True,
    "running_late": False,
}
STRONG_COMPLAINT_SIGNAL = {
    "complaint_score": 0.9,
    "keywords_found": ["late", "cancel"],
    "category": "transport",
    "change_request": False,
}



# Weather monitor

def test_weather_signal_clear_sky(monkeypatch: pytest.MonkeyPatch) -> None:
    """Clear sky produces a neutral rain signal without heat warning."""
    monkeypatch.setenv("OPENWEATHER_API_KEY", "k")
    with mock.patch.object(
        weather_mod.requests, "get", return_value=FakeResponse(weather_payload())
    ):
        signal = WeatherMonitor().monitor(6.9271, 79.8612)

    assert signal["rain_intensity"] == "none"
    assert signal["rain_duration_hours"] == 0.0
    assert signal["temperature_celsius"] == 28.0
    assert signal["heat_warning"] is False


def test_weather_signal_light_rain(monkeypatch: pytest.MonkeyPatch) -> None:
    """Light rain maps to the light intensity with a 1h duration heuristic."""
    monkeypatch.setenv("OPENWEATHER_API_KEY", "k")
    payload = weather_payload(description="light rain", rain={"1h": 1.2})
    with mock.patch.object(
        weather_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = WeatherMonitor().monitor(6.9271, 79.8612)

    assert signal["rain_intensity"] == "light"
    assert signal["rain_duration_hours"] == 1.0


def test_weather_signal_storm_triggers_duration(monkeypatch: pytest.MonkeyPatch) -> None:
    """A thunderstorm drives duration over the 3h rule threshold."""
    monkeypatch.setenv("OPENWEATHER_API_KEY", "k")
    payload = weather_payload(
        description="thunderstorm with heavy rain",
        temperature=36.0,
        rain={"3h": 12.0},
    )
    with mock.patch.object(
        weather_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = WeatherMonitor().monitor(6.9271, 79.8612)

    assert signal["rain_intensity"] == "storm"
    assert signal["rain_duration_hours"] == 4.0
    assert signal["heat_warning"] is True


def test_weather_heat_warning_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    """Heat warning flips exactly at the configured 35C threshold."""
    monkeypatch.setenv("OPENWEATHER_API_KEY", "k")
    for temperature, expected in ((34.9, False), (35.0, True)):
        payload = weather_payload(temperature=temperature)
        with mock.patch.object(
            weather_mod.requests, "get", return_value=FakeResponse(payload)
        ):
            signal = WeatherMonitor().monitor(6.9271, 79.8612)
        assert signal["heat_warning"] is expected


def test_weather_api_error_returns_neutral_signal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """HTTP errors degrade gracefully instead of raising."""
    monkeypatch.setenv("OPENWEATHER_API_KEY", "k")
    with mock.patch.object(
        weather_mod.requests, "get", return_value=FakeResponse(ok=False)
    ):
        signal = WeatherMonitor().monitor(6.9271, 79.8612)

    assert signal == {
        "rain_duration_hours": 0.0,
        "rain_intensity": "none",
        "temperature_celsius": 0.0,
        "heat_warning": False,
    }


def test_weather_missing_api_key_skips_request(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Without an API key the monitor returns neutral and never calls out."""
    monkeypatch.setattr(dm_utils, "REPO_ROOT", tmp_path)
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)
    fake_get = mock.Mock()

    with mock.patch.object(weather_mod.requests, "get", fake_get):
        signal = WeatherMonitor().monitor(6.9271, 79.8612)

    assert signal["rain_intensity"] == "none"
    fake_get.assert_not_called()



# Places monitor

def test_places_open_high_crowd(monkeypatch: pytest.MonkeyPatch) -> None:
    """An open, heavily reviewed place reads as high crowd + capacity issue."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    payload = places_payload(total_ratings=2550)

    with mock.patch.object(
        places_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = PlacesMonitor().monitor(place_id="ChIJx")

    assert signal["is_open"] is True
    assert signal["closure_flag"] is False
    assert signal["crowd_level"] == "high"
    assert signal["capacity_issue"] is True


def test_places_closed_temporarily(monkeypatch: pytest.MonkeyPatch) -> None:
    """A temporarily closed place is closed, no capacity issue."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    payload = places_payload(business_status="CLOSED_TEMPORARILY")

    with mock.patch.object(
        places_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = PlacesMonitor().monitor(place_id="ChIJx")

    assert signal["is_open"] is False
    assert signal["closure_flag"] is True
    assert signal["crowd_level"] == "low"
    assert signal["capacity_issue"] is False


def test_places_open_now_false_is_closure(monkeypatch: pytest.MonkeyPatch) -> None:
    """Operational but not currently open still flags a closure."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    payload = places_payload(open_now=False, total_ratings=500)

    with mock.patch.object(
        places_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = PlacesMonitor().monitor(place_id="ChIJx")

    assert signal["is_open"] is False
    assert signal["closure_flag"] is True


def test_places_crowd_levels(monkeypatch: pytest.MonkeyPatch) -> None:
    """Crowd proxy follows the review-volume thresholds."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    for ratings, expected in ((10, "low"), (200, "medium"), (2000, "high")):
        payload = places_payload(total_ratings=ratings)
        with mock.patch.object(
            places_mod.requests, "get", return_value=FakeResponse(payload)
        ):
            signal = PlacesMonitor().monitor(place_id="ChIJx")
        assert signal["crowd_level"] == expected


def test_places_by_name_resolves_then_details(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A free-text name triggers find-place-then-details (two calls)."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    find_response = FakeResponse({"candidates": [{"place_id": "ChIJy"}]})
    detail_response = FakeResponse(
        places_payload(total_ratings=200)
    )

    with mock.patch.object(
        places_mod.requests,
        "get",
        side_effect=[find_response, detail_response],
    ) as fake_get:
        signal = PlacesMonitor().monitor(place_name="Temple of the Tooth")

    assert fake_get.call_count == 2
    assert signal["is_open"] is True
    assert signal["crowd_level"] == "medium"


def test_places_missing_api_key_skips_request(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Without an API key the monitor returns neutral and never calls out."""
    monkeypatch.setattr(dm_utils, "REPO_ROOT", tmp_path)
    monkeypatch.delenv("GOOGLE_PLACES_API_KEY", raising=False)
    fake_get = mock.Mock()

    with mock.patch.object(places_mod.requests, "get", fake_get):
        signal = PlacesMonitor().monitor(place_name="X")

    assert signal["is_open"] is True
    assert signal["closure_flag"] is False
    fake_get.assert_not_called()



# GPS monitor

def test_gps_no_deviation_when_on_route() -> None:
    """Sitting on the planned waypoint yields zero deviation."""
    signal = GpsMonitor().monitor(
        latitude=6.9271,
        longitude=79.8612,
        planned_waypoints=[{"lat": 6.9271, "lon": 79.8612}],
    )

    assert signal["gps_deviation_km"] == 0.0
    assert signal["off_route"] is False


def test_gps_off_route_beyond_threshold() -> None:
    """Deviation beyond 5 km marks the traveller off-route."""
    signal = GpsMonitor().monitor(
        latitude=6.9271,
        longitude=79.8612,
        planned_waypoints=[{"lat": 7.2906, "lon": 80.6337}],
    )

    assert signal["off_route"] is True
    assert signal["gps_deviation_km"] > 5.0


def test_gps_running_late_over_threshold() -> None:
    """A 90 minute delay is flagged as running late."""
    signal = GpsMonitor().monitor(
        latitude=6.9271,
        longitude=79.8612,
        scheduled_at="09:00",
        actual_at="10:30",
    )

    assert signal["time_delay_minutes"] == 90
    assert signal["running_late"] is True


def test_gps_tolerable_delay_not_late() -> None:
    """A 30 minute delay stays under the 60 minute threshold."""
    signal = GpsMonitor().monitor(
        latitude=6.9271,
        longitude=79.8612,
        scheduled_at="09:00",
        actual_at="09:30",
    )

    assert signal["time_delay_minutes"] == 30
    assert signal["running_late"] is False


def test_gps_missing_fix_is_neutral() -> None:
    """No GPS fix degrades to a neutral signal without raising."""
    signal = GpsMonitor().monitor(latitude=None, longitude=None)

    assert signal["gps_deviation_km"] == 0.0
    assert signal["time_delay_minutes"] == 0
    assert signal["off_route"] is False
    assert signal["running_late"] is False
    assert signal["status"] == "no_fix"
    assert signal["deviation_known"] is False
    assert signal["delay_known"] is False


def test_gps_no_waypoints_zero_deviation() -> None:
    """Missing route data does not trigger a false off-route flag."""
    signal = GpsMonitor().monitor(latitude=6.9271, longitude=79.8612)

    assert signal["gps_deviation_km"] == 0.0
    assert signal["off_route"] is False



# Complaint detector

def test_complaint_clean_message_is_neutral() -> None:
    """An innocent message scores zero and falls back to other."""
    signal = ComplaintDetector().monitor("We loved the temple today!")

    assert signal["complaint_score"] == 0.0
    assert signal["keywords_found"] == []
    assert signal["category"] == "other"
    assert signal["change_request"] is False


def test_complaint_attraction_closed() -> None:
    """The museum is closed flags an attraction complaint."""
    signal = ComplaintDetector().monitor("The museum is closed")

    assert signal["keywords_found"] == ["closed"]
    assert signal["complaint_score"] == 0.2
    assert signal["category"] == "attraction"


def test_complaint_transport_late_stuck() -> None:
    """Late + stuck in traffic reads as a transport complaint."""
    signal = ComplaintDetector().monitor("we are late and stuck in traffic")

    assert set(signal["keywords_found"]) == {"late", "stuck"}
    assert signal["complaint_score"] == 0.4
    assert signal["category"] == "transport"


def test_complaint_change_request() -> None:
    """Change phrases raise the change_request flag and score."""
    signal = ComplaintDetector().monitor("let's go elsewhere instead")

    assert signal["change_request"] is True
    assert signal["complaint_score"] == 0.3
    assert signal["category"] == "other"


def test_complaint_score_capped_at_one() -> None:
    """Enough keywords cap the complaint score at 1.0."""
    signal = ComplaintDetector().monitor(
        "closed crowded boring expensive everyone is late and stuck"
    )

    assert signal["complaint_score"] == 1.0


def test_complaint_weather_category_even_without_match() -> None:
    """Category is classified even when no scoring keyword hits."""
    signal = ComplaintDetector().monitor("it is raining and flooded")

    assert signal["category"] == "weather"
    assert signal["complaint_score"] == 0.0


def test_complaint_word_boundary_no_false_positive() -> None:
    """'late' must not match the middle of 'translated'."""
    signal = ComplaintDetector().monitor("please translate this into English")

    assert signal["keywords_found"] == []
    assert signal["complaint_score"] == 0.0


def test_complaint_empty_message_neutral() -> None:
    """An empty message is handled gracefully."""
    signal = ComplaintDetector().monitor()

    assert signal["complaint_score"] == 0.0
    assert signal["keywords_found"] == []
    assert signal["change_request"] is False


# Config
def test_load_config_finds_module_config_yaml() -> None:
    config = dm_utils.load_config("config.yaml")

    assert isinstance(config, dict)
    assert config["weather"]["api_key_env"] == "OPENWEATHER_API_KEY"
    assert config["places"]["api_key_env"] == "GOOGLE_PLACES_API_KEY"


def test_load_config_contains_fusion_weights() -> None:
    config = dm_utils.load_config("config.yaml")

    weights = config["fusion"]["weights"]
    assert weights == {
        "weather": 0.30,
        "places": 0.30,
        "complaint": 0.25,
        "gps": 0.15,
    }
    assert config["fusion"]["confirmation_threshold"] == 0.75


def test_load_config_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        dm_utils.load_config(str(tmp_path / "nope.yaml"))


def test_load_config_non_mapping_root_raises(tmp_path: Path) -> None:
    bad = tmp_path / "bad.yaml"
    bad.write_text("- just\n- a\n- list\n", encoding="utf-8")

    with pytest.raises(ValueError):
        dm_utils.load_config(str(bad))


# Haversine
def test_haversine_zero_distance() -> None:
    assert dm_utils.haversine_distance(6.9271, 79.8612, 6.9271, 79.8612) == 0.0


def test_haversine_one_degree_longitude() -> None:
    distance = dm_utils.haversine_distance(0.0, 0.0, 0.0, 1.0)

    assert distance == pytest.approx(111.195, abs=0.5)


def test_haversine_colombo_to_kandy() -> None:
    distance = dm_utils.haversine_distance(6.9271, 79.8612, 7.2906, 80.6337)

    assert 90.0 <= distance <= 120.0


# Time diff
def test_time_diff_minutes_basic() -> None:
    start = datetime(2026, 10, 8, 9, 0, tzinfo=timezone.utc)
    end = datetime(2026, 10, 8, 10, 30, tzinfo=timezone.utc)

    assert dm_utils.time_diff_minutes(start, end) == 90


def test_time_diff_minutes_string_times() -> None:
    assert dm_utils.time_diff_minutes("09:00", "10:30") == 90


def test_time_diff_minutes_negative_when_reversed() -> None:
    start = datetime(2026, 10, 8, 10, 0, tzinfo=timezone.utc)
    end = datetime(2026, 10, 8, 9, 0, tzinfo=timezone.utc)

    assert dm_utils.time_diff_minutes(start, end) == -60


def test_time_diff_minutes_invalid_string_raises() -> None:
    with pytest.raises(ValueError):
        dm_utils.time_diff_minutes("not-a-time", "10:00")


# Env keys
def test_get_env_api_key_returns_existing_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-key-123")

    assert dm_utils.get_env_api_key("OPENWEATHER_API_KEY") == "test-key-123"


def test_get_env_api_key_missing_returns_empty(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(dm_utils, "REPO_ROOT", tmp_path)
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)

    assert dm_utils.get_env_api_key("OPENWEATHER_API_KEY") == ""


def test_get_env_api_key_reads_repo_dotenv(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    pytest.importorskip("dotenv")
    (tmp_path / ".env").write_text(
        "OPENWEATHER_API_KEY=from-dotenv-file\n", encoding="utf-8"
    )
    monkeypatch.setattr(dm_utils, "REPO_ROOT", tmp_path)
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)

    assert dm_utils.get_env_api_key("OPENWEATHER_API_KEY") == "from-dotenv-file"


def test_no_new_env_variables_introduced() -> None:
    config = dm_utils.load_config("config.yaml")

    assert config["weather"]["api_key_env"] == "OPENWEATHER_API_KEY"
    assert config["places"]["api_key_env"] == "GOOGLE_PLACES_API_KEY"
    assert "api_key" not in config["weather"]
    assert "api_key" not in config["places"]


# Log formatting
def test_format_disruption_log_contains_key_fields() -> None:
    disruption = make_disruption()
    line = dm_utils.format_disruption_log(disruption)

    assert "d-001" in line
    assert "step" in line
    assert "weather" in line
    assert "conf=0.82" in line
    assert "Heavy rain expected" in line


def test_format_disruption_log_tolerates_reason_object() -> None:
    reason = DisruptionReason(
        short="Closed",
        description="Attraction closed",
        details="Places API reported opening_status",
    )
    line = dm_utils.format_disruption_log(
        {"disruption_id": "d-9", "reason": reason, "confidence": 1.0}
    )

    assert "d-9" in line
    assert "Closed" in line


# Schemas
def test_affected_element_schema() -> None:
    element = AffectedElement(
        activity_name="Temple of the Tooth",
        time_slot="14:00-15:30",
        day="Day 3",
        location="Kandy",
    )

    assert element.activity_name == "Temple of the Tooth"
    assert element.location == "Kandy"


def test_disruption_schema_roundtrip() -> None:
    disruption = Disruption.model_validate(make_disruption())

    assert disruption.severity in dm_models.SEVERITIES
    assert disruption.source in dm_models.SOURCES
    assert disruption.category in dm_models.CATEGORIES
    assert disruption.confidence == pytest.approx(0.82)

    dumped = disruption.model_dump()
    assert dumped["affected_element"]["day"] == "Day 2"
    assert dumped["reason"]["short"] == "Heavy rain expected"


def test_disruption_confidence_out_of_range_rejected() -> None:
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Disruption.model_validate(make_disruption(confidence=1.5))

    with pytest.raises(ValidationError):
        Disruption.model_validate(make_disruption(confidence=-0.1))


def test_disruption_missing_field_rejected() -> None:
    from pydantic import ValidationError

    payload = make_disruption()
    del payload["affected_element"]

    with pytest.raises(ValidationError):
        Disruption.model_validate(payload)


def test_disruption_batch_schema() -> None:
    disruption = Disruption.model_validate(make_disruption())
    batch = DisruptionBatch(
        disruptions=[disruption],
        detected_at=datetime(2026, 10, 8, 9, 5, tzinfo=timezone.utc),
    )

    assert len(batch.disruptions) == 1
    assert batch.detected_at.year == 2026


def test_severity_vocabulary_matches_contract() -> None:
    assert dm_models.SEVERITIES == ("step", "day", "plan")
    assert dm_models.SOURCES == ("weather", "places", "complaint", "gps")
    assert dm_models.CATEGORIES == (
        "weather",
        "attraction",
        "transport",
        "user_report",
    )


def test_schemas_live_in_app_schemas_per_project_structure() -> None:
    assert dm_models.Disruption is Disruption
    assert dm_models.AffectedElement is AffectedElement
    assert dm_models.SOURCES == ("weather", "places", "complaint", "gps")


def test_no_module_local_models_package_exists() -> None:
    import importlib

    with pytest.raises(ModuleNotFoundError):
        importlib.import_module(
            "app.replanning.disruption_detection.models"
        )



# 11. Trigger rules



def test_rules_count_and_names() -> None:
    """The module ships the eight documented rules."""
    assert len(RULES) == 8
    assert {rule.name for rule in RULES} == {
        "rain_3h_outdoor",
        "attraction_closed",
        "multi_closure",
        "gps_off_route",
        "time_delay_major",
        "complaint_detected",
        "change_request_detected",
        "city_change_required",
    }


def test_rules_have_valid_metadata() -> None:
    """Every rule carries valid severity, source and category."""
    valid_sources = {"weather", "places", "gps", "complaint"}
    valid_categories = {
        "weather",
        "attraction",
        "transport",
        "user_report",
    }

    for rule in RULES:
        assert rule.severity in {"step", "day", "plan"}
        assert rule.source in valid_sources
        assert rule.category in valid_categories or callable(rule.category)
        assert callable(rule.condition)
        assert callable(rule.describe)


def test_rule_thresholds_come_from_config() -> None:
    """Rule thresholds mirror config.yaml values."""
    config = dm_utils.load_config("config.yaml")

    assert rules_mod.RAIN_THRESHOLD_HOURS == config["weather"]["rain_threshold_hours"]
    assert rules_mod.GPS_DEVIATION_THRESHOLD_KM == config["gps"]["deviation_threshold_km"]
    assert rules_mod.DELAY_THRESHOLD_MINUTES == config["gps"]["delay_threshold_minutes"]


def test_rain_3h_outdoor_fires() -> None:
    """Over-3h rain on an outdoor activity fires the weather rule."""
    fired = apply_rules(
        signals(
            weather={"rain_duration_hours": 4.0},
            context={"is_outdoor": True},
        )
    )

    assert "rain_3h_outdoor" in fired_names(fired)
    assert next(r for r in fired if r["name"] == "rain_3h_outdoor")["severity"] == "step"


def test_rain_indoor_does_not_fire() -> None:
    """Rain alone does not fire unless the activity is outdoor."""
    fired = apply_rules(
        signals(
            weather={"rain_duration_hours": 4.0},
            context={"is_outdoor": False},
        )
    )

    assert "rain_3h_outdoor" not in fired_names(fired)


def test_rain_at_threshold_does_not_fire() -> None:
    """Duration equal to the threshold is not a trigger."""
    fired = apply_rules(
        signals(
            weather={"rain_duration_hours": 3.0},
            context={"is_outdoor": True},
        )
    )

    assert "rain_3h_outdoor" not in fired_names(fired)


def test_attraction_closed_fires() -> None:
    """A closed attraction fires the step-level closure rule."""
    fired = apply_rules(signals(places={"is_open": False}))

    assert "attraction_closed" in fired_names(fired)


def test_multi_closure_fires_day() -> None:
    """Two closures today escalate to day severity."""
    fired = apply_rules(
        signals(context={"closures_today": 2})
    )

    assert "multi_closure" in fired_names(fired)
    assert next(r for r in fired if r["name"] == "multi_closure")["severity"] == "day"


def test_gps_off_route_fires_over_threshold() -> None:
    """Deviation beyond 5 km fires; exactly 5 km does not."""
    assert "gps_off_route" in fired_names(
        apply_rules(signals(gps={"gps_deviation_km": 5.5}))
    )
    assert "gps_off_route" not in fired_names(
        apply_rules(signals(gps={"gps_deviation_km": 5.0}))
    )


def test_time_delay_major_fires_over_threshold() -> None:
    """Delay beyond 60 minutes fires; exactly 60 does not."""
    assert "time_delay_major" in fired_names(
        apply_rules(signals(gps={"time_delay_minutes": 61}))
    )
    assert "time_delay_major" not in fired_names(
        apply_rules(signals(gps={"time_delay_minutes": 60}))
    )


def test_complaint_detected_fires_over_threshold() -> None:
    """Complaint score beyond 0.7 fires; exactly 0.7 does not."""
    assert "complaint_detected" in fired_names(
        apply_rules(signals(complaint={"complaint_score": 0.71}))
    )
    assert "complaint_detected" not in fired_names(
        apply_rules(signals(complaint={"complaint_score": 0.7}))
    )


def test_change_request_fires_day() -> None:
    """A chat change request fires the day-level rule."""
    fired = apply_rules(
        signals(complaint={"change_request": True})
    )

    assert "change_request_detected" in fired_names(fired)
    assert next(r for r in fired if r["name"] == "change_request_detected")["severity"] == "day"


def test_city_change_required_fires_plan() -> None:
    """Hotel overbooking or a city change request fires the plan rule."""
    hotel_fired = apply_rules(signals(context={"hotel_overbooked": True}))
    city_fired = apply_rules(signals(context={"city_change_requested": True}))

    assert "city_change_required" in fired_names(hotel_fired)
    assert "city_change_required" in fired_names(city_fired)
    plan_rule = next(
        r for r in hotel_fired if r["name"] == "city_change_required"
    )
    assert plan_rule["severity"] == "plan"


def test_clean_signals_fire_nothing() -> None:
    """A happy-path trip fires no rules at all."""
    fired = apply_rules(signals())

    assert fired == []


def test_apply_rules_output_shape() -> None:
    """Fired entries carry name/severity/source/category/reason."""
    fired = apply_rules(signals(places={"is_open": False}))
    entry = fired[0]

    assert set(entry) == {"name", "severity", "source", "category", "reason"}
    assert set(entry["reason"]) == {"short", "description", "details"}


def test_complaint_rule_category_mapping() -> None:
    """Complaint 'other' maps to user_report; real categories pass through."""
    other = apply_rules(
        signals(complaint={"complaint_score": 0.8, "category": "other"})
    )
    transport = apply_rules(
        signals(complaint={"complaint_score": 0.8, "category": "transport"})
    )

    assert next(r for r in other if r["name"] == "complaint_detected")["category"] == "user_report"
    assert next(r for r in transport if r["name"] == "complaint_detected")["category"] == "transport"


def test_get_rule_by_name() -> None:
    """Rules are retrievable by name; unknown names return None."""
    assert get_rule("rain_3h_outdoor") is not None
    assert get_rule("does_not_exist") is None



# Severity classifier



def test_classifier_plan_wins() -> None:
    """plan beats day and step."""
    result = classify_severity(
        [
            {"severity": "step"},
            {"severity": "day"},
            {"severity": "plan"},
        ]
    )

    assert result == "plan"


def test_classifier_day_wins_over_step() -> None:
    """day beats step when no plan is present."""
    result = classify_severity([{"severity": "step"}, {"severity": "day"}])

    assert result == "day"


def test_classifier_step_alone() -> None:
    """A single step rule classifies as step."""
    assert classify_severity([{"severity": "step"}]) == "step"


def test_classifier_empty_is_none() -> None:
    """No triggered rules classify as none."""
    assert classify_severity([]) == "none"


def test_classifier_ignores_unknown_severity() -> None:
    """Rules with unrecognised severity do not break classification."""
    assert classify_severity([{"severity": "banana"}]) == "none"
    assert classify_severity([{"severity": "banana"}, {"severity": "day"}]) == "day"


def test_classifier_severity_order() -> None:
    """Severity order and numeric rank match the documented hierarchy."""
    assert SEVERITY_ORDER == ("none", "step", "day", "plan")
    assert severity_rank("step") < severity_rank("day") < severity_rank("plan")
    assert severity_rank("unknown") == severity_rank("none")



# Fusion

def test_fusion_weights_come_from_config() -> None:
    """Weights and confirmation threshold come from config.yaml."""
    engine = FusionEngine()

    assert engine.weights == {
        "weather": 0.30,
        "places": 0.30,
        "complaint": 0.25,
        "gps": 0.15,
    }
    assert engine.confirmation_threshold == 0.75


def test_fusion_clean_signals_zero_and_confirmation() -> None:
    """Happy-path signals fuse to zero and still need confirmation-free no-op."""
    result = fuse(signals())

    assert result["score"] == 0.0
    assert result["contributing_sources"] == []
    assert result["requires_confirmation"] is True


def test_fusion_weather_storm_alone() -> None:
    """A full storm alone contributes its 0.30 weight."""
    result = fuse(
        signals(weather={"rain_intensity": "storm", "rain_duration_hours": 4.0})
    )

    assert result["score"] == 0.30
    assert result["contributing_sources"] == ["weather"]
    assert result["requires_confirmation"] is True


def test_fusion_all_sources_strong() -> None:
    """Fully disrupted signals fuse to the maximum score."""
    result = fuse(
        signals(
            weather={"rain_intensity": "storm", "rain_duration_hours": 4.0},
            places={"is_open": False},
            complaint={"complaint_score": 1.0},
            gps={"gps_deviation_km": 6.0},
        )
    )

    assert result["score"] == 1.0
    assert result["contributing_sources"] == [
        "weather",
        "places",
        "complaint",
        "gps",
    ]
    assert result["requires_confirmation"] is False


def test_fusion_confirmation_off_at_threshold() -> None:
    """Score equal to the threshold does not require confirmation."""
    result = fuse(
        signals(
            weather={"rain_intensity": "storm", "rain_duration_hours": 4.0},
            places={"is_open": False},
            complaint={"complaint_score": 0.6},
        )
    )

    assert result["score"] == 0.75
    assert result["requires_confirmation"] is False


def test_fusion_confirmation_below_threshold() -> None:
    """A score just below the threshold does require confirmation."""
    result = fuse(
        signals(
            weather={"rain_intensity": "storm", "rain_duration_hours": 4.0},
            places={"is_open": False},
            complaint={"complaint_score": 0.5},
        )
    )

    assert result["score"] == 0.725
    assert result["requires_confirmation"] is True


def test_fusion_complaint_alone_weighted() -> None:
    """A complaint alone contributes 0.25 * complaint_score."""
    result = fuse(signals(complaint={"complaint_score": 0.8}))

    assert result["score"] == 0.20
    assert result["contributing_sources"] == ["complaint"]


def test_fusion_gps_deviation_contribution() -> None:
    """Deviation beyond the 5 km mark saturates the GPS contribution."""
    result = fuse(signals(gps={"gps_deviation_km": 6.0}))

    assert result["score"] == 0.15
    assert result["contributing_sources"] == ["gps"]


def test_fusion_heat_warning_raises_weather_score() -> None:
    """Heat warning floors the weather contributor at 0.5."""
    result = fuse(
        signals(
            weather={
                "rain_intensity": "none",
                "rain_duration_hours": 0.0,
                "heat_warning": True,
            }
        )
    )

    assert result["score"] == 0.15
    assert result["contributing_sources"] == ["weather"]


def test_fusion_crowd_medium_contribution() -> None:
    """A medium crowd level contributes the medium places probe."""
    result = fuse(
        signals(places={"is_open": True, "crowd_level": "medium"})
    )

    assert result["score"] == 0.09
    assert result["contributing_sources"] == ["places"]


def test_fusion_missing_section_is_tolerated() -> None:
    """A missing source section simply contributes zero."""
    merged = signals()
    del merged["complaint"]

    result = fuse(merged)

    assert result["score"] == 0.0
    assert "complaint" not in result["contributing_sources"]


def test_fusion_values_are_clamped() -> None:
    """Out-of-range raw values clamp to the [0,1] score range."""
    result = fuse(
        signals(
            complaint={"complaint_score": 5.0},
            gps={"gps_deviation_km": 1_000_000.0},
        )
    )

    assert result["score"] == 0.40
    assert result["requires_confirmation"] is True


# ---------------------------------------------------------------------------
# 14. Detector
# ---------------------------------------------------------------------------


def test_detector_initialises_all_components() -> None:
    """The detector wires up every monitor and the fusion engine."""
    detector = DisruptionDetector()

    assert detector.weather_monitor is not None
    assert detector.places_monitor is not None
    assert detector.gps_monitor is not None
    assert detector.complaint_detector is not None
    assert detector.fusion_engine is not None


def test_check_source_weather_dispatches() -> None:
    """check_source routes to the weather monitor with location coords."""
    detector = DisruptionDetector()
    with mock.patch.object(
        detector.weather_monitor, "monitor", return_value=STORM_SIGNAL
    ) as mocked:
        signal = detector.check_source("weather", trip())

    mocked.assert_called_once_with(6.9271, 79.8612)
    assert signal == STORM_SIGNAL


def test_check_source_complaint_handles_missing_message(monkeypatch, tmp_path) -> None:
    """A missing chat message yields the neutral complaint signal."""
    without_api_keys(monkeypatch, tmp_path)
    signal = DisruptionDetector().check_source("complaint", trip())

    assert signal["complaint_score"] == 0.0
    assert signal["change_request"] is False


def test_check_source_unknown_returns_empty() -> None:
    """Unknown sources degrade to an empty signal instead of raising."""
    detector = DisruptionDetector()

    assert detector.check_source("telepathy", trip()) == {}


def test_detect_clean_trip_returns_empty(monkeypatch, tmp_path) -> None:
    """A happy-path trip results in zero disruptions."""
    without_api_keys(monkeypatch, tmp_path)

    result = DisruptionDetector().detect(trip())

    assert result == []


def test_detect_full_disruption_set(caplog) -> None:
    """All four sources firing produce one disruption per rule."""
    caplog.set_level(logging.INFO)
    detector = DisruptionDetector()
    with (
        mock.patch.object(
            detector.weather_monitor, "monitor", return_value=STORM_SIGNAL
        ),
        mock.patch.object(
            detector.places_monitor,
            "monitor",
            return_value=CLOSED_PLACES_SIGNAL,
        ),
        mock.patch.object(
            detector.gps_monitor, "monitor", return_value=OFF_ROUTE_GPS_SIGNAL
        ),
        mock.patch.object(
            detector.complaint_detector,
            "monitor",
            return_value=STRONG_COMPLAINT_SIGNAL,
        ),
    ):
        result = detector.detect(trip())

    assert len(result) == 4
    assert {disruption.source for disruption in result} == {
        "weather",
        "places",
        "gps",
        "complaint",
    }
    assert {disruption.severity for disruption in result} == {"step"}
    assert len({disruption.disruption_id for disruption in result}) == 4

    for disruption in result:
        assert 0.0 <= disruption.confidence <= 1.0
        assert disruption.requires_confirmation is False
        assert disruption.detected_at.tzinfo is not None
        assert disruption.reason.short
        assert disruption.reason.description
        assert disruption.reason.details

    assert any("Disruption" in record.message for record in caplog.records)


def test_detect_affected_element_from_context() -> None:
    """Disruption payloads reflect the trip itinerary fields."""
    detector = DisruptionDetector()
    with mock.patch.object(
        detector.weather_monitor, "monitor", return_value=STORM_SIGNAL
    ):
        result = detector.detect(trip())

    affected = result[0].affected_element
    assert affected.activity_name == "Sigiriya climb"
    assert affected.time_slot == "09:00-11:00"
    assert affected.day == "Day 2"
    assert affected.location == "Sigiriya"


def test_detect_and_fuse_strong_signals_no_confirmation() -> None:
    """High fused score clears the confirmation requirement."""
    detector = DisruptionDetector()
    with (
        mock.patch.object(
            detector.weather_monitor, "monitor", return_value=STORM_SIGNAL
        ),
        mock.patch.object(
            detector.places_monitor,
            "monitor",
            return_value=CLOSED_PLACES_SIGNAL,
        ),
        mock.patch.object(
            detector.gps_monitor, "monitor", return_value=OFF_ROUTE_GPS_SIGNAL
        ),
        mock.patch.object(
            detector.complaint_detector,
            "monitor",
            return_value=STRONG_COMPLAINT_SIGNAL,
        ),
    ):
        result = detector.detect_and_fuse(trip())

    assert len(result) == 4
    assert all(
        disruption.requires_confirmation is False for disruption in result
    )


def test_detect_and_fuse_weak_signals_require_confirmation() -> None:
    """Low fused score sets requires_confirmation on every disruption."""
    detector = DisruptionDetector()
    weak_complaint = {
        "complaint_score": 0.3,
        "keywords_found": ["instead"],
        "category": "other",
        "change_request": True,
    }
    with (
        mock.patch.object(
            detector.weather_monitor,
            "monitor",
            return_value={
                "rain_duration_hours": 0.0,
                "rain_intensity": "none",
                "temperature_celsius": 30.0,
                "heat_warning": False,
            },
        ),
        mock.patch.object(
            detector.places_monitor,
            "monitor",
            return_value={
                "is_open": True,
                "closure_flag": False,
                "capacity_issue": False,
                "crowd_level": "low",
            },
        ),
        mock.patch.object(
            detector.gps_monitor,
            "monitor",
            return_value={
                "gps_deviation_km": 0.0,
                "time_delay_minutes": 0,
                "off_route": False,
                "running_late": False,
            },
        ),
        mock.patch.object(
            detector.complaint_detector, "monitor", return_value=weak_complaint
        ),
    ):
        result = detector.detect_and_fuse(trip())

    assert len(result) == 1
    assert result[0].severity == "day"
    assert result[0].source == "complaint"
    assert result[0].requires_confirmation is True


def test_detect_confidence_uses_source_floor() -> None:
    """A fired rule's confidence never drops below the 0.5 floor."""
    detector = DisruptionDetector()
    weak_complaint = {
        "complaint_score": 0.3,
        "keywords_found": ["instead"],
        "category": "other",
        "change_request": True,
    }
    with mock.patch.object(
        detector.complaint_detector, "monitor", return_value=weak_complaint
    ):
        weak_result = detector.detect(trip())

    with mock.patch.object(
        detector.weather_monitor, "monitor", return_value=STORM_SIGNAL
    ):
        strong_result = detector.detect(trip())

    change_rule = next(
        d for d in weak_result if d.source == "complaint"
    )
    rain_rule = next(d for d in strong_result if d.source == "weather")

    assert change_rule.confidence == 0.5
    assert rain_rule.confidence == 1.0


def test_detector_graceful_without_api_keys(
    monkeypatch, tmp_path
) -> None:
    """Local signals still trigger detection when API keys are absent."""
    without_api_keys(monkeypatch, tmp_path)

    context = trip(
        route_waypoints=[{"lat": 7.2906, "lon": 80.6337}],
        chat_message=(
            "we are late and stuck the place is closed and crowded "
            "cancel everything"
        ),
    )
    result = DisruptionDetector().detect_and_fuse(context)

    assert len(result) >= 2
    assert {disruption.source for disruption in result} == {"gps", "complaint"}
    assert all(disruption.requires_confirmation is True for disruption in result)


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    sys.exit(pytest.main([__file__, "-v"]))


def test_places_open_now_missing_is_unknown_not_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing open_now yields unknown (is_open=True, no closure)."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    payload = {"result": {
        "place_id": "ChIJx", "name": "Test Place",
        "business_status": "OPERATIONAL",
        "current_opening_hours": {},  # no open_now
        "user_ratings_total": 10,
    }}
    with mock.patch.object(
        places_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = PlacesMonitor().monitor(place_id="ChIJx")

    assert signal["is_open"] is True
    assert signal["open_status"] == "unknown"
    assert signal["closure_flag"] is False


def test_places_open_now_explicit_false_is_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An explicit open_now=False is a definite closure."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    payload = places_payload(open_now=False, total_ratings=500)
    with mock.patch.object(
        places_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = PlacesMonitor().monitor(place_id="ChIJx")

    assert signal["is_open"] is False
    assert signal["open_status"] == "closed"
    assert signal["closure_flag"] is True


def test_places_time_slot_closed_via_regular_hours(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A slot outside regular opening hours is closed."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    payload = {"result": {
        "place_id": "ChIJx", "name": "Test Place",
        "business_status": "OPERATIONAL",
        "regular_opening_hours": {
            "periods": [{"open": {"time": "0900"},
                         "close": {"time": "1700"}}]
        },
        "user_ratings_total": 10,
    }}
    with mock.patch.object(
        places_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = PlacesMonitor().monitor(place_id="ChIJx",
                                         time_slot="18:00-19:00")

    assert signal["is_open"] is False
    assert signal["open_status"] == "closed"
    assert signal["closure_flag"] is True


def test_places_time_slot_open_via_regular_hours(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A slot inside regular opening hours is open."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    payload = {"result": {
        "place_id": "ChIJx", "name": "Test Place",
        "business_status": "OPERATIONAL",
        "regular_opening_hours": {
            "periods": [{"open": {"time": "0900"},
                         "close": {"time": "1700"}}]
        },
        "user_ratings_total": 10,
    }}
    with mock.patch.object(
        places_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = PlacesMonitor().monitor(place_id="ChIJx",
                                         time_slot="09:00-11:00")

    assert signal["is_open"] is True
    assert signal["open_status"] == "open"
    assert signal["closure_flag"] is False


def test_places_crowd_thresholds_from_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Crowd thresholds are read from config, not hardcoded."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    cfg = {"places": {"crowd_high_min": 100, "crowd_medium_min": 10}}
    payload = places_payload(total_ratings=150)
    with mock.patch.object(
        places_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = PlacesMonitor(config=cfg).monitor(place_id="ChIJx")

    assert signal["crowd_level"] == "high"


def test_places_find_prefers_exact_name_match(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exact normalized name match is preferred over candidates[0]."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    find_response = FakeResponse({"candidates": [
        {"place_id": "WRONG", "name": "Other Place"},
        {"place_id": "RIGHT", "name": "Temple of the Tooth"},
    ]})
    detail_response = FakeResponse(places_payload(total_ratings=200))
    with mock.patch.object(
        places_mod.requests, "get",
        side_effect=[find_response, detail_response],
    ) as fake_get:
        signal = PlacesMonitor().monitor(
            place_name="Temple of the Tooth", time_slot="09:00-11:00"
        )

    # second call (details) should use the exact-matched place_id
    details_call_params = fake_get.call_args_list[1].kwargs["params"]
    assert details_call_params["place_id"] == "RIGHT"
    assert signal["is_open"] is True    


# Places monitor — P1 reliability

def test_places_retry_on_transient_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    """First GET fails; retry succeeds and returns a valid signal."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    calls = {"n": 0}

    def fake_get(url, params=None, timeout=None):
        calls["n"] += 1
        if calls["n"] == 1:
            raise requests.RequestException("transient")
        return FakeResponse(places_payload(total_ratings=200))

    with mock.patch.object(places_mod.requests, "get", fake_get):
        signal = PlacesMonitor().monitor(place_id="ChIJx")

    assert calls["n"] == 2
    assert signal["crowd_level"] == "medium"


def test_places_cache_hit_avoids_second_request(monkeypatch: pytest.MonkeyPatch) -> None:
    """Two calls with the same place_id hit the cache; only one HTTP call."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    calls = {"n": 0}

    def fake_get(url, params=None, timeout=None):
        calls["n"] += 1
        return FakeResponse(places_payload(total_ratings=200))

    with mock.patch.object(places_mod.requests, "get", fake_get):
        monitor = PlacesMonitor()
        monitor.monitor(place_id="ChIJx")
        monitor.monitor(place_id="ChIJx")

    assert calls["n"] == 1


def test_places_missing_key_single_warning(monkeypatch, caplog, tmp_path) -> None:
    """Missing key logs a single warning and returns neutral."""
    import logging
    monkeypatch.setattr(dm_utils, "REPO_ROOT", tmp_path)
    monkeypatch.delenv("GOOGLE_PLACES_API_KEY", raising=False)
    caplog.set_level(logging.WARNING)
    signal = PlacesMonitor().monitor(place_name="X")
    assert signal["open_status"] == "unknown"
    warnings = [
        r for r in caplog.records
        if r.levelno == logging.WARNING and "GOOGLE_PLACES_API_KEY" in r.message
    ]
    assert len(warnings) == 1


def test_places_weekday_open_at_slot(monkeypatch) -> None:
    """Regular hours evaluated for a weekday + slot returns open."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    payload = {"result": {
        "place_id": "ChIJx", "name": "Temple",
        "business_status": "OPERATIONAL",
        "regular_opening_hours": {
            "periods": [
                {"open": {"day": 1, "time": "0900"},
                 "close": {"day": 1, "time": "1700"}}
            ]
        },
        "user_ratings_total": 100,
    }}
    with mock.patch.object(
        places_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = PlacesMonitor().monitor(
            place_id="ChIJx", time_slot="10:00-11:00", day="monday"
        )
    assert signal["is_open"] is True
    assert signal["open_status"] == "open"


def test_places_weekday_slot_closed(monkeypatch) -> None:
    """A slot on a non-opening weekday is closed."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    payload = {"result": {
        "place_id": "ChIJx", "name": "Temple",
        "business_status": "OPERATIONAL",
        "regular_opening_hours": {
            "periods": [
                {"open": {"day": 1, "time": "0900"},
                 "close": {"day": 1, "time": "1700"}}
            ]
        },
        "user_ratings_total": 100,
    }}
    with mock.patch.object(
        places_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = PlacesMonitor().monitor(
            place_id="ChIJx", time_slot="10:00-11:00", day="tuesday"
        )
    assert signal["is_open"] is False
    assert signal["open_status"] == "closed"


def test_places_rating_and_price_level_in_signal(monkeypatch) -> None:
    """rating and price_level are surfaced (additive signal keys)."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    payload = {"result": {
        "place_id": "ChIJx", "name": "Test Place",
        "business_status": "OPERATIONAL",
        "current_opening_hours": {"open_now": True},
        "user_ratings_total": 200,
        "rating": 4.6,
        "price_level": 2,
    }}
    with mock.patch.object(
        places_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        signal = PlacesMonitor().monitor(place_id="ChIJx")
    assert signal["rating"] == 4.6
    assert signal["price_level"] == 2


def test_places_name_mismatch_flagged(monkeypatch) -> None:
    """A resolved name far from the requested name flags name_mismatch."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    find_response = FakeResponse({"candidates": [
        {"place_id": "WRONG", "name": "Completely Different Place"}
    ]})
    detail_response = FakeResponse({"result": {
        "place_id": "WRONG", "name": "Completely Different Place",
        "business_status": "OPERATIONAL",
        "current_opening_hours": {"open_now": True},
        "user_ratings_total": 10,
    }})
    with mock.patch.object(
        places_mod.requests, "get",
        side_effect=[find_response, detail_response],
    ):
        signal = PlacesMonitor().monitor(place_name="Temple of the Tooth")
    assert signal["name_mismatch"] is True


def test_places_counters_track_requests_and_cache_hits(monkeypatch):
    """Counters record requests and cache hits across calls."""
    monkeypatch.setenv("GOOGLE_PLACES_API_KEY", "k")
    monitor = PlacesMonitor()
    payload = places_payload(total_ratings=200)
    with mock.patch.object(
        places_mod.requests, "get", return_value=FakeResponse(payload)
    ):
        monitor.monitor(place_id="ChIJx")
        monitor.monitor(place_id="ChIJx")  # cache hit

    assert monitor.stats["requests"] == 1
    assert monitor.stats["cache_hits"] == 1  


def test_gps_segment_deviation_between_sparse_waypoints() -> None:
    signal = GpsMonitor().monitor(
        latitude=7.11,
        longitude=80.25,
        planned_waypoints=[
            {"lat": 6.9271, "lon": 79.8612},
            {"lat": 7.2906, "lon": 80.6337},
        ],
    )
    assert signal["off_route"] is False
    assert signal["gps_deviation_km"] < 5.0
    assert signal["deviation_known"] is True


def test_gps_invalid_coordinates_is_no_fix() -> None:
    signal = GpsMonitor().monitor(latitude=999, longitude=999)
    assert signal["status"] == "no_fix"
    assert signal["off_route"] is False
    assert signal["deviation_known"] is False


def test_gps_waypoint_validation_skips_malformed() -> None:
    signal = GpsMonitor().monitor(
        latitude=6.9271,
        longitude=79.8612,
        planned_waypoints=[
            {"lat": "bad", "lon": 79.8612},
            {"lat": 6.9271, "lon": 79.8612},
        ],
    )
    assert signal["off_route"] is False
    assert signal["status"] == "degraded"


def test_gps_tz_aware_delay_no_phantom() -> None:
    signal = GpsMonitor().monitor(
        latitude=6.9271,
        longitude=79.8612,
        scheduled_at="2026-10-08 09:00",
        actual_at="2026-10-08 10:30",
        tz_offset_minutes=330,
    )
    assert signal["time_delay_minutes"] == 90
    assert signal["delay_known"] is True
    assert signal["running_late"] is True


def test_gps_parse_error_sets_delay_unknown() -> None:
    signal = GpsMonitor().monitor(
        latitude=6.9271,
        longitude=79.8612,
        scheduled_at="not-a-time",
        actual_at="10:30",
    )
    assert signal["time_delay_minutes"] == 0
    assert signal["delay_known"] is False
    assert signal["status"] == "degraded"


def test_gps_accuracy_too_low_distrusts_deviation() -> None:
    signal = GpsMonitor().monitor(
        latitude=7.2906,
        longitude=80.6337,
        planned_waypoints=[{"lat": 6.9271, "lon": 79.8612}],
        accuracy_m=500,
    )
    assert signal["status"] == "degraded"
    assert signal["deviation_known"] is False


def test_gps_accuracy_good_trusts_deviation() -> None:
    signal = GpsMonitor().monitor(
        latitude=6.9271,
        longitude=79.8612,
        planned_waypoints=[{"lat": 6.9271, "lon": 79.8612}],
        accuracy_m=20,
    )
    assert signal["status"] == "ok"
    assert signal["deviation_known"] is True



def test_gps_counters_track_off_route_and_late() -> None:
    """Counters increment for off-route and late hits."""
    monitor = GpsMonitor()
    monitor.monitor(
        latitude=6.9271,
        longitude=79.8612,
        planned_waypoints=[{"lat": 7.2906, "lon": 80.6337}],
        scheduled_at="09:00",
        actual_at="10:30",
    )
    assert monitor.stats["off_route_hits"] == 1
    assert monitor.stats["late_hits"] == 1


def test_gps_counters_track_fix_missing() -> None:
    """Counters increment when no fix is provided."""
    monitor = GpsMonitor()
    monitor.monitor(latitude=None, longitude=None)
    assert monitor.stats["fix_missing"] == 1


def test_gps_counters_track_parse_errors() -> None:
    """Counters increment on malformed time input."""
    monitor = GpsMonitor()
    monitor.monitor(
        latitude=6.9271,
        longitude=79.8612,
        scheduled_at="not-a-time",
        actual_at="10:30",
    )
    assert monitor.stats["parse_errors"] == 1
    assert monitor.stats["degraded"] == 1


def test_gps_missing_fix_single_debug_log(caplog) -> None:
    """Missing fix logs at DEBUG, not a second WARNING."""
    import logging
    caplog.set_level(logging.WARNING)
    monitor = GpsMonitor()
    monitor.monitor(latitude=None, longitude=None)
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    # No WARNING should mention "no fix available" anymore.
    assert not any("no fix available" in r.message for r in warnings)    




def test_gps_route_progress_and_remaining() -> None:
    """Midpoint between two waypoints is ~50% progress."""
    signal = GpsMonitor().monitor(
        latitude=7.11,
        longitude=80.25,
        planned_waypoints=[
            {"lat": 6.9271, "lon": 79.8612},
            {"lat": 7.2906, "lon": 80.6337},
        ],
    )
    assert 40.0 <= signal["progress_pct"] <= 60.0
    assert signal["remaining_km"] > 0.0


def test_gps_mode_aware_threshold_walking() -> None:
    """Walking mode uses a tighter deviation threshold."""
    signal = GpsMonitor().monitor(
        latitude=6.94,
        longitude=79.88,
        planned_waypoints=[{"lat": 6.9271, "lon": 79.8612}],
        mode="walking",
    )
    # ~2.5 km away: off-route for walking (1 km) though on-route for car (5 km)
    assert signal["off_route"] is True
    assert signal["deviation_threshold_km"] == 1.0


def test_gps_mode_aware_threshold_car() -> None:
    """Car mode keeps the default 5 km threshold."""
    signal = GpsMonitor().monitor(
        latitude=6.94,
        longitude=79.88,
        planned_waypoints=[{"lat": 6.9271, "lon": 79.8612}],
        mode="car",
    )
    assert signal["off_route"] is False
    assert signal["deviation_threshold_km"] == 5.0


def test_gps_speed_recorded() -> None:
    """Speed input is passed through to the signal."""
    signal = GpsMonitor().monitor(
        latitude=6.9271, longitude=79.8612, speed_kmh=42.567
    )
    assert signal["speed_kmh"] == 42.6


def test_gps_stale_fix_flagged() -> None:
    """An old fix timestamp marks stale_fix and degraded status."""
    signal = GpsMonitor().monitor(
        latitude=6.9271,
        longitude=79.8612,
        fix_timestamp="2020-01-01T00:00:00+00:00",
    )
    assert signal["stale_fix"] is True
    assert signal["status"] == "degraded"


def test_gps_fresh_fix_not_stale() -> None:
    """A fresh fix timestamp is not stale."""
    now = datetime.now(timezone.utc).isoformat()
    signal = GpsMonitor().monitor(
        latitude=6.9271, longitude=79.8612, fix_timestamp=now
    )
    assert signal["stale_fix"] is False


def test_gps_counters_track_stale_fix() -> None:
    """Stale-fix counter increments."""
    monitor = GpsMonitor()
    monitor.monitor(
        latitude=6.9271,
        longitude=79.8612,
        fix_timestamp="2020-01-01T00:00:00+00:00",
    )
    assert monitor.stats["stale_fix"] == 1


    

def test_complaint_explicit_floors_score() -> None:
    """Explicit report floors the complaint score high."""
    signal = ComplaintDetector().monitor("the temple is closed", explicit=True)
    assert signal["complaint_score"] >= 0.8
    assert signal["explicit"] is True


def test_complaint_category_hint_overrides_guess() -> None:
    """category_hint from a button chip takes precedence."""
    signal = ComplaintDetector().monitor(
        "something is wrong", explicit=True, category_hint="transport"
    )
    assert signal["category"] == "transport"


def test_complaint_negation_does_not_count() -> None:
    """'not crowded' should not count as a crowded complaint."""
    signal = ComplaintDetector().monitor("the place is not crowded")
    assert "crowded" not in signal["keywords_found"]
    assert signal["complaint_score"] == 0.0


def test_complaint_apostrophe_normalized() -> None:
    """'lets go' matches the 'let's go' change-request keyword."""
    signal = ComplaintDetector().monitor("lets go somewhere else instead")
    assert signal["change_request"] is True


def test_complaint_repeated_chars_collapsed() -> None:
    """'sooo tired' still matches 'tired'."""
    signal = ComplaintDetector().monitor("I am sooo tired")
    assert "tired" in signal["keywords_found"]


def test_complaint_length_cap_truncates() -> None:
    """Long messages are truncated and flagged."""
    long_msg = "closed " * 1000
    signal = ComplaintDetector().monitor(long_msg)
    assert signal["status"] == "truncated"


def test_complaint_counters_track() -> None:
    """Counters record scored, complaint and change-request events."""
    monitor = ComplaintDetector()
    monitor.monitor("we are late and stuck")
    monitor.monitor("let's go instead")
    monitor.monitor("")
    assert monitor.stats["messages_scored"] == 2
    assert monitor.stats["complaints_detected"] >= 1
    assert monitor.stats["change_requests"] >= 1
    assert monitor.stats["empty_messages"] == 1


def test_complaint_category_keywords_from_config() -> None:
    """Category keywords can be overridden via config."""
    cfg = {"complaints": {"category_keywords": {"transport": ["ferry"]}}}
    signal = ComplaintDetector(config=cfg).monitor("the ferry is late")
    assert signal["category"] == "transport"    

def test_rules_config_override_rain_threshold_fires() -> None:
    """Lower rain threshold makes rain_3h_outdoor fire at lower duration (I-1)."""
    signals = {
        "weather": {"rain_duration_hours": 1.5},
        "context": {"is_outdoor": True},
    }
    # Default-like threshold (3) should NOT fire at 1.5h.
    default_names = [
        r["name"]
        for r in apply_rules(
            signals,
            config={"weather": {"rain_threshold_hours": 3}, "gps": {}},
        )
    ]
    assert "rain_3h_outdoor" not in default_names

    # Lower threshold (1.0) SHOULD fire at 1.5h.
    fired = apply_rules(
        signals,
        config={"weather": {"rain_threshold_hours": 1.0}, "gps": {}},
    )
    names = [r["name"] for r in fired]
    assert "rain_3h_outdoor" in names


def test_fusion_gps_score_uses_config_thresholds() -> None:
    """GPS fusion score normalizes using configured deviation/delay thresholds (I-1)."""
    engine = FusionEngine(
        config={
            "fusion": {
                "weights": {
                    "weather": 0.3,
                    "places": 0.3,
                    "complaint": 0.25,
                    "gps": 0.15,
                },
                "confirmation_threshold": 0.75,
            },
            "gps": {"deviation_threshold_km": 10.0, "delay_threshold_minutes": 120},
        }
    )
    # 5km deviation is 100% of default (5km) but only 50% of configured 10km.
    score = engine.source_score(
        {"gps": {"gps_deviation_km": 5.0, "time_delay_minutes": 0}}, "gps"
    )
    assert score == 0.5

    # 60min delay is 100% of default but 50% of configured 120min.
    delay_score = engine.source_score(
        {"gps": {"gps_deviation_km": 0.0, "time_delay_minutes": 60}}, "gps"
    )
    assert delay_score == 0.5


def test_detector_rule_thresholds_respect_config(tmp_path: Path) -> None:
    """DisruptionDetector(config_path=...) makes rule thresholds respect config (I-1)."""
    import yaml

    config = {
        "weather": {"rain_threshold_hours": 1.0, "api_key_env": "OPENWEATHER_API_KEY"},
        "gps": {"deviation_threshold_km": 5, "delay_threshold_minutes": 60},
        "fusion": {
            "weights": {"weather": 0.3, "places": 0.3, "complaint": 0.25, "gps": 0.15},
            "confirmation_threshold": 0.75,
        },
        "complaints": {"keywords": ["late"], "change_request_keywords": ["change"]},
        "places": {"api_key_env": "GOOGLE_PLACES_API_KEY"},
    }
    config_path = tmp_path / "config.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")

    detector = DisruptionDetector(config_path=str(config_path))
    # rain 1.5h would not fire at default threshold 3, but should fire at 1.0
    signals = {
        "weather": {
            "rain_duration_hours": 1.5,
            "rain_intensity": "heavy",
            "temperature_celsius": 30.0,
            "heat_warning": False,
        },
        "places": {
            "is_open": True,
            "open_status": "open",
            "closure_flag": False,
            "capacity_issue": False,
            "crowd_level": "low",
        },
        "gps": {
            "gps_deviation_km": 0.0,
            "time_delay_minutes": 0,
            "off_route": False,
            "running_late": False,
        },
        "complaint": {
            "complaint_score": 0.0,
            "keywords_found": [],
            "category": "other",
            "change_request": False,
        },
        "context": {
            "is_outdoor": True,
            "closures_today": 0,
            "hotel_overbooked": False,
            "city_change_requested": False,
        },
    }
    triggered = apply_rules(signals, detector.config)
    names = [r["name"] for r in triggered]
    assert "rain_3h_outdoor" in names


def test_detector_passes_monitor_params() -> None:
    """Detector passes new monitor params through check_source (I-2)."""
    detector = DisruptionDetector()
    detector.weather_monitor = mock.Mock()
    detector.weather_monitor.monitor.return_value = {}
    detector.places_monitor = mock.Mock()
    detector.places_monitor.monitor.return_value = {}
    detector.gps_monitor = mock.Mock()
    detector.gps_monitor.monitor.return_value = {}
    detector.complaint_detector = mock.Mock()
    detector.complaint_detector.monitor.return_value = {}

    context = {
        "location": {"lat": 6.9, "lon": 79.8, "accuracy_m": 12.5},
        "place": {"name": "Sigiriya", "place_id": "p1"},
        "itinerary": {
            "time_slot": "09:00-11:00",
            "day": "2026-12-31",
            "scheduled_at": "09:00",
            "actual_at": "09:10",
        },
        "route_waypoints": [{"lat": 7.0, "lon": 80.0}],
        "chat_message": "too crowded",
        "tz_offset_minutes": 330,
        "complaint_explicit": True,
        "category_hint": "attraction",
        "speed_kmh": 25.0,
        "mode": "car",
        "fix_timestamp": "2026-12-31T09:10:00+05:30",
    }

    detector.check_source("places", context)
    detector.places_monitor.monitor.assert_called_once_with(
        place_name="Sigiriya",
        place_id="p1",
        time_slot="09:00-11:00",
        day="2026-12-31",
    )

    detector.check_source("gps", context)
    gps_kwargs = detector.gps_monitor.monitor.call_args.kwargs
    assert gps_kwargs["tz_offset_minutes"] == 330
    assert gps_kwargs["accuracy_m"] == 12.5
    assert gps_kwargs["speed_kmh"] == 25.0
    assert gps_kwargs["mode"] == "car"
    assert gps_kwargs["fix_timestamp"] == "2026-12-31T09:10:00+05:30"

    detector.check_source("complaint", context)
    detector.complaint_detector.monitor.assert_called_once_with(
        "too crowded", explicit=True, category_hint="attraction"
    )


def test_detector_populates_detected_by() -> None:
    """Each disruption carries detected_by provenance (I-2)."""
    detector = DisruptionDetector()
    detector.weather_monitor = mock.Mock()
    detector.weather_monitor.monitor.return_value = {
        "rain_duration_hours": 4.0,
        "rain_intensity": "heavy",
        "temperature_celsius": 30.0,
        "heat_warning": False,
    }
    detector.places_monitor = mock.Mock()
    detector.places_monitor.monitor.return_value = {
        "is_open": False,
        "open_status": "closed",
        "closure_flag": True,
        "capacity_issue": False,
        "crowd_level": "low",
    }
    detector.gps_monitor = mock.Mock()
    detector.gps_monitor.monitor.return_value = {
        "gps_deviation_km": 0.0,
        "time_delay_minutes": 0,
        "off_route": False,
        "running_late": False,
    }
    detector.complaint_detector = mock.Mock()
    detector.complaint_detector.monitor.return_value = {
        "complaint_score": 0.0,
        "keywords_found": [],
        "category": "other",
        "change_request": False,
    }

    context = {
        "location": {"lat": 6.9, "lon": 79.8},
        "place": {"name": "Sigiriya", "place_id": "p1"},
        "itinerary": {
            "day": "Day 2",
            "activity_name": "Sigiriya climb",
            "time_slot": "09:00-11:00",
            "location": "Sigiriya",
            "is_outdoor": True,
        },
        "route_waypoints": [],
        "chat_message": "",
        "planner": {},
    }
    disruptions = detector.detect(context)
    assert disruptions
    for disruption in disruptions:
        assert disruption.detected_by is not None
        assert isinstance(disruption.detected_by.rules, list)
        assert len(disruption.detected_by.rules) >= 1
        assert disruption.detected_by.ml_classifier is False
        assert disruption.detected_by.ml_severity == "none"


def test_detector_deterministic_disruption_ids() -> None:
    """Same trip twice yields same disruption_id (I-3)."""
    def make_detector() -> DisruptionDetector:
        detector = DisruptionDetector()
        detector.weather_monitor = mock.Mock()
        detector.weather_monitor.monitor.return_value = {
            "rain_duration_hours": 4.0,
            "rain_intensity": "heavy",
            "temperature_celsius": 30.0,
            "heat_warning": False,
        }
        detector.places_monitor = mock.Mock()
        detector.places_monitor.monitor.return_value = {
            "is_open": True,
            "open_status": "open",
            "closure_flag": False,
            "capacity_issue": False,
            "crowd_level": "low",
        }
        detector.gps_monitor = mock.Mock()
        detector.gps_monitor.monitor.return_value = {
            "gps_deviation_km": 0.0,
            "time_delay_minutes": 0,
            "off_route": False,
            "running_late": False,
        }
        detector.complaint_detector = mock.Mock()
        detector.complaint_detector.monitor.return_value = {
            "complaint_score": 0.0,
            "keywords_found": [],
            "category": "other",
            "change_request": False,
        }
        return detector

    context = {
        "location": {"lat": 6.9, "lon": 79.8},
        "place": {"name": "Sigiriya", "place_id": "p1"},
        "itinerary": {
            "day": "Day 2",
            "activity_name": "Sigiriya climb",
            "time_slot": "09:00-11:00",
            "location": "Sigiriya",
            "is_outdoor": True,
        },
        "route_waypoints": [],
        "chat_message": "",
        "planner": {},
    }

    first = make_detector().detect(context)
    second = make_detector().detect(context)
    assert first
    assert second
    assert [d.disruption_id for d in first] == [d.disruption_id for d in second]
    assert all("rain-3h-outdoor" in d.disruption_id for d in first if d.source == "weather")


def test_detector_dedup_suppresses_within_window() -> None:
    """Duplicate disruption is suppressed within dedup window (I-3)."""
    detector = DisruptionDetector()
    detector.dedup_window_seconds = 300
    detector.weather_monitor = mock.Mock()
    detector.weather_monitor.monitor.return_value = {
        "rain_duration_hours": 4.0,
        "rain_intensity": "heavy",
        "temperature_celsius": 30.0,
        "heat_warning": False,
    }
    detector.places_monitor = mock.Mock()
    detector.places_monitor.monitor.return_value = {
        "is_open": True,
        "open_status": "open",
        "closure_flag": False,
        "capacity_issue": False,
        "crowd_level": "low",
    }
    detector.gps_monitor = mock.Mock()
    detector.gps_monitor.monitor.return_value = {
        "gps_deviation_km": 0.0,
        "time_delay_minutes": 0,
        "off_route": False,
        "running_late": False,
    }
    detector.complaint_detector = mock.Mock()
    detector.complaint_detector.monitor.return_value = {
        "complaint_score": 0.0,
        "keywords_found": [],
        "category": "other",
        "change_request": False,
    }

    context = {
        "location": {"lat": 6.9, "lon": 79.8},
        "place": {"name": "Sigiriya", "place_id": "p1"},
        "itinerary": {
            "day": "Day 2",
            "activity_name": "Sigiriya climb",
            "time_slot": "09:00-11:00",
            "location": "Sigiriya",
            "is_outdoor": True,
        },
        "route_waypoints": [],
        "chat_message": "",
        "planner": {},
    }

    first = detector.detect(context)
    second = detector.detect(context)
    assert len(first) >= 1
    assert second == []


def test_detector_different_element_gets_different_id() -> None:
    """Different affected element produces a different deterministic ID (I-3)."""
    detector = DisruptionDetector()
    detector.dedup_window_seconds = 300
    detector.weather_monitor = mock.Mock()
    detector.weather_monitor.monitor.return_value = {
        "rain_duration_hours": 4.0,
        "rain_intensity": "heavy",
        "temperature_celsius": 30.0,
        "heat_warning": False,
    }
    detector.places_monitor = mock.Mock()
    detector.places_monitor.monitor.return_value = {
        "is_open": True,
        "open_status": "open",
        "closure_flag": False,
        "capacity_issue": False,
        "crowd_level": "low",
    }
    detector.gps_monitor = mock.Mock()
    detector.gps_monitor.monitor.return_value = {
        "gps_deviation_km": 0.0,
        "time_delay_minutes": 0,
        "off_route": False,
        "running_late": False,
    }
    detector.complaint_detector = mock.Mock()
    detector.complaint_detector.monitor.return_value = {
        "complaint_score": 0.0,
        "keywords_found": [],
        "category": "other",
        "change_request": False,
    }

    base = {
        "location": {"lat": 6.9, "lon": 79.8},
        "place": {"name": "Sigiriya", "place_id": "p1"},
        "route_waypoints": [],
        "chat_message": "",
        "planner": {},
    }
    ctx_a = {**base, "itinerary": {"day": "Day 2", "activity_name": "Sigiriya climb", "time_slot": "09:00-11:00", "location": "Sigiriya", "is_outdoor": True}}
    ctx_b = {**base, "itinerary": {"day": "Day 3", "activity_name": "Pidurangala hike", "time_slot": "09:00-11:00", "location": "Sigiriya", "is_outdoor": True}}

    first = detector.detect(ctx_a)
    second = detector.detect(ctx_b)
    assert first and second
    assert first[0].disruption_id != second[0].disruption_id


def test_disruption_adapter_output_shape() -> None:
    """Adapter returns the replanner-compatible disruption dict (I-4)."""
    from app.replanning.disruption_detection.adapter import disruption_to_replanner_dict

    disruption = Disruption(
        disruption_id="rain-3h-outdoor-sigiriya-climb-day-2",
        source="weather",
        category="weather",
        severity="step",
        affected_element=AffectedElement(
            activity_name="Sigiriya climb",
            time_slot="09:00-11:00",
            day="Day 2",
            location="Sigiriya",
        ),
        reason=DisruptionReason(short="Rain", description="Heavy rain", details="rule=rain_3h_outdoor"),
        confidence=0.9,
        requires_confirmation=False,
        detected_at=datetime(2026, 12, 31, tzinfo=timezone.utc),
        detected_by=None,
    )

    payload = disruption_to_replanner_dict(disruption)

    assert payload["disruption_id"] == "rain-3h-outdoor-sigiriya-climb-day-2"
    assert payload["severity"] == "step"
    assert payload["source"] == "weather"
    assert payload["category"] == "weather"
    assert isinstance(payload["affected_element"], dict)
    assert payload["affected_element"]["activity_name"] == "Sigiriya climb"
    assert payload["affected_element"]["time_slot"] == "09:00-11:00"
    assert payload["affected_element"]["day"] == "Day 2"
    assert payload["affected_element"]["location"] == "Sigiriya"


def test_disruption_adapter_replanner_extracts_affected() -> None:
    """Replanner can extract affected element from adapter output (I-4)."""
    from app.replanning.disruption_detection.adapter import disruption_to_replanner_dict
    from app.replanning.dynamic_replanning.replanner import DynamicReplanner

    disruption = Disruption(
        disruption_id="attraction-closed-sigiriya-climb-day-2",
        source="places",
        category="attraction",
        severity="step",
        affected_element=AffectedElement(
            activity_name="Sigiriya climb",
            time_slot="09:00-11:00",
            day="Day 2",
            location="Sigiriya",
        ),
        reason=DisruptionReason(short="Closed", description="Closed", details="rule=attraction_closed"),
        confidence=0.8,
        requires_confirmation=False,
        detected_at=datetime(2026, 12, 31, tzinfo=timezone.utc),
    )

    payload = disruption_to_replanner_dict(disruption)
    affected = DynamicReplanner._extract_affected(payload)

    assert affected.activity_name == "Sigiriya climb"
    assert affected.time_slot == "09:00-11:00"
    assert affected.day == "Day 2"
    assert affected.location == "Sigiriya"


def _make_disruption_test_client():
    """Build a minimal FastAPI app for disruption router tests."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.routers.disruption import router as disruption_router

    app = FastAPI()
    app.include_router(disruption_router, prefix="/disruptions", tags=["disruptions"])
    return TestClient(app)


def test_disruption_api_check_disrupted_and_clean() -> None:
    """POST /disruptions/check returns disrupted and clean batches (I-5)."""
    from app.services import disruption_service

    client = _make_disruption_test_client()
    context = {
        "location": {"lat": 6.9, "lon": 79.8},
        "place": {"name": "Sigiriya", "place_id": "p1"},
        "itinerary": {
            "day": "Day 2",
            "activity_name": "Sigiriya climb",
            "time_slot": "09:00-11:00",
            "location": "Sigiriya",
            "is_outdoor": True,
        },
        "route_waypoints": [],
        "chat_message": "",
        "planner": {},
    }

    disrupted = Disruption(
        disruption_id="weather-test-day-2",
        source="weather",
        category="weather",
        severity="step",
        affected_element=AffectedElement(
            activity_name="Sigiriya climb",
            time_slot="09:00-11:00",
            day="Day 2",
            location="Sigiriya",
        ),
        reason=DisruptionReason(short="Rain", description="Heavy rain", details="rule=rain_3h_outdoor"),
        confidence=0.9,
        requires_confirmation=False,
        detected_at=datetime(2026, 12, 31, tzinfo=timezone.utc),
    )

    original_detect = disruption_service.detector.detect
    try:
        disruption_service.detector.detect = mock.Mock(return_value=[disrupted])  # type: ignore[method-assign]
        resp = client.post("/disruptions/check", json=context)
        assert resp.status_code == 200
        body = resp.json()
        assert len(body["disruptions"]) == 1
        assert body["disruptions"][0]["disruption_id"] == "weather-test-day-2"

        disruption_service.detector.detect = mock.Mock(return_value=[])  # type: ignore[method-assign]
        resp2 = client.post("/disruptions/check", json=context)
        assert resp2.status_code == 200
        body2 = resp2.json()
        assert body2["disruptions"] == []
    finally:
        disruption_service.detector.detect = original_detect  # type: ignore[method-assign]


def test_disruption_api_report_explicit_high_confidence() -> None:
    """POST /disruptions/report returns explicit high-confidence disruption (I-5)."""
    client = _make_disruption_test_client()
    payload = {
        "trip_context": {
            "itinerary": {"day": "Day 2", "activity_name": "Sigiriya climb", "time_slot": "09:00-11:00", "location": "Sigiriya"},
            "place": {"name": "Sigiriya"},
        },
        "category_chip": "attraction",
        "text": "This place is closed",
        "user_id": "u1",
    }
    resp = client.post("/disruptions/report", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert body["source"] == "user_report"
    assert body["requires_confirmation"] is False
    assert body["confidence"] >= 0.8
    assert body["detected_by"]["rules"] == ["user_report"]


def test_disruption_api_confirm_yes_no() -> None:
    """POST /disruptions/confirm resolves pending prompts (I-5)."""
    from app.schemas.disruption import DetectedBy
    from app.services import disruption_service

    client = _make_disruption_test_client()
    disruption_service.reset_state_for_tests()

    disruption = Disruption(
        disruption_id="complaint-test-day-2",
        source="complaint",
        category="user_report",
        severity="step",
        affected_element=AffectedElement(activity_name="Sigiriya climb", time_slot="09:00-11:00", day="Day 2", location="Sigiriya"),
        reason=DisruptionReason(short="Complaint", description="Possible complaint", details="score=0.5"),
        confidence=0.5,
        requires_confirmation=True,
        detected_at=datetime(2026, 12, 31, tzinfo=timezone.utc),
        detected_by=DetectedBy(rules=["complaint_detected"], ml_classifier=False, ml_severity="none"),
    )

    prompt_id = disruption_service.store_pending_prompt(disruption)
    yes = client.post("/disruptions/confirm", json={"prompt_id": prompt_id, "answer": "yes"})
    assert yes.status_code == 200
    yes_body = yes.json()
    assert yes_body["accepted"] is True
    assert yes_body["disruption"]["requires_confirmation"] is False

    prompt_id2 = disruption_service.store_pending_prompt(disruption)
    no = client.post("/disruptions/confirm", json={"prompt_id": prompt_id2, "answer": "no"})
    assert no.status_code == 200
    no_body = no.json()
    assert no_body["accepted"] is False
    assert "disruption" not in no_body


def test_detector_confirm_band_flags_maybe_complaint() -> None:
    """Auto-scan complaint in confirm band gets prompt_id + requires_confirmation (I-6)."""
    from app.services import disruption_service

    disruption_service.reset_state_for_tests()
    detector = DisruptionDetector()
    detector.dedup_window_seconds = 0
    detector.weather_monitor = mock.Mock()
    detector.weather_monitor.monitor.return_value = {
        "rain_duration_hours": 0.0, "rain_intensity": "none",
        "temperature_celsius": 28.0, "heat_warning": False,
    }
    detector.places_monitor = mock.Mock()
    detector.places_monitor.monitor.return_value = {
        "is_open": True, "open_status": "open", "closure_flag": False,
        "capacity_issue": False, "crowd_level": "low",
    }
    detector.gps_monitor = mock.Mock()
    detector.gps_monitor.monitor.return_value = {
        "gps_deviation_km": 0.0, "time_delay_minutes": 0,
        "off_route": False, "running_late": False,
    }
    # No complaint detector mock: use real detector for score/band logic.

    context = {
        "location": {"lat": 6.9, "lon": 79.8},
        "place": {"name": "Sigiriya", "place_id": "p1"},
        "itinerary": {"day": "Day 2", "activity_name": "Sigiriya climb", "time_slot": "09:00-11:00", "location": "Sigiriya", "is_outdoor": False},
        "route_waypoints": [],
        "chat_message": "lets go somewhere else instead",
        "planner": {},
        "complaint_explicit": False,
    }

    disruptions = detector.detect(context)
    complaint_disruptions = [d for d in disruptions if d.source == "complaint"]
    assert complaint_disruptions
    maybe = complaint_disruptions[0]
    assert maybe.requires_confirmation is True
    assert maybe.prompt_id is not None
    assert maybe.prompt_id.startswith("prompt-")


def test_service_check_stores_confirm_band_prompt() -> None:
    """Service.check stores maybe-complaint prompt for confirm endpoint (I-6)."""
    from app.services import disruption_service

    disruption_service.reset_state_for_tests()
    original = disruption_service.detector
    try:
        detector = DisruptionDetector()
        detector.dedup_window_seconds = 0
        detector.weather_monitor = mock.Mock()
        detector.weather_monitor.monitor.return_value = {
            "rain_duration_hours": 0.0, "rain_intensity": "none",
            "temperature_celsius": 28.0, "heat_warning": False,
        }
        detector.places_monitor = mock.Mock()
        detector.places_monitor.monitor.return_value = {
            "is_open": True, "open_status": "open", "closure_flag": False,
            "capacity_issue": False, "crowd_level": "low",
        }
        detector.gps_monitor = mock.Mock()
        detector.gps_monitor.monitor.return_value = {
            "gps_deviation_km": 0.0, "time_delay_minutes": 0,
            "off_route": False, "running_late": False,
        }
        disruption_service.detector = detector

        context = {
            "location": {"lat": 6.9, "lon": 79.8},
            "place": {"name": "Sigiriya", "place_id": "p1"},
            "itinerary": {"day": "Day 2", "activity_name": "Sigiriya climb", "time_slot": "09:00-11:00", "location": "Sigiriya", "is_outdoor": False},
            "route_waypoints": [],
            "chat_message": "lets go somewhere else instead",
            "planner": {},
            "complaint_explicit": False,
        }

        batch = disruption_service.check(context)
        maybe = [d for d in batch.disruptions if d.prompt_id]
        assert maybe
        prompt_id = maybe[0].prompt_id
        assert disruption_service.get_pending_prompt(prompt_id) is not None

        yes = disruption_service.confirm(prompt_id, "yes")
        assert yes["accepted"] is True
        assert yes["disruption"].requires_confirmation is False

        # No -> increments false positive counter
        batch2 = disruption_service.check(context)
        maybe2 = [d for d in batch2.disruptions if d.prompt_id]
        assert maybe2
        no = disruption_service.confirm(maybe2[0].prompt_id, "no")
        assert no["accepted"] is False
        assert disruption_service.false_positive_count() >= 1
    finally:
        disruption_service.detector = original
        disruption_service.reset_state_for_tests()


def test_disruption_detection_package_version() -> None:
    """Integration housekeeping keeps the public module version bumped."""
    from app.replanning import disruption_detection as dd

    assert dd.__version__ == "0.5.0"


def test_detector_main_mock_trip_uses_integration_context() -> None:
    """The `__main__` demo trip mirrors the fields consumed by the API."""
    source = (
        BACKEND_ROOT
        / "app/replanning/disruption_detection/detector.py"
    ).read_text(encoding="utf-8")
    tree = ast.parse(source)
    mock_trip = None
    for node in tree.body:
        if isinstance(node, ast.If) and isinstance(node.test, ast.Compare):
            for stmt in node.body:
                if (
                    isinstance(stmt, ast.Assign)
                    and any(
                        isinstance(target, ast.Name)
                        and target.id == "MOCK_TRIP_CONTEXT"
                        for target in stmt.targets
                    )
                ):
                    mock_trip = ast.literal_eval(stmt.value)
    assert mock_trip is not None
    assert mock_trip["trip_id"] == "demo-trip-001"
    assert mock_trip["itinerary"]["scheduled_start"]
    assert "chat_message" in mock_trip
    assert "planner" in mock_trip

    from app.replanning.disruption_detection.detector import DisruptionDetector

    detector = DisruptionDetector()
    detector.check_source = mock.Mock(  # type: ignore[method-assign]
        side_effect=lambda source, ctx: (
            {"complaint_score": 0.9, "explicit": False, "change_request": False}
            if source == "complaint"
            else {}
        )
    )
    disruptions = detector.detect_and_fuse(mock_trip)
    assert disruptions
    assert all(d.detected_by.ml_severity == "none" for d in disruptions)


def test_integration_detector_service_adapter_confirm_flow() -> None:
    """End-to-end: check -> adapter -> confirm -> report (I-9)."""
    from app.replanning.disruption_detection.adapter import (
        disruption_to_replanner_dict,
    )
    from app.services import disruption_service

    disruption_service.reset_state_for_tests()
    original = disruption_service.detector
    try:
        detector = DisruptionDetector()
        detector.dedup_window_seconds = 0
        detector.weather_monitor = mock.Mock()
        detector.weather_monitor.monitor.return_value = {
            "rain_duration_hours": 0.0,
            "rain_intensity": "none",
            "temperature_celsius": 31.0,
            "heat_warning": False,
        }
        detector.places_monitor = mock.Mock()
        detector.places_monitor.monitor.return_value = {
            "is_open": True,
            "open_status": "open",
            "closure_flag": False,
            "capacity_issue": False,
            "crowd_level": "low",
        }
        detector.gps_monitor = mock.Mock()
        detector.gps_monitor.monitor.return_value = {
            "gps_deviation_km": 0.0,
            "time_delay_minutes": 0,
            "off_route": False,
            "running_late": False,
        }
        disruption_service.detector = detector

        context = {
            "trip_id": "demo-trip-001",
            "location": {"lat": 6.9271, "lon": 79.8612},
            "place": {"name": "Sigiriya Rock Fortress", "place_id": ""},
            "itinerary": {
                "day": "Day 2",
                "activity_name": "Sigiriya climb",
                "time_slot": "09:00-11:00",
                "location": "Sigiriya",
                "scheduled_start": "2026-04-04T09:00:00+05:30",
                "is_outdoor": True,
            },
            "route_waypoints": [{"lat": 7.9570, "lon": 80.7603}],
            "chat_message": "lets go somewhere else instead",
            "planner": {},
            "complaint_explicit": False,
        }

        batch = disruption_service.check(context)
        assert batch.disruptions
        ids = [d.disruption_id for d in batch.disruptions]
        assert len(ids) == len(set(ids))

        adapted = [disruption_to_replanner_dict(d) for d in batch.disruptions]
        assert adapted[0]["disruption_id"] == batch.disruptions[0].disruption_id
        assert adapted[0]["affected_element"]["activity_name"] == "Sigiriya climb"

        prompted = [d for d in batch.disruptions if d.prompt_id]
        assert prompted
        confirmed = disruption_service.confirm(prompted[0].prompt_id, "yes")
        assert confirmed["accepted"] is True
        assert confirmed["disruption"].requires_confirmation is False

        report = disruption_service.report(
            category_chip="attraction",
            text="This place is closed",
            trip_context=context,
            user_id="demo-user",
        )
        assert report.source == "user_report"
        assert report.requires_confirmation is False
        assert report.confidence >= 0.9
    finally:
        disruption_service.detector = original
        disruption_service.reset_state_for_tests()

