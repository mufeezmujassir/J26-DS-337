"""
WANDARAYA Component 2 - Dedicated Swagger UI Runner
====================================================
Runs interactive Swagger UI documentation exclusively for Component 2:
- Multimodal Dijkstra Routing (Shortest, Fastest, Cheapest, Slower, Scenic)
- Sri Lanka Railways (SLR) 1st, 2nd, and 3rd Class Fares
- National Transport Commission (NTC) Regulated Bus Fares
- Live Groq AI Fare Audit Verification
- Continuous Polyline Scenic Scoring (Railway vs Bus)
- External ORS Driving Route Benchmark & Fallback

No database, Redis, Qdrant, or Airflow dependencies required.
Does NOT modify app/main.py or any other existing project files.
"""

import logging
import sys
import threading
import time
import uvicorn
from typing import Dict, Any, Optional, List, Tuple
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel, Field
import os

# Ensure UTF-8 output on Windows
logger = logging.getLogger(__name__)
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.routers import route_validation
from app.routers import routes
from app.routers import transit
from app.routers import trip_extras

# Multimodal Core Services
from datetime import date as dt_date
from app.schemas.route import (
    DijkstraRouteRequest,
    DijkstraRouteResponse,
    RouteRequest,
    RouteResult,
    Coordinate,
    BestRouteSelectionRequest,
    RouteChatRequest,
)
from app.services.best_route_selector import (
    best_route_selector,
    RouteSelectionPreferences,
    SafetyPreferences,
)
from app.services.weather_risk_service import weather_risk_service
from app.services.route_validation import RouteValidationService
from app.services.graph import MultimodalGraph, GraphMode, Node, Edge
from app.services.dijkstra import DijkstraRouter
from app.services.rail_graph_loader import (
    rail_graph_loader,
    reprice_transit_segments_with_official_tariffs,
)
from app.services.bus_graph_loader import bus_graph_loader
from app.services.road_distance_service import road_distance_service
from app.services.transfer_loader import build_transfers, haversine as haversine_km
from app.services.scenic_service import scenic_service
from app.services.fare_verifier import fare_verifier
from app.services.environmental_risk_service import environmental_risk_service, get_model_risk_category
from app.services.flood_warning_service import flood_warning_service
from app.services.landslide_service import landslide_service
from app.services.warning_service import warning_service, STATUS_ACTIVE, STATUS_NONE_FOUND, STATUS_UNKNOWN
from app.services.ragro import RAGROOptimizer, RAGROConfig
from app.services.fuel_service import fuel_service
from app.services.route_chat_service import route_chat_service
from app.routers import fuel

app = FastAPI(
    title="WANDARAYA Component 2: Multimodal Routing & Scenic Intelligence",
    description="""
## All-Island Multimodal Routing, Fare Verification & Scenic Scoring Engine

This interactive Swagger UI exposes all Component 2 services:
* **All 5 Routing Objectives**: Shortest (km), Fastest (min), Cheapest (LKR), Slower (Leisure), and Scenic (Picturesque Landscapes).
* **Official Public Transit Tariffs**: Sri Lanka Railways (1st/2nd/3rd class) & NTC Regulated Bus Fares.
* **Live AI Audit**: Real-time fare verification via Groq Cloud (`openai/gpt-oss-20b`).
* **Continuous Corridor Scenic Scoring**: Decoupled Railway vs. Bus scenic ratings & journey progress landmarks.
    """,
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include existing Component 2 non-shadowing routers (routes.router included after /api/routes/best-select)
app.include_router(route_validation.router, prefix="/api")
app.include_router(fuel.router)
app.include_router(transit.router)
app.include_router(trip_extras.router)

# Mount static assets (Local Leaflet CSS/JS, icons) for zero-latency offline loading
static_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Mount compiled Flutter Web application
flutter_web_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "wandaraya-frontend", "build", "web")
if os.path.exists(flutter_web_dir):
    app.mount("/flutter", StaticFiles(directory=flutter_web_dir, html=True), name="flutter")

# Predefined coordinates for common Sri Lankan destinations
POPULAR_LOCATIONS = {
    # Capital & Western Coast Hubs
    "colombo": (6.9389, 79.8542),
    "colombo fort": (6.9344, 79.8428),
    "pettah": (6.9366, 79.8525),
    "mount lavinia": (6.8378, 79.8656),
    "dehiwala": (6.8528, 79.8647),
    "moratuwa": (6.7730, 79.8816),
    "panadura": (6.7132, 79.9074),
    "wadduwa": (6.6667, 79.9333),
    "kalutara": (6.5854, 79.9607),
    "beruwala": (6.4789, 79.9828),
    "bentota": (6.4256, 79.9958),
    "ambalangoda": (6.2361, 80.0542),
    "hikkaduwa": (6.1395, 80.1063),
    # Southern Coastal & Surf Tourism Corridors
    "galle": (6.0328, 80.2150),
    "galle fort": (6.0270, 80.2175),
    "unawatuna": (6.0104, 80.2492),
    "weligama": (5.9723, 80.4289),
    "mirissa": (5.9483, 80.4578),
    "matara": (5.9496, 80.5469),
    "dickwella": (5.9678, 80.6922),
    "hiriketiya": (5.9622, 80.6975),
    "tangalle": (6.0244, 80.7941),
    "hambantota": (6.1246, 81.1185),
    # Wildlife & Safari National Parks
    "tissamaharama": (6.2806, 81.2878),
    "kataragama": (6.4136, 81.3325),
    "yala": (6.3719, 81.5204),
    "udawalawe": (6.4746, 80.8986),
    "wilpattu": (8.4550, 80.0388),
    "minneriya": (8.0336, 80.8942),
    "sinharaja": (6.4170, 80.4167),
    # Hill Country Scenic Vistas & Tea Country
    "kandy": (7.2906, 80.6337),
    "peradeniya": (7.2608, 80.5960),
    "pinnawala": (7.3013, 80.3867),
    "matale": (7.4675, 80.6234),
    "hatton": (6.8916, 80.5960),
    "adams peak": (6.8096, 80.4994),
    "sri pada": (6.8096, 80.4994),
    "kitulgala": (6.9906, 80.4139),
    "nanu oya": (6.9392, 80.7417),
    "nuwara eliya": (6.9708, 80.7829),
    "horton plains": (6.8028, 80.8044),
    "worlds end": (6.7869, 80.7936),
    "haputale": (6.7686, 80.9503),
    "bandarawela": (6.8259, 80.9982),
    "ella": (6.8667, 81.0466),
    "badulla": (6.9900, 81.0570),
    # Cultural Triangle & Ancient Cities
    "kurunegala": (7.4863, 80.3623),
    "dambulla": (7.8742, 80.6511),
    "sigiriya": (7.9570, 80.7603),
    "habarana": (8.0336, 80.7511),
    "polonnaruwa": (7.9403, 81.0188),
    "anuradhapura": (8.3114, 80.4037),
    # Eastern Coast & Uva Province Hubs
    "trincomalee": (8.5874, 81.2152),
    "nilaveli": (8.6875, 81.1892),
    "batticaloa": (7.7170, 81.7000),
    "kattankudy": (7.6805, 81.7290),
    "ampara": (7.2978, 81.6790),
    "kalmunai": (7.4167, 81.8333),
    "monaragala": (6.8728, 81.3507),
    "wellawaya": (6.7410, 81.1017),
    "pottuvil": (6.8711, 81.8286),
    "arugam bay": (6.8422, 81.8290),
    "pasikuda": (7.9256, 81.5644),
    # Northern Peninsula & Mannar
    "vavuniya": (8.7542, 80.4982),
    "mannar": (8.9810, 79.9044),
    "kilinochchi": (9.3803, 80.3992),
    "jaffna": (9.6651, 80.0093),
    "point pedro": (9.8241, 80.2362),
    # Airport & Commercial Corridors
    "negombo": (7.2088, 79.8358),
    "katunayake": (7.1690, 79.8860),
    "ratnapura": (6.6828, 80.3992),
    "avissawella": (6.9536, 80.2081),
    # Universities & Campuses
    "sliit": (6.9143, 79.9727),
    "sliit malabe": (6.9143, 79.9727),
    "sliit metro campus": (6.9068, 79.8542),
    "sliit kandy": (7.2755, 80.6128),
    "university of colombo": (6.9000, 79.8588),
    "university of moratuwa": (6.7969, 79.9018),
    "university of peradeniya": (7.2547, 80.5925),
    "university of kelaniya": (6.9749, 79.9157),
    "university of sri jayewardenepura": (6.8528, 79.9036),
    "university of ruhuna": (5.9381, 80.5762),
    "university of jaffna": (9.6849, 80.0219),
    "nsbm green university": (6.8211, 80.0415),
    "kdu": (6.8152, 79.8860),
    "cinec campus": (6.9174, 79.9701),
    "horizon campus": (6.9161, 79.9772),
    # Famous Buildings, Towers, Malls & Landmarks
    "lotus tower": (6.9270, 79.8583),
    "colombo lotus tower": (6.9270, 79.8583),
    "bmich": (6.9013, 79.8735),
    "world trade center": (6.9334, 79.8436),
    "wtc colombo": (6.9334, 79.8436),
    "nelum pokuna": (6.9103, 79.8633),
    "independence square": (6.9042, 79.8679),
    "galle face green": (6.9234, 79.8439),
    "one galle face": (6.9261, 79.8458),
    "colombo city centre": (6.9175, 79.8550),
    "national museum colombo": (6.9077, 79.8608),
    "temple of the tooth": (7.2936, 80.6413),
    "dalada maligawa": (7.2936, 80.6413),
    "gangaramaya temple": (6.9168, 79.8566),
    "national hospital colombo": (6.9197, 79.8688),
    "hatch": (6.9372, 79.8436),
    "hatch works": (6.9372, 79.8436),
    "trace expert city": (6.9298, 79.8655),
    "daladagama": (7.8215, 80.2502),
    "galbokka": (6.9405, 79.8450),
    "gelioya": (7.2139, 80.5986),
    "gelioya train station": (7.2139, 80.5986),
    "thambuttegama": (8.1544, 80.3038),
    "thambuttegama station": (8.1544, 80.3038),
    "badureliya": (6.5333, 80.2333),
    "aluthgama": (6.4333, 79.9986),
    "belihuloya": (6.7083, 80.7722),
    "passara": (6.9333, 81.1500),
    "welimada": (6.9033, 80.9083),
    "polgahawela": (7.3325, 80.2986),
    "ragama": (7.0289, 79.9239),
    "mahawa": (7.8183, 80.2764),
    "ambuluwawa": (7.1644, 80.5694),
    "nine arch bridge": (6.8767, 81.0608),
    "diyaluma": (6.7328, 81.0319),
    # Gampaha & Western Corridors (including user-requested villages)
    "kahatowita": (7.1350, 80.1250),
    "nittambuwa": (7.1444, 80.0964),
    "veyangoda": (7.1558, 80.0575),
    "attanagalla": (7.1122, 80.1344),
    "urapola": (7.1472, 80.1736),
    "pasyala": (7.1481, 80.1442),
    "wathupitiwala": (7.1286, 80.1147),
    "radawana": (7.0722, 80.1083),
    "kirindiwela": (7.0436, 80.1311),
    "alawala": (7.1258, 80.1897),
    "mirigama": (7.2436, 80.1311),
    "warakapola": (7.2242, 80.1983),
    "gampaha": (7.0897, 79.9925),
    "yakkala": (7.0850, 80.0333),
    "kadawatha": (7.0017, 79.9511),
    "kiribathgoda": (6.9806, 79.9286),
    "kelaniya": (6.9556, 79.9222),
    "biyagama": (6.9389, 79.9889),
    "delgoda": (6.9833, 80.0167),
    "pugoda": (6.9722, 80.1222),
    "dompe": (6.9500, 80.0833),
    "minuwangoda": (7.1667, 79.9500),
    "divulapitiya": (7.2167, 80.0167),
    "ja-ela": (7.0744, 79.8919),
    "kandana": (7.0475, 79.8967),
    "wattala": (6.9897, 79.8919),
    "ganemulla": (7.0667, 79.9667),
    "malwana": (6.9417, 79.9750),
    "rajagiriya": (6.9100, 79.8950),
    "battaramulla": (6.8989, 79.9189),
    "kotte": (6.8917, 79.9000),
    "nugegoda": (6.8649, 79.8997),
    "maharagama": (6.8483, 79.9267),
    "kaduwela": (6.9333, 79.9833),
    "malabe": (6.9042, 79.9542),
    "athurugiriya": (6.8722, 79.9889),
    "homagama": (6.8417, 80.0028),
    "kottawa": (6.8417, 79.9667),
    "padukka": (6.8500, 80.1000),
    "hanwella": (6.9000, 80.0833),
    "boralesgamuwa": (6.8467, 79.9056),
    "piliyandala": (6.8017, 79.9228),
    "kesbewa": (6.7833, 79.9500),
    "ratmalana": (6.8208, 79.8750),
    "wellawatte": (6.8739, 79.8611),
    "bambalapitiya": (6.8917, 79.8556),
    "kollupitiya": (6.9111, 79.8500),
    # Kalutara & Southern Districts
    "horana": (6.7167, 80.0667),
    "bandaragama": (6.7167, 79.9833),
    "matugama": (6.5222, 80.1167),
    "ingiriya": (6.7333, 80.1667),
    "bulathsinhala": (6.6500, 80.1667),
    "agalawatta": (6.5333, 80.1500),
    "dodangoda": (6.5833, 80.0500),
    "induruwa": (6.3833, 80.0167),
    "kosgoda": (6.3333, 80.0333),
    "balapitiya": (6.2667, 80.0500),
    "elpitiya": (6.2567, 80.1433),
    "baddegama": (6.1833, 80.1833),
    "karapitiya": (6.0667, 80.2333),
    "koggala": (6.0000, 80.3333),
    "ahangama": (5.9722, 80.3667),
    "dondra": (5.9247, 80.5892),
    "akuressa": (6.0989, 80.4744),
    "deniyaya": (6.3442, 80.5594),
    "hakmana": (6.0833, 80.6500),
    "morawaka": (6.2667, 80.4833),
    "beliatta": (6.0469, 80.7417),
    "ambalantota": (6.1228, 81.0250),
    "lunugamvehera": (6.3333, 81.2000),
    "suriyawewa": (6.3333, 81.0000),
    "weeraketiya": (6.1333, 80.7667),
    "walasmulla": (6.1333, 80.7000),
    # Sabaragamuwa & Central Hill Country
    "kegalle": (7.2522, 80.3456),
    "mawanella": (7.2528, 80.4464),
    "rambukkana": (7.3167, 80.3833),
    "aranayaka": (7.1500, 80.4667),
    "hemmathagama": (7.1833, 80.4833),
    "ruwanwella": (7.0500, 80.2500),
    "yatiyantota": (7.0333, 80.3000),
    "dehiowita": (6.9833, 80.2667),
    "deraniyagala": (6.9333, 80.3333),
    "pelmadulla": (6.6167, 80.5500),
    "balangoda": (6.6500, 80.7000),
    "kuruwita": (6.7667, 80.3667),
    "eheliyagoda": (6.8500, 80.2667),
    "kalawana": (6.5333, 80.4000),
    "rakwana": (6.4667, 80.6167),
    "godakawela": (6.5333, 80.6333),
    "embilipitiya": (6.3417, 80.8500),
    "gampola": (7.1644, 80.5694),
    "nawalapitiya": (7.0500, 80.5333),
    "kadugannawa": (7.2556, 80.5222),
    "pilimathalawa": (7.2667, 80.5500),
    "katugastota": (7.3167, 80.6167),
    "wattegama": (7.3500, 80.6833),
    "kundasale": (7.2833, 80.6833),
    "digana": (7.2944, 80.7333),
    "teldeniya": (7.3000, 80.7667),
    "menikhinna": (7.3167, 80.7167),
    "madawala": (7.3333, 80.6667),
    "akurana": (7.3667, 80.6167),
    "rattota": (7.5167, 80.6667),
    "ukuwela": (7.4167, 80.6333),
    "naula": (7.7000, 80.6500),
    "galewela": (7.8000, 80.5667),
    "talawakele": (6.9372, 80.6567),
    "kotagala": (6.9333, 80.6000),
    "maskeliya": (6.8333, 80.5667),
    "norwood": (6.8333, 80.6167),
    "bogawantalawa": (6.8000, 80.6667),
    "ginigathena": (6.9833, 80.4833),
    "ragala": (7.0000, 80.8500),
    "kandapola": (6.9833, 80.8333),
    "walapane": (7.0833, 80.8667),
    "hanguranketha": (7.1833, 80.7167),
    "rikillagaskada": (7.1500, 80.7833),
    # Uva & Eastern Provinces
    "diyatalawa": (6.8167, 80.9667),
    "hali-ela": (6.9500, 81.0333),
    "demodara": (6.9000, 81.0667),
    "mahiyanganaya": (7.3167, 81.0000),
    "keppetipola": (6.9167, 80.8667),
    "ohiya": (6.8167, 80.8500),
    "buttala": (6.7583, 81.2417),
    "bibile": (7.1667, 81.2333),
    "thanamalwila": (6.4333, 81.1333),
    "siyambalanduwa": (6.9000, 81.5500),
    "eravur": (7.7833, 81.6000),
    "chenkalady": (7.8000, 81.5833),
    "valaichchenai": (7.9167, 81.5333),
    "kalkudah": (7.9167, 81.5667),
    "sammanthurai": (7.3667, 81.8000),
    "akkaraippattu": (7.2167, 81.8500),
    "thirukkovil": (7.1167, 81.8500),
    "uhana": (7.3500, 81.6500),
    "mahaoya": (7.5333, 81.3500),
    "padiyathalawa": (7.3833, 81.2000),
    "kinniya": (8.5000, 81.1833),
    "mutur": (8.4500, 81.2667),
    "kantale": (8.3667, 81.0000),
    "serunuwara": (8.4167, 81.2833),
    # North Western & North Central Provinces
    "mawathagama": (7.4333, 80.4333),
    "narammala": (7.4333, 80.2167),
    "giriulla": (7.3333, 80.1167),
    "alawwa": (7.3000, 80.2333),
    "kekunagolla": (7.5683, 80.1750),
    "bulathkohupitiya": (7.1264, 80.3792),
    "kuliyapitiya": (7.4667, 80.0500),
    "wariyapola": (7.6167, 80.2333),
    "nikaweratiya": (7.7500, 80.1167),
    "maho": (7.8183, 80.2764),
    "galgamuwa": (8.0000, 80.2833),
    "bingiriya": (7.5833, 80.0167),
    "chilaw": (7.5758, 79.7953),
    "marawila": (7.4167, 79.8167),
    "wennappuwa": (7.3667, 79.8333),
    "dankotuwa": (7.3000, 79.8833),
    "nattandiya": (7.4167, 79.8667),
    "madampe": (7.5000, 79.8333),
    "anamaduwa": (7.9000, 80.0167),
    "kalpitiya": (8.2333, 79.7667),
    "mihintale": (8.3500, 80.5000),
    "medawachchiya": (8.5333, 80.4833),
    "kebithigollewa": (8.6333, 80.6833),
    "padaviya": (8.8167, 80.7500),
    "eppawala": (8.1500, 80.4167),
    "kekirawa": (8.0333, 80.6000),
    "kaduruwela": (7.9333, 81.0000),
    "hingurakgoda": (8.0500, 80.9833),
    "medirigiriya": (8.1500, 81.0167),
    "giritale": (7.9833, 80.9167),
    # Northern Province
    "cheddikulam": (8.6667, 80.3167),
    "nedunkeni": (8.9833, 80.6500),
    "pesalai": (9.0833, 79.8167),
    "talaimannar": (9.1000, 79.7167),
    "murunkan": (8.8333, 80.0167),
    "paranthan": (9.4333, 80.4167),
    "poonakary": (9.5000, 80.2000),
    "elephant pass": (9.5333, 80.4000),
    "mullaitivu": (9.2667, 80.8167),
    "puthukkudiyiruppu": (9.3167, 80.7000),
    "mankulam": (9.1333, 80.4500),
    "nallur": (9.6744, 80.0292),
    "chavakachcheri": (9.6500, 80.1500),
    "chunnakam": (9.7500, 80.0333),
    "manipay": (9.7333, 79.9833),
    "vaddukoddai": (9.7500, 79.9333),
    "velanai": (9.6500, 79.9167),
    "kayts": (9.6833, 79.8667),
    "karainagar": (9.7500, 79.8667),
    "delft": (9.5000, 79.6833),
}

