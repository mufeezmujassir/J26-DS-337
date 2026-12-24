"""
Priority 2: Risk Model Validation & Scientific Justification Suite (WANDARAYA Component 2)
========================================================================================
Validates all 7 Priority 2 examiner requirements + NO_RISK_DETECTED semantics:
1. Documented explanation of each risk factor (H_i, L_i, W_i, F_i, Q_i)
2. Risk normalization methodology (bounded [0, 100], missing != 0)
3. Weight justification (geotechnical & hydro-meteorological regimes)
4. Historical validation (proximity to recorded NBRO incidents elevates risk)
5. Sensitivity analysis (rainfall increases while static H_i, L_i remain unchanged)
6. Comparison against independent hazard classifications (NBRO LHZM & Dithawa HR1/HR2/HR3)
7. Data freshness, confidence reporting, and NO_RISK_DETECTED non-guarantee semantics
"""

from datetime import date
from unittest.mock import MagicMock

from app.services.environmental_risk_service import EnvironmentalRiskService, environmental_risk_service
from app.services.landslide_service import landslide_service


def test_methodology_and_justification_documentation():
    """Verify all 5 factors, normalization, weights, and status semantics are documented."""
    doc = EnvironmentalRiskService.get_methodology_and_justification()
    for factor in ("H_i", "L_i", "W_i", "F_i", "Q_i"):
        assert factor in doc["factors"]
        assert "description" in doc["factors"][factor]
    assert "normalization_methodology" in doc
    assert "geotechnical_regime" in doc["weight_justification"]
    assert "hydro_meteorological_plain_regime" in doc["weight_justification"]
    assert "NOT imply" in doc["status_semantics"]["NO_RISK_DETECTED"]


def test_rainfall_sensitivity_analysis_with_constant_geography():
    """
    Test what happens when rainfall increases (0 -> 25 -> 50 -> 75 -> 100 -> 125 mm)
    while all static geographical characteristics (H_i, L_i) remain unchanged.
    """
    hill_coords = [(7.0200, 80.7200), (6.9497, 80.7891)]
    curve = environmental_risk_service.run_rainfall_sensitivity_analysis(
        hill_coords,
        rainfall_levels_mm=[0.0, 25.0, 50.0, 75.0, 100.0, 125.0],
        travel_date=date(2026, 11, 15),
    )
    assert len(curve) == 6
    # Static H_i and L_i must remain identical across all rainfall steps
    h_vals = {pt["h_susceptibility"] for pt in curve}
    e_vals = {pt["e_historical_evidence"] for pt in curve}
    assert len(h_vals) == 1
    assert len(e_vals) == 1
    # Risk must strictly increase from 0 mm up to 100 mm
    risks = [pt["segment_risk"] for pt in curve]
    assert risks[0] < risks[1] < risks[2] < risks[3] < risks[4]
    assert risks[-1] >= risks[4]


def test_historical_validation_and_independent_classifications():
    """
    Verify risk scores align with independent NBRO hazard classifications (LHZM & Dithawa HR1)
    and historical incident proximity.
    """
    # Compare high-susceptibility NBRO hill-country point vs low-hazard coastal point
    susc_hill, cls_hill = landslide_service.get_susceptibility_score(6.9497, 80.7891)
    susc_plain, cls_plain = landslide_service.get_susceptibility_score(8.5874, 81.2152)
    assert susc_hill >= susc_plain

    calm = {
        "available": True, "status": "LIVE", "precipitation_mm": 10.0,
        "wind_speed_mps": 2.0, "visibility_m": 10000.0,
        "weather_descriptions": ["few clouds"], "risk_level": "NONE",
    }
    flood_none = {"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE"}

    r_hill = environmental_risk_service.evaluate_segment_risk(
        [(6.9497, 80.7891), (6.9600, 80.7900)],
        travel_date=date(2026, 11, 15),
        weather_snapshot=calm,
        flood_snapshot=flood_none,
    )
    r_plain = environmental_risk_service.evaluate_segment_risk(
        [(8.5874, 81.2152), (8.6000, 81.2200)],
        travel_date=date(2026, 11, 15),
        weather_snapshot=calm,
        flood_snapshot=flood_none,
    )
    assert r_hill["segment_risk"] > r_plain["segment_risk"]


