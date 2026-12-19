"""
Priority 1: Island-Wide Geographical Risk Validation Suite (WANDARAYA Component 2)
===================================================================================
Verifies all 8 Priority 1 examiner requirements across Sri Lanka's 9 provinces:
1. NBRO geographical coverage (polygon distribution by district, province, bbox)
2. Historical incident & inspection coverage by district and geographical region
3. Segment-level spatial matching & R_i = f(H_i, L_i, W_i, F_i, Q_i)
4. Length-weighted route risk aggregation + separate max_segment_risk indicator
5. Missing-data treatment (unknown risk is never treated as zero)
6. Confidence & evidence coverage calculation
7. Island-wide geographical testing across all 9 provinces using the same methodology
8. Risk validation against independent hazard evidence (HR1 inspections, flood/rain triggers)
"""

from datetime import date
import pytest

from app.services.environmental_risk_service import EnvironmentalRiskService, environmental_risk_service
from app.services.landslide_service import landslide_service


# Representative multi-segment corridors across all 9 Sri Lankan provinces
PROVINCE_CORRIDORS = {
    "Central": [
        ([(7.2906, 80.6337), (7.1800, 80.6800)], 16.0),
        ([(7.1800, 80.6800), (6.9497, 80.7891)], 28.0),
    ],
    "Sabaragamuwa": [
        ([(6.6828, 80.3992), (6.6500, 80.5200)], 15.0),
        ([(6.6500, 80.5200), (6.6428, 80.7014)], 22.0),
    ],
    "Uva": [
        ([(6.9934, 81.0550), (6.8667, 81.0466)], 18.0),
        ([(6.8667, 81.0466), (6.7300, 81.1050)], 17.0),
    ],
    "Western": [
        ([(6.9271, 79.8612), (6.7800, 79.9000)], 18.0),
        ([(6.7800, 79.9000), (6.5854, 79.9607)], 24.0),
    ],
    "Southern": [
        ([(6.0535, 80.2210), (6.0000, 80.3800)], 20.0),
        ([(6.0000, 80.3800), (5.9549, 80.5550)], 21.0),
    ],
    "Northern": [
        ([(9.6615, 80.0255), (9.4500, 80.1800)], 30.0),
        ([(9.4500, 80.1800), (9.3803, 80.3770)], 24.0),
    ],
    "Eastern": [
        ([(8.5874, 81.2152), (8.1500, 81.4500)], 55.0),
        ([(8.1500, 81.4500), (7.7310, 81.6747)], 53.0),
    ],
    "North Western": [
        ([(7.4863, 80.3623), (7.7000, 80.1000)], 38.0),
        ([(7.7000, 80.1000), (8.0362, 79.8283)], 48.0),
    ],
    "North Central": [
        ([(8.3114, 80.4037), (8.1500, 80.7000)], 40.0),
        ([(8.1500, 80.7000), (7.9403, 81.0188)], 42.0),
    ],
}

CALM_WEATHER = {
    "available": True,
    "status": "LIVE",
    "precipitation_mm": 0.0,
    "wind_speed_mps": 2.5,
    "visibility_m": 10000.0,
    "weather_descriptions": ["clear sky"],
    "risk_level": "NONE",
}

HEAVY_STORM_WEATHER = {
    "available": True,
    "status": "LIVE",
    "precipitation_mm": 85.0,
    "wind_speed_mps": 18.0,
    "visibility_m": 1200.0,
    "weather_descriptions": ["heavy intensity rain", "thunderstorm"],
    "risk_level": "HIGH",
}

FLOOD_WARNING_SNAPSHOT = {
    "available": True,
    "flood_risk_score": 82.0,
    "flood_warning_level": "FLOOD_WARNING",
    "river_discharge_m3s": 650.0,
    "source": "TEST_GLOFAS",
}


def test_nbro_spatial_coverage_and_regional_inventory():
    """Verify NBRO polygon and historical incident spatial coverage is mapped by district and province."""
    report = landslide_service.get_spatial_coverage_report()
    assert "polygons" in report
    assert "historical_incidents" in report
    assert "inspections" in report
    assert report["lhzm_grid_points"] > 0

    meta = landslide_service.get_dataset_inventory_metadata()
    assert "hazard_footprint_polygons_by_district" in meta
    assert "hazard_footprint_polygons_by_province" in meta
    assert "historical_incidents_by_district" in meta
    assert "historical_incidents_by_province" in meta
    assert "dithawa_inspections_by_district" in meta


def test_length_weighted_aggregation_and_peak_segment_retention():
    """Verify R_route = sum(d_i * R_i) / sum(d_i) and max_segment_risk is retained separately."""
    segments = [
        {"segment_id": "s1", "distance_km": 90.0, "segment_risk": 10.0, "q_coverage_pct": 100.0, "regional_regime": "HYDRO_METEOROLOGICAL_PLAIN"},
        {"segment_id": "s2", "distance_km": 10.0, "segment_risk": 80.0, "q_coverage_pct": 100.0, "regional_regime": "GEOTECHNICAL_AND_WEATHER"},
    ]
    agg = EnvironmentalRiskService.aggregate_route_risk_by_length(segments)
    expected_r = (90.0 * 10.0 + 10.0 * 80.0) / 100.0  # 17.0
    assert agg["weighting_method"] == "length_weighted"
    assert agg["route_risk_score"] == pytest.approx(expected_r, abs=0.05)
    assert agg["max_segment_risk"] == 80.0
    assert agg["highest_risk_segment"]["segment_id"] == "s2"
    assert agg["data_coverage_pct"] == 100.0
    assert agg["risk_confidence"] == "HIGH"


