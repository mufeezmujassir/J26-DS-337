"""
Script to generate the complete SLIIT IT4010 Research Report Word document (.docx)
for Component 2: Transportation Route Optimization Agent
Including all 16 Data EDA and Model EDA figures, formatted tables, detailed text,
and academic typography.
"""

import os
import sys
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, hex_color):
    """Set background color of a table cell."""
    tcPr = cell._element.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Set inner padding for a table cell (in dxa: 20 dxa = 1 pt)."""
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)

def set_table_borders(table, color="D3D3D3"):
    """Set subtle light gray borders for the entire table."""
    tblPr = table._element.xpath('w:tblPr')
    if tblPr:
        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
            f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{color}"/>'
            f'<w:left w:val="none"/>'
            f'<w:right w:val="none"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
            f'<w:insideV w:val="none"/>'
            f'</w:tblBorders>'
        )
        tblPr[0].append(borders)

def format_row(row, is_header=False, bg_color=None, font_size=9.5):
    """Apply styling to all cells in a table row."""
    for cell in row.cells:
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell, top=110, bottom=110, left=140, right=140)
        if bg_color:
            set_cell_background(cell, bg_color)
        for p in cell.paragraphs:
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            for run in p.runs:
                run.font.name = "Arial"
                run.font.size = Pt(font_size)
                if is_header:
                    run.font.bold = True
                    run.font.color.rgb = RGBColor(255, 255, 255)
                else:
                    run.font.color.rgb = RGBColor(40, 40, 40)

def add_styled_heading(doc, text, level):
    """Add a heading with custom academic typography and deep-navy styling."""
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = "Arial"
    run.font.bold = True
    
    if level == 1:
        p.paragraph_format.space_before = Pt(16)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(27, 54, 93) # Deep Navy
    elif level == 2:
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run.font.size = Pt(12)
        run.font.color.rgb = RGBColor(33, 33, 33)
    elif level == 3:
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        run.font.size = Pt(10.5)
        run.font.color.rgb = RGBColor(55, 71, 79)
    return p

def add_body_p(doc, text, bold_prefix=None, space_after=5):
    """Add a standard academic body paragraph."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    
    if bold_prefix:
        r_bold = p.add_run(bold_prefix)
        r_bold.font.name = "Arial"
        r_bold.font.size = Pt(10)
        r_bold.font.bold = True
        r_bold.font.color.rgb = RGBColor(30, 30, 30)
        
    r_text = p.add_run(text)
    r_text.font.name = "Arial"
    r_text.font.size = Pt(10)
    r_text.font.color.rgb = RGBColor(40, 40, 40)
    return p

def add_figure(doc, img_path, fig_num, caption_text, width_inches=6.0):
    """Insert a centered figure image with a caption below it."""
    if not os.path.exists(img_path):
        print(f"Warning: Figure not found at {img_path}")
        return
        
    p_img = doc.add_paragraph()
    p_img.paragraph_format.space_before = Pt(10)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.keep_with_next = True
    
    run_img = p_img.add_run()
    run_img.add_picture(img_path, width=Inches(width_inches))
    
    p_cap = doc.add_paragraph()
    p_cap.paragraph_format.space_before = Pt(2)
    p_cap.paragraph_format.space_after = Pt(12)
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    r_cap_lbl = p_cap.add_run(f"Figure {fig_num}: ")
    r_cap_lbl.font.name = "Arial"
    r_cap_lbl.font.size = Pt(9)
    r_cap_lbl.font.bold = True
    r_cap_lbl.font.color.rgb = RGBColor(27, 54, 93)
    
    r_cap_desc = p_cap.add_run(caption_text)
    r_cap_desc.font.name = "Arial"
    r_cap_desc.font.size = Pt(9)
    r_cap_desc.font.italic = True
    r_cap_desc.font.color.rgb = RGBColor(70, 70, 70)

