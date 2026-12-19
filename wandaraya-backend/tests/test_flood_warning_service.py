"""
Unit & Integration Tests for WANDARAYA Hydrological Flood Warning & Risk Integration.
Tests Google Flood Hub adapter, Open-Meteo GloFAS discharge anomaly scoring,
GDACS escalation, honest disclosure when Google Flood Hub key is absent/unauthorized,
and verified segment + route risk score increase under active flood warnings.
"""

from datetime import date
from unittest.mock import MagicMock

from app.services.flood_warning_service import FloodWarningService, FloodPointAssessment
from app.services.environmental_risk_service import EnvironmentalRiskService


def test_glofas_discharge_ratio_scoring_levels():
    # Normal seasonal flow -> NONE (<20 risk score)
    s_norm, lvl_norm, ratio_norm = FloodWarningService.score_river_discharge(
        discharge=120.0, mean_discharge=115.0, max_discharge=130.0, p75_discharge=135.0
    )
    assert lvl_norm == "NONE"
    assert s_norm < 20.0
    assert ratio_norm < 1.2

    # Moderate surge -> FLOOD_WATCH (35..59)
    s_watch, lvl_watch, _ = FloodWarningService.score_river_discharge(
        discharge=185.0, mean_discharge=115.0, max_discharge=210.0, p75_discharge=135.0
    )
    assert lvl_watch == "FLOOD_WATCH"
    assert 35.0 <= s_watch <= 59.0

    # Major river flood -> FLOOD_WARNING (60..84)
    s_warn, lvl_warn, _ = FloodWarningService.score_river_discharge(
        discharge=260.0, mean_discharge=115.0, max_discharge=300.0, p75_discharge=135.0
    )
    assert lvl_warn == "FLOOD_WARNING"
    assert 60.0 <= s_warn <= 84.0

    # Extreme flood -> SEVERE_FLOOD_WARNING (>=85)
    s_sev, lvl_sev, _ = FloodWarningService.score_river_discharge(
        discharge=450.0, mean_discharge=115.0, max_discharge=520.0, p75_discharge=135.0
    )
    assert lvl_sev == "SEVERE_FLOOD_WARNING"
    assert s_sev >= 85.0

    # Minor creek (4.68 m3/s) must NOT raise false river FLOOD_WATCH
    s_tiny, lvl_tiny, _ = FloodWarningService.score_river_discharge(
        discharge=4.68, mean_discharge=4.0, max_discharge=12.0, p75_discharge=5.0
    )
    assert lvl_tiny == "NONE"
    assert s_tiny < 15.0


def test_google_flood_hub_unconfigured_or_mocked(monkeypatch):
    svc = FloodWarningService()

    # Without GOOGLE_FLOOD_API_KEY, must honestly report UNCONFIGURED (never fabricate)
    from app import config
    monkeypatch.setattr(config.settings, "GOOGLE_FLOOD_API_KEY", "")
    monkeypatch.setattr(svc, "_query_glofas", lambda lat, lon, d: {
        "discharge": 160.0, "mean": 155.0, "max": 170.0, "p75": 175.0,
    })
    monkeypatch.setattr(svc, "_fetch_gdacs_lka_events", lambda: ([], "NO_ACTIVE_ALERTS"))

    pt = svc.assess_point_flood(6.9389, 79.8542, travel_date=date(2026, 12, 14), force_fresh=True)
    assert pt.available is True
    assert pt.source == "GLOFAS_LIVE"
    assert pt.google_flood_hub_status == "UNCONFIGURED"
    assert pt.flood_warning_level == "NONE"

    # When Google Flood Hub returns SEVERE alert (mocked licensed response), it takes top priority
    monkeypatch.setattr(
        svc,
        "_query_google_flood_hub",
        lambda lat, lon: ({"severity": "SEVERE"}, "VERIFIED_LIVE"),
    )
    pt_g = svc.assess_point_flood(6.9389, 79.8542, travel_date=date(2026, 12, 14), force_fresh=True)
    assert pt_g.source == "GOOGLE_FLOOD_HUB"
    assert pt_g.google_flood_hub_status == "VERIFIED_LIVE"
    assert pt_g.flood_warning_level == "SEVERE_FLOOD_WARNING"
    assert pt_g.flood_risk_score == 90.0