def parse_location(loc_str: str):
    if not loc_str:
        return 6.9389, 79.8542, "Colombo"

    cleaned = loc_str.strip().lower()

    # 1. Decimal coordinates: "6.0367, 80.2170" or "6.0367 80.2170"
    if "," in loc_str or " " in loc_str:
        parts = [p.strip() for p in loc_str.replace(",", " ").split() if p.strip()]
        if len(parts) == 2:
            try:
                lat = float(parts[0])
                lon = float(parts[1])
                if 5.0 <= lat <= 10.5 and 79.0 <= lon <= 82.5:
                    return lat, lon, f"Coord ({lat:.4f}, {lon:.4f})"
            except ValueError:
                pass

    # 2. Direct exact match in POPULAR_LOCATIONS
    if cleaned in POPULAR_LOCATIONS:
        lat, lon = POPULAR_LOCATIONS[cleaned]
        return lat, lon, loc_str.strip().title()

    # 3. Substring match in POPULAR_LOCATIONS
    for k, v in POPULAR_LOCATIONS.items():
        if k in cleaned or (len(cleaned) >= 3 and cleaned in k):
            return v[0], v[1], k.title()

    # 4. Railway station coordinates lookup
    try:
        from app.services.rail_graph_loader import (
    rail_graph_loader,
    reprice_transit_segments_with_official_tariffs,
)
        st_norm = cleaned.replace(" railway station", "").replace(" station", "").strip()
        if st_norm in rail_graph_loader.station_coords:
            lat, lon = rail_graph_loader.station_coords[st_norm]
            return lat, lon, f"{st_norm.title()} Station"
    except Exception:
        pass

    # 5. IslandGeocoder 6,900+ places gazetteer with live network fallback
    try:
        from app.services.island_geocoder import geocoder
        lat, lon, label = geocoder.resolve(cleaned, allow_network=True)
        if lat is not None and lon is not None:
            return lat, lon, label or loc_str.strip().title()
    except Exception:
        pass

    raise HTTPException(
        status_code=422,
        detail=f"Could not resolve location '{loc_str}' in Sri Lanka.",
    )

_GRAPH: Optional[MultimodalGraph] = None
_GRAPH_INIT_LOCK = threading.Lock()
_STARTUP_PRELOAD_METRICS: Dict[str, float] = {}

def get_graph() -> MultimodalGraph:
    global _GRAPH
    if _GRAPH is not None:
        return _GRAPH
    with _GRAPH_INIT_LOCK:
        if _GRAPH is None:
            g_tmp = MultimodalGraph()
            rail_graph_loader.load_into_graph(g_tmp)
            bus_graph_loader.load_into_graph(g_tmp)

            # Regional trunk bus corridors connecting provinces across Sri Lanka
            regional_corridors = [
                ("bus_batticaloa", "bus_kattankudy", "Batticaloa Bus Stand", "Kattankudy Bus Stop", 7.7170, 81.7000, 7.6805, 81.7290, 5.2, 12.0, 35.0, "BUS 22", "Main Road"),
                ("bus_kattankudy", "bus_ampara", "Kattankudy Bus Stop", "Ampara Bus Stand", 7.6805, 81.7290, 7.2978, 81.6790, 48.0, 70.0, 125.0, "BUS 22", "Kalmunai"),
                ("bus_batticaloa", "bus_ampara", "Batticaloa Bus Stand", "Ampara Bus Stand", 7.7170, 81.7000, 7.2978, 81.6790, 52.0, 75.0, 130.0, "BUS 22", "Kalmunai"),
                ("bus_ampara", "bus_pottuvil", "Ampara Bus Stand", "Pottuvil / Arugam Bay Bus Stand", 7.2978, 81.6790, 6.8711, 81.8286, 54.0, 75.0, 135.0, "BUS 35", "Akkaraipattu"),
                ("bus_pottuvil", "bus_monaragala", "Pottuvil / Arugam Bay Bus Stand", "Monaragala Bus Stand", 6.8711, 81.8286, 6.8728, 81.3507, 78.0, 110.0, 195.0, "BUS 35", "Siyambalanduwa"),
                ("bus_ampara", "bus_hambantota", "Ampara Bus Stand", "Hambantota Bus Stand", 7.2978, 81.6790, 6.1246, 81.1185, 135.0, 180.0, 360.0, "BUS 35/32", "Monaragala, Thanamalwila"),
                ("bus_hambantota", "bus_tangalle", "Hambantota Bus Stand", "Tangalle Bus Stand", 6.1246, 81.1185, 6.0244, 80.7941, 37.0, 50.0, 135.0, "BUS 32", "Ambalantota"),
                ("bus_tangalle", "bus_matara", "Tangalle Bus Stand", "Matara Bus Stand", 6.0244, 80.7941, 5.9496, 80.5469, 38.0, 55.0, 140.0, "BUS 32", "Dickwella"),
                ("bus_hambantota", "bus_matara", "Hambantota Bus Stand", "Matara Bus Stand", 6.1246, 81.1185, 5.9496, 80.5469, 75.0, 110.0, 290.0, "BUS 32", "Tangalle"),
                ("bus_matara", "bus_mirissa", "Matara Bus Stand", "Mirissa Bus Stop", 5.9496, 80.5469, 5.9483, 80.4578, 11.0, 20.0, 50.0, "BUS 2", "Coast Road"),
                ("bus_mirissa", "bus_galle", "Mirissa Bus Stop", "Galle Bus Stand", 5.9483, 80.4578, 6.0328, 80.2150, 32.0, 50.0, 120.0, "BUS 2", "Weligama, Ahangama"),
                ("bus_badulla", "bus_ella", "Badulla Bus Stand", "Ella Bus Stop", 6.9900, 81.0570, 6.8667, 81.0466, 23.0, 40.0, 75.0, "BUS 10", "Hali-Ela"),
                ("bus_ella", "bus_wellawaya", "Ella Bus Stop", "Wellawaya Bus Stand", 6.8667, 81.0466, 6.7410, 81.1017, 27.0, 45.0, 90.0, "BUS 99", "Ravana Falls"),
                ("bus_wellawaya", "bus_hambantota", "Wellawaya Bus Stand", "Hambantota Bus Stand", 6.7410, 81.1017, 6.1246, 81.1185, 75.0, 95.0, 210.0, "BUS 32", "Thanamalwila"),
                ("bus_badulla", "bus_ampara", "Badulla Bus Stand", "Ampara Bus Stand", 6.9900, 81.0570, 7.2978, 81.6790, 95.0, 150.0, 250.0, "BUS 35", "Bibile"),
                ("bus_badulla", "bus_hambantota", "Badulla Bus Stand", "Hambantota Bus Stand", 6.9900, 81.0570, 6.1246, 81.1185, 115.0, 160.0, 310.0, "BUS 32", "Ella, Wellawaya"),
                ("bus_kandy", "bus_dambulla", "Kandy Bus Stand", "Dambulla Bus Stand", 7.2906, 80.6337, 7.8742, 80.6511, 72.0, 110.0, 210.0, "BUS 43", "Matale"),
                ("bus_dambulla", "bus_sigiriya", "Dambulla Bus Stand", "Sigiriya Bus Stop", 7.8742, 80.6511, 7.9570, 80.7603, 16.0, 25.0, 60.0, "BUS 490", "Inamaluwa"),
                ("bus_dambulla", "bus_polonnaruwa", "Dambulla Bus Stand", "Polonnaruwa Bus Stand", 7.8742, 80.6511, 7.9403, 81.0188, 67.0, 90.0, 180.0, "BUS 48", "Habarana"),
                ("bus_polonnaruwa", "bus_batticaloa", "Polonnaruwa Bus Stand", "Batticaloa Bus Stand", 7.9403, 81.0188, 7.7170, 81.7000, 105.0, 150.0, 320.0, "BUS 48", "Valaichchenai"),
                ("bus_trincomalee", "bus_batticaloa", "Trincomalee Bus Stand", "Batticaloa Bus Stand", 8.5874, 81.2152, 7.7170, 81.7000, 138.0, 195.0, 420.0, "BUS 89", "Valaichchenai"),
                ("bus_anuradhapura", "bus_trincomalee", "Anuradhapura Bus Stand", "Trincomalee Bus Stand", 8.3114, 80.4037, 8.5874, 81.2152, 110.0, 150.0, 310.0, "BUS 42", "Horowupotana"),
            ]
            for f_id, t_id, f_name, t_name, lat1, lon1, lat2, lon2, dist, time_m, fare, r_no, via in regional_corridors:
                if f_id not in g_tmp.nodes:
                    g_tmp.add_node(Node(f_id, lat=lat1, lon=lon1, properties={"name": f_name, "mode": "bus"}))
                if t_id not in g_tmp.nodes:
                    g_tmp.add_node(Node(t_id, lat=lat2, lon=lon2, properties={"name": t_name, "mode": "bus"}))
                g_tmp.add_edge(Edge(f_id, t_id, GraphMode.BUS, False, {"distance_km": dist, "travel_time_min": time_m, "cost_lkr": fare, "route_no": r_no, "via": via}))

            build_transfers(g_tmp, max_walk_km=2.0)
            _GRAPH = g_tmp
    return _GRAPH


def _clone_graph_shallow(base: MultimodalGraph) -> MultimodalGraph:
    """Returns a per-request isolated shallow copy so concurrent threads never mutate _GRAPH."""
    g_req = MultimodalGraph(
        graph_source=base.graph_source,
        data_version=base.data_version,
        built_at_utc=base.built_at_utc,
        dataset_timestamps=dict(base.dataset_timestamps),
    )
    g_req.nodes = dict(base.nodes)
    g_req.edges = {u: {v: list(el) for v, el in td.items()} for u, td in base.edges.items()}
    return g_req

def find_transit_access(lat: float, lon: float, graph: MultimodalGraph):
    min_rail_d = float("inf")
    nearest_rail = None
    min_bus_d = float("inf")
    nearest_bus = None

    for n_id, n in graph.nodes.items():
        if n.lat is None or n.lon is None:
            continue
        d = haversine_km(lat, lon, n.lat, n.lon)
        if n_id.startswith("rail_") and d < min_rail_d:
            min_rail_d = d
            nearest_rail = n_id
        elif n_id.startswith("bus_") and d < min_bus_d:
            min_bus_d = d
            nearest_bus = n_id

    return {
        "rail": (nearest_rail, min_rail_d),
        "bus": (nearest_bus, min_bus_d)
    }

class MultimodalPlanRequest(BaseModel):
    start: Optional[str] = Field(default=None, description="Origin city name or coordinates (e.g. 'Colombo' or '6.9389, 79.8542')")
    end: Optional[str] = Field(default=None, description="Destination city name or coordinates (e.g. 'Badulla' or '6.9900, 81.0570')")
    origin: Optional[str] = Field(default=None, description="Alias for start")
    destination: Optional[str] = Field(default=None, description="Alias for end")
    start_name: Optional[str] = None
    end_name: Optional[str] = None
    modes: Optional[str] = Field(default="train,bus,car,bike,walking", description="Selected transport modes (comma-separated: train, bus, car, bike, walking)")
    excluded_modes: Optional[List[str]] = Field(default=None, description="Modes explicitly excluded by traveller")
    travel_date: Optional[str] = Field(default=None, description="ISO travel date YYYY-MM-DD")
    departure_time: Optional[str] = Field(default=None, description="Preferred departure time HH:MM")
    num_travellers: int = Field(default=1, ge=1, le=50)
    max_budget_lkr: Optional[float] = Field(default=None, ge=0.0)
    max_duration_min: Optional[float] = Field(default=None, ge=1.0)
    max_walking_km: Optional[float] = Field(default=None, ge=0.0)
    max_transfers: Optional[int] = Field(default=None, ge=0)
    max_detour_ratio: float = Field(default=1.30, ge=1.0, le=3.0)
    max_acceptable_risk: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    max_acceptable_segment_risk: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    optimization_preference: str = Field(
        default="best_balanced",
        description="best_balanced, safest, fastest, cheapest, shortest, min_transfer, custom",
    )
    custom_weights: Optional[Dict[str, float]] = Field(default=None, description="Custom weights for risk, time, cost, distance, transfers")
    prioritize_low_risk: bool = True
    avoid_high_susceptibility: bool = False
    avoid_known_hazards: bool = False
    prefer_high_risk_coverage: bool = True
    vehicle_id: Optional[int] = Field(default=None, description="Selected vehicle model ID for fuel efficiency calculation")
    fuel_type: Optional[str] = Field(default=None, description="Fuel grade, e.g., 'Petrol 92 Octane', 'Petrol 95 Octane', 'Auto Diesel', 'Super Diesel'")
    custom_efficiency_value: Optional[float] = Field(default=None, description="User-entered average fuel efficiency")
    custom_efficiency_unit: Optional[str] = Field(default="km/L", description="Efficiency unit: 'km/L' or 'L/100 km'")
    is_return_trip: Optional[bool] = Field(default=False, description="Whether this is a two-way return journey")

_SWAGGER_ROAD_BENCHMARK_CACHE = {}
_GLOBAL_SUSC_CACHE: Dict[Tuple[float, float], Tuple[float, str]] = {}
_GLOBAL_WEATHER_TTL_CACHE: Dict[Tuple[float, float, str], Tuple[float, Dict[str, Any]]] = {}
_GLOBAL_FLOOD_TTL_CACHE: Dict[Tuple[float, float, str], Tuple[float, Dict[str, Any]]] = {}
_GLOBAL_SEG_RISK_CACHE: Dict[Tuple[Any, ...], Tuple[float, Dict[str, Any]]] = {}
_GLOBAL_SCENIC_CACHE: Dict[Tuple[Any, ...], Tuple[float, Dict[str, Any]]] = {}
_GLOBAL_FARE_AUDIT_CACHE: Dict[Tuple[Any, ...], Tuple[float, Dict[str, Any]]] = {}
_GLOBAL_ASSESS_ROUTE_CACHE: Dict[Tuple[Any, ...], Tuple[float, Dict[str, Any]]] = {}
_EXT_TELEMETRY_TTL_SEC = 600.0


reprice_candidate_legs_with_official_tariffs = reprice_transit_segments_with_official_tariffs


