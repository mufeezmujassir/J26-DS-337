"""
Generates Component2_Risk_and_Safety_Methodology_Report.pdf
containing exact Flood Risk, Landslide Risk, DEM Slope, Total Risk & Safety formulas,
plus live/real verification results across two contrasting Sri Lankan corridors.
"""

import os
import sys
from datetime import datetime, timezone

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.services.environmental_risk_service import environmental_risk_service
from app.services.landslide_service import landslide_service


def run_corridor_test(name: str, coords, dist_km: float, region_key: str):
    ev = landslide_service.evaluate_segment_hazard_evidence(coords)
    seg = environmental_risk_service.evaluate_segment_risk(coords, mode="road", distance_km=dist_km)
    seg["segment_id"] = name
    agg = environmental_risk_service.aggregate_route_risk_by_length([seg])
    three_stage = environmental_risk_service.evaluate_three_stage_landslide_pipeline(
        coords,
        rain_1h_mm=0.0,
        rain_24h_mm=float(seg.get("w_rain_trigger") or 0.0),
        cum_event_rain_mm=float(seg.get("w_rain_trigger") or 0.0),
        event_duration_hours=48.0,
        region_key=region_key,
    )
    return {"name": name, "ev": ev, "seg": seg, "agg": agg, "three_stage": three_stage}