def test_flood_warning_raises_segment_and_route_risk_scores():
    mock_ls = MagicMock()
    mock_ls.evaluate_segment_hazard_evidence.return_value = {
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
    mock_ls.assess_route_summary.return_value = {
        "status": "NO_RISK_DETECTED",
        "hazard_count": 0,
        "closest_hazard_distance_m": None,
        "hazards": [],
    }

    mock_w = MagicMock()
    mock_w.assess_route_weather.return_value = {
        "status": "NO_RISK_DETECTED",
        "available": True,
        "overall_risk_level": "LOW",
        "max_precipitation_forecast_mm": 12.0,
        "weather_points": [],
        "summary": "Light showers.",
    }

    env_svc = EnvironmentalRiskService(landslide_svc=mock_ls, weather_svc=mock_w)
    seg_coords = [(6.93, 79.86), (6.95, 79.92)]
    weather_snap = {
        "available": True,
        "precipitation_mm": 12.0,
        "wind_speed_mps": 4.0,
        "visibility_m": 10000.0,
        "weather_descriptions": ["light rain"],
        "risk_level": "LOW",
        "status": "LIVE",
    }

    seg_normal = env_svc.evaluate_segment_risk(
        segment_coordinates=seg_coords,
        mode="bus",
        distance_km=8.0,
        travel_date=date(2026, 12, 14),
        weather_snapshot=weather_snap,
        flood_snapshot={
            "available": True,
            "flood_risk_score": 8.0,
            "flood_warning_level": "NONE",
            "river_discharge_m3s": 110.0,
            "source": "GLOFAS_LIVE",
            "google_flood_hub_status": "UNCONFIGURED",
        },
    )
    seg_flooded = env_svc.evaluate_segment_risk(
        segment_coordinates=seg_coords,
        mode="bus",
        distance_km=8.0,
        travel_date=date(2026, 12, 14),
        weather_snapshot=weather_snap,
        flood_snapshot={
            "available": True,
            "flood_risk_score": 90.0,
            "flood_warning_level": "SEVERE_FLOOD_WARNING",
            "river_discharge_m3s": 620.0,
            "source": "GOOGLE_FLOOD_HUB",
            "google_flood_hub_status": "VERIFIED_LIVE",
        },
    )

    assert seg_flooded["flood_warning_level"] == "SEVERE_FLOOD_WARNING"
    assert seg_flooded["f_flood_risk"] == 90.0
    assert seg_flooded["segment_risk"] > seg_normal["segment_risk"] + 30.0

    # Route-level assess_route check with mocked active Flood Hub alert
    mock_flood = MagicMock()
    mock_flood.assess_route_flood.return_value = {
        "available": True,
        "status": "ACTIVE_FLOOD_WARNING",
        "highest_warning_level": "SEVERE_FLOOD_WARNING",
        "max_flood_risk_score": 90.0,
        "mean_flood_risk_score": 85.0,
        "river_discharge_peak_m3s": 620.0,
        "sources_checked": ["GOOGLE_FLOOD_HUB"],
        "google_flood_hub_status": "VERIFIED_LIVE",
        "flood_points": [],
        "warnings": [{"flood_warning_level": "SEVERE_FLOOD_WARNING"}],
        "summary": "Google Flood Hub severe flood warning active.",
    }
    env_flood_svc = EnvironmentalRiskService(
        landslide_svc=mock_ls, weather_svc=mock_w, flood_svc=mock_flood
    )
    route_eval = env_flood_svc.assess_route(seg_coords, travel_date=date(2026, 12, 14))
    assert route_eval.status == "RISK_DETECTED"
    assert route_eval.risk_score_breakdown["flood_hazard_score"] == 90
    assert route_eval.environmental_risk_score >= 50
    assert any("FLOOD_HAZARD_ALERT" in r for r in route_eval.detected_risks)