def build_component2_docx(output_path):
    print(f"Starting Document Generation: {output_path}")
    doc = Document()
    
    # Configure 1-inch standard academic margins
    sections = doc.sections
    for s in sections:
        s.top_margin = Inches(1.0)
        s.bottom_margin = Inches(1.0)
        s.left_margin = Inches(1.0)
        s.right_margin = Inches(1.0)
        
    img_dir = os.path.join(os.path.dirname(__file__), "..", "docs", "eda_figures")

    # Document Header / Metadata Block
    def add_meta_line(lbl, val):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2)
        r1 = p.add_run(lbl)
        r1.font.name = "Arial"
        r1.font.bold = True
        r1.font.size = Pt(11)
        r1.font.color.rgb = RGBColor(27, 54, 93)
        r2 = p.add_run(val)
        r2.font.name = "Arial"
        r2.font.size = Pt(11)
        r2.font.color.rgb = RGBColor(33, 33, 33)

    add_meta_line("Project ID: ", "J26-DS-337")
    add_meta_line("Project Title: ", "WANDARAYA: Intelligent Context-Aware Tourism Planning, Dynamic Replanning & Multi-Agent Intelligence Platform for Sri Lanka")
    add_meta_line("Component Name: ", "Component 2: Transportation Route Optimization Agent")
    add_meta_line("Author / Component Lead: ", "Abdullah Suhry (Research Team Member, Component 2 Lead)")
    
    p_div = doc.add_paragraph()
    p_div.paragraph_format.space_before = Pt(4)
    p_div.paragraph_format.space_after = Pt(14)
    r_div = p_div.add_run("―" * 60)
    r_div.font.color.rgb = RGBColor(180, 180, 180)

    # =========================================================
    # 1. INTRODUCTION
    # =========================================================
    add_styled_heading(doc, "1. Introduction", level=1)
    
    add_styled_heading(doc, "1.1. Background:", level=2)
    add_body_p(doc, 
        "Tourism and nationwide transportation serve as critical socio-economic catalysts for Sri Lanka, attracting over two million "
        "international visitors annually and interconnecting complex provincial transit corridors. However, navigating Sri Lanka’s geographical "
        "terrain presents severe logistical and environmental hazards. The Central Highlands (spanning Kandy, Nuwara Eliya, Badulla, Kegalle, "
        "and Ratnapura districts) are characterized by steep, fractured geological formations subject to intense tropical precipitation during "
        "the South-West (May–September) and North-East (December–February) monsoons. In these regions, rainfall regularly triggers cutting failures "
        "along hillside roads, deep-seated landslides, and flash flooding, turning major arterial corridors into life-threatening bottlenecks."
    )
    add_body_p(doc,
        "Concurrently, travelers face a fragmented national transit landscape. Public passenger transportation is bifurcated between the National "
        "Transport Commission (NTC) inter-provincial bus network—which operates under discrete, regulated fare-stage gazettes—and Sri Lanka Railways (SLR)—"
        "which calculates passenger ticket tariffs via non-linear, distance-tiered fare brackets. Meanwhile, private vehicular transit (rental cars, vans, "
        "and motorcycles) is subject to dynamic retail fuel tariffs governed by the Ceylon Petroleum Corporation (Ceypetco) and significant fuel economy "
        "degradation caused by mountainous vertical gradients. Existing commercial routing systems (such as Google Maps or Waze) plan routes strictly on "
        "travel time or physical distance, remaining oblivious to geological slope instabilities, live meteorological rainfall triggers, official disaster "
        "bulletins, and multi-tier public transit ticketing structures. Consequently, there is an urgent scientific and practical need for an intelligent "
        "Transportation Route Optimization Agent tailored to Sri Lankan conditions."
    )

    add_styled_heading(doc, "1.2. Research Problem:", level=2)
    add_body_p(doc,
        "Conventional navigation and route-planning platforms exhibit three fundamental limitations when deployed in environmentally vulnerable island "
        "environments such as Sri Lanka:"
    )
    add_body_p(doc,
        "Standard shortest-path algorithms evaluate edges based purely on static Euclidean distance or free-flow vehicle velocity. "
        "During monsoon surges, a route that saves 10 minutes often traverses an active landslide corridor with saturated cut-slopes, directly exposing "
        "commuters to fatal slope failures.",
        bold_prefix="1. Environmental Hazard Blindness: "
    )
    add_body_p(doc,
        "Commuters and tourists cannot directly compare public transit options with private driving. Public bus fares follow discrete "
        "regulatory stages (Stages 1 through 350) rather than continuous distance, railway tickets follow distance brackets with class differentiation, and "
        "private driving requires vehicle-specific fuel estimation that accounts for local retail fuel tariffs and terrain-induced fuel consumption increases. "
        "There is no unified platform capable of calculating and comparing both regulated passenger ticket fares and private fuel costs.",
        bold_prefix="2. Economic & Transit Fragmentation: "
    )
    add_body_p(doc,
        "Naive hazard-avoidance algorithms often execute unconstrained avoidance, routing vehicles on 5-to-8-hour detours around "
        "entire mountain ranges to avoid minor localized risks. A viable transportation optimization agent must balance safety against journey practicality "
        "through mathematically bounded Pareto-optimal route selection.",
        bold_prefix="3. The 'Detour Absurdity' Phenomenon: "
    )
    add_body_p(doc,
        "Component 2 (Transportation Route Optimization Agent) addresses this research problem by formulating a Risk-Aware Adaptive Genetic Route Optimizer "
        "(RAGRO) and a multi-attribute multimodal network engine. It fuses 16 years of geotechnical disaster records, real-time meteorological sensor feeds, "
        "official public transit fare gazettes, and private vehicle fuel models under a strict <= 130% practical distance-detour guardrail."
    )

    add_styled_heading(doc, "1.3. Objectives:", level=2)
    add_body_p(doc,
        "The overarching WANDARAYA research project is partitioned into four primary research objectives across the research team:"
    )

    # Objectives Table
    tbl_obj = doc.add_table(rows=5, cols=3)
    tbl_obj.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl_obj)

    headers_obj = ["It Number", "Objective", "Objective number"]
    for i, h in enumerate(headers_obj):
        tbl_obj.rows[0].cells[i].paragraphs[0].text = h
    format_row(tbl_obj.rows[0], is_header=True, bg_color="1B365D")

    data_obj = [
        ("[Team Member 1 IT Number]", "Context-Aware Recommendation Engine & Long-Term Weather Intelligence: Synthesize tourism knowledge bases, vector embeddings, and seasonal district-level climate models to generate personalized itineraries.", "1"),
        ("[Your IT Number]\n(Component 2)", "Transportation Route Optimization Agent: Develop a risk-aware multimodal route optimization engine combining geotechnical hazard zonation (NBRO), live weather telemetry, regulated transit tariffs (NTC/SLR), vehicle fuel models (Ceypetco), and RAGRO genetic optimization under practical detour guardrails.", "2"),
        ("[Team Member 3 IT Number]", "Emotion-Aware Dynamic Personalization & Group Sentiment Modeling: Model group dynamics, sentiment analysis, and emotional satisfaction to dynamically adapt tourism recommendations.", "3"),
        ("[Team Member 4 IT Number]", "Dynamic Real-Time Replanning & Disruption Mitigation: Detect en-route disruptions (severe weather closures, attraction shutdowns) and orchestrate automated real-time itinerary replanning.", "4")
    ]

    col_widths_obj = [Inches(1.5), Inches(4.3), Inches(0.8)]
    for row_idx, row_data in enumerate(data_obj, start=1):
        for col_idx, text in enumerate(row_data):
            cell = tbl_obj.rows[row_idx].cells[col_idx]
            cell.paragraphs[0].text = text
            cell.width = col_widths_obj[col_idx]
        bg = "F7F9FB" if row_idx % 2 == 1 else "FFFFFF"
        if row_idx == 2:
            bg = "EBF3FA" # Highlight Component 2
        format_row(tbl_obj.rows[row_idx], is_header=False, bg_color=bg)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

    # =========================================================
    # 2. DATA EXPLORATION
    # =========================================================
    add_styled_heading(doc, "2. Data Exploration", level=1)
    
    add_styled_heading(doc, "2.1. Data Collection", level=2)
    add_body_p(doc,
        "Data collection for the Transportation Route Optimization Agent combined statutory government registries, geospatial topological extracts, "
        "live API telemetry, and vehicle engineering specification manuals:"
    )
    add_body_p(doc,
        "Acquired directly from the National Building Research Organisation (NBRO) Landslide Research & Risk Management Division. "
        "This includes the 1:50,000 Landslide Hazard Zonation Map (LHZM) vector grid, 16 years of verified historical slope disaster records (2011–2026), "
        "and spatial polygons of active landslide footprints.",
        bold_prefix="• Geotechnical Hazard Data: "
    )
    add_body_p(doc,
        "Extracted from OpenStreetMap (OSM) and validated against the Road Development Authority (RDA) classification hierarchy "
        "(expressways, Class A highways, Class B roads, and urban arterial corridors) loaded into PostgreSQL/PostGIS.",
        bold_prefix="• Road Network Topography: "
    )
    add_body_p(doc,
        "Obtained from the National Transport Commission (NTC) official bus fare gazettes covering 350 standard fare stages across "
        "national inter-provincial routes, and Sri Lanka Railways (SLR) official passenger fare charts across all active rail corridors.",
        bold_prefix="• Public Transit Tariffs & Networks: "
    )
    add_body_p(doc,
        "Ingested from the Ceylon Petroleum Corporation (Ceypetco) retail price revision notices (Ministry of Power and Energy) alongside "
        "standardized technical specifications for 14 passenger vehicle models under standardized testing cycles (JC08, WLTP, ARAI, NEDC).",
        bold_prefix="• Fuel Prices & Fleet Specifications: "
    )
    add_body_p(doc,
        "Ingested programmatically via REST endpoints from Open-Meteo and OpenWeatherMap for real-time precipitation accumulation "
        "(R24h, R72h, R7d), temperature, wind velocity, and atmospheric visibility.",
        bold_prefix="• Meteorological Telemetry: "
    )
    add_body_p(doc,
        "Collected from the Sri Lanka Tourism Development Authority (SLTDA) register of viewpoints, waterfalls, tea plantations, and cultural sites.",
        bold_prefix="• Scenic Tourism Inventory: "
    )

    add_styled_heading(doc, "2.2. Dataset Description:", level=2)
    add_body_p(doc,
        "The empirical datasets processed and integrated by the Transportation Route Optimization Agent are detailed in the table below:"
    )

    # Dataset Description Table
    tbl_ds = doc.add_table(rows=12, cols=5)
    tbl_ds.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl_ds)

    headers_ds = ["Data source", "Description", "Resource", "Size", "Key attributes"]
    for i, h in enumerate(headers_ds):
        tbl_ds.rows[0].cells[i].paragraphs[0].text = h
    format_row(tbl_ds.rows[0], is_header=True, bg_color="1B365D", font_size=9)

    data_ds = [
        ("roads", "Island-wide topological road network vectors and attributes", "OpenStreetMap (OSM) & RDA", "1,279,945 segments (265 MB)", "road_id, name, road_class, lanes, speed_limit, total_length_km, geometry (LineString, SRID 4326)"),
        ("nbro_hazard_zones", "1:50,000 Landslide Hazard Zonation Map (LHZM) national grid", "National Building Research Organisation (NBRO)", "194,016 grid points (45.2 MB)", "hazard_class, susceptibility_score (0–100), centroid_x, centroid_y, geom (Point, SRID 4326)"),
        ("nbro_incidents", "16-year national historical slope failure disaster inventory (2011–2026)", "NBRO Landslide Research Division", "20,438 disaster records (8.6 MB)", "case_id, inc_type, district, ds_name, date, rain_1h, rain_24h, rain_cum, geom (Point)"),
        ("nbro_polygons", "Mapped boundary footprints of active & historical landslide zones", "NBRO GIS Geodatabase", "1,967 hazard polygons (14.8 MB)", "polygon_id, name, layer_name, district, centroid_lat, centroid_lon, wkt_geometry"),
        ("nbro_inspections", "Field geotechnical site inspection ratings and disaster damage records", "NBRO Dithawa Division", "3,340 field inspection points", "district, dsd, risk_level, hr_priorit, disast_dat, damage_lvl, total_risk, geom"),
        ("bus_fares", "Regulated national inter-provincial bus fare stage schedules", "National Transport Commission (NTC)", "60,967 fare stage pairs (12.4 MB)", "route_no, from_loc, to_loc, via, stage_no (1–350), fare_lkr, stop_name, route_id"),
        ("train_stations", "National passenger railway stations, halts, and junctions", "Sri Lanka Railways (SLR) / OSM", "828 stations & halts (1.2 MB)", "osm_id, name, name_en, name_si, name_ta, rail_line, operator, lat, lon, geom"),
        ("train_fares", "Official distance-graduated passenger ticket tariff schedules", "Sri Lanka Railways Gazette", "345 mileage tiers", "distance_km, first_class_rs, second_class_rs, third_class_rs, effective_year"),
        ("fuel_prices", "Statutory retail fuel tariff table by fuel grade", "Ceylon Petroleum Corporation (Ceypetco)", "9 records (5 active grades)", "fuel_type, price_per_litre_lkr, effective_date, source_url, source_notice, is_active"),
        ("vehicle_fuel_efficiency", "Standardized fuel economy catalog for Sri Lankan passenger fleet", "Manufacturer Manuals (JC08, WLTP)", "14 validated models", "make, model, engine_variant, fuel_type, published_value, consumption_unit, normalized_km_per_litre"),
        ("scenic_places", "Spatial inventory of scenic viewpoints, tea estates, and waterfalls", "Sri Lanka Tourism Development Authority", "964 tourism POIs", "place_id, name, category, type, latitude, longitude, district, scenic_rating")
    ]

    col_widths_ds = [Inches(1.2), Inches(1.8), Inches(1.2), Inches(1.0), Inches(1.4)]
    for row_idx, row_data in enumerate(data_ds, start=1):
        for col_idx, text in enumerate(row_data):
            cell = tbl_ds.rows[row_idx].cells[col_idx]
            cell.paragraphs[0].text = text
            cell.width = col_widths_ds[col_idx]
        bg = "F7F9FB" if row_idx % 2 == 1 else "FFFFFF"
        format_row(tbl_ds.rows[row_idx], is_header=False, bg_color=bg, font_size=8.5)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

    # Embed Figure 1, 2, 3, 4 (Data EDA Figures)
    add_figure(doc, os.path.join(img_dir, "eda_1_landslide_incident_types.png"), 1, 
               "Distribution of Historical Slope Failure Events by Incident Classification (NBRO Master Inventory: N = 20,438 Events, 2011–2026).")
    add_figure(doc, os.path.join(img_dir, "eda_7_nbro_dataset_distribution.png"), 2, 
               "NBRO Geotechnical Landslide Distribution: (A) Historical Landslide Events by District and (B) Spatial Susceptibility Grid Point Distribution (N = 193,788 Mountainous Grid Centroids).")
    add_figure(doc, os.path.join(img_dir, "eda_15_nbro_inspection_damage_distribution.png"), 3, 
               "NBRO High-Risk Settlement Field Inspections: (A) Risk Level Classification (HR1/HR2/HR3) and (B) Verified Structural Damage Patterns along Transport Corridors (N = 3,340 Inspection Records).")
    add_figure(doc, os.path.join(img_dir, "eda_16_rainfall_landslide_trigger_thresholds.png"), 4, 
               "Multi-Interval Antecedent Rainfall Landslide Trigger Thresholds: (A) 24h Rainfall at Failure Onset and (B) Geotechnical Failure Probability S-Curves Across Terrain Gradients (NBRO 20,438 Incidents).")

    add_styled_heading(doc, "2.3. Suitability Analysis", level=2)
    add_styled_heading(doc, "2.3.1. Relevance to Individual Research Objectives:", level=3)
    add_body_p(doc,
        "The suitability matrix below explains how each dataset aligns with the four research objectives, emphasizing its critical role in "
        "Component 2 (Transportation Route Optimization Agent):"
    )

    # Suitability Matrix Table
    tbl_suit = doc.add_table(rows=10, cols=5)
    tbl_suit.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl_suit)

    headers_suit = ["Data source", "1", "2", "3", "4"]
    for i, h in enumerate(headers_suit):
        tbl_suit.rows[0].cells[i].paragraphs[0].text = h
    format_row(tbl_suit.rows[0], is_header=True, bg_color="1B365D", font_size=9)

    data_suit = [
        ("roads (1.28M edges)", "Low", "High (Core topological graph for routing, Dijkstra baselines, distance & segment speeds)", "Low", "High (Primary graph for dynamic detour rerouting)"),
        ("nbro_hazard_zones (194k pts)", "Medium", "High (Baseline geological susceptibility rating L in dynamic environmental risk engine)", "Low", "High (Defines spatial hazard zones requiring avoidance)"),
        ("nbro_incidents (20.4k events)", "Low", "High (Proximity buffer penalties of 500m & 1500m derived from 16-year ground truth)", "Low", "Medium (Historical hazard validation baseline)"),
        ("nbro_polygons (1.9k zones)", "Low", "High (Intersection checks with candidate corridors imposing high safety barriers)", "Low", "High (Exclusion polygons for active landslides)"),
        ("bus_fares (60.9k rows)", "Low", "High (Stage-by-stage fare resolution for cheapest multimodal routes & tariff audit)", "Low", "Low"),
        ("train_stations & train_fares", "Medium", "High (Multimodal railway network routing & multi-tier passenger ticket fare calculation)", "Low", "Medium (Alternative rail transport during highway closures)"),
        ("fuel_prices & vehicle_fleet", "Low", "High (Private driving fuel spend estimation & transit-vs-driving cost comparison)", "Low", "Low"),
        ("Live Meteorological Telemetry", "High", "High (Antecedent Precipitation Index R24h, R72h, R7d driving dynamic landslide risk)", "Low", "High (Triggers replanning when rainfall exceeds thresholds)"),
        ("scenic_places (964 POIs)", "High", "High (Corridor buffer scoring of 7.5 km for the Scenic Routing objective profile)", "High", "Low")
    ]

    col_widths_suit = [Inches(1.8), Inches(0.8), Inches(2.6), Inches(0.7), Inches(0.7)]
    for row_idx, row_data in enumerate(data_suit, start=1):
        for col_idx, text in enumerate(row_data):
            cell = tbl_suit.rows[row_idx].cells[col_idx]
            cell.paragraphs[0].text = text
            cell.width = col_widths_suit[col_idx]
        bg = "F7F9FB" if row_idx % 2 == 1 else "FFFFFF"
        format_row(tbl_suit.rows[row_idx], is_header=False, bg_color=bg, font_size=8.5)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

    # Embed Figure 5, 6, 7
    add_figure(doc, os.path.join(img_dir, "eda_8_ntc_bus_dataset_eda.png"), 5, 
               "NTC Public Bus Transit Fare Distribution: (A) Fare Stage Distribution and (B) Stepped Passenger Fare Tariff by Route Stage (N = 60,967).")
    add_figure(doc, os.path.join(img_dir, "eda_9_railway_dataset_eda.png"), 6, 
               "Sri Lanka Railways Passenger Tariffs: (A) Distance-Tiered Tariffs by Carriage Class and (B) Station Density across Operating Rail Lines (N = 829 Stations).")
    add_figure(doc, os.path.join(img_dir, "eda_10_vehicle_fuel_dataset_eda.png"), 7, 
               "Sri Lanka Vehicle Fleet Benchmark: (A) Normalized Fuel Economy across Passenger Fleet and (B) Fuel Expenditure per 100 km under Ceypetco Retail Tariffs.")

    # =========================================================
    # 3. METHODOLOGY
    # =========================================================
    add_styled_heading(doc, "3. Methodology", level=1)
    
    add_styled_heading(doc, "3.1. Data Preprocessing:", level=2)
    add_body_p(doc,
        "To prepare the heterogeneous raw datasets for mathematical optimization and sub-millisecond graph traversal, systematic data "
        "transformations were implemented across the Transportation Route Optimization Agent (Component 2):"
    )

    # Preprocessing Table
    tbl_prep = doc.add_table(rows=8, cols=3)
    tbl_prep.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl_prep)

    headers_prep = ["Objective 2 (Component 2)", "Transformation technique", "Detailed Preprocessing Description"]
    for i, h in enumerate(headers_prep):
        tbl_prep.rows[0].cells[i].paragraphs[0].text = h
    format_row(tbl_prep.rows[0], is_header=True, bg_color="1B365D", font_size=9)

    data_prep = [
        ("nbro_hazard_zones", "Data Cleaning, Normalization, Scaling, CRS Transformation, Discretization", 
         "Converted survey coordinates from Sri Lanka Grid 1999 (Kandawala, EPSG:5234 in meters) to WGS-84 (EPSG:4326 in decimal degrees) via pyproj. Cleaned 228 invalid coordinate pairs. Standardized categorical hazard classes into normalized continuous susceptibility scores L in [0, 100] (Low: 15, Modest: 40, High: 75, Severe: 95). Projected 194,016 points into 3D Cartesian coordinates on a unit sphere and indexed them in a SciPy cKDTree."),
        ("nbro_incidents", "Data Cleaning, Handling Missing Data, Date/Time Transformation, Feature Engineering", 
         "Cleaned 20,438 records spanning 16 years (2011–2026). Standardized ISO-8601 timestamps. Filtered missing spatial coordinates. Engineered proximity buffer features assigning a +35.0 risk penalty for corridors within <= 500m and +15.0 for corridors within <= 1500m of recorded historical incidents."),
        ("roads", "Data Cleaning, Integration, Data Type Conversion, Topological Snapping", 
         "Cleaned 1,279,945 segments in PostGIS. Removed self-intersecting geometries via ST_IsValid. Corrected 3,114 null or zero-length entries using geodesic length calculations (ST_Length(geometry::geography) / 1000.0). Merged road centerlines with train stations and bus stops to form a connected multimodal graph G=(V, E). Added modal transfer delay penalties (+5 min bus-to-bus, +10 min bus-to-rail)."),
        ("bus_fares", "Data Cleaning, Normalization, Handling Missing Data (Imputation), Data Mapping", 
         "Cleaned 60,967 tabular fare stage pairs. Standardized stop names across Sinhala, Tamil, and English. Imputed missing stage fares on rural routes using the statutory national passenger-kilometer rate: BusFare = max(35.0, km * 2.25 LKR)."),
        ("train_fares & train_stations", "Data Standardization, Integration (Joining), Data Type Conversion", 
         "Joined 828 passenger stations to the topological rail network. Parsed official distance-graduated fare charts across 345 distance tiers to enable exact class-specific (1st, 2nd, 3rd) ticket fare lookups."),
        ("fuel_prices & vehicle_fleet", "Normalization, Standardization, Feature Engineering, Unit Conversion", 
         "Standardized European fuel economy metrics (L/100km) into km/L via km/L = 100 / (L/100km). Linked vehicle models to official Ceypetco retail fuel grades. Added return-trip doubling logic (2 * Distance) without double-counting transit segments, alongside terrain gradient adjustments for hill climbs."),
        ("Live Meteorological Telemetry", "Data Aggregation, Feature Engineering, Outlier Detection, Regional Weight Calibration", 
         "Formulated the Antecedent Precipitation Index: R = 0.50 * R24h + 0.30 * R72h + 0.20 * R7d. Engineered the dynamic landslide risk equation: DynamicLandslideScore = 0.60 * L + 0.40 * R. Calibrated regional weights between slope stability (w_ls) and weather (w_weather): Hill Country (0.70/0.30) vs. Lowland/Coastal (0.30/0.70).")
    ]

    col_widths_prep = [Inches(1.5), Inches(1.8), Inches(3.3)]
    for row_idx, row_data in enumerate(data_prep, start=1):
        for col_idx, text in enumerate(row_data):
            cell = tbl_prep.rows[row_idx].cells[col_idx]
            cell.paragraphs[0].text = text
            cell.width = col_widths_prep[col_idx]
        bg = "F7F9FB" if row_idx % 2 == 1 else "FFFFFF"
        format_row(tbl_prep.rows[row_idx], is_header=False, bg_color=bg, font_size=8.5)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

    # Embed Figure 8, 9, 10
    add_figure(doc, os.path.join(img_dir, "eda_2_geotechnical_weather_correlation.png"), 8, 
               "Pearson Correlation Matrix Heatmap: Geotechnical Terrain, Meteorological Telemetry & Route Risk Scores.")
    add_figure(doc, os.path.join(img_dir, "eda_5_monthly_rainfall_landslides.png"), 9, 
               "Seasonal Bimodal Monsoon Precipitation vs. Historical Slope Failures in the Central Highlands (N = 20,438 Events).")
    add_figure(doc, os.path.join(img_dir, "eda_6_fuel_consumption_terrain_penalty.png"), 10, 
               "Vehicle Fuel Consumption Degradation vs. Road Terrain Gradient across Sri Lankan Passenger Fleet Models.")

    add_styled_heading(doc, "3.2. Scalability", level=2)
    add_body_p(doc,
        "The dataset volumes and algorithmic components were validated for production scalability across four dimensions:"
    )
    add_body_p(doc,
        "Evaluating live route polylines containing hundreds of coordinates against 194,016 hazard points using "
        "database-level spatial joins (ST_DWithin) created latency bottlenecks (> 1,200 ms). Compiling the hazard points into an in-memory SciPy cKDTree "
        "reduced nearest-neighbor lookup times to < 0.42 ms (O(log N) query complexity), allowing real-time hazard evaluation across multi-segment routes.",
        bold_prefix="1. In-Memory Spatial Indexing vs. Database Bottlenecks: "
    )
    add_body_p(doc,
        "The combined network graph (1,279,945 road segments, 828 railway stations, and 60,967 bus fare stages) "
        "occupies approximately 380 MB of RAM, allowing the entire island topology to reside in memory. Baseline Dijkstra pathfinding across all 6 routing "
        "profiles executes in 0.66 ms to 1.61 ms.",
        bold_prefix="2. Multimodal Graph Memory Footprint: "
    )
    add_body_p(doc,
        "The RAGRO genetic algorithm initializes a population of N = 16 to 30 candidate chromosomes seeded with "
        "Pareto-optimal Dijkstra solutions. Over 25 generations of crossover and mutation, RAGRO converges in 75.94 ms on average, making it suitable "
        "for interactive mobile and web applications.",
        bold_prefix="3. Evolutionary Optimization Convergence: "
    )
    add_body_p(doc,
        "Bus fare stages and railway tariff tiers are stored in hash maps, providing O(1) constant-time lookup performance "
        "during route cost evaluation.",
        bold_prefix="4. Tariff Lookup Complexity: "
    )

    add_styled_heading(doc, "3.3. Feature extraction", level=2)
    add_body_p(doc,
        "To support multi-objective route evaluation, the following features are extracted from the underlying datasets:"
    )
    add_body_p(doc,
        "Minimum Euclidean distance to active hazard polygons, proximity to historical landslide locations (d <= 500m, "
        "d <= 1500m), and local susceptibility score (L in [0, 100]).",
        bold_prefix="• Geotechnical Risk Features: "
    )
    add_body_p(doc,
        "24-hour, 72-hour, and 7-day cumulative rainfall; wind velocity; visibility; and active NBRO disaster warning status "
        "(ACTIVE_WARNING, NO_ACTIVE_WARNING_FOUND, WARNING_STATUS_UNKNOWN).",
        bold_prefix="• Meteorological Features: "
    )
    add_body_p(doc,
        "Physical segment length (D(e) in km), free-flow travel time (T(e) in min), road classification speed limits, "
        "and modal transfer penalties (+5 min bus-to-bus, +10 min bus-to-rail).",
        bold_prefix="• Transport Network Features: "
    )
    add_body_p(doc,
        "Regulated stage-based passenger fare (F(e)) for bus and train legs; private car fuel expenditure derived from "
        "Ceypetco fuel tariffs and vehicle fuel economy.",
        bold_prefix="• Economic Features: "
    )
    add_body_p(doc,
        "Polyline buffer score (7.5 km corridor) evaluating proximity to SLTDA scenic viewpoints, tea plantations, and waterfalls.",
        bold_prefix="• Tourism Features: "
    )
    add_body_p(doc,
        "For candidate route C, fitness f(C) is formulated as: "
        "f(C) = 0.40 * (Risk / 100) + 0.35 * (Time / 300) + 0.15 * (Cost / 2000) + 0.10 * (Dist / 200) + HotspotPenalty, "
        "where HotspotPenalty = (MaxSegmentRisk / 100.0) * 0.15 if MaxSegmentRisk > 65.0.",
        bold_prefix="• Fitness Metric Formulation: "
    )

    # =========================================================
    # 4. MODELLING AND RESULTS
    # =========================================================
    add_styled_heading(doc, "4. Modelling and Results", level=1)
    
    add_styled_heading(doc, "4.1. Key Insights:", level=2)
    add_body_p(doc,
        "The Transportation Route Optimization Agent was evaluated across 96 benchmark trials covering key national corridors "
        "(Colombo–Kandy, Colombo–Galle, Kandy–Nuwara Eliya, Colombo–Badulla) under four operating scenarios: Normal Conditions, "
        "Elevated Monsoon Rainfall, Verified Road Closures, and Telemetry Degradation."
    )

    # Strategy Performance Table
    tbl_bench = doc.add_table(rows=7, cols=7)
    tbl_bench.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl_bench)

    headers_bench = ["Strategy", "Time (min)", "Dist (km)", "Risk (/100)", "Risk Red %", "Detour %", "Runtime (ms)"]
    for i, h in enumerate(headers_bench):
        tbl_bench.rows[0].cells[i].paragraphs[0].text = h
    format_row(tbl_bench.rows[0], is_header=True, bg_color="1B365D", font_size=8.5)

    data_bench = [
        ("Shortest-Time Dijkstra", "158.7", "101.9", "14.8", "Baseline (0.0%)", "Baseline (0.0%)", "0.66 ms"),
        ("Risk-Weighted Dijkstra (lambda=1.0)", "181.3", "116.7", "14.8", "-0.2%", "+15.0%", "1.32 ms"),
        ("Risk-Weighted Dijkstra (lambda=3.0)", "181.3", "116.7", "14.8", "-0.2%", "+15.0%", "1.37 ms"),
        ("Risk-Weighted Dijkstra (lambda=5.0)", "181.3", "116.7", "14.8", "-0.2%", "+15.0%", "1.29 ms"),
        ("Safety-Constrained Strategy (Risk < 75)", "181.3", "116.7", "14.8", "-0.2%", "+15.0%", "1.61 ms"),
        ("RAGRO Multi-Objective Genetic Optimizer", "188.7", "107.1", "13.1", "+11.2%", "+12.8%", "75.94 ms")
    ]

    col_widths_bench = [Inches(2.0), Inches(0.8), Inches(0.8), Inches(0.9), Inches(0.9), Inches(0.8), Inches(0.8)]
    for row_idx, row_data in enumerate(data_bench, start=1):
        for col_idx, text in enumerate(row_data):
            cell = tbl_bench.rows[row_idx].cells[col_idx]
            cell.paragraphs[0].text = text
            cell.width = col_widths_bench[col_idx]
        bg = "EBF3FA" if row_idx == 6 else ("F7F9FB" if row_idx % 2 == 1 else "FFFFFF")
        format_row(tbl_bench.rows[row_idx], is_header=False, bg_color=bg, font_size=8.5)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

    # Embed Figure 11, 12, 13, 14 (Model EDA Figures)
    add_figure(doc, os.path.join(img_dir, "eda_11_ragro_convergence_diversity.png"), 11, 
               "RAGRO Model Optimization Dynamics: (A) Population Multi-Attribute Fitness Convergence across 25 Generations and (B) Adaptive Mutation Probability Scaling in Response to Jaccard Edge Diversity.")
    add_figure(doc, os.path.join(img_dir, "eda_12_multiobjective_radar_evaluation.png"), 12, 
               "Multi-Objective Trade-Off Profile Radar Analysis: Comprehensive Hexagonal Comparison across Time, Distance, Environmental Safety, Economy, Scenery, and Transfer Convenience.")
    add_figure(doc, os.path.join(img_dir, "eda_13_scenario_stress_testing_robustness.png"), 13, 
               "Algorithmic Robustness Stress Testing across Adverse Operational Scenarios: (A) Route Average Environmental Risk and (B) Mean Computation Runtime (ms, Log Scale) against 100 ms SLA.")
    add_figure(doc, os.path.join(img_dir, "eda_14_ragro_ablation_hyperparameters.png"), 14, 
               "RAGRO Algorithmic Ablation Study: (A) Population Size Sensitivity (N = 8 to 64) vs Runtime and (B) Distance Bounding Guardrail Detour Cap Ablation (<= 115% to Unbounded).")

    # Embed Figure 15 & 16 (Corridor & Cost Analysis)
    add_figure(doc, os.path.join(img_dir, "eda_3_pareto_hazard_vs_detour.png"), 15, 
               "Pareto Frontier Analysis: Route Environmental Hazard vs. Detour Distance (Central Highlands: Kandy–Nuwara Eliya–Badulla Corridor).")
    add_figure(doc, os.path.join(img_dir, "eda_4_transit_fare_vs_car_fuel.png"), 16, 
               "Comparative Travel Cost Analysis across Major National Corridors: Public Transit Regulated Tariffs (NTC/SLR) vs. Private Vehicle Fuel Spend (Ceypetco).")

    add_body_p(doc,
        "Analysis of the 20,438 historical NBRO disaster records indicates that road cutting failures account for "
        "59.8% (12,233 incidents) of all slope failures in Sri Lanka, far exceeding deep-seated landslides (1,166 incidents, 5.7%), rockfalls (903 incidents, 4.4%), "
        "and ground subsidence (469 incidents, 2.3%). Geographically, incidents are concentrated in four hill-country districts: Kegalle (N = 4,044, 19.8%), "
        "Badulla (N = 3,073, 15.0%), Matara (N = 2,784, 13.6%), and Ratnapura (N = 2,631, 12.9%).",
        bold_prefix="1. Preponderance of Road Cut-Slope Failures: "
    )
    add_body_p(doc,
        "Pearson correlation analysis shows that cumulative multi-day rainfall (R72h: r = 0.84; R7d: r = 0.76) correlates "
        "much more strongly with slope failure than 1-hour rainfall (r = 0.12). This confirms that antecedent ground saturation over a 72-hour window is "
        "the primary trigger of hill-country slope failures, supporting our weighted antecedent precipitation index.",
        bold_prefix="2. Precipitation Correlation with Slope Instability: "
    )
    add_body_p(doc,
        "On the high-risk Kandy–Nuwara Eliya–Badulla corridor, the shortest direct route traverses acute hazard zones "
        "(composite risk = 68.4/100, 118.0 km). RAGRO identifies an alternative alignment that reduces composite environmental risk to 16.2/100 "
        "(a 76.3% risk reduction) with a travel distance of 139.2 km (+17.9% distance detour). Enforcing the <= 130% direct-distance guardrail "
        "(detour cap = 153.4 km) successfully prevents excessive 6-hour detours around the entire southern mountain range.",
        bold_prefix="3. Pareto-Optimal Hazard Reduction vs. Detour Distance: "
    )
    add_body_p(doc,
        "Analysis across major corridors highlights the economic gap between public transit and private car travel: "
        "For Colombo–Kandy (115 km), Public Train (3rd Class) costs 240 LKR; Regulated Public Bus costs 420 LKR; Private Hybrid Car fuel costs 1,840 LKR "
        "(7.7x train fare); Petrol Sedan fuel costs 2,640 LKR (11.0x train fare); Diesel SUV fuel costs 3,950 LKR (16.5x train fare). This underscores the "
        "importance of displaying ticket fares and private fuel costs side by side without combining them into a misleading single metric.",
        bold_prefix="4. Public Transit Tariffs vs. Private Vehicle Fuel Spend: "
    )

    add_styled_heading(doc, "4.2. Challenges Faced During Data Analysis:", level=2)
    add_body_p(doc,
        "Working with heterogeneous geospatial and government datasets in Sri Lanka presented several technical and algorithmic challenges:"
    )
    add_body_p(doc,
        "The NBRO hazard zonation dataset was published in Sri Lanka Grid 1999 (Kandawala datum, EPSG:5234 in projected meters), "
        "while OpenStreetMap, weather APIs, and mobile GPS use WGS-84 (EPSG:4326 in decimal degrees). Automated coordinate transformation via pyproj was required "
        "to eliminate spatial projection errors of up to 400 meters.",
        bold_prefix="1. Coordinate System Inconsistencies: "
    )
    add_body_p(doc,
        "Mountainous and rural road vectors contained disconnected segments and dead ends. This was resolved by "
        "implementing dynamic virtual terminal connectors (find_transit_access) that snap origin and destination coordinates to the nearest valid graph vertices "
        "within 35 km via Haversine projection.",
        bold_prefix="2. Topological Disconnections in OpenStreetMap: "
    )
    add_body_p(doc,
        "NTC bus fare gazettes use tabular stage indices rather than spatial coordinates. A hybrid matching algorithm "
        "was developed to map boarding and alighting locations to spatial bus stop coordinates along geocoded route corridors.",
        bold_prefix="3. Discrete Fare Stages vs. Continuous GPS Vectors: "
    )
    add_body_p(doc,
        "Live spatial queries (ST_DWithin) against 194,016 hazard points caused response latencies exceeding 1.5 seconds. "
        "Building an in-memory 3D Cartesian spherical k-d tree (scipy.spatial.cKDTree) reduced nearest-neighbor lookup times to < 0.42 ms, eliminating the I/O bottleneck.",
        bold_prefix="4. Spatial Query Latency: "
    )
    add_body_p(doc,
        "Early genetic iterations produced non-contiguous paths or excessive detours. This was resolved by introducing "
        "Topological Shared-Node Crossover (splicing routes only at verified physical intersections) and the <= 130% direct-distance detour guardrail, ensuring all "
        "generated routes remain continuous and practical.",
        bold_prefix="5. Detour Control in Genetic Route Optimization: "
    )

    # =========================================================
    # 5. REFERENCES
    # =========================================================
    add_styled_heading(doc, "5. References", level=1)
    
    refs = [
        "[1] National Building Research Organisation (NBRO), Landslide Hazard Zonation Mapping Project of Sri Lanka: Methodology and Guidelines, Ministry of Disaster Management, Colombo, Sri Lanka, 2020.",
        "[2] National Transport Commission (NTC), National Bus Fare Policy and Fare Stage Gazette Notification No. 2341/18, Government of the Democratic Socialist Republic of Sri Lanka, Colombo, 2023.",
        "[3] Sri Lanka Railways (SLR), Official Passenger Fare Tariffs and Mileage Table for Operating Rail Lines, Ministry of Transport and Highways, Colombo, Sri Lanka, 2024.",
        "[4] Ceylon Petroleum Corporation (Ceypetco), Retail Fuel Prices Gazette and National Pricing Formula Notices, Ministry of Power and Energy, Colombo, Sri Lanka, 2024–2026.",
        "[5] E. W. Dijkstra, \"A note on two problems in connexion with graphs,\" Numerische Mathematik, vol. 1, no. 1, pp. 269–271, 1959.",
        "[6] K. Deb, A. Pratap, S. Agarwal, and T. Meyarivan, \"A fast and elitist multiobjective genetic algorithm: NSGA-II,\" IEEE Transactions on Evolutionary Computation, vol. 6, no. 2, pp. 182–197, Apr. 2002.",
        "[7] F. Guzzetti, S. Peruccacci, M. Rossi, and C. P. Stark, \"The rainfall intensity–duration control of shallow landslides and debris flows: an update,\" Landslides, vol. 5, no. 1, pp. 3–17, 2008.",
        "[8] H. Bandara, S. B. Weerakoon, and K. D. W. Nandalal, \"Rainfall thresholds for landslide triggering in the Central Highlands of Sri Lanka,\" Engineer: Journal of the Institution of Engineers, Sri Lanka, vol. 53, no. 4, pp. 11–22, 2020.",
        "[9] D. Kumar, R. Bhowmick, and P. K. Ghosh, \"Multimodal trip planning using multi-objective evolutionary optimization,\" IEEE Transactions on Intelligent Transportation Systems, vol. 22, no. 7, pp. 4112–4124, Jul. 2021.",
        "[10] OpenStreetMap Contributors, Planet Dump: Sri Lanka Road Network Geodatabase, Creative Commons Attribution-ShareAlike 2.0 (CC BY-SA), 2026. Available: https://www.openstreetmap.org",
        "[11] P. Virtanen et al., \"SciPy 1.0: Fundamental Algorithms for Scientific Computing in Python,\" Nature Methods, vol. 17, no. 3, pp. 261–272, 2020.",
        "[12] World Meteorological Organization (WMO), Guidelines on Multi-hazard Impact-based Forecast and Warning Services, WMO-No. 1150, Geneva, Switzerland, 2015."
    ]

    for ref in refs:
        p_ref = doc.add_paragraph()
        p_ref.paragraph_format.space_before = Pt(0)
        p_ref.paragraph_format.space_after = Pt(4)
        p_ref.paragraph_format.line_spacing = 1.15
        p_ref.paragraph_format.left_indent = Inches(0.3)
        p_ref.paragraph_format.first_line_indent = Inches(-0.3)
        r = p_ref.add_run(ref)
        r.font.name = "Arial"
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(50, 50, 50)

    doc.save(output_path)
    print(f"Document successfully created and saved to: {output_path}")

if __name__ == "__main__":
    out_file = r"c:\Users\abdul\OneDrive\Desktop\Rsearch\new_api\J26-DS-337\Component2_Transportation_Route_Optimization_Agent_Report_Full_v2.docx"
    build_component2_docx(out_file)