def build_pdf(output_path: str) -> None:
    t1 = run_corridor_test(
        "Kandy -> Nuwara Eliya (Hill Country)",
        [(7.2906, 80.6337), (7.1800, 80.6800), (7.0200, 80.7200), (6.9497, 80.7891)],
        dist_km=44.0,
        region_key="CENTRAL_HIGHLANDS",
    )
    t2 = run_corridor_test(
        "Anuradhapura -> Jaffna (Northern Plain)",
        [(8.3114, 80.4037), (8.7514, 80.4971), (9.3803, 80.3770), (9.6651, 80.0093)],
        dist_km=195.0,
        region_key="GENERAL_SLOPE",
    )

    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=1.8 * cm,
        rightMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleCustom",
        parent=styles["Title"],
        fontSize=17,
        leading=21,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "H2Custom",
        parent=styles["Heading2"],
        fontSize=12.5,
        leading=16,
        textColor=colors.HexColor("#0369A1"),
        spaceBefore=12,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "BodyCustom",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=5,
    )

    def make_table(data, col_widths):
        tbl = Table(data, colWidths=col_widths)
        tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ])
        )
        return tbl

    story = []
    story.append(Paragraph("WANDARAYA Component 2: Flood Risk, Landslide Risk &amp; Route Safety Methodology", title_style))
    story.append(
        Paragraph(
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | "
            "Zero-Fabrication Multi-Objective Environmental Risk Engine",
            body_style,
        )
    )
    story.append(Spacer(1, 6))

    # Section 1: Flood Risk
    story.append(Paragraph("1. How Flood Risk (F_i) Is Obtained and Measured", h2_style))
    story.append(
        Paragraph(
            "Flood risk (0-100) is evaluated by <b>FloodWarningService</b> (<i>flood_warning_service.py</i>) and "
            "<b>OfficialWarningService</b> (<i>warning_service.py</i>) using live hydrological feeds (never simulated):",
            body_style,
        )
    )
    flood_tbl = make_table(
        [
            ["Source / Rule", "How It Works", "Output / Threshold"],
            ["1. Google Flood Hub", "Queries floodforecasting.googleapis.com/v1 when GOOGLE_FLOOD_API_KEY is configured.", "EXTREME->90, WARNING->72, WATCH->45; else UNCONFIGURED"],
            ["2. Open-Meteo GloFAS v4", "Live river discharge Q (m3/s), seasonal mean, p75, and peak Q_max; effective_base = max(mean, p75, 15.0).", "Requires Q_max>=25 or Q>=20 m3/s; ratio=Q/base"],
            ["3. Surge Classification", "SEVERE: peak_ratio>=3.25 or ratio>=2.75 (85-100); WARNING: >=2.00/1.75 (60-84); WATCH: >=1.35/1.25 (35-59).", "Normal baseflow returns 0-18 (NONE)"],
            ["4. GDACS & Official DMC", "GDACS LKA flood feed + DMC Flood/River bulletins (report_type_id=6) matched to DMC_RIVER_STATIONS.", "Upgrades route status to RISK_DETECTED if active"],
        ],
        [4.0 * cm, 7.6 * cm, 5.6 * cm],
    )
    story.append(flood_tbl)

    # Section 2: Landslide Risk & DEM
    story.append(Paragraph("2. How Landslide Risk (H_i, L_i, W_i) &amp; Terrain Are Identified", h2_style))
    story.append(
        Paragraph(
            "Landslide exposure is measured spatially along every route segment by <b>LandslideService</b> "
            "(<i>landslide_service.py</i>), <b>ElevationService</b> (<i>elevation_service.py</i>), and "
            "<b>EnvironmentalRiskService</b> (<i>environmental_risk_service.py</i>):",
            body_style,
        )
    )
    ls_tbl = make_table(
        [
            ["Factor", "Data Source &amp; Spatial Method", "Scoring Logic"],
            ["H_i (Susceptibility)", "194,016 NBRO 1:50,000 LHZM grid points + 3,347 Dithawa inspections (HR1/HR2/HR3).", "max(h_lhzm, 0.90 * h_insp) + 5.0 boost (0-100)"],
            ["L_i (Shape &amp; History)", "1,967 NBROPolygon Shapely footprints + 20,364 incidents (2011-2026) with temporal decay.", "Polygon intersect/<=250m -> 85; <=600m -> 60; <=1000m -> 35"],
            ["DEM Slope (All-Island)", "Copernicus/SRTM 90m 5-point stencil (compute_slope_from_stencil) across all 25 districts.", "Steep >=25 deg or >=600m &amp; >=15 deg -> slope boost under rain"],
            ["3-Stage Alert Pipeline", "Stage 1: NBRO 75/100/150mm 24h &amp; 75mm 1h; Stage 2: E = alpha * D^gamma; Stage 3: 24h forecast.", "Captures both sudden 1h spikes and multi-day saturation"],
        ],
        [4.0 * cm, 7.6 * cm, 5.6 * cm],
    )
    story.append(ls_tbl)

    # Section 3: Total Risk & Safety
    story.append(Paragraph("3. How Total Route Risk (R_route) and Safety Score Are Calculated", h2_style))
    story.append(
        Paragraph(
            "<b>Segment Risk (R_i):</b><br/>"
            "- <b>GEOTECHNICAL_AND_WEATHER</b> (NBRO-covered slope districts): "
            "geo_base = 0.62*H_i + 0.38*L_i; rain_amp = 0.38 + 0.42*min(1, w_rain/75); "
            "dyn_geo = min(100, geo_base*rain_amp + 0.35*w_rain); R_i = 0.68*dyn_geo + 0.32*w_ctx + uncertainty_penalty "
            "(blended with F_i if flood warning is active).<br/>"
            "- <b>HYDRO_METEOROLOGICAL_PLAIN</b> (outside NBRO LHZM): "
            "R_i = 0.65*w_rain + 0.35*w_ctx (+10 storm boost + DEM slope boost if steep + F_i flood blend).<br/>"
            "<b>Route Aggregation:</b> R_route = sum(d_i * R_i) / sum(d_i), while <b>max_segment_risk</b> is retained separately so a dangerous segment is never hidden by averaging.<br/>"
            "<b>Safety Score &amp; Missing Data:</b> SafetyScore = 100 - R_route (withheld as None if data coverage &lt; 50%). "
            "Missing weather applies a +15.0 uncertainty penalty (never treated as 0 risk). "
            "<b>NO_RISK_DETECTED</b> means no risk was detected by the available assessment, not a guarantee of absolute safety.",
            body_style,
        )
    )

    # Section 4: Two-Place Verification
    story.append(Paragraph("4. Real Two-Place Verification Results (Hill Country vs. Northern Plain)", h2_style))
    comp_tbl = make_table(
        [
            ["Metric", t1["name"], t2["name"]],
            ["Regional Regime", t1["seg"]["regional_regime"], t2["seg"]["regional_regime"]],
            ["NBRO LHZM Covered", str(t1["ev"]["lhzm_covered"]), str(t2["ev"]["lhzm_covered"])],
            ["NBRO Polygons / Closest", f"{t1['ev']['polygon_count']} ({t1['ev']['closest_polygon_m']} m)", f"{t2['ev']['polygon_count']} ({t2['ev']['closest_polygon_m']})"],
            ["Incidents / Inspections", f"{t1['ev']['incident_count']} / {t1['ev']['inspection_count']}", f"{t2['ev']['incident_count']} / {t2['ev']['inspection_count']}"],
            ["H_i / L_i Scores", f"{t1['ev']['h_susceptibility']} / {t1['ev']['e_historical_evidence']}", f"{t2['ev']['h_susceptibility']} / {t2['ev']['e_historical_evidence']}"],
            ["Flood Source / Level / F_i", f"{t1['seg']['flood_source']} / {t1['seg']['flood_warning_level']} / {t1['seg']['f_flood_risk']}", f"{t2['seg']['flood_source']} / {t2['seg']['flood_warning_level']} / {t2['seg']['f_flood_risk']}"],
            ["DEM Elevation / Slope", f"{t1['seg']['dem_elevation_m']} m / {t1['seg']['dem_slope_degrees']} deg", f"{t2['seg']['dem_elevation_m']} m / {t2['seg']['dem_slope_degrees']} deg"],
            ["Route Risk (R_route)", str(t1["agg"]["route_risk_score"]), str(t2["agg"]["route_risk_score"])],
            ["Max Segment Risk", str(t1["agg"]["max_segment_risk"]), str(t2["agg"]["max_segment_risk"])],
            ["Safety Score (100 - R)", str(t1["agg"]["safety_score"]), str(t2["agg"]["safety_score"])],
            ["Coverage % / Confidence", f"{t1['agg']['data_coverage_pct']}% ({t1['agg']['risk_confidence']})", f"{t2['agg']['data_coverage_pct']}% ({t2['agg']['risk_confidence']})"],
            ["Stage 1 / Stage 2 E-D", f"{t1['three_stage']['stage_1_operational_nbro']['level']} / triggered={t1['three_stage']['stage_2_probabilistic_ed_curve']['triggered']}", f"{t2['three_stage']['stage_1_operational_nbro']['level']} / triggered={t2['three_stage']['stage_2_probabilistic_ed_curve']['triggered']}"],
        ],
        [4.6 * cm, 6.3 * cm, 6.3 * cm],
    )
    story.append(comp_tbl)
    story.append(Spacer(1, 8))
    story.append(
        Paragraph(
            "<b>Interpretation:</b> Kandy -> Nuwara Eliya is evaluated under GEOTECHNICAL_AND_WEATHER with direct NBRO "
            "polygon/LHZM/inspection evidence, while Anuradhapura -> Jaffna is evaluated transparently under "
            "HYDRO_METEOROLOGICAL_PLAIN without fabricating landslide zonation.",
            body_style,
        )
    )

    doc.build(story)


if __name__ == "__main__":
    root_dir = os.path.dirname(backend_dir)
    out_pdf = os.path.join(root_dir, "Component2_Risk_and_Safety_Methodology_Report.pdf")
    build_pdf(out_pdf)
    print(f"PDF_CREATED: {out_pdf}")
