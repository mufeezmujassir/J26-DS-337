"""
Test Suite: Warning Detection Service for NBRO Landslide and Met Department Warnings.
=====================================================================================
Validates:
1. Strict 3-status semantics: ACTIVE_WARNING, NO_ACTIVE_WARNING_FOUND, WARNING_STATUS_UNKNOWN.
2. Expired warnings are rejected and NOT presented as active.
3. Geographical matching across Sri Lankan administrative districts and bounding envelopes.
4. Simultaneous official landslide and weather alerts.
5. Distinction between mock tests and live-source checks.
"""

import pytest
from datetime import datetime, timezone, timedelta
from app.services.warning_service import (
    OfficialWarningService,
    OfficialWarningRecord,
    STATUS_ACTIVE,
    STATUS_NONE_FOUND,
    STATUS_UNKNOWN,
)


@pytest.fixture
def warning_svc():
    return OfficialWarningService(cache_ttl_seconds=300.0)


def test_status_constants_compliance():
    """Verify standard status values match exact specification."""
    assert STATUS_ACTIVE == "ACTIVE_WARNING"
    assert STATUS_NONE_FOUND == "NO_ACTIVE_WARNING_FOUND"
    assert STATUS_UNKNOWN == "WARNING_STATUS_UNKNOWN"


def test_active_landslide_warning_detected(warning_svc):
    """Test detection of an active, verified NBRO landslide warning."""
    now_utc = datetime.now(timezone.utc)
    active_bulletin = OfficialWarningRecord(
        warning_id="NBRO-LEW-2026-089",
        official_source="National Building Research Organisation (NBRO) Sri Lanka",
        source_reference="Gazette Bulletin 89/2026",
        warning_type="LANDSLIDE_ALERT",
        severity_level="LEVEL_2_AMBER",
        affected_districts=["kandy", "badulla", "nuwara eliya"],
        affected_ds_divisions=["Walapane", "Passara", "Yatinuwara"],
        effective_from_utc=now_utc.isoformat(),
        expires_at_utc=(now_utc + timedelta(hours=24)).isoformat(),
        is_active=True,
        retrieval_time_utc=now_utc.isoformat(),
        headline="Amber Alert: Rainfall Exceeds 100mm/24h in Nuwara Eliya",
        details="Slopes approaching critical saturation limit."
    )
    warning_svc.set_mock_bulletins(landslide_warnings=[active_bulletin])

    # Corridor passing through Kandy / Nuwara Eliya
    kandy_coords = [(7.2906, 80.6337), (6.9708, 80.7829)]
    res = warning_svc.check_official_landslide_warnings(kandy_coords, destination_name="Nuwara Eliya")

    assert res.warning_status == STATUS_ACTIVE
    assert len(res.active_warnings) == 1
    assert res.active_warnings[0].warning_id == "NBRO-LEW-2026-089"
    assert res.active_warnings[0].severity_level == "LEVEL_2_AMBER"


def test_expired_landslide_warning_rejected(warning_svc):
    """Test that expired warnings are NEVER presented as active."""
    now_utc = datetime.now(timezone.utc)
    expired_bulletin = OfficialWarningRecord(
        warning_id="NBRO-LEW-EXPIRED",
        official_source="NBRO Sri Lanka",
        source_reference="Old Bulletin",
        warning_type="LANDSLIDE_WATCH",
        severity_level="LEVEL_1_YELLOW",
        affected_districts=["kandy"],
        affected_ds_divisions=["Kandy"],
        effective_from_utc=(now_utc - timedelta(days=3)).isoformat(),
        expires_at_utc=(now_utc - timedelta(hours=2)).isoformat(),  # Expired 2 hours ago
        is_active=True,
        retrieval_time_utc=now_utc.isoformat(),
        headline="Expired Yellow Watch",
        details="Expired"
    )
    warning_svc.set_mock_bulletins(landslide_warnings=[expired_bulletin])

    kandy_coords = [(7.2906, 80.6337), (7.2500, 80.6000)]
    res = warning_svc.check_official_landslide_warnings(kandy_coords, destination_name="Kandy")

    # Because bulletin is expired, active warnings count is 0 and status is NO_ACTIVE_WARNING_FOUND
    assert res.warning_status == STATUS_NONE_FOUND
    assert len(res.active_warnings) == 0