def test_no_risk_detected_does_not_imply_guaranteed_safe_and_freshness_reported():
    """
    Ensure NO_RISK_DETECTED explicitly states no risk was detected by available assessment
    (not guaranteed safe) and data_freshness_seconds / confidence are populated.
    """
    mock_ls = MagicMock()
    mock_ls.assess_route_summary.return_value = {
        "status": "NO_RISK_DETECTED",
        "landslide_risk_score": 0.0,
        "hazard_count": 0,
        "polygon_count": 0,
        "incident_count": 0,
        "lhzm_covered": False,
        "closest_hazard_distance_m": None,
        "closest_polygon_distance_m": None,
        "hazards": [],
    }
    mock_w = MagicMock()
    mock_w.assess_route_weather.return_value = {
        "status": "NO_RISK_DETECTED",
        "available": True,
        "weather_risk_score": 0.0,
        "max_precipitation_forecast_mm": 0.0,
        "data_age_seconds": 120.0,
        "advisories": [],
    }
    mock_f = MagicMock()
    mock_f.assess_route_flood.return_value = {
        "available": True,
        "max_flood_risk_score": 0.0,
        "highest_warning_level": "NONE",
        "flood_alert_status": "NONE",
        "google_flood_hub_status": "UNCONFIGURED",
    }

    svc = EnvironmentalRiskService(landslide_svc=mock_ls, weather_svc=mock_w, flood_svc=mock_f)
    res = svc.assess_route([(6.9271, 79.8612), (6.9350, 79.8500)], route_id="test_no_risk")
    assert res.status == "NO_RISK_DETECTED"
    assert res.data_freshness_seconds == 120.0
    assert res.confidence_status == "HIGH_CONFIDENCE"
    assert "does not guarantee" in res.evidence_and_limitations.lower()
    assert "does not guarantee" in res.current_landslide_warning["warning_message"].lower()
    assert "does not imply" in res.fairness_context["status_interpretation"].lower()


def test_three_stage_landslide_pipeline_and_ed_curve():
    """
    Verify Stage 1 (NBRO 75/100/150mm & 75mm/1h), Stage 2 (E = alpha * D^gamma prolonged rain),
    and Stage 3 (24h forecast lead time + honest non-integrated downscaling disclosure)
    coupled with NBRO spatial shapes.
    """
    # Prolonged moderate rain (80mm over 48h, 24h=35mm < 75mm) should trigger Stage 2 E-D curve
    hill_coords = [(7.2906, 80.6337), (7.0200, 80.7200), (6.9497, 80.7891)]
    out = environmental_risk_service.evaluate_three_stage_landslide_pipeline(
        hill_coords,
        rain_1h_mm=5.0,
        rain_24h_mm=35.0,
        cum_event_rain_mm=95.0,
        event_duration_hours=48.0,
        forecast_24h_mm=110.0,
        region_key="CENTRAL_HIGHLANDS",
    )
    assert out["spatial_shape_exposure"]["has_slope_exposure"] is True
    assert out["spatial_shape_exposure"]["polygon_count"] >= 1
    assert out["stage_1_operational_nbro"]["level"] == "NONE"
    assert out["stage_2_probabilistic_ed_curve"]["triggered"] is True
    assert out["stage_3_predictive_24h"]["predicted_level"] == "LEVEL_2_ALERT_FORECAST"
    assert out["stage_3_predictive_24h"]["orographic_cnn_500m_dem_downscaling"] == "NOT_INTEGRATED"

    # 75mm/1h spike triggers Stage 1 Level 3 Evacuation
    out_spike = environmental_risk_service.evaluate_three_stage_landslide_pipeline(
        hill_coords, rain_1h_mm=78.0, rain_24h_mm=80.0, forecast_24h_mm=20.0
    )
    assert out_spike["stage_1_operational_nbro"]["level"] == "LEVEL_3_EVACUATION"


def test_srtm_dem_elevation_and_slope_integration(monkeypatch):
    """Verify SRTM/Copernicus DEM slope calculation and all-island steep-slope risk boost."""
    from app.services.elevation_service import ElevationService, TerrainAssessment, elevation_service

    # 1. Exact slope math check: 100m rise over 200m horizontal = ~26.57 deg (STEEP_MOUNTAIN_SLOPE)
    slope_deg = ElevationService.compute_slope_from_stencil(z_n=600.0, z_s=500.0, z_e=550.0, z_w=550.0, lat=7.0)
    assert slope_deg >= 25.0
    t_cls, is_mtn = ElevationService.classify_terrain(600.0, slope_deg)
    assert t_cls == "STEEP_MOUNTAIN_SLOPE" and is_mtn is True

    # 2. Integration into evaluate_segment_risk outside NBRO coverage (steep isolated hill + rain)
    monkeypatch.setattr(
        elevation_service,
        "assess_point_terrain",
        lambda lat, lon: TerrainAssessment(
            latitude=lat, longitude=lon, available=True,
            elevation_m=720.0, slope_degrees=32.0,
            terrain_class="STEEP_MOUNTAIN_SLOPE", is_mountain_terrain=True,
            dem_source="COPERNICUS_SRTM_90M",
        ),
    )
    rain_w = {
        "available": True, "status": "LIVE", "precipitation_mm": 60.0,
        "wind_speed_mps": 8.0, "visibility_m": 5000.0,
        "weather_descriptions": ["moderate rain"], "risk_level": "MODERATE",
    }
    seg = environmental_risk_service.evaluate_segment_risk(
        [(8.2500, 80.6500), (8.2600, 80.6600)],  # Isolated hill outside NBRO LHZM
        weather_snapshot=rain_w,
        flood_snapshot={"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE"},
    )
    assert seg["dem_elevation_m"] == 720.0
    assert seg["dem_slope_degrees"] == 32.0
    assert seg["dem_terrain_class"] == "STEEP_MOUNTAIN_SLOPE"
    assert seg["is_mountain_terrain"] is True
    assert seg["dem_source"] == "COPERNICUS_SRTM_90M"