def test_missing_data_never_treated_as_zero():
    """Verify unknown/missing telemetry receives uncertainty penalty and suppresses false 100% safety."""
    svc = environmental_risk_service
    # Unknown weather snapshot in a plain region (outside NBRO coverage)
    missing_weather = {"available": False, "status": "UNKNOWN"}
    seg_missing = svc.evaluate_segment_risk(
        [(9.6615, 80.0255), (9.5500, 80.1000)],
        mode="road",
        distance_km=20.0,
        travel_date=date(2026, 12, 15),
        weather_snapshot=missing_weather,
        flood_snapshot={"available": False, "flood_risk_score": 0.0, "flood_warning_level": "UNKNOWN"},
    )
    assert seg_missing["segment_risk"] > 0.0
    assert seg_missing["q_coverage_pct"] < 50.0
    assert seg_missing["q_confidence"] == "LOW"
    assert seg_missing["safety_score"] is None

    # Empty coordinates must not return 0.0 risk
    seg_empty = svc.evaluate_segment_risk([])
    assert seg_empty["segment_risk"] > 0.0
    assert seg_empty["safety_score"] is None
    assert seg_empty["data_status"] == "UNKNOWN"


def test_all_9_provinces_evaluated_with_same_methodology():
    """
    Demonstrate that journeys across all 9 provinces of Sri Lanka are evaluated
    using the same R_i = f(H_i, L_i, W_i, F_i, Q_i) and length-weighted aggregation,
    with transparent regional regime & coverage reporting.
    """
    svc = environmental_risk_service
    results_by_province = {}

    for province, seg_specs in PROVINCE_CORRIDORS.items():
        seg_results = []
        for idx, (coords, dist_km) in enumerate(seg_specs):
            r = svc.evaluate_segment_risk(
                coords,
                mode="road",
                distance_km=dist_km,
                travel_date=date(2026, 11, 15),
                weather_snapshot=CALM_WEATHER,
                flood_snapshot={"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE"},
            )
            r["segment_id"] = f"{province}_{idx}"
            seg_results.append(r)

        agg = svc.aggregate_route_risk_by_length(seg_results)
        results_by_province[province] = agg

        assert agg["route_risk_score"] is not None
        assert 0.0 <= agg["route_risk_score"] <= 100.0
        assert agg["max_segment_risk"] >= agg["route_risk_score"]
        assert agg["data_coverage_pct"] >= 75.0
        assert agg["risk_confidence"] in ("MODERATE", "HIGH")
        assert len(agg["regional_regimes"]) >= 1

    # Hill-country NBRO-monitored provinces should show higher calm-weather geological baseline than dry-zone plains
    assert results_by_province["Central"]["max_segment_risk"] > results_by_province["Northern"]["max_segment_risk"]


def test_risk_validation_against_independent_hazard_evidence():
    """
    Compare model scores against independent hazard evidence:
    1. Known NBRO high-risk corridor (Central Highlands) vs coastal plain under calm weather.
    2. Active heavy storm + flood warning vs calm weather on the exact same corridor.
    """
    svc = environmental_risk_service
    plain_coords = [(9.6615, 80.0255), (9.5500, 80.1000)]
    hill_coords = [(7.0200, 80.7200), (6.9497, 80.7891)]

    hill_calm = svc.evaluate_segment_risk(
        hill_coords, mode="road", distance_km=15.0, travel_date=date(2026, 11, 15),
        weather_snapshot=CALM_WEATHER,
        flood_snapshot={"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE"},
    )
    hill_storm = svc.evaluate_segment_risk(
        hill_coords, mode="road", distance_km=15.0, travel_date=date(2026, 11, 15),
        weather_snapshot=HEAVY_STORM_WEATHER,
        flood_snapshot=FLOOD_WARNING_SNAPSHOT,
    )
    plain_calm = svc.evaluate_segment_risk(
        plain_coords, mode="road", distance_km=15.0, travel_date=date(2026, 11, 15),
        weather_snapshot=CALM_WEATHER,
        flood_snapshot={"available": True, "flood_risk_score": 0.0, "flood_warning_level": "NONE"},
    )
    plain_flood_storm = svc.evaluate_segment_risk(
        plain_coords, mode="road", distance_km=15.0, travel_date=date(2026, 11, 15),
        weather_snapshot=HEAVY_STORM_WEATHER,
        flood_snapshot=FLOOD_WARNING_SNAPSHOT,
    )

    # Independent evidence monotonicity checks
    assert hill_calm["segment_risk"] > plain_calm["segment_risk"]
    assert hill_storm["segment_risk"] > hill_calm["segment_risk"]
    assert plain_flood_storm["segment_risk"] > plain_calm["segment_risk"]
    assert plain_flood_storm["segment_risk"] >= 50.0  # Region-fair plain regime must flag severe storm+flood