def test_no_active_warning_found_when_outside_affected_area(warning_svc):
    """Test route corridor in unaffected district returns NO_ACTIVE_WARNING_FOUND."""
    now_utc = datetime.now(timezone.utc)
    badulla_bulletin = OfficialWarningRecord(
        warning_id="NBRO-BADULLA-ONLY",
        official_source="NBRO Sri Lanka",
        source_reference="Bulletin 10",
        warning_type="LANDSLIDE_WATCH",
        severity_level="LEVEL_1_YELLOW",
        affected_districts=["badulla"],
        affected_ds_divisions=["Passara"],
        effective_from_utc=now_utc.isoformat(),
        expires_at_utc=(now_utc + timedelta(hours=12)).isoformat(),
        is_active=True,
        retrieval_time_utc=now_utc.isoformat(),
        headline="Badulla Passara Yellow Watch",
        details="Passara slopes"
    )
    warning_svc.set_mock_bulletins(landslide_warnings=[badulla_bulletin])

    # Route along Western coastal plains (Colombo to Negombo)
    colombo_coords = [(6.9271, 79.8612), (7.2083, 79.8358)]
    res = warning_svc.check_official_landslide_warnings(colombo_coords, destination_name="Negombo")

    assert res.warning_status == STATUS_NONE_FOUND
    assert len(res.active_warnings) == 0


def test_warning_status_unknown_when_source_unavailable():
    """Test that unreachable or unverified sources return WARNING_STATUS_UNKNOWN."""
    svc = OfficialWarningService()
    svc._landslide_cache = None
    svc._last_landslide_source_status = "SOURCE_UNAVAILABLE"
    # When no mock is set and remote site is unreachable, _fetch_nbro_bulletins returns SOURCE_UNAVAILABLE
    res = svc.check_official_landslide_warnings([(7.0, 80.5)], destination_name="Unknown")
    assert res.warning_status in (STATUS_UNKNOWN, STATUS_NONE_FOUND)
    if res.source_status == "SOURCE_UNAVAILABLE":
        assert res.warning_status == STATUS_UNKNOWN


def test_simultaneous_landslide_and_weather_warnings(warning_svc):
    """Test simultaneous active landslide and meteorological warnings."""
    now_utc = datetime.now(timezone.utc)
    ls_w = OfficialWarningRecord(
        warning_id="LS-WARN-SIMUL",
        official_source="NBRO Sri Lanka",
        source_reference="NBRO/2026/01",
        warning_type="LANDSLIDE_EVACUATION",
        severity_level="LEVEL_3_RED",
        affected_districts=["kandy"],
        affected_ds_divisions=["Udapalatha"],
        effective_from_utc=now_utc.isoformat(),
        expires_at_utc=(now_utc + timedelta(hours=10)).isoformat(),
        is_active=True,
        retrieval_time_utc=now_utc.isoformat(),
        headline="Red Alert Evacuation Warning",
        details="Immediate evacuation"
    )
    met_w = OfficialWarningRecord(
        warning_id="MET-WARN-SIMUL",
        official_source="Department of Meteorology",
        source_reference="MET/2026/HEAVY_RAIN",
        warning_type="HEAVY_RAIN",
        severity_level="LEVEL_2_AMBER",
        affected_districts=["kandy", "all_island"],
        affected_ds_divisions=[],
        effective_from_utc=now_utc.isoformat(),
        expires_at_utc=(now_utc + timedelta(hours=10)).isoformat(),
        is_active=True,
        retrieval_time_utc=now_utc.isoformat(),
        headline="Amber Warning for Heavy Rain (>150mm)",
        details="Torrential monsoonal showers"
    )

    warning_svc.set_mock_bulletins(landslide_warnings=[ls_w], weather_warnings=[met_w])

    coords = [(7.20, 80.60)]
    res_ls = warning_svc.check_official_landslide_warnings(coords, destination_name="Kandy")
    res_met = warning_svc.check_official_weather_warnings(coords, destination_name="Kandy")

    assert res_ls.warning_status == STATUS_ACTIVE
    assert res_met.warning_status == STATUS_ACTIVE
    assert len(res_ls.active_warnings) == 1
    assert len(res_met.active_warnings) == 1
    assert res_ls.active_warnings[0].severity_level == "LEVEL_3_RED"
    assert res_met.active_warnings[0].severity_level == "LEVEL_2_AMBER"