def _compact_geojson_polygon_str(raw_geojson: Optional[str], max_ring_vertices: int = 120) -> Optional[str]:
    """
    Compacts oversized GeoJSON Polygon/MultiPolygon strings (>2,500 bytes) for
    per-objective comparisons while keeping 100% valid closed GeoJSON parseable by
    Flutter's RouteMapView._parseGeoJsonPolygon(). Rounds coordinates to 5 decimals
    (~1.1 m) and performs ring-preserving vertex decimation when a ring exceeds
    max_ring_vertices. Top-level environmental_assessment always retains verbatim GeoJSON.
    """
    if not raw_geojson or not isinstance(raw_geojson, str) or len(raw_geojson) <= 2500:
        return raw_geojson
    try:
        import json as _json
        obj = _json.loads(raw_geojson)
        gtype = obj.get("type")
        coords = obj.get("coordinates")
        if gtype not in ("Polygon", "MultiPolygon") or not isinstance(coords, list):
            return raw_geojson

        def _compact_ring(ring: List[Any]) -> List[List[float]]:
            if not isinstance(ring, list) or len(ring) < 4:
                return ring
            step = max(1, len(ring) // max_ring_vertices) if len(ring) > max_ring_vertices else 1
            sampled = ring[::step]
            out_r = [
                [round(float(pt[0]), 5), round(float(pt[1]), 5)]
                for pt in sampled
                if isinstance(pt, (list, tuple)) and len(pt) >= 2
            ]
            if len(out_r) < 3:
                return [
                    [round(float(pt[0]), 5), round(float(pt[1]), 5)]
                    for pt in ring
                    if isinstance(pt, (list, tuple)) and len(pt) >= 2
                ]
            if out_r[0] != out_r[-1]:
                out_r.append(list(out_r[0]))
            return out_r

        if gtype == "Polygon":
            comp_coords = [_compact_ring(r) for r in coords]
        else:
            comp_coords = [[_compact_ring(r) for r in poly] for poly in coords if isinstance(poly, list)]
        return _json.dumps({"type": gtype, "coordinates": comp_coords}, separators=(",", ":"))
    except Exception:
        return raw_geojson


def _compact_objective_env_dict(env_dict: Dict[str, Any]) -> Dict[str, Any]:
    """
    Produces a Flutter-compatible lightweight per-objective environmental_assessment
    copy for objectives_comparison. Preserves ALL hazards (zero truncation) and EVERY
    field required by Flutter's ObjectivePlan.fromJson / EnvironmentalAssessment.fromJson /
    LandslideHazardItem.fromJson / RouteMapView._parseGeoJsonPolygon, compacting only
    oversized GeoJSON polygon strings via 5-decimal rounding & closed-ring decimation
    (while top-level optimization_result.environmental_assessment remains verbatim).
    """
    out = dict(env_dict)
    ls = out.get("landslide_assessment")
    if isinstance(ls, dict):
        ls_copy = dict(ls)
        hazards = ls_copy.get("hazards")
        if isinstance(hazards, list):
            compact_hazards = []
            for h in hazards:
                if isinstance(h, dict):
                    hc = dict(h)
                    rec = hc.get("record")
                    if isinstance(rec, dict) and rec.get("geojson"):
                        rec_c = dict(rec)
                        rec_c["geojson"] = _compact_geojson_polygon_str(rec_c["geojson"])
                        hc["record"] = rec_c
                    compact_hazards.append(hc)
            ls_copy["hazards"] = compact_hazards
            ls_copy["geojson_compacted_for_objective_comparison"] = True
            ls_copy["full_resolution_geojson_in_top_level_environmental_assessment"] = True
        out["landslide_assessment"] = ls_copy
    return out


def _cached_eval_seg_risk(coords, mode_s: str, dist_km: float, t_date, w_snap: Dict[str, Any], f_snap: Dict[str, Any]) -> Dict[str, Any]:
    if not coords:
        return environmental_risk_service.evaluate_segment_risk(
            segment_coordinates=coords, mode=mode_s, distance_km=dist_km,
            travel_date=t_date, weather_snapshot=w_snap, flood_snapshot=f_snap,
        )
    p0, p1 = coords[0], coords[-1]
    ck = (
        round(float(p0[0]), 3), round(float(p0[1]), 3),
        round(float(p1[0]), 3), round(float(p1[1]), 3),
        mode_s, round(float(dist_km), 2),
        t_date.isoformat() if t_date else "today",
        bool(w_snap.get("available")),
        str(w_snap.get("provider") or "UNAVAILABLE"),
        w_snap.get("forecast_horizon_days"),
        round(float(w_snap.get("precipitation_mm") or 0.0), 1),
        round(float(w_snap.get("wind_speed_mps") or 0.0), 1),
        int(w_snap.get("visibility_m") if w_snap.get("visibility_m") is not None else -1),
        bool(f_snap.get("available")),
        round(float(f_snap["flood_risk_score"]), 1) if f_snap.get("flood_risk_score") is not None else None,
        str(f_snap.get("flood_warning_level") or "UNKNOWN"),
        str(f_snap.get("telemetry_state") or ""),
    )
    now_m = time.monotonic()
    hit = _GLOBAL_SEG_RISK_CACHE.get(ck)
    if hit and (now_m - hit[0]) < _EXT_TELEMETRY_TTL_SEC:
        return dict(hit[1])
    res = environmental_risk_service.evaluate_segment_risk(
        segment_coordinates=coords, mode=mode_s, distance_km=dist_km,
        travel_date=t_date, weather_snapshot=w_snap, flood_snapshot=f_snap,
    )
    _GLOBAL_SEG_RISK_CACHE[ck] = (now_m, dict(res))
    return dict(res)


def _cached_scenic(coords, dist_km: float, corridor_radius_km: float = 7.5, objective: str = "fastest") -> Dict[str, Any]:
    if not coords:
        return scenic_service.calculate_scenic_score(coords, dist_km, corridor_radius_km=corridor_radius_km, objective=objective)
    p0, p1 = coords[0], coords[-1]
    ck = (round(float(p0[0]), 3), round(float(p0[1]), 3), round(float(p1[0]), 3), round(float(p1[1]), 3), round(float(dist_km), 1), corridor_radius_km, objective)
    now_m = time.monotonic()
    hit = _GLOBAL_SCENIC_CACHE.get(ck)
    if hit and (now_m - hit[0]) < 3600.0:
        return hit[1]
    res = scenic_service.calculate_scenic_score(coords, dist_km, corridor_radius_km=corridor_radius_km, objective=objective)
    _GLOBAL_SCENIC_CACHE[ck] = (now_m, res)
    return res

def _decode_encoded_polyline(encoded: str, precision: int = 5) -> List[Tuple[float, float]]:
    """Decode a Google/OSRM/ORS encoded polyline string into (lat, lon) tuples."""
    if not encoded or not isinstance(encoded, str):
        return []
    pts: List[Tuple[float, float]] = []
    idx = 0
    lat = 0
    lon = 0
    scale = float(10 ** precision)
    n = len(encoded)
    try:
        while idx < n:
            shift = 0
            result = 0
            while True:
                b = ord(encoded[idx]) - 63
                idx += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20 or idx >= n:
                    break
            dlat = ~(result >> 1) if (result & 1) else (result >> 1)
            lat += dlat

            if idx >= n:
                break
            shift = 0
            result = 0
            while True:
                b = ord(encoded[idx]) - 63
                idx += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20 or idx >= n:
                    break
            dlon = ~(result >> 1) if (result & 1) else (result >> 1)
            lon += dlon
            pts.append((round(lat / scale, 5), round(lon / scale, 5)))
    except Exception:
        return []
    return pts


def _extract_road_geometry_points(route_geometry: Any, max_points: int = 32) -> List[Tuple[float, float]]:
    """Extract and evenly subsample validated (lat, lon) waypoints from OSRM/ORS road geometry."""
    raw_pts: List[Tuple[float, float]] = []
    if isinstance(route_geometry, str) and route_geometry.strip():
        raw_pts = _decode_encoded_polyline(route_geometry.strip())
    elif isinstance(route_geometry, dict):
        coords_list = route_geometry.get("coordinates") or []
        for c in coords_list:
            if isinstance(c, (list, tuple)) and len(c) >= 2:
                raw_pts.append((round(float(c[1]), 5), round(float(c[0]), 5)))
    if len(raw_pts) < 2:
        return []
    # Filter to Sri Lanka bounding box to guard against malformed geometry
    valid_pts = [
        (la, lo) for (la, lo) in raw_pts
        if 5.5 <= la <= 10.2 and 79.3 <= lo <= 82.2
    ]
    if len(valid_pts) < 2:
        return []
    if len(valid_pts) <= max_points:
        return valid_pts
    step = (len(valid_pts) - 1) / float(max_points - 1)
    sampled = [valid_pts[int(round(i * step))] for i in range(max_points - 1)]
    sampled.append(valid_pts[-1])
    return sampled


def enrich_corridor_coords(
    coords: List[Tuple[float, float]],
    graph: MultimodalGraph,
    route_geometry: Any = None,
) -> List[Tuple[float, float]]:
    """
    Enriches a 2-point direct road coordinate line ONLY when verified road-routing
    geometry (OSRM/ORS polyline or GeoJSON) is available. Never fabricates intermediate
    waypoints using a wide straight-line ellipse across unrelated districts/highlands.
    """
    if len(coords) != 2:
        return coords
    if route_geometry:
        geom_pts = _extract_road_geometry_points(route_geometry, max_points=32)
        if len(geom_pts) >= 2:
            return geom_pts
    return coords


@app.post(
    "/api/routes/best-select",
    tags=["Component 2 - Best Route Selection Model"],
    summary="Risk-Aware Multi-Objective Best Route Selection Model"
)
async def best_select_route(payload: BestRouteSelectionRequest):
    """Executes the full 22-step Risk-Aware Multi-Objective Best Route Selection Model."""
    modes_str = ",".join(payload.allowed_modes) if payload.allowed_modes else "train,bus,car,bike,walking"
    cw_dict = payload.custom_weights.model_dump() if payload.custom_weights else None
    req = MultimodalPlanRequest(
        origin=f"{payload.origin_coord.latitude},{payload.origin_coord.longitude}" if payload.origin_coord else payload.origin,
        destination=f"{payload.destination_coord.latitude},{payload.destination_coord.longitude}" if payload.destination_coord else payload.destination,
        start_name=payload.origin,
        end_name=payload.destination,
        modes=modes_str,
        excluded_modes=payload.excluded_modes,
        travel_date=payload.travel_date,
        departure_time=payload.departure_time,
        num_travellers=payload.num_travellers,
        max_budget_lkr=payload.max_budget_lkr,
        max_duration_min=payload.max_duration_min,
        max_walking_km=payload.max_walking_km,
        max_transfers=payload.max_transfers,
        max_detour_ratio=payload.max_detour_ratio,
        max_acceptable_risk=payload.max_acceptable_risk,
        max_acceptable_segment_risk=payload.max_acceptable_segment_risk,
        optimization_preference=payload.optimization_preference,
        custom_weights=cw_dict,
        prioritize_low_risk=payload.safety_preferences.prioritize_low_risk,
        avoid_high_susceptibility=payload.safety_preferences.avoid_high_susceptibility,
        avoid_known_hazards=payload.safety_preferences.avoid_known_hazards,
        prefer_high_risk_coverage=payload.safety_preferences.prefer_high_risk_coverage,
        vehicle_id=payload.vehicle_id,
        fuel_type=payload.fuel_type,
        custom_efficiency_value=payload.custom_efficiency_value,
        custom_efficiency_unit=payload.custom_efficiency_unit,
        is_return_trip=payload.is_return_trip,
    )
    import asyncio
    return await asyncio.to_thread(plan_journey, payload=req)


@app.post(
    "/api/routes/chat",
    tags=["Component 2 - Guided Route Chatbot"],
    summary="Guided Q&A Traveller Route Optimization Chatbot"
)
async def route_assistant_chat(payload: RouteChatRequest):
    """
    Conducts guided traveller Q&A (Origin, Destination, Modes, Optimization Preference, Constraints)
    and automatically invokes the full 22-step Best Route Selection Model once inputs are collected.
    """
    async def _exec_best_select(req_dict: Dict[str, Any]) -> Dict[str, Any]:
        req_model = BestRouteSelectionRequest.model_validate(req_dict)
        return await best_select_route(req_model)

    return await route_chat_service.handle_chat_turn(
        session_id=payload.session_id,
        message=payload.message,
        reset=payload.reset,
        optimizer_fn=_exec_best_select,
    )


@app.on_event("startup")
def _startup_preload():
    t0 = time.perf_counter()
    get_graph()
    _STARTUP_PRELOAD_METRICS["graph_init_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
    t1 = time.perf_counter()
    try:
        landslide_service.get_susceptibility_score(6.95, 80.78)
        environmental_risk_service.evaluate_segment_risk(
            segment_coordinates=[(6.95, 80.78), (6.96, 80.79)],
            mode="bus",
            distance_km=5.0,
            weather_snapshot={"available": False, "precipitation_mm": 0.0},
            flood_snapshot={"available": False, "flood_warning_level": "UNKNOWN"},
        )
    except Exception:
        pass
    _STARTUP_PRELOAD_METRICS["nbro_init_ms"] = round((time.perf_counter() - t1) * 1000.0, 2)
    t2 = time.perf_counter()
    try:
        scenic_service.calculate_scenic_score([(6.93, 79.85), (7.29, 80.63)], 120.0)
    except Exception:
        pass
    _STARTUP_PRELOAD_METRICS["scenic_init_ms"] = round((time.perf_counter() - t2) * 1000.0, 2)
    def _bg_warm_warnings():
        try:
            warning_service.prefetch_all_bulletins(timeout_seconds=8.0)
        except Exception:
            pass
    threading.Thread(target=_bg_warm_warnings, daemon=True).start()


app.include_router(routes.router)


@app.post(
    "/api/routes/multimodal",
    tags=["Component 2 - High Level Plan"],
    summary="Complete Multimodal Plan with Environmental Risk (5 Objectives)"
)
@app.post(
    "/api/routes/multimodal-plan",
    tags=["Component 2 - High Level Plan"],
    summary="Complete Multimodal Plan (5 Objectives, Rail & Bus Fares, Groq AI & Scenic Scores)"
)
@app.get(
    "/api/routes/multimodal-plan",
    tags=["Component 2 - High Level Plan"],
    summary="Complete Multimodal Plan (GET via Query Parameters)"
)
def plan_journey(
    payload: Optional[MultimodalPlanRequest] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
    start_name: Optional[str] = None,
    end_name: Optional[str] = None,
    modes: Optional[str] = "train,bus,car,bike,walking",
    excluded_modes: Optional[str] = None,
    travel_date: Optional[str] = None,
    departure_time: Optional[str] = None,
    num_travellers: int = 1,
    max_budget_lkr: Optional[float] = None,
    max_duration_min: Optional[float] = None,
    max_walking_km: Optional[float] = None,
    max_transfers: Optional[int] = None,
    max_detour_ratio: float = 1.30,
    optimization_preference: str = "best_balanced",
    prioritize_low_risk: bool = True,
    avoid_high_susceptibility: bool = False,
    avoid_known_hazards: bool = False,
    prefer_high_risk_coverage: bool = True,
    vehicle_id: Optional[int] = None,
    fuel_type: Optional[str] = None,
    custom_efficiency_value: Optional[float] = None,
    custom_efficiency_unit: Optional[str] = "km/L",
    is_return_trip: Optional[bool] = False
):
    """
    Computes complete all-island multimodal journey plans:
    * **5 Routing Objectives**: Shortest, Fastest, Cheapest, Slower, Scenic
    * **Multi-Modal Transport Modes**: Train, Bus, Car, Bike, Walking
    * **Selective Fare Calculation**: ONLY Bus and Train Have Ticket Fares (Car/Bike/Walk = 0 LKR)
    * **Official Ceypetco Car Trip Fuel Cost Estimation**: Retail prices & verified vehicle specifications
    * **External Route API Benchmark**: Live OpenRouteService driving distance & geometry validation
    * **Unified Environmental Risk Assessment**: Real-time NBRO Landslide + Weather API
    * **Sri Lanka Railways 1st, 2nd, and 3rd Class Fares & NTC Regulated Bus Fares**
    * **Live Groq AI Fare Audit Verification (`openai/gpt-oss-20b`)**
    * **Decoupled Railway vs. Bus Scenic Scores** & Landmark Highlights
    """
    try:
        _t_req_0 = time.perf_counter()
        req_start = (payload.start or payload.origin) if payload else None
        req_end = (payload.end or payload.destination) if payload else None
        eff_start = req_start or start or "Colombo"
        eff_end = req_end or end or "Badulla"
        eff_start_name = (payload.start_name if payload else None) or start_name
        eff_end_name = (payload.end_name if payload else None) or end_name
        raw_modes = (payload.modes if payload and payload.modes else modes) or "train,bus,car,bike,walking"

        eff_vehicle_id = (payload.vehicle_id if payload else None) or vehicle_id
        eff_fuel_type = (payload.fuel_type if payload else None) or fuel_type
        eff_custom_val = (payload.custom_efficiency_value if payload else None) or custom_efficiency_value
        eff_custom_unit = (payload.custom_efficiency_unit if payload else None) or custom_efficiency_unit or "km/L"
        eff_is_return = (payload.is_return_trip if payload else None) or is_return_trip or False

        eff_excl = (
            {m.strip().lower() for m in payload.excluded_modes if m.strip()}
            if payload and payload.excluded_modes
            else ({m.strip().lower() for m in excluded_modes.split(",") if m.strip()} if excluded_modes else set())
        )
        raw_tdate = (payload.travel_date if payload else None) or travel_date
        parsed_travel_date = None
        if raw_tdate:
            try:
                parsed_travel_date = dt_date.fromisoformat(raw_tdate.strip()[:10])
            except Exception:
                parsed_travel_date = None

        eff_dep_time = (payload.departure_time if payload else None) or departure_time
        eff_num_trav = (payload.num_travellers if payload else None) or num_travellers or 1
        eff_max_budget = payload.max_budget_lkr if (payload and payload.max_budget_lkr is not None) else max_budget_lkr
        eff_max_dur = payload.max_duration_min if (payload and payload.max_duration_min is not None) else max_duration_min
        eff_max_walk = payload.max_walking_km if (payload and payload.max_walking_km is not None) else max_walking_km
        eff_max_tr = payload.max_transfers if (payload and payload.max_transfers is not None) else max_transfers
        eff_max_detour = payload.max_detour_ratio if payload else max_detour_ratio
        eff_max_risk = payload.max_acceptable_risk if payload else None
        eff_max_seg_risk = payload.max_acceptable_segment_risk if payload else None
        eff_opt_pref = (payload.optimization_preference if payload else None) or optimization_preference or "best_balanced"
        eff_custom_weights = payload.custom_weights if payload else None
        eff_safety_prefs = SafetyPreferences(
            prioritize_low_risk=payload.prioritize_low_risk if payload else prioritize_low_risk,
            avoid_high_susceptibility=payload.avoid_high_susceptibility if payload else avoid_high_susceptibility,
            avoid_known_hazards=payload.avoid_known_hazards if payload else avoid_known_hazards,
            prefer_high_risk_coverage=payload.prefer_high_risk_coverage if payload else prefer_high_risk_coverage,
        )

        # Parse selected transport modes minus excluded_modes
        selected_modes = {m.strip().lower() for m in raw_modes.split(",") if m.strip()} - eff_excl
        allow_train = ("train" in selected_modes or "rail" in selected_modes) and ("train" not in eff_excl and "rail" not in eff_excl)
        allow_bus = ("bus" in selected_modes) and ("bus" not in eff_excl)
        allow_car = ("car" in selected_modes or "road" in selected_modes or "driving" in selected_modes) and ("car" not in eff_excl and "road" not in eff_excl)
        allow_bike = ("bike" in selected_modes or "cycling" in selected_modes) and ("bike" not in eff_excl)
        allow_walk = ("walking" in selected_modes or "walk" in selected_modes) and ("walking" not in eff_excl and "walk" not in eff_excl)

        if selected_modes and selected_modes.issubset({"walking", "walk"}) and eff_max_walk is None:
            eff_max_walk = 25.0

        # Build allowed modes set for DijkstraRouter
        dijkstra_allowed = set()
        if allow_train:
            dijkstra_allowed.update(["rail", "train"])
        if allow_bus:
            dijkstra_allowed.update(["bus"])
        if allow_walk:
            dijkstra_allowed.update(["walking", "transfer"])
        if allow_car:
            dijkstra_allowed.update(["car", "road"])
        if allow_bike:
            dijkstra_allowed.update(["bike"])

        # Critical: In multimodal transit networks, walking transfers and station access links
        # MUST be allowed if public transit (train or bus) is active, otherwise travelers cannot board.
        if allow_train or allow_bus:
            dijkstra_allowed.update(["walking", "transfer"])

        start_lat, start_lon, parsed_start_label = parse_location(eff_start)
        end_lat, end_lon, parsed_end_label = parse_location(eff_end)
        start_label = eff_start_name if eff_start_name and not eff_start_name.startswith("(") else parsed_start_label
        end_label = eff_end_name if eff_end_name and not eff_end_name.startswith("(") else parsed_end_label
        direct_dist = haversine_km(start_lat, start_lon, end_lat, end_lon)

        # 1. External Route API (OpenRouteService/OSRM) driving benchmark:
        # Skip unnecessary external road API calls when private car driving is disabled (allow_car=False).
        _t_road_0 = time.perf_counter()
        b_key = (round(start_lat, 3), round(start_lon, 3), round(end_lat, 3), round(end_lon, 3))
        approx_road_km = round(direct_dist * 1.25, 2)
        if not allow_car:
            if b_key in _SWAGGER_ROAD_BENCHMARK_CACHE:
                car_api_res = _SWAGGER_ROAD_BENCHMARK_CACHE[b_key]
            else:
                road_est = road_distance_service.lookup_road_distance_and_time(
                    start_lat, start_lon, end_lat, end_lon,
                    start_name=start_label, end_name=end_label,
                )
                approx_road_km = float(road_est["distance_km"])
                approx_road_duration_s = float(road_est["duration_min"]) * 60.0
                car_api_res = RouteResult(
                    distance=approx_road_km,
                    duration=approx_road_duration_s,
                    geometry=None,
                    source="skipped_car_not_requested",
                )
        elif b_key in _SWAGGER_ROAD_BENCHMARK_CACHE:
            car_api_res = _SWAGGER_ROAD_BENCHMARK_CACHE[b_key]
        else:
            route_val_service = RouteValidationService()
            road_est = road_distance_service.lookup_road_distance_and_time(
                start_lat, start_lon, end_lat, end_lon,
                start_name=start_label, end_name=end_label,
            )
            approx_road_km = float(road_est["distance_km"])
            approx_road_duration_s = float(road_est["duration_min"]) * 60.0
            import asyncio
            car_api_res = asyncio.run(route_val_service.validate_route(
                RouteRequest(
                    origin=Coordinate(latitude=start_lat, longitude=start_lon),
                    destination=Coordinate(latitude=end_lat, longitude=end_lon)
                ),
                local_distance_km=approx_road_km,
                local_duration=approx_road_duration_s
            ))
            _SWAGGER_ROAD_BENCHMARK_CACHE[b_key] = car_api_res
        _road_api_ms = round((time.perf_counter() - _t_road_0) * 1000.0, 2)

        driving_distance_km = round(car_api_res.distance, 2) if car_api_res.distance is not None else approx_road_km
        driving_duration_min = round(car_api_res.duration / 60.0, 1) if car_api_res.duration is not None else round((driving_distance_km / 50.0) * 60.0, 1)
        h_drive = int(driving_duration_min // 60)
        m_drive = int(driving_duration_min % 60)

        graph = _clone_graph_shallow(get_graph())

        # Estimate Private Car fuel operating cost using official Ceypetco retail fuel tariffs
        # BEFORE constructing graph edges so Dijkstra/RAGRO never treat driving as 0.0 LKR free travel.
        car_fuel_est = fuel_service.estimate_fuel_cost(
            distance_km=driving_distance_km,
            vehicle_id=eff_vehicle_id,
            fuel_type=eff_fuel_type or "Petrol 92 Octane",
            custom_efficiency_value=eff_custom_val,
            custom_efficiency_unit=eff_custom_unit,
            is_return_trip=eff_is_return,
        )
        if car_fuel_est.get("estimate_status") in ("VERIFIED", "USER_ESTIMATE") and car_fuel_est.get("total_fuel_cost_lkr") is not None:
            car_graph_cost_lkr = round(float(car_fuel_est["total_fuel_cost_lkr"]), 2)
        else:
            _std_car_est = fuel_service.estimate_fuel_cost(
                distance_km=driving_distance_km,
                fuel_type=eff_fuel_type or "Petrol 92 Octane",
                custom_efficiency_value=14.0,
                custom_efficiency_unit="km/L",
                is_return_trip=eff_is_return,
            )
            car_graph_cost_lkr = round(float(_std_car_est.get("total_fuel_cost_lkr") or (driving_distance_km * 29.57)), 2)

        # Purge any virtual nodes from previous queries
        for v in ["origin_point", "destination_point"]:
            if v in graph.nodes:
                del graph.nodes[v]
            if v in graph.edges:
                del graph.edges[v]
            for u in list(graph.edges.keys()):
                if v in graph.edges[u]:
                    del graph.edges[u][v]

        s_nodes = find_transit_access(start_lat, start_lon, graph)
        e_nodes = find_transit_access(end_lat, end_lon, graph)

        v_start = "origin_point"
        v_end = "destination_point"

        graph.add_node(Node(v_start, lat=start_lat, lon=start_lon, properties={"name": start_label, "label": start_label}))
        graph.add_node(Node(v_end, lat=end_lat, lon=end_lon, properties={"name": end_label, "label": end_label}))

        # Add private/direct edges based on mode selection:
        # Car Driving edge uses estimated Ceypetco fuel operating cost (not 0.0 LKR)
        if allow_car:
            graph.add_edge(Edge(v_start, v_end, GraphMode.CAR, True, {
                "distance_km": driving_distance_km,
                "travel_time_min": driving_duration_min,
                "cost_lkr": car_graph_cost_lkr,
                "route_no": "Car Driving Route",
                "via": f"Road Network ({car_api_res.source})"
            }))
            graph.add_edge(Edge(v_end, v_start, GraphMode.CAR, True, {
                "distance_km": driving_distance_km,
                "travel_time_min": driving_duration_min,
                "cost_lkr": car_graph_cost_lkr,
                "route_no": "Car Driving Route",
                "via": f"Road Network ({car_api_res.source})"
            }))

        # Bicycle edge: Ticket fare is strictly 0.0 LKR (personal cycling)
        # For multimodal trips, direct cycling across the entire journey is evaluated for trips <= 25 km
        # or if cycling is the exclusive transport mode selected.
        is_bike_only = allow_bike and not (allow_train or allow_bus or allow_car)
        if allow_bike and (direct_dist <= 25.0 or is_bike_only):
            bike_km = round(direct_dist * 1.08, 2)
            bike_duration_min = round((bike_km / 16.0) * 60.0, 1)
            graph.add_edge(Edge(v_start, v_end, GraphMode.BIKE, True, {
                "distance_km": bike_km,
                "travel_time_min": bike_duration_min,
                "cost_lkr": 0.0,  # Zero ticket fare for bike
                "route_no": "Bicycle Route",
                "via": "Cycling Road Network"
            }))
            graph.add_edge(Edge(v_end, v_start, GraphMode.BIKE, True, {
                "distance_km": bike_km,
                "travel_time_min": bike_duration_min,
                "cost_lkr": 0.0,
                "route_no": "Bicycle Route",
                "via": "Cycling Road Network"
            }))

        # Pure walking edge: Ticket fare is strictly 0.0 LKR.
        # Only add a direct walking edge across the entire trip if the trip is short (<= 5.0 km)
        # or if walking is the ONLY selected transport mode!
        is_walk_only = allow_walk and not (allow_train or allow_bus or allow_car or allow_bike)
        if allow_walk and (direct_dist <= 5.0 or is_walk_only):
            walk_km = round(direct_dist * 1.05, 2)
            walk_duration_min = round((walk_km / 4.5) * 60.0, 1)
            graph.add_edge(Edge(v_start, v_end, GraphMode.WALKING, True, {
                "distance_km": walk_km,
                "travel_time_min": walk_duration_min,
                "cost_lkr": 0.0,  # Zero ticket fare for walking
                "route_no": "Pedestrian Path",
                "via": "Direct Walking Trail"
            }))
            graph.add_edge(Edge(v_end, v_start, GraphMode.WALKING, True, {
                "distance_km": walk_km,
                "travel_time_min": walk_duration_min,
                "cost_lkr": 0.0,
                "route_no": "Pedestrian Path",
                "via": "Direct Walking Trail"
            }))

        # Add walking links to public transit access nodes if public transit is enabled
        if allow_train:
            s_rail, s_rail_d = s_nodes["rail"]
            e_rail, e_rail_d = e_nodes["rail"]
            if s_rail and s_rail_d <= 35.0:
                graph.add_edge(Edge(v_start, s_rail, GraphMode.WALKING, True, {"distance_km": s_rail_d, "travel_time_min": (s_rail_d / 4.5) * 60.0, "cost_lkr": 0.0}))
                graph.add_edge(Edge(s_rail, v_start, GraphMode.WALKING, True, {"distance_km": s_rail_d, "travel_time_min": (s_rail_d / 4.5) * 60.0, "cost_lkr": 0.0}))
            if e_rail and e_rail_d <= 35.0:
                graph.add_edge(Edge(e_rail, v_end, GraphMode.WALKING, True, {"distance_km": e_rail_d, "travel_time_min": (e_rail_d / 4.5) * 60.0, "cost_lkr": 0.0}))
                graph.add_edge(Edge(v_end, e_rail, GraphMode.WALKING, True, {"distance_km": e_rail_d, "travel_time_min": (e_rail_d / 4.5) * 60.0, "cost_lkr": 0.0}))

        if allow_bus:
            s_bus, s_bus_d = s_nodes["bus"]
            e_bus, e_bus_d = e_nodes["bus"]
            if s_bus and s_bus_d <= 35.0:
                graph.add_edge(Edge(v_start, s_bus, GraphMode.WALKING, True, {"distance_km": s_bus_d, "travel_time_min": (s_bus_d / 4.5) * 60.0, "cost_lkr": 0.0}))
                graph.add_edge(Edge(s_bus, v_start, GraphMode.WALKING, True, {"distance_km": s_bus_d, "travel_time_min": (s_bus_d / 4.5) * 60.0, "cost_lkr": 0.0}))
            if e_bus and e_bus_d <= 35.0:
                graph.add_edge(Edge(e_bus, v_end, GraphMode.WALKING, True, {"distance_km": e_bus_d, "travel_time_min": (e_bus_d / 4.5) * 60.0, "cost_lkr": 0.0}))
                graph.add_edge(Edge(v_end, e_bus, GraphMode.WALKING, True, {"distance_km": e_bus_d, "travel_time_min": (e_bus_d / 4.5) * 60.0, "cost_lkr": 0.0}))

            # Safety fallback for bus transit
            best_s_bus, best_s_dist = s_nodes["bus"]
            if best_s_bus and (v_start not in graph.edges or not graph.edges[v_start]):
                graph.add_edge(Edge(v_start, best_s_bus, GraphMode.WALKING, True, {"distance_km": best_s_dist, "travel_time_min": (best_s_dist / 4.5) * 60.0, "cost_lkr": 0.0}))
                graph.add_edge(Edge(best_s_bus, v_start, GraphMode.WALKING, True, {"distance_km": best_s_dist, "travel_time_min": (best_s_dist / 4.5) * 60.0, "cost_lkr": 0.0}))

            best_e_bus, best_e_dist = e_nodes["bus"]
            if best_e_bus and (v_end not in graph.edges or not graph.edges[v_end]):
                graph.add_edge(Edge(best_e_bus, v_end, GraphMode.WALKING, True, {"distance_km": best_e_dist, "travel_time_min": (best_e_dist / 4.5) * 60.0, "cost_lkr": 0.0}))
                graph.add_edge(Edge(v_end, best_e_bus, GraphMode.WALKING, True, {"distance_km": best_e_dist, "travel_time_min": (best_e_dist / 4.5) * 60.0, "cost_lkr": 0.0}))

        rail_s, rail_s_dist = s_nodes["rail"]
        rail_e, rail_e_dist = e_nodes["rail"]
        bus_s, bus_s_dist = s_nodes["bus"]
        bus_e, bus_e_dist = e_nodes["bus"]

        susc_cache: Dict[Tuple[float, float], Tuple[float, str]] = {}
        env_assess_cache: Dict[str, Any] = {}

        # Sample corridor weather & flood telemetry concurrently with TTL cache + bounded timeout (P1 cold-cache fix)
        from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

        corridor_weather_cache: Dict[Tuple[float, float], Dict[str, Any]] = {}
        corridor_flood_cache: Dict[Tuple[float, float], Dict[str, Any]] = {}
        sample_weather_pts = [
            (start_lat, start_lon),
            ((start_lat + end_lat) / 2.0, (start_lon + end_lon) / 2.0),
            (end_lat, end_lon),
        ]
        _tdate_key = parsed_travel_date.isoformat() if parsed_travel_date else "today"
        _now_mono = time.monotonic()

        _t_wf_0 = time.perf_counter()
        _FAILURE_CACHE_TTL_SEC = 45.0

        def _fetch_weather_pt(wlat: float, wlon: float) -> Tuple[Tuple[float, float], Dict[str, Any]]:
            wk = (round(wlat, 2), round(wlon, 2))
            ck = (wk[0], wk[1], _tdate_key)
            cached = _GLOBAL_WEATHER_TTL_CACHE.get(ck)
            if cached:
                ttl = _EXT_TELEMETRY_TTL_SEC if cached[1].get("available") else _FAILURE_CACHE_TTL_SEC
                if (_now_mono - cached[0]) < ttl:
                    return wk, cached[1]
            try:
                wp = weather_risk_service.assess_point_weather(wlat, wlon, travel_date=parsed_travel_date)
                val = wp.to_dict() if hasattr(wp, "to_dict") else {
                    "available": wp.available,
                    "status": wp.status,
                    "precipitation_mm": wp.precipitation_mm,
                    "wind_speed_mps": wp.wind_speed_mps,
                    "visibility_m": wp.visibility_m,
                    "weather_descriptions": wp.weather_descriptions,
                    "risk_level": wp.risk_level,
                    "provider": getattr(wp, "provider", "UNAVAILABLE"),
                    "forecast_horizon_days": getattr(wp, "forecast_horizon_days", None),
                    "fetched_at": getattr(wp, "fetched_at", None),
                }
                if val.get("available") and val.get("precipitation_mm") is None:
                    val["precipitation_mm"] = 0.0
            except Exception:
                val = {
                    "available": False,
                    "status": "RISK_DATA_UNAVAILABLE",
                    "precipitation_mm": None,
                    "provider": "UNAVAILABLE",
                    "timestamp_utc": None,
                    "forecast_horizon_days": None,
                    "visibility_m": None,
                }
            _GLOBAL_WEATHER_TTL_CACHE[ck] = (_now_mono, val)
            return wk, val

        def _fetch_flood_pt(flat: float, flon: float) -> Tuple[Tuple[float, float], Dict[str, Any]]:
            fk = (round(flat, 1), round(flon, 1))
            ck = (fk[0], fk[1], _tdate_key)
            cached = _GLOBAL_FLOOD_TTL_CACHE.get(ck)
            if cached:
                ttl = _EXT_TELEMETRY_TTL_SEC if cached[1].get("available") else _FAILURE_CACHE_TTL_SEC
                if (_now_mono - cached[0]) < ttl:
                    return fk, cached[1]
            try:
                fp = flood_warning_service.assess_point_flood(flat, flon, travel_date=parsed_travel_date)
                val = fp.to_dict()
            except Exception as exc:
                val = {
                    "available": False,
                    "flood_risk_score": None,
                    "flood_warning_level": "UNKNOWN",
                    "source": "UNAVAILABLE",
                    "telemetry_state": "SOURCE_FAILED",
                    "google_flood_hub_status": "UNCONFIGURED",
                    "error_message": str(exc),
                }
            _GLOBAL_FLOOD_TTL_CACHE[ck] = (_now_mono, val)
            return fk, val

        def _prefetch_dmc_warnings() -> Dict[str, str]:
            try:
                if hasattr(warning_service, "prefetch_all_bulletins"):
                    return warning_service.prefetch_all_bulletins(timeout_seconds=7.0)
            except Exception:
                pass
            return {}

        with ThreadPoolExecutor(max_workers=7) as _pool:
            w_futs = [_pool.submit(_fetch_weather_pt, pt[0], pt[1]) for pt in sample_weather_pts]
            f_futs = [_pool.submit(_fetch_flood_pt, pt[0], pt[1]) for pt in sample_weather_pts]
            dmc_fut = _pool.submit(_prefetch_dmc_warnings)
            for pt, fut in zip(sample_weather_pts, w_futs):
                wk = (round(pt[0], 2), round(pt[1], 2))
                try:
                    wk_res, w_val = fut.result(timeout=4.5)
                    corridor_weather_cache[wk_res] = w_val
                except (FuturesTimeoutError, Exception):
                    corridor_weather_cache[wk] = {
                        "available": False,
                        "status": "TIMEOUT",
                        "precipitation_mm": None,
                        "provider": "UNAVAILABLE",
                        "timestamp_utc": None,
                        "forecast_horizon_days": None,
                        "visibility_m": None,
                    }
            for pt, fut in zip(sample_weather_pts, f_futs):
                fk = (round(pt[0], 1), round(pt[1], 1))
                try:
                    fk_res, f_val = fut.result(timeout=4.5)
                    corridor_flood_cache[fk_res] = f_val
                except (FuturesTimeoutError, Exception):
                    corridor_flood_cache[fk] = {
                        "available": False,
                        "flood_risk_score": None,
                        "flood_warning_level": "UNKNOWN",
                        "source": "UNAVAILABLE",
                        "telemetry_state": "SOURCE_TIMEOUT",
                        "google_flood_hub_status": "UNCONFIGURED",
                        "error_message": "Corridor GloFAS flood prefetch timed out after 4.5s.",
                    }
            try:
                dmc_fut.result(timeout=7.5)
            except (FuturesTimeoutError, Exception):
                pass
        _weather_flood_fetch_ms = round((time.perf_counter() - _t_wf_0) * 1000.0, 2)
        _t_pretag_0 = time.perf_counter()

        def _nearest_corridor_weather(lat: float, lon: float) -> Dict[str, Any]:
            best_k = min(
                corridor_weather_cache.keys(),
                key=lambda k: (k[0] - lat) ** 2 + (k[1] - lon) ** 2,
            )
            return corridor_weather_cache[best_k]

        def _nearest_corridor_flood(lat: float, lon: float) -> Dict[str, Any]:
            best_k = min(
                corridor_flood_cache.keys(),
                key=lambda k: (k[0] - lat) ** 2 + (k[1] - lon) ** 2,
            )
            return corridor_flood_cache[best_k]

        # Pre-tag edges with coordinate-based region-fair risk (NBRO + live weather + flood) for Dijkstra & RAGRO
        _corridor_lat_min = min(start_lat, end_lat) - 0.6
        _corridor_lat_max = max(start_lat, end_lat) + 0.6
        _corridor_lon_min = min(start_lon, end_lon) - 0.6
        _corridor_lon_max = max(start_lon, end_lon) + 0.6
        for u, to_dict in graph.edges.items():
            u_node = graph.get_node(u)
            for to_node, edge_list in to_dict.items():
                v_node = graph.get_node(to_node)
                for edge in edge_list:
                    if u_node and v_node and u_node.lat is not None and v_node.lat is not None:
                        mid_lat = (u_node.lat + v_node.lat) / 2.0
                        mid_lon = (u_node.lon + v_node.lon) / 2.0
                        m_str = (edge.mode.value if hasattr(edge.mode, "value") else str(edge.mode)).lower()
                        s_key = (round(mid_lat, 2), round(mid_lon, 2))
                        if s_key in _GLOBAL_SUSC_CACHE:
                            susc_val, haz_class = _GLOBAL_SUSC_CACHE[s_key]
                        else:
                            susc_val, haz_class = landslide_service.get_susceptibility_score(mid_lat, mid_lon)
                            _GLOBAL_SUSC_CACHE[s_key] = (susc_val, haz_class)

                        w_snap = _nearest_corridor_weather(mid_lat, mid_lon)
                        f_snap = _nearest_corridor_flood(mid_lat, mid_lon)
                        seg_dist_e = float(edge.attributes.get("distance_km") or 0.0)
                        if "_geo_eval_done" in edge.attributes and (
                            not (_corridor_lat_min <= mid_lat <= _corridor_lat_max and _corridor_lon_min <= mid_lon <= _corridor_lon_max)
                            or edge.attributes.get("_w_snap_key") == (
                                w_snap.get("available"),
                                w_snap.get("precipitation_mm"),
                                f_snap.get("available"),
                                f_snap.get("flood_risk_score"),
                                f_snap.get("telemetry_state"),
                            )
                        ):
                            continue
                        seg_eval_e = _cached_eval_seg_risk(
                            [(u_node.lat, u_node.lon), (mid_lat, mid_lon), (v_node.lat, v_node.lon)],
                            m_str,
                            seg_dist_e,
                            parsed_travel_date,
                            w_snap,
                            f_snap,
                        )
                        edge.attributes["_geo_eval_done"] = True
                        edge.attributes["_w_snap_key"] = (
                            w_snap.get("available"),
                            w_snap.get("precipitation_mm"),
                            f_snap.get("available"),
                            f_snap.get("flood_risk_score"),
                            f_snap.get("telemetry_state"),
                        )
                        edge_risk = round(float(seg_eval_e["segment_risk"]), 1)
                        edge.attributes["environmental_risk_score"] = edge_risk
                        edge.attributes["segment_risk"] = edge_risk
                        edge.attributes["rainfall_risk"] = seg_eval_e["w_rain_trigger"]
                        edge.attributes["weather_risk"] = seg_eval_e["w_weather_context"]
                        if susc_val >= 40.0 or seg_eval_e["h_susceptibility"] >= 40.0:
                            edge.attributes["landslide_proximity"] = True

        _edge_pretag_ms = round((time.perf_counter() - _t_pretag_0) * 1000.0, 2)
        objectives = ["shortest", "fastest", "cheapest", "slower", "scenic", "safety", "min_transfer"]
        objectives_comparison = {}
        scenic_results = {}
        _t_dijk_0 = time.perf_counter()

        for obj in objectives:
            router = DijkstraRouter(graph, objective=obj, allowed_modes=dijkstra_allowed)
            try:
                res = router.route(v_start, v_end)
                if res:
                    coords = [
                        (graph.get_node(n_id).lat, graph.get_node(n_id).lon)
                        for n_id in res.nodes
                        if graph.get_node(n_id) and graph.get_node(n_id).lat is not None
                    ]
                    _is_direct_car = (
                        len(res.edges) == 1
                        and (res.edges[0].mode.value if hasattr(res.edges[0].mode, "value") else str(res.edges[0].mode)).lower() in ("car", "road")
                    )
                    coords = enrich_corridor_coords(coords, graph, route_geometry=(car_api_res.geometry if _is_direct_car else None))
                    scenic_info = _cached_scenic(coords, res.total_distance_km, corridor_radius_km=7.5, objective=obj)
                    scenic_results[obj] = scenic_info
                    h = int(res.total_travel_time_min // 60) if res.total_travel_time_min else 0
                    m = int(res.total_travel_time_min % 60) if res.total_travel_time_min else 0

                    # Calibrated Fare Calculation Rule: ONLY Public Bus and Train Have Passenger Fares!
                    # For Rail: calculate official SLR tariff for total rail track distance
                    total_rail_km = sum(
                        float(e.attributes.get("distance_km") or 0.0)
                        for e in res.edges
                        if (e.mode.value if hasattr(e.mode, "value") else str(e.mode)).lower() == "rail"
                    )
                    rail_ticket_fare = 0.0
                    if total_rail_km > 0.0:
                        rf = rail_graph_loader.lookup_distance_tariff(total_rail_km)
                        rail_ticket_fare = float(rf["3rd_class_rs"])

                    # For Bus: preserve verified official bus_fares_clean.csv fares and use calibrated
                    # NTC stage fallback (estimate_ntc_bus_fare) only for estimated fallback legs.
                    from app.services.component2.transit_timetables.fare_verifier import (
                        NTC_NORMAL_TARIFF_EFFECTIVE_DATE,
                        estimate_ntc_bus_fare,
                    )

                    def _is_verified_bus_edge(edge_obj) -> bool:
                        em_v = (edge_obj.mode.value if hasattr(edge_obj.mode, "value") else str(edge_obj.mode)).lower()
                        return (
                            em_v == "bus"
                            and edge_obj.attributes.get("fare_status") == "VERIFIED_OFFICIAL_TABLE"
                            and not bool(edge_obj.attributes.get("is_estimated_fallback", False))
                            and float(edge_obj.attributes.get("cost_lkr") or 0.0) > 0.0
                        )

                    verified_bus_fare_sum = sum(
                        float(e.attributes.get("cost_lkr") or 0.0)
                        for e in res.edges
                        if _is_verified_bus_edge(e)
                    )
                    fallback_bus_km = sum(
                        float(e.attributes.get("distance_km") or 0.0)
                        for e in res.edges
                        if (e.mode.value if hasattr(e.mode, "value") else str(e.mode)).lower() == "bus"
                        and not _is_verified_bus_edge(e)
                    )
                    fallback_bus_ticket_fare = (
                        float(estimate_ntc_bus_fare(fallback_bus_km, service_type="normal")["fare_lkr"] or 0.0)
                        if fallback_bus_km > 0.0
                        else 0.0
                    )
                    bus_ticket_fare = round(verified_bus_fare_sum + fallback_bus_ticket_fare, 2)

                    # Total journey fare is the unified ticket tariff across public transit modes
                    total_journey_fare = round(rail_ticket_fare + bus_ticket_fare, 2)

                    legs_data = []
                    modes_present = set()

                    for e in res.edges:
                        m_str = (e.mode.value if hasattr(e.mode, "value") else str(e.mode)).lower()
                        leg_dist = float(e.attributes.get("distance_km") or 0.0)
                        leg_time = float(e.attributes.get("travel_time_min") or 0.0)
                        r_no = e.attributes.get("route_no", "")
                        line = e.attributes.get("line_name", "") or e.attributes.get("line", "")
                        via = e.attributes.get("via", "")
                        lbl = r_no or line
                        if via:
                            lbl += f" (via {via})"
                        fn = graph.get_node(e.from_node)
                        tn = graph.get_node(e.to_node)
                        fn_name = fn.properties.get("name", e.from_node) if fn else e.from_node
                        tn_name = tn.properties.get("name", e.to_node) if tn else e.to_node

                        # Clean human-friendly waypoint names for virtual terminal nodes
                        if e.from_node in ("origin_point", v_start) or fn_name == "origin_point":
                            fn_name = f"{start_label} (Start Point)"
                        if e.to_node in ("destination_point", v_end) or tn_name == "destination_point":
                            tn_name = f"{end_label} (Destination)"
                        if fn_name == "destination_point":
                            fn_name = f"{end_label} (Destination)"
                        if tn_name == "origin_point":
                            tn_name = f"{start_label} (Start Point)"

                        from_c = [fn.lat, fn.lon] if (fn and fn.lat is not None and fn.lon is not None) else [start_lat, start_lon]
                        to_c = [tn.lat, tn.lon] if (tn and tn.lat is not None and tn.lon is not None) else [end_lat, end_lon]
                        if e.from_node in ("origin_point", v_start):
                            from_c = [start_lat, start_lon]
                        if e.to_node in ("destination_point", v_end):
                            to_c = [end_lat, end_lon]

                        display_mode = e.mode.value if hasattr(e.mode, "value") else str(e.mode)

                        if m_str == "rail":
                            modes_present.add("Train")
                            display_mode = "rail"
                        elif m_str == "bus":
                            modes_present.add("Bus")
                            display_mode = "bus"
                        elif m_str in ("road", "car"):
                            if "bike" in lbl.lower() or "bicycle" in via.lower():
                                modes_present.add("Bike")
                                display_mode = "bike"
                            else:
                                modes_present.add("Car")
                                display_mode = "car"
                        elif m_str == "bike":
                            modes_present.add("Bike")
                            display_mode = "bike"
                        elif m_str in ("walking", "transfer"):
                            display_mode = "walking"
                            if len(res.edges) == 1:
                                modes_present.add("Walking")

                        # Assign leg cost: proportional SLR passenger fare for Rail, verified official
                        # table fare or calibrated NTC fallback for Bus, Ceypetco fuel for Car, 0.0 for Bike/Walking.
                        leg_fare_status = None
                        leg_fare_source = None
                        leg_fare_eff_date = None
                        leg_is_est_fb = None
                        leg_is_confirmed = None
                        if m_str == "rail" and total_rail_km > 0.0:
                            leg_fare = rail_ticket_fare * (leg_dist / total_rail_km)
                            leg_fare_status = "SCHEDULED_TARIFF"
                            leg_fare_source = "SLR_GAZETTE_DISTANCE_TARIFF"
                            leg_is_est_fb = False
                            leg_is_confirmed = True
                        elif m_str == "bus":
                            if _is_verified_bus_edge(e):
                                leg_fare = float(e.attributes.get("cost_lkr") or 0.0)
                                leg_fare_status = "VERIFIED_OFFICIAL_TABLE"
                                leg_fare_source = str(e.attributes.get("fare_source") or "NTC_BUS_FARES_CLEAN_CSV")
                                leg_fare_eff_date = str(e.attributes.get("fare_effective_date") or NTC_NORMAL_TARIFF_EFFECTIVE_DATE)
                                leg_is_est_fb = False
                                leg_is_confirmed = True
                            elif fallback_bus_km > 0.0:
                                leg_fare = fallback_bus_ticket_fare * (leg_dist / fallback_bus_km)
                                leg_fare_status = "ESTIMATED_FALLBACK"
                                leg_fare_source = "NTC_STAGE_DISTANCE_FALLBACK_MODEL"
                                leg_fare_eff_date = NTC_NORMAL_TARIFF_EFFECTIVE_DATE
                                leg_is_est_fb = True
                                leg_is_confirmed = False
                            else:
                                leg_fare = 0.0
                        elif display_mode == "car":
                            leg_fare = float(
                                e.attributes.get("cost_lkr")
                                or (car_graph_cost_lkr * (leg_dist / max(1.0, driving_distance_km)))
                            )
                        else:
                            leg_fare = 0.0

                        # Provide rich corridor polyline coordinates for map drawing
                        leg_coords = [from_c, to_c]
                        if m_str in ("road", "car", "bike") and leg_dist > 10.0:
                            leg_coords = enrich_corridor_coords(
                                [from_c, to_c],
                                graph,
                                route_geometry=(car_api_res.geometry if m_str in ("road", "car") else None),
                            )

                        # Segment-level Environmental Risk calculation using real NBRO + live weather (R_i = f(H_i, E_i, W_i, Q_i))
                        mid_lat = (from_c[0] + to_c[0]) / 2.0
                        mid_lon = (from_c[1] + to_c[1]) / 2.0
                        w_snap = _nearest_corridor_weather(mid_lat, mid_lon)
                        f_snap = _nearest_corridor_flood(mid_lat, mid_lon)
                        seg_eval = _cached_eval_seg_risk(
                            [(float(c[0]), float(c[1])) for c in leg_coords],
                            display_mode,
                            leg_dist,
                            parsed_travel_date,
                            w_snap,
                            f_snap,
                        )
                        seg_ls = float(seg_eval["h_susceptibility"])
                        seg_r = float(seg_eval["w_rain_trigger"])
                        seg_w = float(seg_eval["w_weather_context"])
                        seg_env_score = round(float(seg_eval["segment_risk"]), 1)
                        seg_safety_ind = round(float(seg_eval["safety_score"]), 1) if seg_eval["safety_score"] is not None else round(100.0 - seg_env_score, 1)
                        haz_class = seg_eval["evidence"].get("dominant_hazard_class", "OUTSIDE_NBRO_ZONATION")
                        seg_id = f"{e.from_node}->{e.to_node}"
                        seg_explanation = (
                            f"Segment {fn_name} to {tn_name} ({display_mode.upper()} | {seg_eval['regional_regime']}): "
                            f"H={seg_ls:.1f} ({haz_class}), E={seg_eval['e_historical_evidence']:.1f}, "
                            f"RainTrigger={seg_r:.1f}, WeatherCtx={seg_w:.1f}, Coverage={seg_eval['q_coverage_pct']:.0f}%."
                        )

                        legs_data.append({
                            "segment_id": seg_id,
                            "from_node": e.from_node,
                            "to_node": e.to_node,
                            "from_name": fn_name,
                            "to_name": tn_name,
                            "mode": display_mode,
                            "distance_km": round(leg_dist, 2),
                            "travel_time_min": round(leg_time, 1),
                            "fare_lkr": round(leg_fare, 2),
                            "fare_status": leg_fare_status,
                            "fare_source": leg_fare_source,
                            "fare_effective_date": leg_fare_eff_date,
                            "is_estimated_fallback": leg_is_est_fb,
                            "is_confirmed_price": leg_is_confirmed,
                            "label": lbl,
                            "from_coord": from_c,
                            "to_coord": to_c,
                            "coords": leg_coords,
                            "landslide_susceptibility_score": seg_ls,
                            "historical_incident_evidence": seg_eval["e_historical_evidence"],
                            "rainfall_risk_score": seg_r,
                            "weather_risk_score": seg_w,
                            "environmental_risk_score": seg_env_score,
                            "segment_risk": seg_env_score,
                            "segment_safety_indicator": seg_safety_ind,
                            "regional_regime": seg_eval["regional_regime"],
                            "q_coverage_pct": seg_eval["q_coverage_pct"],
                            "q_confidence": seg_eval["q_confidence"],
                            "data_completeness": "COMPLETE" if seg_eval["q_coverage_pct"] >= 80 else "PARTIAL",
                            "data_freshness": seg_eval["data_status"],
                            "landslide_warning_status": "NO_ACTIVE_WARNING_FOUND",
                            "weather_warning_status": "NO_ACTIVE_WARNING_FOUND",
                            "risk_explanation": seg_explanation,
                            "verified_restrictions": []
                        })

                    # If only private transport (car, bike, walking) is used, fare is strictly 0.0 LKR
                    if not any(m in ("Train", "Bus") for m in modes_present):
                        total_journey_fare = 0.0
                    else:
                        total_journey_fare = round(total_journey_fare, 2)

                    env_k = f"{round(coords[0][0], 2)}_{round(coords[0][1], 2)}_{round(coords[-1][0], 2)}_{round(coords[-1][1], 2)}_{_tdate_key}"
                    if env_k in env_assess_cache:
                        obj_env = env_assess_cache[env_k]
                    else:
                        obj_env = environmental_risk_service.assess_route(
                            coords,
                            route_id=f"objective_{obj}",
                            travel_date=parsed_travel_date,
                        )
                        env_assess_cache[env_k] = obj_env

                    # Route-level risk aggregation
                    max_seg_risk = max((l["environmental_risk_score"] for l in legs_data), default=0.0)
                    highest_risk_leg = max(legs_data, key=lambda l: l["environmental_risk_score"], default=None)
                    tot_leg_time = sum(float(l["travel_time_min"] or 0) for l in legs_data)
                    if tot_leg_time > 0:
                        route_env_score = round(sum(l["environmental_risk_score"] * l["travel_time_min"] for l in legs_data) / tot_leg_time, 1)
                    else:
                        route_env_score = round(sum(l["environmental_risk_score"] * l["distance_km"] for l in legs_data) / max(1.0, sum(l["distance_km"] for l in legs_data)), 1)
                    route_safety_ind = round(100.0 - route_env_score, 1)

                    elevated_leg_time = round(sum(float(l["travel_time_min"] or 0) for l in legs_data if l["environmental_risk_score"] >= 50.0), 1)
                    elevated_leg_dist = round(sum(float(l["distance_km"] or 0) for l in legs_data if l["environmental_risk_score"] >= 50.0), 2)
                    model_cat = get_model_risk_category(route_env_score)

                    obj_env_dict = _compact_objective_env_dict(obj_env.to_dict())
                    obj_env_dict["environmental_risk_score"] = route_env_score
                    obj_env_dict["environmental_safety_indicator"] = route_safety_ind
                    obj_env_dict["model_risk_category"] = model_cat
                    obj_env_dict["time_spent_in_elevated_risk_min"] = elevated_leg_time
                    obj_env_dict["distance_in_elevated_risk_km"] = elevated_leg_dist

                    objectives_comparison[obj] = {
                        "distance_km": round(res.total_distance_km, 2),
                        "travel_time_min": round(res.total_travel_time_min, 1) if res.total_travel_time_min else 0,
                        "travel_time_formatted": f"{h}h {m:02d}m",
                        "fare_cost_lkr": total_journey_fare,
                        "modes": sorted(list(modes_present)) or ["Walking"],
                        "transfers": res.transfers_count,
                        "scenic_score": scenic_info["scenic_score"],
                        "scenic_rating": scenic_info["scenic_rating"],
                        "environmental_status": obj_env.status,
                        "environmental_assessment": obj_env_dict,
                        "environmental_risk_score": route_env_score,
                        "safety_indicator": route_safety_ind,
                        "model_risk_category": model_cat,
                        "time_spent_in_elevated_risk_min": elevated_leg_time,
                        "distance_in_elevated_risk_km": elevated_leg_dist,
                        "maximum_segment_risk": max_seg_risk,
                        "highest_risk_segment": {
                            "segment_id": highest_risk_leg["segment_id"] if highest_risk_leg else "",
                            "from_name": highest_risk_leg["from_name"] if highest_risk_leg else "",
                            "to_name": highest_risk_leg["to_name"] if highest_risk_leg else "",
                            "mode": highest_risk_leg["mode"] if highest_risk_leg else "",
                            "environmental_risk_score": highest_risk_leg["environmental_risk_score"] if highest_risk_leg else 0.0,
                            "segment_safety_indicator": highest_risk_leg["segment_safety_indicator"] if highest_risk_leg else 100.0,
                            "coordinates": highest_risk_leg["coords"] if highest_risk_leg else [],
                            "risk_explanation": highest_risk_leg["risk_explanation"] if highest_risk_leg else ""
                        } if highest_risk_leg else None,
                        "coordinates": coords,
                        "legs": legs_data,
                        "scenic_places": scenic_info.get("scenic_places", [])[:15]
                    }
                else:
                    objectives_comparison[obj] = None
            except Exception:
                objectives_comparison[obj] = None

        # Fallback only when Car mode is allowed (never fabricate a Car route if Car was excluded)
        shared_fb_coords = None
        shared_fb_scenic = None
        shared_fb_env_dict = None
        if allow_car:
            for obj in objectives:
                if objectives_comparison.get(obj) is None:
                    if shared_fb_coords is None:
                        shared_fb_coords = enrich_corridor_coords(
                            [(start_lat, start_lon), (end_lat, end_lon)],
                            graph,
                            route_geometry=car_api_res.geometry,
                        )
                        shared_fb_scenic = _cached_scenic(shared_fb_coords, driving_distance_km, corridor_radius_km=7.5, objective="fastest")
                        fb_env_obj = environmental_risk_service.assess_route(
                            shared_fb_coords,
                            route_id="objective_fallback",
                            travel_date=parsed_travel_date,
                        )
                        shared_fb_env_dict = _compact_objective_env_dict(fb_env_obj.to_dict())
                    h = int(driving_duration_min // 60)
                    m = int(driving_duration_min % 60)
                    fb_risk = float(shared_fb_env_dict.get("environmental_risk_score", 20.0))
                    fb_safety = round(100.0 - fb_risk, 1)
                    objectives_comparison[obj] = {
                        "distance_km": round(driving_distance_km, 2),
                        "travel_time_min": round(driving_duration_min, 1),
                        "travel_time_formatted": f"{h}h {m:02d}m",
                        "fare_cost_lkr": 0.0,
                        "modes": ["Car"],
                        "transfers": 0,
                        "scenic_score": shared_fb_scenic.get("scenic_score", 65.0),
                        "scenic_rating": shared_fb_scenic.get("scenic_rating", "Picturesque"),
                        "environmental_status": shared_fb_env_dict.get("status", "NO_RISK_DETECTED"),
                        "environmental_assessment": shared_fb_env_dict,
                        "environmental_risk_score": fb_risk,
                        "safety_indicator": fb_safety,
                        "maximum_segment_risk": fb_risk,
                        "highest_risk_segment": None,
                        "coordinates": shared_fb_coords,
                        "legs": [{
                            "segment_id": "origin_point->destination_point",
                            "from_node": "origin_point",
                            "to_node": "destination_point",
                            "from_name": start_label,
                            "to_name": end_label,
                            "mode": "car",
                            "distance_km": round(driving_distance_km, 2),
                            "travel_time_min": round(driving_duration_min, 1),
                            "fare_lkr": car_graph_cost_lkr,
                            "label": f"Verified Highway Corridor ({start_label} -> {end_label})",
                            "from_coord": [start_lat, start_lon],
                            "to_coord": [end_lat, end_lon],
                            "coords": shared_fb_coords,
                            "landslide_susceptibility_score": 0.0,
                            "rainfall_risk_score": 0.0,
                            "weather_risk_score": 0.0,
                            "environmental_risk_score": fb_risk,
                            "segment_safety_indicator": fb_safety,
                            "landslide_warning_status": "NO_ACTIVE_WARNING_FOUND",
                            "weather_warning_status": "NO_ACTIVE_WARNING_FOUND",
                            "data_completeness": "PARTIAL",
                            "data_freshness": "ESTIMATED",
                            "risk_explanation": f"Direct road network connection between {start_label} and {end_label}.",
                            "verified_restrictions": []
                        }],
                        "scenic_places": shared_fb_scenic.get("scenic_places", [])[:15]
                    }

        # Dedicated Railway Option (Available only if allow_train and track exists)
        rail_option = None
        rail_scenic = None
        if allow_train and rail_s and rail_e and rail_s != rail_e and rail_s_dist <= 35.0 and rail_e_dist <= 35.0:
            try:
                res_rail = DijkstraRouter(graph, objective="fastest", allowed_modes=["rail"]).route(rail_s, rail_e)
                if res_rail:
                    s_name = graph.get_node(rail_s).properties.get("name", rail_s)
                    e_name = graph.get_node(rail_e).properties.get("name", rail_e)
                    rail_fare = rail_graph_loader.lookup_distance_tariff(res_rail.total_distance_km)
                    direct_fare = rail_graph_loader.get_fare(s_name, e_name)
                    if direct_fare and abs(direct_fare.get("distance_km", 0) - res_rail.total_distance_km) < 15.0 and direct_fare.get("3rd_class_rs", 0) > 0:
                        rail_fare = direct_fare
                    r_coords = [
                        (graph.get_node(n_id).lat, graph.get_node(n_id).lon)
                        for n_id in res_rail.nodes
                        if graph.get_node(n_id) and graph.get_node(n_id).lat is not None
                    ]
                    rail_scenic = _cached_scenic(r_coords, res_rail.total_distance_km, corridor_radius_km=6.0, objective="rail")
                    h = int(res_rail.total_travel_time_min // 60)
                    m = int(res_rail.total_travel_time_min % 60)
                    rail_option = {
                        "available": True,
                        "stations": f"{s_name} -> {e_name}",
                        "track_distance_km": round(res_rail.total_distance_km, 2),
                        "travel_time_formatted": f"{h}h {m:02d}m",
                        "scenic_score": rail_scenic["scenic_score"],
                        "scenic_rating": rail_scenic["scenic_rating"],
                        "fares_lkr": {
                            "third_class": rail_fare["3rd_class_rs"],
                            "second_class": rail_fare["2nd_class_rs"],
                            "first_class": rail_fare["1st_class_rs"]
                        }
                    }
            except Exception:
                pass

        # Dedicated Bus Option (Available only if allow_bus)
        bus_option = None
        bus_scenic = None
        if allow_bus and bus_s and bus_e and bus_s != bus_e:
            try:
                res_bus = DijkstraRouter(graph, objective="fastest", allowed_modes=["bus"]).route(bus_s, bus_e)
                if res_bus:
                    labels = [e.attributes.get("route_no") for e in res_bus.edges if e.attributes.get("route_no")]
                    bus_name = ", ".join(set(labels)) if labels else "Direct / Trunk Bus Service"
                    b_coords = [
                        (graph.get_node(n_id).lat, graph.get_node(n_id).lon)
                        for n_id in res_bus.nodes
                        if graph.get_node(n_id) and graph.get_node(n_id).lat is not None
                    ]
                    bus_scenic = _cached_scenic(b_coords, res_bus.total_distance_km, corridor_radius_km=6.0, objective="fastest")
                    h = int(res_bus.total_travel_time_min // 60)
                    m = int(res_bus.total_travel_time_min % 60)
                    bus_fare_val = res_bus.total_cost_lkr if (res_bus.total_cost_lkr and res_bus.total_cost_lkr > 0) else max(30.0, round(res_bus.total_distance_km * 2.20, 2))
                    road_km = round(res_bus.total_distance_km, 2)
                    travel_time_m = res_bus.total_travel_time_min or (road_km / 40.0) * 60.0

                    if direct_dist >= 20.0 and road_km > direct_dist * 2.2:
                        from app.services.component2.transit_timetables.fare_verifier import (
                            NTC_NORMAL_TARIFF_EFFECTIVE_DATE as _NTC_EFF_DT,
                            estimate_ntc_bus_fare as _est_ntc_fare,
                        )
                        road_km = round(direct_dist * 1.25, 2)
                        travel_time_m = (road_km / 42.0) * 60.0
                        bus_fare_val = float(_est_ntc_fare(road_km, service_type="normal")["fare_lkr"] or 30.0)
                        bus_name = "Inter-Provincial Highway Stage Service"

                    h = int(travel_time_m // 60)
                    m = int(travel_time_m % 60)
                    bus_option = {
                        "available": True,
                        "service_route": bus_name,
                        "road_distance_km": road_km,
                        "travel_time_formatted": f"{h}h {m:02d}m",
                        "scenic_score": bus_scenic["scenic_score"] if bus_scenic else 65,
                        "regulated_fare_lkr": round(bus_fare_val, 2),
                        "fare_lkr": round(bus_fare_val, 2)
                    }
            except Exception:
                pass

        if allow_bus and not bus_option and direct_dist > 1.0:
            from app.services.component2.transit_timetables.fare_verifier import (
                NTC_NORMAL_TARIFF_EFFECTIVE_DATE as _NTC_EFF_DT2,
                estimate_ntc_bus_fare as _est_ntc_fare2,
            )
            road_km = round(direct_dist * 1.25, 2)
            travel_time_m = (road_km / 40.0) * 60.0
            h = int(travel_time_m // 60)
            m = int(travel_time_m % 60)
            bus_fare_val = float(_est_ntc_fare2(road_km, service_type="normal")["fare_lkr"] or 30.0)
            bus_option = {
                "available": True,
                "service_route": "National Regulated Highway Stage Service",
                "road_distance_km": road_km,
                "travel_time_formatted": f"{h}h {m:02d}m",
                "scenic_score": 65,
                "regulated_fare_lkr": bus_fare_val,
                "fare_lkr": bus_fare_val,
                "fare_status": "ESTIMATED_FALLBACK",
                "fare_source": "NTC_STAGE_DISTANCE_FALLBACK_MODEL",
                "fare_effective_date": _NTC_EFF_DT2,
                "is_estimated_fallback": True,
                "is_confirmed_price": False,
            }

        # Car Option payload reuses Ceypetco car_fuel_est calculated above

        car_option = {
            "available": allow_car,
            "service_type": "Private Car Driving",
            "distance_km": driving_distance_km,
            "travel_time_formatted": f"{h_drive}h {m_drive:02d}m",
            "travel_time_min": driving_duration_min,
            "ticket_fare_lkr": 0.0,
            "fare_note": "Free / Private Vehicle (No Public Ticket)",
            "route_api_source": car_api_res.source,
            "fuel_cost_estimation": car_fuel_est,
            "fuel_estimate_lkr": car_fuel_est.get("total_fuel_cost_lkr") if car_fuel_est.get("estimate_status") in ("VERIFIED", "USER_ESTIMATE") else None,
            "litres_estimated": car_fuel_est.get("litres_estimated"),
            "fuel_grade": car_fuel_est.get("fuel_grade"),
            "fuel_price_lkr_per_litre": car_fuel_est.get("fuel_price", {}).get("price_per_litre_lkr") if car_fuel_est.get("fuel_price") else None,
            "price_effective_date": car_fuel_est.get("fuel_price", {}).get("effective_date") if car_fuel_est.get("fuel_price") else None,
            "price_source_url": car_fuel_est.get("fuel_price", {}).get("source_url") if car_fuel_est.get("fuel_price") else None,
            "price_source_notice": car_fuel_est.get("fuel_price", {}).get("source_notice") if car_fuel_est.get("fuel_price") else None,
            "estimate_status": car_fuel_est.get("estimate_status"),
            "vehicle_details": car_fuel_est.get("vehicle_details"),
            "disclaimer": car_fuel_est.get("disclaimer"),
            "is_return_trip": car_fuel_est.get("is_return_trip", False),
            "total_trip_distance_km": car_fuel_est.get("total_trip_distance_km", driving_distance_km),
        }

        # Dedicated Bike Option
        bike_dist = round(direct_dist * 1.08, 2)
        bike_min = round((bike_dist / 16.0) * 60.0, 1)
        bike_option = {
            "available": allow_bike,
            "service_type": "Bicycle / Cycling Route",
            "distance_km": bike_dist,
            "travel_time_formatted": f"{int(bike_min // 60)}h {int(bike_min % 60):02d}m",
            "travel_time_min": bike_min,
            "ticket_fare_lkr": 0.0,
            "fare_note": "Free / Personal Cycling"
        }

        # Dedicated Walking Option
        walk_dist = round(direct_dist * 1.05, 2)
        walk_min = round((walk_dist / 4.5) * 60.0, 1)
        walking_option = {
            "available": allow_walk,
            "service_type": "Pedestrian Walking",
            "distance_km": walk_dist,
            "travel_time_formatted": f"{int(walk_min // 60)}h {int(walk_min % 60):02d}m",
            "travel_time_min": walk_min,
            "ticket_fare_lkr": 0.0,
            "fare_note": "Free / Pedestrian Path"
        }

        # Record Dijkstra + segment evaluation end before Groq audit & official warning checks
        _t_dijk_1 = time.perf_counter()

        # Groq AI Audit (TTL cached per corridor/fare)
        _t_groq_0 = time.perf_counter()
        _audit_ck = (start_label, end_label, round(direct_dist, 1), bool(rail_option), bus_option["regulated_fare_lkr"] if bus_option else None)
        _audit_hit = _GLOBAL_FARE_AUDIT_CACHE.get(_audit_ck)
        if _audit_hit and (time.monotonic() - _audit_hit[0]) < 3600.0:
            audit = _audit_hit[1]
        else:
            audit = fare_verifier.verify_fares(
                origin=start_label,
                destination=end_label,
                distance_km=direct_dist,
                train_fares=rail_option["fares_lkr"] if rail_option else None,
                bus_fare=bus_option["regulated_fare_lkr"] if bus_option else None,
                bus_service_name=bus_option["service_route"] if bus_option else None
            )
            _GLOBAL_FARE_AUDIT_CACHE[_audit_ck] = (time.monotonic(), audit)
        _groq_audit_ms = round((time.perf_counter() - _t_groq_0) * 1000.0, 2)

        best_scenic = rail_scenic or max((sc for sc in scenic_results.values() if sc), key=lambda x: x["scenic_score"], default=None)

        # Unified Environmental Risk Assessment along primary route corridor
        primary_coords = (
            objectives_comparison.get("fastest", {}).get("coordinates")
            if objectives_comparison.get("fastest") else None
        ) or (
            objectives_comparison.get("shortest", {}).get("coordinates")
            if objectives_comparison.get("shortest") else None
        ) or [(start_lat, start_lon), (end_lat, end_lon)]

        # Check current official warnings using WarningService (already warmed concurrently above)
        _t_warn_0 = time.perf_counter()
        ls_warning_res = warning_service.check_official_landslide_warnings(primary_coords, destination_name=end_label)
        met_warning_res = warning_service.check_official_weather_warnings(primary_coords, destination_name=end_label)
        _official_warnings_ms = round((time.perf_counter() - _t_warn_0) * 1000.0, 2)
        landslide_warning_status = ls_warning_res.warning_status
        weather_warning_status = met_warning_res.warning_status
        active_warnings = [w.to_dict() for w in (ls_warning_res.active_warnings + met_warning_res.active_warnings)]

        # Determine honest telemetry completeness across corridor weather & flood feeds
        _corridor_wx_complete = bool(corridor_weather_cache) and all(v.get("available") for v in corridor_weather_cache.values())
        _corridor_fl_complete = bool(corridor_flood_cache) and all(v.get("available") for v in corridor_flood_cache.values())
        _corridor_completeness = "COMPLETE" if (_corridor_wx_complete and _corridor_fl_complete) else "PARTIAL"

        # RAGRO (Risk-Aware Adaptive Genetic Route Optimizer) execution
        _t_ragro_0 = time.perf_counter()
        ragro_result = None
        ragro_optimized_route = None
        try:
            ragro_opt = RAGROOptimizer(
                graph,
                config=RAGROConfig(
                    population_size=16,
                    max_generations=12,
                    max_detour_ratio=eff_max_detour,
                    max_budget_lkr=eff_max_budget,
                    max_duration_min=eff_max_dur,
                    max_transfers=eff_max_tr,
                    max_walking_km=eff_max_walk,
                    max_acceptable_risk=eff_max_risk,
                    max_acceptable_segment_risk=eff_max_seg_risk,
                ),
                allowed_modes=dijkstra_allowed
            )
            ragro_result = ragro_opt.optimize(v_start, v_end)

            def _chrom_to_route_dict(r_chrom, r_id: str, r_name: str, obj_label: str) -> Dict[str, Any]:
                from app.services.component2.transit_timetables.fare_verifier import (
                    NTC_NORMAL_TARIFF_EFFECTIVE_DATE as _R_NTC_DT,
                )

                r_legs = []
                # Build segment dicts carrying any VERIFIED_OFFICIAL_TABLE graph-edge fare provenance
                # so reprice_candidate_legs_with_official_tariffs preserves official bus_fares_clean.csv
                # fares and marks fallback bus legs ESTIMATED_FALLBACK consistently with Dijkstra.
                reprice_inputs = []
                for s in r_chrom.segments:
                    m_norm = str(s.mode or "").lower()
                    sd: Dict[str, Any] = {
                        "mode": m_norm,
                        "distance_km": float(s.distance_km or 0.0),
                        "fare_lkr": float(getattr(s, "cost_lkr", 0.0) or 0.0),
                    }
                    if m_norm == "bus":
                        for ge in graph.get_all_edges_from(s.from_node):
                            gm = (ge.mode.value if hasattr(ge.mode, "value") else str(ge.mode)).lower()
                            if ge.to_node == s.to_node and gm == "bus":
                                if (
                                    ge.attributes.get("fare_status") == "VERIFIED_OFFICIAL_TABLE"
                                    and not bool(ge.attributes.get("is_estimated_fallback", False))
                                    and float(ge.attributes.get("cost_lkr") or 0.0) > 0.0
                                ):
                                    sd["fare_lkr"] = float(ge.attributes["cost_lkr"])
                                    sd["fare_status"] = "VERIFIED_OFFICIAL_TABLE"
                                    sd["fare_source"] = str(ge.attributes.get("fare_source") or "NTC_BUS_FARES_CLEAN_CSV")
                                    sd["fare_effective_date"] = str(ge.attributes.get("fare_effective_date") or _R_NTC_DT)
                                    sd["is_estimated_fallback"] = False
                                    sd["is_confirmed_price"] = True
                                break
                    reprice_inputs.append(sd)

                repriced_fares, repriced_total_lkr = reprice_candidate_legs_with_official_tariffs(
                    reprice_inputs,
                    car_graph_cost_lkr=car_graph_cost_lkr,
                    driving_distance_km=driving_distance_km,
                )
                for seg_idx, s in enumerate(r_chrom.segments):
                    sd = reprice_inputs[seg_idx]
                    fn = graph.get_node(s.from_node)
                    tn = graph.get_node(s.to_node)
                    fn_name = fn.properties.get("name", s.from_node) if fn else s.from_node
                    tn_name = tn.properties.get("name", s.to_node) if tn else s.to_node
                    if s.from_node in ("origin_point", v_start):
                        fn_name = f"{start_label} (Start Point)"
                    if s.to_node in ("destination_point", v_end):
                        tn_name = f"{end_label} (Destination)"
                    from_c = [fn.lat, fn.lon] if (fn and fn.lat is not None and fn.lon is not None) else [start_lat, start_lon]
                    to_c = [tn.lat, tn.lon] if (tn and tn.lat is not None and tn.lon is not None) else [end_lat, end_lon]
                    if s.from_node in ("origin_point", v_start):
                        from_c = [start_lat, start_lon]
                    if s.to_node in ("destination_point", v_end):
                        to_c = [end_lat, end_lon]
                    m_norm = str(s.mode or "").lower()
                    disp_mode = "walking" if m_norm == "transfer" else m_norm
                    r_legs.append({
                        "segment_id": f"{s.from_node}->{s.to_node}",
                        "from_node": s.from_node,
                        "to_node": s.to_node,
                        "from_name": fn_name,
                        "to_name": tn_name,
                        "mode": disp_mode,
                        "distance_km": round(s.distance_km, 2),
                        "travel_time_min": round(s.travel_time_min, 1),
                        "fare_lkr": repriced_fares[seg_idx],
                        "fare_status": sd.get("fare_status") or ("SCHEDULED_TARIFF" if disp_mode == "rail" else None),
                        "fare_source": sd.get("fare_source") or ("SLR_GAZETTE_DISTANCE_TARIFF" if disp_mode == "rail" else None),
                        "fare_effective_date": sd.get("fare_effective_date"),
                        "is_estimated_fallback": sd.get("is_estimated_fallback") if disp_mode == "bus" else (False if disp_mode == "rail" else None),
                        "is_confirmed_price": sd.get("is_confirmed_price") if disp_mode == "bus" else (True if disp_mode == "rail" else None),
                        "from_coord": from_c,
                        "to_coord": to_c,
                        "coords": s.coordinates or [from_c, to_c],
                        "landslide_susceptibility_score": round(s.landslide_susceptibility, 1),
                        "rainfall_risk_score": round(s.rainfall_risk, 1),
                        "weather_risk_score": round(s.weather_risk, 1),
                        "environmental_risk_score": round(s.segment_environmental_risk, 1),
                        "segment_risk": round(s.segment_environmental_risk, 1),
                        "segment_safety_indicator": round(s.segment_safety_indicator, 1),
                        "landslide_warning_status": landslide_warning_status,
                        "weather_warning_status": weather_warning_status,
                        "data_completeness": _corridor_completeness,
                        "data_freshness": "LIVE_TELEMETRY" if _corridor_completeness == "COMPLETE" else "PARTIAL_TELEMETRY",
                        "risk_explanation": f"RAGRO evaluated segment {fn_name} to {tn_name}.",
                        "verified_restrictions": []
                    })
                h_r = int(r_chrom.total_travel_time_min // 60)
                m_r = int(r_chrom.total_travel_time_min % 60)
                return {
                    "route_id": r_id,
                    "route_name": r_name,
                    "objective": obj_label,
                    "is_recommended": False,
                    "distance_km": round(r_chrom.total_distance_km, 2),
                    "travel_time_min": round(r_chrom.total_travel_time_min, 1),
                    "travel_time_formatted": f"{h_r}h {m_r:02d}m",
                    "fare_cost_lkr": repriced_total_lkr,
                    "modes": sorted(list({l["mode"] for l in r_legs})) or ["Transit"],
                    "environmental_risk_score": round(r_chrom.environmental_risk_score, 1),
                    "safety_indicator": round(r_chrom.safety_indicator, 1),
                    "model_risk_category": r_chrom.model_risk_category,
                    "time_spent_in_elevated_risk_min": round(r_chrom.time_spent_in_elevated_risk_min, 1),
                    "distance_in_elevated_risk_km": round(r_chrom.distance_in_elevated_risk_km, 2),
                    "maximum_segment_risk": round(r_chrom.max_segment_risk, 1),
                    "highest_risk_segment": {
                        "segment_id": r_chrom.highest_risk_segment_id or "",
                        "mode": r_chrom.highest_risk_segment_mode or "Transit",
                        "environmental_risk_score": round(r_chrom.max_segment_risk, 1),
                        "segment_safety_indicator": round(100.0 - r_chrom.max_segment_risk, 1)
                    },
                    "landslide_warning_status": landslide_warning_status,
                    "weather_warning_status": weather_warning_status,
                    "active_warnings": active_warnings,
                    "verified_restrictions": [] if r_chrom.is_eligible else r_chrom.ineligibility_reasons,
                    "data_completeness": _corridor_completeness,
                    "data_freshness": "LIVE_METEOROLOGY_AND_NBRO_GIS" if _corridor_completeness == "COMPLETE" else "PARTIAL_TELEMETRY_AND_NBRO_GIS",
                    "is_official_government_warning": False,
                    "scientific_disclaimer": "Model categories are research-estimated scores (0-100), not official NBRO/DMC evacuation directives.",
                    "risk_explanation": "RAGRO multi-objective genetic algorithm path minimizing hazard exposure and travel delay.",
                    "coordinates": r_chrom.coordinates,
                    "legs": r_legs,
                }

            if ragro_result and ragro_result.get("recommended_lowest_risk_route"):
                ragro_optimized_route = _chrom_to_route_dict(
                    ragro_result["recommended_lowest_risk_route"],
                    "ragro_optimized",
                    "RAGRO Risk-Aware Optimized Route",
                    "ragro_adaptive",
                )
        except Exception as e:
            logger.warning(f"RAGRO optimization skipped: {e}")

        # Assemble candidate pool from Dijkstra (all objectives) + RAGRO alternatives
        routes_list = []
        selector_candidates_raw = []

        for obj_key in ["safety", "fastest", "shortest", "cheapest", "slower", "scenic", "min_transfer"]:
            obj_data = objectives_comparison.get(obj_key)
            if obj_data:
                r_item = {
                    "route_id": f"objective_{obj_key}",
                    "route_name": f"{obj_key.replace('_', ' ').title()} Alternative Route",
                    "objective": obj_key,
                    "is_recommended": False,
                    "distance_km": obj_data.get("distance_km", 0.0),
                    "travel_time_min": obj_data.get("travel_time_min", 0.0),
                    "travel_time_formatted": obj_data.get("travel_time_formatted", ""),
                    "fare_cost_lkr": obj_data.get("fare_cost_lkr", 0.0),
                    "modes": obj_data.get("modes", []),
                    "transfers": obj_data.get("transfers", 0),
                    "scenic_score": obj_data.get("scenic_score", 0),
                    "scenic_rating": obj_data.get("scenic_rating", ""),
                    "environmental_risk_score": obj_data.get("environmental_risk_score", 0.0),
                    "safety_indicator": obj_data.get("safety_indicator", 100.0),
                    "model_risk_category": obj_data.get("model_risk_category", get_model_risk_category(obj_data.get("environmental_risk_score", 0.0))),
                    "time_spent_in_elevated_risk_min": obj_data.get("time_spent_in_elevated_risk_min", 0.0),
                    "distance_in_elevated_risk_km": obj_data.get("distance_in_elevated_risk_km", 0.0),
                    "maximum_segment_risk": obj_data.get("maximum_segment_risk", 0.0),
                    "highest_risk_segment": obj_data.get("highest_risk_segment"),
                    "landslide_warning_status": landslide_warning_status,
                    "weather_warning_status": weather_warning_status,
                    "active_warnings": active_warnings,
                    "verified_restrictions": [],
                    "data_completeness": _corridor_completeness,
                    "data_freshness": "LIVE_METEOROLOGY_AND_NBRO_GIS" if _corridor_completeness == "COMPLETE" else "PARTIAL_TELEMETRY_AND_NBRO_GIS",
                    "is_official_government_warning": False,
                    "scientific_disclaimer": "Model categories are research-estimated scores (0-100), not official NBRO/DMC evacuation directives.",
                    "risk_explanation": f"Evaluated under objective '{obj_key}' with route environmental risk score {obj_data.get('environmental_risk_score', 0):.1f}/100.",
                    "coordinates": obj_data.get("coordinates", []),
                    "legs": obj_data.get("legs", [])
                }
                routes_list.append(r_item)
                selector_candidates_raw.append({
                    "route_id": f"objective_{obj_key}",
                    "route_name": r_item["route_name"],
                    "source_algorithm": "DIJKSTRA",
                    "segments": obj_data.get("legs", []),
                    "nodes": [l.get("from_node") for l in obj_data.get("legs", [])] + ([obj_data["legs"][-1].get("to_node")] if obj_data.get("legs") else []),
                })

        if ragro_optimized_route:
            routes_list.insert(0, ragro_optimized_route)
            selector_candidates_raw.append({
                "route_id": "ragro_optimized",
                "route_name": "RAGRO Risk-Aware Optimized Route",
                "source_algorithm": "RAGRO",
                "segments": ragro_optimized_route.get("legs", []),
                "nodes": [l.get("from_node") for l in ragro_optimized_route.get("legs", [])] + ([ragro_optimized_route["legs"][-1].get("to_node")] if ragro_optimized_route.get("legs") else []),
            })

        if ragro_result and ragro_result.get("distinct_alternatives"):
            for idx_a, alt_chrom in enumerate(ragro_result["distinct_alternatives"]):
                alt_id = f"ragro_alt_{idx_a + 1}"
                alt_dict = _chrom_to_route_dict(alt_chrom, alt_id, f"RAGRO Diverse Alternative #{idx_a + 1}", "ragro_alternative")
                selector_candidates_raw.append({
                    "route_id": alt_id,
                    "route_name": alt_dict["route_name"],
                    "source_algorithm": "RAGRO",
                    "segments": alt_dict.get("legs", []),
                    "nodes": list(alt_chrom.nodes),
                })

        # Inject dedicated modal baselines (Rail-only and Bus-only via Dijkstra) so BestRouteSelector
        # always compares public transit vs private car vs multimodal alternatives when available.
        modal_baselines: List[Tuple[str, str, set]] = []
        if allow_train:
            modal_baselines.append(("modal_rail", "Sri Lanka Railways (Train)", {"rail", "train", "walking", "transfer"}))
        if allow_bus:
            modal_baselines.append(("modal_bus", "NTC Regulated Highway Bus", {"bus", "walking", "transfer"}))

        for m_id, m_name, m_set in modal_baselines:
            try:
                m_res = DijkstraRouter(graph, objective="fastest", allowed_modes=m_set).route(v_start, v_end)
                if m_res and m_res.edges:
                    has_primary_mode = any(
                        (e.mode.value if hasattr(e.mode, "value") else str(e.mode)).lower() in m_set - {"walking", "transfer"}
                        for e in m_res.edges
                    )
                    if has_primary_mode:
                        from app.services.component2.transit_timetables.fare_verifier import (
                            NTC_NORMAL_TARIFF_EFFECTIVE_DATE as _M_NTC_DT,
                            estimate_ntc_bus_fare as _m_est_ntc,
                        )
                        def _m_is_verified_bus(edge_obj) -> bool:
                            em_v = (edge_obj.mode.value if hasattr(edge_obj.mode, "value") else str(edge_obj.mode)).lower()
                            return (
                                em_v == "bus"
                                and edge_obj.attributes.get("fare_status") == "VERIFIED_OFFICIAL_TABLE"
                                and not bool(edge_obj.attributes.get("is_estimated_fallback", False))
                                and float(edge_obj.attributes.get("cost_lkr") or 0.0) > 0.0
                            )
                        m_rail_km = sum(float(e.attributes.get("distance_km") or 0.0) for e in m_res.edges if (e.mode.value if hasattr(e.mode, "value") else str(e.mode)).lower() == "rail")
                        m_fb_bus_km = sum(float(e.attributes.get("distance_km") or 0.0) for e in m_res.edges if (e.mode.value if hasattr(e.mode, "value") else str(e.mode)).lower() == "bus" and not _m_is_verified_bus(e))
                        m_rail_fare = float(rail_graph_loader.lookup_distance_tariff(m_rail_km)["3rd_class_rs"]) if m_rail_km > 0 else 0.0
                        m_fb_bus_fare = float(_m_est_ntc(m_fb_bus_km, service_type="normal")["fare_lkr"] or 0.0) if m_fb_bus_km > 0 else 0.0
                        m_segs = []
                        for e in m_res.edges:
                            em = (e.mode.value if hasattr(e.mode, "value") else str(e.mode)).lower()
                            ed = float(e.attributes.get("distance_km") or 0.0)
                            et = float(e.attributes.get("travel_time_min") or 0.0)
                            fn = graph.get_node(e.from_node)
                            tn = graph.get_node(e.to_node)
                            fc = [fn.lat, fn.lon] if (fn and fn.lat is not None) else [start_lat, start_lon]
                            tc = [tn.lat, tn.lon] if (tn and tn.lat is not None) else [end_lat, end_lon]
                            m_f_status = None
                            m_f_source = None
                            m_f_date = None
                            m_f_est_fb = None
                            m_f_conf = None
                            if em == "rail" and m_rail_km > 0:
                                lf = m_rail_fare * ed / m_rail_km
                                m_f_status = "SCHEDULED_TARIFF"
                                m_f_source = "SLR_GAZETTE_DISTANCE_TARIFF"
                                m_f_est_fb = False
                                m_f_conf = True
                            elif em == "bus":
                                if _m_is_verified_bus(e):
                                    lf = float(e.attributes.get("cost_lkr") or 0.0)
                                    m_f_status = "VERIFIED_OFFICIAL_TABLE"
                                    m_f_source = str(e.attributes.get("fare_source") or "NTC_BUS_FARES_CLEAN_CSV")
                                    m_f_date = str(e.attributes.get("fare_effective_date") or _M_NTC_DT)
                                    m_f_est_fb = False
                                    m_f_conf = True
                                elif m_fb_bus_km > 0:
                                    lf = m_fb_bus_fare * ed / m_fb_bus_km
                                    m_f_status = "ESTIMATED_FALLBACK"
                                    m_f_source = "NTC_STAGE_DISTANCE_FALLBACK_MODEL"
                                    m_f_date = _M_NTC_DT
                                    m_f_est_fb = True
                                    m_f_conf = False
                                else:
                                    lf = 0.0
                            else:
                                lf = 0.0
                            m_segs.append({
                                "segment_id": f"{e.from_node}->{e.to_node}",
                                "from_node": e.from_node,
                                "to_node": e.to_node,
                                "from_name": (fn.properties.get("name", e.from_node) if fn else e.from_node),
                                "to_name": (tn.properties.get("name", e.to_node) if tn else e.to_node),
                                "mode": "walking" if em == "transfer" else em,
                                "label": str(e.attributes.get("route_no") or e.attributes.get("line_name") or ""),
                                "distance_km": round(ed, 2),
                                "travel_time_min": round(et, 1),
                                "fare_lkr": round(lf, 2),
                                "fare_status": m_f_status,
                                "fare_source": m_f_source,
                                "fare_effective_date": m_f_date,
                                "is_estimated_fallback": m_f_est_fb,
                                "is_confirmed_price": m_f_conf,
                                "from_coord": fc,
                                "to_coord": tc,
                                "coords": [fc, tc],
                            })
                        selector_candidates_raw.append({
                            "route_id": m_id,
                            "route_name": m_name,
                            "source_algorithm": "DIJKSTRA_MODAL",
                            "segments": m_segs,
                            "nodes": list(m_res.nodes),
                        })
            except Exception:
                pass

        # Run BestRouteSelector (Feasibility -> Min-Max Normalization -> Pareto -> Preference Ranking -> Explanation)
        _t_ragro_1 = time.perf_counter()
        _t_sel_0 = _t_ragro_1
        sel_prefs = RouteSelectionPreferences(
            optimization_preference=eff_opt_pref,
            custom_weights=eff_custom_weights,
            travel_date=parsed_travel_date,
            departure_time=eff_dep_time,
            num_travellers=eff_num_trav,
            max_budget_lkr=eff_max_budget,
            max_duration_min=eff_max_dur,
            max_walking_km=eff_max_walk,
            max_transfers=eff_max_tr,
            max_detour_ratio=eff_max_detour,
            max_acceptable_risk=eff_max_risk,
            max_acceptable_segment_risk=eff_max_seg_risk,
            allowed_modes=selected_modes if selected_modes else None,
            excluded_modes=eff_excl if eff_excl else None,
            safety_preferences=eff_safety_prefs,
        )
        selection_res = best_route_selector.select_best_routes(
            selector_candidates_raw,
            sel_prefs,
            weather_by_point=corridor_weather_cache,
            flood_by_point=corridor_flood_cache,
        )

        # Synchronize objectives_comparison['safety'] with safest_eligible route when available
        safest_cat_id = selection_res.get("recommendation_categories", {}).get("safest_eligible")
        safest_ranked = next(
            (r for r in selection_res.get("ranked_routes", []) if r.get("route_id") == safest_cat_id),
            None,
        )
        if safest_ranked:
            sr_risk = safest_ranked.get("route_risk") or 0.0
            sr_safety = safest_ranked.get("safety_score") if safest_ranked.get("safety_score") is not None else round(100.0 - sr_risk, 1)
            objectives_comparison["safety"] = {
                "distance_km": safest_ranked.get("distance_km", 0.0),
                "travel_time_min": safest_ranked.get("travel_time_min", 0.0),
                "travel_time_formatted": safest_ranked.get("travel_time_formatted", ""),
                "fare_cost_lkr": safest_ranked.get("total_cost_lkr", 0.0),
                "modes": [m.capitalize() for m in safest_ranked.get("modes", [])] or ["Transit"],
                "transfers": safest_ranked.get("transfers", 0),
                "scenic_score": (objectives_comparison.get("safety") or {}).get("scenic_score", 60),
                "scenic_rating": (objectives_comparison.get("safety") or {}).get("scenic_rating", "Scenic Corridor"),
                "environmental_status": "RISK_DETECTED" if sr_risk >= 35.0 else "NO_RISK_DETECTED",
                "environmental_risk_score": sr_risk,
                "safety_indicator": sr_safety,
                "model_risk_category": get_model_risk_category(sr_risk),
                "time_spent_in_elevated_risk_min": 0.0,
                "distance_in_elevated_risk_km": safest_ranked.get("elevated_hazard_length_km", 0.0),
                "maximum_segment_risk": safest_ranked.get("max_segment_risk", sr_risk),
                "highest_risk_segment": safest_ranked.get("highest_risk_segment"),
                "coordinates": [(c[0], c[1]) for c in safest_ranked.get("coordinates", [])] or primary_coords,
                "legs": safest_ranked.get("segments", []),
                "scenic_places": (objectives_comparison.get("safety") or {}).get("scenic_places", []),
            }

        if selection_res.get("status") == "NO_FEASIBLE_ROUTE":
            recommended_route = None
            recommended_route_id = None
            rec_risk = None
            rec_safety = None
            rec_max = None
            final_risk_explanation = (
                "No feasible route satisfies all hard constraints. "
                + " ".join(selection_res.get("feasibility_diagnostics", {}).get("suggestions", []))
            )
            _cw_sig = tuple((k, bool(v.get("available")), round(float(v.get("precipitation_mm") or 0.0), 1)) for k, v in sorted(corridor_weather_cache.items()))
            _cf_sig = tuple((k, bool(v.get("available")), round(float(v["flood_risk_score"]), 1) if v.get("flood_risk_score") is not None else None, str(v.get("telemetry_state") or "")) for k, v in sorted(corridor_flood_cache.items()))
            try:
                _ar_ck = (start_label, end_label, len(primary_coords), parsed_travel_date.isoformat() if parsed_travel_date else "today", _cw_sig, _cf_sig, "no_feasible")
                _ar_hit = _GLOBAL_ASSESS_ROUTE_CACHE.get(_ar_ck)
                if _ar_hit and (time.monotonic() - _ar_hit[0]) < _EXT_TELEMETRY_TTL_SEC:
                    top_env_dict = dict(_ar_hit[1])
                else:
                    _prim_env_k = f"{round(primary_coords[0][0], 2)}_{round(primary_coords[0][1], 2)}_{round(primary_coords[-1][0], 2)}_{round(primary_coords[-1][1], 2)}_{_tdate_key}" if primary_coords else None
                    if _prim_env_k and _prim_env_k in env_assess_cache:
                        top_env = env_assess_cache[_prim_env_k]
                    else:
                        top_env = environmental_risk_service.assess_route(
                            primary_coords,
                            route_id=f"{start_label}->{end_label}",
                            travel_date=parsed_travel_date,
                        )
                    top_env_dict = top_env.to_dict()
                    _GLOBAL_ASSESS_ROUTE_CACHE[_ar_ck] = (time.monotonic(), dict(top_env_dict))
            except Exception:
                top_env_dict = {"status": "RISK_DATA_UNAVAILABLE", "landslide_warning_status": landslide_warning_status, "weather_warning_status": weather_warning_status}
        else:
            rec_sel = selection_res["recommended_route"]
            recommended_route_id = rec_sel.get("route_id", "objective_safety")
            for r in routes_list:
                r["is_recommended"] = (r.get("route_id") == recommended_route_id)
            rec_risk = rec_sel.get("route_risk") if rec_sel.get("route_risk") is not None else 0.0
            rec_safety = rec_sel.get("safety_score") if rec_sel.get("safety_score") is not None else round(100.0 - rec_risk, 1)
            rec_max = rec_sel.get("max_segment_risk") if rec_sel.get("max_segment_risk") is not None else rec_risk
            final_risk_explanation = rec_sel.get("explanation", "")
            recommended_route = rec_sel

            _cw_sig = tuple((k, bool(v.get("available")), round(float(v.get("precipitation_mm") or 0.0), 1)) for k, v in sorted(corridor_weather_cache.items()))
            _cf_sig = tuple((k, bool(v.get("available")), round(float(v["flood_risk_score"]), 1) if v.get("flood_risk_score") is not None else None, str(v.get("telemetry_state") or "")) for k, v in sorted(corridor_flood_cache.items()))
            try:
                _ar_ck = (start_label, end_label, len(primary_coords), parsed_travel_date.isoformat() if parsed_travel_date else "today", _cw_sig, _cf_sig, "feasible")
                _ar_hit = _GLOBAL_ASSESS_ROUTE_CACHE.get(_ar_ck)
                if _ar_hit and (time.monotonic() - _ar_hit[0]) < _EXT_TELEMETRY_TTL_SEC:
                    top_env_dict = dict(_ar_hit[1])
                else:
                    _prim_env_k = f"{round(primary_coords[0][0], 2)}_{round(primary_coords[0][1], 2)}_{round(primary_coords[-1][0], 2)}_{round(primary_coords[-1][1], 2)}_{_tdate_key}" if primary_coords else None
                    if _prim_env_k and _prim_env_k in env_assess_cache:
                        top_env = env_assess_cache[_prim_env_k]
                    else:
                        top_env = environmental_risk_service.assess_route(
                            primary_coords,
                            route_id=f"{start_label}->{end_label}",
                            travel_date=parsed_travel_date,
                        )
                    top_env_dict = top_env.to_dict()
                    _GLOBAL_ASSESS_ROUTE_CACHE[_ar_ck] = (time.monotonic(), dict(top_env_dict))
            except Exception:
                top_env_dict = {"status": "RISK_DATA_UNAVAILABLE"}
            top_env_dict["environmental_risk_score"] = rec_risk
            top_env_dict["environmental_safety_indicator"] = rec_safety
            top_env_dict["model_risk_category"] = get_model_risk_category(rec_risk)
            top_env_dict["landslide_warning_status"] = landslide_warning_status
            top_env_dict["weather_warning_status"] = weather_warning_status

        response_payload = {
            "status": selection_res.get("status", "OPTIMAL"),
            "origin": {"name": start_label, "lat": start_lat, "lon": start_lon},
            "destination": {"name": end_label, "lat": end_lat, "lon": end_lon},
            "haversine_distance_km": round(direct_dist, 2),
            "selected_modes": list(selected_modes),
            "optimization_preference": selection_res.get("optimization_preference"),
            "preference_rationale": selection_res.get("preference_rationale"),
            "weights_used": selection_res.get("weights_used"),
            "normalization_ranges": selection_res.get("normalization_ranges"),
            "pareto_front_ids": selection_res.get("pareto_front_ids", []),
            "recommendation_categories": selection_res.get("recommendation_categories", {}),
            "safest_withheld_reason": selection_res.get("safest_withheld_reason"),
            "feasibility_diagnostics": selection_res.get("feasibility_diagnostics", {}),
            "ranked_routes": selection_res.get("ranked_routes", []),
            "infeasible_routes": selection_res.get("infeasible_routes", []),
            "scope_and_assumptions": selection_res.get("scope_and_assumptions", {}),
            "routes": routes_list if selection_res.get("status") == "OPTIMAL" else [],
            "recommended_route_id": recommended_route_id,
            "selected_route_id": recommended_route_id,
            "recommended_route": recommended_route,
            "optimization_algorithm": "RAGRO_BEST_ROUTE_SELECTOR" if ragro_result else "DIJKSTRA_BEST_ROUTE_SELECTOR",
            "optimization_status": selection_res.get("status", "OPTIMAL"),
            "route_environmental_risk_score": rec_risk,
            "route_safety_indicator": rec_safety,
            "model_risk_category": get_model_risk_category(rec_risk) if rec_risk is not None else "Unknown",
            "time_spent_in_elevated_risk_min": recommended_route.get("time_spent_in_elevated_risk_min", 0.0) if recommended_route else 0.0,
            "distance_in_elevated_risk_km": recommended_route.get("elevated_hazard_length_km", 0.0) if recommended_route else 0.0,
            "maximum_segment_risk": rec_max,
            "highest_risk_segment": recommended_route.get("highest_risk_segment") if recommended_route else None,
            "landslide_warning_status": landslide_warning_status,
            "weather_warning_status": weather_warning_status,
            "active_warnings": active_warnings,
            "verified_restrictions": [],
            "data_completeness": (
                f"{recommended_route.get('data_coverage_pct', 0.0):.0f}% COVERAGE"
                if recommended_route else "NO_FEASIBLE_ROUTE"
            ),
            "data_freshness": recommended_route.get("data_quality", {}).get("risk_status", "LIVE") if recommended_route else "UNKNOWN",
            "is_official_government_warning": False,
            "scientific_disclaimer": "Model categories are research-estimated scores (0-100), not official NBRO/DMC evacuation directives.",
            "risk_explanation": final_risk_explanation,
            "environmental_assessment": top_env_dict,
            "objectives_comparison": objectives_comparison,
            "railway_option": rail_option if allow_train else {"available": False, "note": "Train mode deselected by user"},
            "bus_option": bus_option if allow_bus else {"available": False, "note": "Bus mode deselected by user"},
            "car_option": car_option if allow_car else {"available": False, "note": "Car mode deselected by user"},
            "bike_option": bike_option if allow_bike else {"available": False, "note": "Bike mode deselected by user"},
            "walking_option": walking_option if allow_walk else {"available": False, "note": "Walking mode deselected by user"},
            "trip_cost_comparison": {
                "public_transit_ticket_fare_lkr": rail_option["fares_lkr"]["third_class"] if rail_option else (bus_option["regulated_fare_lkr"] if bus_option else None),
                "car_trip_fuel_cost_lkr": car_fuel_est.get("total_fuel_cost_lkr") if (allow_car and car_fuel_est.get("estimate_status") in ("VERIFIED", "USER_ESTIMATE")) else None,
                "car_estimate_status": car_fuel_est.get("estimate_status") if allow_car else "EXCLUDED",
                "is_comparable": allow_car and car_fuel_est.get("estimate_status") in ("VERIFIED", "USER_ESTIMATE"),
                "comparison_note": "Public transit costs represent official SLR/NTC passenger ticket fares. Car trip cost represents estimated fuel consumption based on official Ceypetco retail fuel tariffs. These costs are kept strictly distinct and only compared for complete, verified estimates."
            },
            "route_api_benchmark": {
                "source": car_api_res.source,
                "distance_km": car_api_res.distance,
                "duration_seconds": car_api_res.duration,
                "duration_formatted": f"{h_drive}h {m_drive:02d}m",
                "api_endpoint": "https://api.openrouteservice.org/v2/directions/driving-car",
                "status": (
                    "active_verified"
                    if car_api_res.source == "route_api"
                    else ("skipped" if car_api_res.source == "skipped_car_not_requested" else "fallback_active")
                )
            },
            "groq_fare_audit": {
                "source": audit.get("source"),
                "status": audit.get("status"),
                "analysis_text": audit.get("analysis_text")
            },
            "scenic_intelligence": {
                "railway_scenic_score": rail_scenic["scenic_score"] if rail_scenic else None,
                "bus_scenic_score": bus_scenic["scenic_score"] if bus_scenic else None,
                "corridor_scenic_score": best_scenic["scenic_score"] if best_scenic else 25,
                "scenic_rating": best_scenic["scenic_rating"] if best_scenic else "Standard Transit Corridor",
                "attractions_count": best_scenic["total_scenic_places"] if best_scenic else 0,
                "notable_highlights": best_scenic["scenic_places"][:10] if best_scenic and best_scenic["scenic_places"] else []
            },
            "performance_breakdown_ms": {
                "startup_preload_ms": dict(_STARTUP_PRELOAD_METRICS),
                "road_api_ms": _road_api_ms,
                "weather_flood_fetch_ms": _weather_flood_fetch_ms,
                "edge_pretag_ms": _edge_pretag_ms,
                "dijkstra_and_segment_eval_ms": round((_t_dijk_1 - _t_dijk_0) * 1000.0, 2),
                "groq_audit_ms": _groq_audit_ms,
                "official_warnings_ms": _official_warnings_ms,
                "ragro_optimization_ms": round((_t_ragro_1 - _t_ragro_0) * 1000.0, 2),
                "selector_ranking_ms": round((time.perf_counter() - _t_sel_0) * 1000.0, 2),
                "total_request_ms": round((time.perf_counter() - _t_req_0) * 1000.0, 2),
                "note": "Separates startup preload, road API benchmark, corridor telemetry, edge pre-tagging, Dijkstra/segment eval, Groq audit, official warnings, RAGRO, and selector ranking from total request time.",
            },
            "live_tracking_disclosure": {
                "live_gps_available": False,
                "blocked_providers_count": 6,
                "schedule_type": "STATIC_TIMETABLE_AND_ESTIMATED_HEADWAY",
                "disclosure": "Six live public transport GPS feeds remain BLOCKED_BY_API_ACCESS. Displayed schedules and 10-minute bus headways do not represent live vehicle GPS positions.",
            },
            "cost_transparency": {
                "verified_scheduled_fares": ["SLR_RAIL_TARIFF", "NTC_BUS_TARIFF"],
                "estimated_costs": ["FUEL_CONSUMPTION_ESTIMATE", "FOOD_BENCHMARK_ESTIMATE"],
                "unavailable_costs": ["LIVE_HOTEL_ROOM_RATES", "PARKING_FEES", "EXPRESSWAY_TOLLS"],
                "is_complete_trip_cost": False,
                "note": "Route fares cover transportation only. Accommodation, parking, and tolls are excluded unless explicitly verified.",
            },
            "graph_sparsity_diagnostics": {
                "candidate_routes_evaluated": len(selector_candidates_raw),
                "pareto_front_count": len(selection_res.get("pareto_front_ids", [])),
                "has_diverse_alternatives": len(selection_res.get("pareto_front_ids", [])) > 1,
                "note": "On sparse regional transit corridors, few topological alternatives exist; RAGRO generates diverse alternatives primarily on dense road networks.",
            },
        }
        return response_payload
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class EnvironmentalRiskRequest(BaseModel):
    coordinates: Optional[List[List[float]]] = Field(None, description="List of [latitude, longitude] pairs along route")
    origin_name: Optional[str] = None
    destination_name: Optional[str] = None
    travel_date: Optional[str] = Field(None, description="Optional ISO travel date YYYY-MM-DD")
    buffer_meters: float = Field(default=1000.0, ge=100.0, le=5000.0)

@app.post("/api/routes/environmental-risk", tags=["Environmental Risk"])
async def evaluate_environmental_risk(payload: EnvironmentalRiskRequest):
    """
    Evaluates unified environmental risk (NBRO Landslide Data + OpenWeatherMap API + DMC Status)
    along a proposed route trajectory.
    """
    coords: List[Tuple[float, float]] = []
    if payload.coordinates:
        coords = [(c[0], c[1]) for c in payload.coordinates if len(c) >= 2]
    elif payload.origin_name and payload.destination_name:
        s_lat, s_lon, _ = parse_location(payload.origin_name)
        e_lat, e_lon, _ = parse_location(payload.destination_name)
        coords = [(s_lat, s_lon), (e_lat, e_lon)]
    else:
        raise HTTPException(status_code=400, detail="Either coordinates or origin_name + destination_name must be provided.")

    req_tdate = None
    if payload.travel_date:
        try:
            req_tdate = dt_date.fromisoformat(payload.travel_date.strip()[:10])
        except Exception:
            req_tdate = None
    assessment = environmental_risk_service.assess_route(coords, travel_date=req_tdate, landslide_buffer_m=payload.buffer_meters)
    return assessment.to_dict()

static_file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "index.html")

@app.get("/", response_class=HTMLResponse, tags=["Frontend"])
async def serve_frontend():
    """Serves the single-file Component 2 Frontend UI directly at the root URL."""
    if os.path.exists(static_file_path):
        return FileResponse(static_file_path)
    return HTMLResponse("<h2>WANDARAYA Component 2 Engine Active. Access <a href='/docs'>/docs</a></h2>")

@app.get("/api/routes/geocode", tags=["Component 2 - High Level Plan"])
async def search_locations(q: str = ""):
    """Fast location autocomplete endpoint for Sri Lanka places, stations, campuses, buildings, and addresses."""
    query = q.strip().lower()
    if not query:
        return {"results": []}

    results = []
    # 1. Check popular locations (cities, campuses, iconic buildings)
    for name, coords in POPULAR_LOCATIONS.items():
        if query in name:
            if any(u in name for u in ["sliit", "university", "campus", "kdu", "nsbm", "cinec", "horizon"]):
                cat = "Campus / University"
            elif any(b in name for b in ["tower", "bmich", "center", "centre", "mall", "hospital", "pokuna", "square", "museum", "temple", "maligawa", "stadium"]):
                cat = "Famous Building / Landmark"
            else:
                cat = "Famous Destination"
            results.append({"name": name.title(), "lat": coords[0], "lon": coords[1], "type": cat})

    # 2. Railway stations
    from app.services.rail_graph_loader import (
    rail_graph_loader,
    reprice_transit_segments_with_official_tariffs,
)
    for k, v in rail_graph_loader.station_coords.items():
        if query in k and len(results) < 20:
            st_name = k.title() + " Station"
            if not any(r["name"].lower() == st_name.lower() for r in results):
                results.append({"name": st_name, "lat": v[0], "lon": v[1], "type": "Railway Station"})

    # 3. Query IslandGeocoder gazetteer
    try:
        from app.services.island_geocoder import geocoder
        for k, v in geocoder._gazetteer.items():
            if query in k and len(results) < 25:
                if not any(r["name"].lower() == v[2].lower() for r in results):
                    results.append({"name": v[2], "lat": v[0], "lon": v[1], "type": v[3].replace("_", " ").title()})
    except Exception:
        pass

    # 4. OpenStreetMap Nominatim Live Geocoder for Buildings, Campuses, and Street Addresses
    if len(query) >= 3 and len(results) < 10:
        try:
            import httpx
            url = "https://nominatim.openstreetmap.org/search"
            headers = {"User-Agent": "WandarayaRoutingEngine/1.0 (admin@wandaraya.lk)"}
            params = {
                "q": f"{q.strip()}, Sri Lanka",
                "format": "json",
                "limit": 6,
                "countrycodes": "lk",
            }
            async with httpx.AsyncClient(timeout=3.5) as client:
                resp = await client.get(url, params=params, headers=headers)
                if resp.status_code == 200:
                    for item in resp.json():
                        raw_name = item.get("display_name", "")
                        parts = [p.strip() for p in raw_name.split(",")]
                        clean_title = parts[0]
                        sub_area = parts[1] if len(parts) > 1 else "Sri Lanka"
                        formatted_label = f"{clean_title} ({sub_area})"
                        lat = float(item["lat"])
                        lon = float(item["lon"])
                        fclass = item.get("type", "Building / Place").replace("_", " ").title()
                        if not any(clean_title.lower() in r["name"].lower() for r in results):
                            results.append({
                                "name": formatted_label,
                                "lat": lat,
                                "lon": lon,
                                "type": fclass,
                            })
        except Exception:
            pass

    return {"results": results[:15]}

@app.get("/api/health", tags=["Health"])
def health():
    return {
        "status": "healthy",
        "service": "WANDARAYA Component 2 Multimodal Engine",
        "docs": "/docs"
    }

if __name__ == "__main__":
    import asyncio
    if sys.platform == "win32" and hasattr(asyncio, "WindowsSelectorEventLoopPolicy"):
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    print("\n" + "=" * 70)
    print("  LAUNCHING WANDARAYA COMPONENT 2 SWAGGER UI SERVER")
    print("=" * 70)
    print("  [*] Swagger Documentation : http://127.0.0.1:8000/docs")
    print("  [*] ReDoc Documentation   : http://127.0.0.1:8000/redoc")
    print("=" * 70 + "\n")
    _workers = int(os.environ.get("UVICORN_WORKERS", "1"))
    if _workers > 1:
        uvicorn.run("scripts.run_swagger:app", host="0.0.0.0", port=8000, workers=_workers)
    else:
        uvicorn.run(app, host="0.0.0.0", port=8000)