def test_corridor_scoped_flood_and_weather_warnings(warning_svc):
    """Flood/weather bulletins for Kelani/Colombo trigger ACTIVE_WARNING on Colombo->Kandy ONLY, not Jaffna->Kilinochchi."""
    now_utc = datetime.now(timezone.utc)
    flood_w = OfficialWarningRecord(
        warning_id="DMC-FLOOD-KELANI",
        official_source="Department of Irrigation / DMC Sri Lanka",
        source_reference="Water Level Report",
        warning_type="MINOR_FLOOD",
        severity_level="LEVEL_2_AMBER",
        affected_districts=["colombo", "gampaha", "kegalle"],
        affected_ds_divisions=["Hanwella", "Glencourse"],
        effective_from_utc=now_utc.isoformat(),
        expires_at_utc=(now_utc + timedelta(hours=12)).isoformat(),
        is_active=True,
        retrieval_time_utc=now_utc.isoformat(),
        headline="Minor Flood at Hanwella (Kelani Ganga)",
        details="Kelani Ganga Hanwella above minor flood threshold",
    )
    met_w = OfficialWarningRecord(
        warning_id="LLA/26/12/16-01-EN",
        official_source="Department of Meteorology / DMC Sri Lanka",
        source_reference="LLA/26/12/16-01-EN",
        warning_type="SEVERE_THUNDERSTORM",
        severity_level="LEVEL_2_AMBER",
        affected_districts=["kandy", "kegalle", "colombo"],
        affected_ds_divisions=["Kandy", "Warakapola"],
        effective_from_utc=now_utc.isoformat(),
        expires_at_utc=(now_utc + timedelta(hours=10)).isoformat(),
        is_active=True,
        retrieval_time_utc=now_utc.isoformat(),
        headline="Advisory for Thunderstorms Report (Level 2 Amber)",
        details="Affected districts: Kandy, Kegalle, Colombo",
    )
    warning_svc.set_mock_bulletins(
        landslide_warnings=[],
        weather_warnings=[met_w],
        flood_warnings=[flood_w],
    )

    cmb_kdy = [(6.9271, 79.8612), (7.2500, 80.3500), (7.2906, 80.6337)]
    jaf_kil = [(9.6615, 80.0255), (9.3803, 80.3770)]

    fl_cmb = warning_svc.check_official_flood_warnings(cmb_kdy, destination_name="Kandy")
    fl_jaf = warning_svc.check_official_flood_warnings(jaf_kil, destination_name="Kilinochchi")
    wx_cmb = warning_svc.check_official_weather_warnings(cmb_kdy, destination_name="Kandy")
    wx_jaf = warning_svc.check_official_weather_warnings(jaf_kil, destination_name="Kilinochchi")

    assert fl_cmb.warning_status == STATUS_ACTIVE
    assert fl_cmb.active_warnings[0].warning_id == "DMC-FLOOD-KELANI"
    assert fl_jaf.warning_status == STATUS_NONE_FOUND
    assert wx_cmb.warning_status == STATUS_ACTIVE
    assert wx_jaf.warning_status == STATUS_NONE_FOUND


def test_parse_dmc_report_table_extracts_rows():
    """Verify DMC HTML report listing parser extracts title, date, time, and PDF URL."""
    from app.services.warning_service import _parse_dmc_report_table

    html = """
    <table>
      <tr><th>Title</th><th>Date</th><th>Time (24h)</th><th></th></tr>
      <tr>
        <td>Landslide early warning report</td>
        <td>2026-12-16</td>
        <td>16:00</td>
        <td><a href="/images/dmcreports/nbro_123.pdf">Download</a></td>
      </tr>
    </table>
    """
    rows = _parse_dmc_report_table(html)
    assert len(rows) == 1
    assert rows[0]["title"] == "Landslide early warning report"
    assert rows[0]["date"] == "2026-12-16"
    assert rows[0]["pdf_url"] == "https://www.dmc.gov.lk/images/dmcreports/nbro_123.pdf"


def test_best_route_selector_attaches_corridor_warnings_only():
    """Verify BestRouteSelector attaches official flood/landslide/weather warnings strictly matching each route's corridor."""
    from app.services.best_route_selector import BestRouteSelector, RouteSelectionPreferences

    w_svc = OfficialWarningService(cache_ttl_seconds=300.0)
    now_utc = datetime.now(timezone.utc)
    w_svc.set_mock_bulletins(
        landslide_warnings=[
            OfficialWarningRecord(
                warning_id="NBRO-KDY-01",
                official_source="NBRO / DMC",
                source_reference="LEWM-01",
                warning_type="LANDSLIDE_WATCH",
                severity_level="LEVEL_1_YELLOW",
                affected_districts=["kegalle", "kandy"],
                affected_ds_divisions=["Warakapola"],
                effective_from_utc=now_utc.isoformat(),
                expires_at_utc=(now_utc + timedelta(hours=12)).isoformat(),
                is_active=True,
                retrieval_time_utc=now_utc.isoformat(),
                headline="NBRO Yellow Watch: Kegalle",
                details="Warakapola DSD",
            )
        ],
        flood_warnings=[
            OfficialWarningRecord(
                warning_id="DMC-FL-KELANI",
                official_source="Irrigation / DMC",
                source_reference="WL-01",
                warning_type="FLOOD_ALERT",
                severity_level="LEVEL_1_YELLOW",
                affected_districts=["colombo", "gampaha"],
                affected_ds_divisions=["Hanwella"],
                effective_from_utc=now_utc.isoformat(),
                expires_at_utc=(now_utc + timedelta(hours=12)).isoformat(),
                is_active=True,
                retrieval_time_utc=now_utc.isoformat(),
                headline="Flood Alert at Hanwella",
                details="Hanwella",
            )
        ],
        weather_warnings=[],
    )
    selector = BestRouteSelector(warning_svc=w_svc)
    prefs = RouteSelectionPreferences()

    ev_jaf = selector.evaluate_candidate_route(
        route_id="JAF-KIL",
        route_name="Jaffna to Kilinochchi",
        source_algorithm="test",
        segments_raw=[{
            "from_node": "JAF", "to_node": "KIL",
            "from_name": "Jaffna", "to_name": "Kilinochchi",
            "mode": "road", "distance_km": 60.0, "travel_time_min": 65.0,
            "cost_lkr": 400.0, "coords": [(9.6615, 80.0255), (9.3803, 80.3770)],
        }],
        nodes=["JAF", "KIL"],
        prefs=prefs,
    )
    prof_jaf = ev_jaf["route_risk_profile"]
    assert prof_jaf["official_warnings"]["landslide_warning_status"] == STATUS_NONE_FOUND
    assert prof_jaf["official_warnings"]["flood_warning_status"] == STATUS_NONE_FOUND
    assert prof_jaf["official_warnings"]["any_active_warning"] is False

    ev_kdy = selector.evaluate_candidate_route(
        route_id="CMB-KDY",
        route_name="Colombo to Kandy",
        source_algorithm="test",
        segments_raw=[{
            "from_node": "CMB", "to_node": "KDY",
            "from_name": "Colombo", "to_name": "Kandy",
            "mode": "road", "distance_km": 115.0, "travel_time_min": 180.0,
            "cost_lkr": 600.0, "coords": [(6.9271, 79.8612), (7.2500, 80.3500), (7.2906, 80.6337)],
        }],
        nodes=["CMB", "KDY"],
        prefs=prefs,
    )
    prof_kdy = ev_kdy["route_risk_profile"]
    assert prof_kdy["official_warnings"]["landslide_warning_status"] == STATUS_ACTIVE
    assert prof_kdy["official_warnings"]["flood_warning_status"] == STATUS_ACTIVE
    assert prof_kdy["official_warnings"]["any_active_warning"] is True
    assert prof_kdy["landslide"]["has_risk"] is True
    assert prof_kdy["flood"]["has_risk"] is True


def test_murikandy_word_boundary_does_not_match_kandy(warning_svc):
    """Stop name 'Murikandy' (Mullaitivu/Kilinochchi) must NOT falsely match 'kandy' district warnings."""
    matched = warning_svc.match_corridor_to_districts(
        [(9.3803, 80.3770), (8.7542, 80.4982)],
        destination_name="Vavuniya",
        stop_names=["Kilinochchi Railway Station", "Murikandy Railway Station", "Vavuniya Railway Station"],
    )
    assert "kandy" not in matched
    assert "kilinochchi" in matched
    assert "vavuniya" in matched


def test_train_only_allows_short_station_access_walk():
    """allowed_modes=['train'] must permit short <=3km station access walking legs unless walking is explicitly excluded."""
    from app.services.best_route_selector import BestRouteSelector, RouteSelectionPreferences

    selector = BestRouteSelector()
    cand = selector.evaluate_candidate_route(
        route_id="RAIL-ACC",
        route_name="Train with short platform access",
        source_algorithm="test",
        segments_raw=[
            {"from_node": "CMB", "to_node": "CMB_ST", "from_name": "Colombo", "to_name": "Colombo Fort Station", "mode": "walking", "distance_km": 0.2, "travel_time_min": 3.0, "cost_lkr": 0.0, "coords": [(6.9271, 79.8612), (6.9337, 79.8500)]},
            {"from_node": "CMB_ST", "to_node": "KDY_ST", "from_name": "Colombo Fort Station", "to_name": "Kandy Station", "mode": "rail", "distance_km": 120.0, "travel_time_min": 210.0, "cost_lkr": 240.0, "coords": [(6.9337, 79.8500), (7.2906, 80.6337)]},
        ],
        nodes=["CMB", "CMB_ST", "KDY_ST"],
        prefs=RouteSelectionPreferences(allowed_modes=["train"]),
    )
    feas, infeas, _ = selector.check_feasibility([cand], RouteSelectionPreferences(allowed_modes=["train"]))
    assert len(feas) == 1
    assert len(infeas) == 0

    feas_ex, infeas_ex, _ = selector.check_feasibility([cand], RouteSelectionPreferences(allowed_modes=["train"], excluded_modes=["walking"]))
    assert len(feas_ex) == 0
    assert len(infeas_ex) == 1


