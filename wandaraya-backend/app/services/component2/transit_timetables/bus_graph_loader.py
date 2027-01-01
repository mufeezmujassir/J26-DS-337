import csv
import logging
import os
import re
from typing import Dict, List, Optional, Set, Tuple

from app.services.graph import Edge, GraphMode, MultimodalGraph, Node
from app.services.island_geocoder import geocoder
from app.services.road_distance_service import road_distance_service
from app.services.spatial import haversine_km
from app.services.component2.transit_timetables.fare_verifier import (
    NTC_NORMAL_TARIFF_EFFECTIVE_DATE,
    estimate_ntc_bus_fare,
)

logger = logging.getLogger(__name__)

# Verified Sinhala/Tamil OCR spelling aliases present in official NTC bus_fares_clean.csv
_SL_OCR_TOWN_ALIASES: Dict[str, str] = {
    "manarama": "manar",
    "manaram": "manar",
    "taleyimanarama": "talaimanar",
    "talaimanar": "talaimanar",
    "butala": "butala",
    "kalmune": "kalmunai",
    "hetan": "haton",
    "haetan": "haton",
    "ela": "ela",
    "embilipitiya": "embilipitiya",
    "aembilipitiya": "embilipitiya",
    "tisamaharama": "tisamaharama",
    "ratnapura": "ratnapura",
    "moneragala": "monaragala",
}

# Verified regional/rural towns already present in island_geocoder & NTC bus_fares_clean.csv
_VERIFIED_RURAL_REGIONAL_HUBS = (
    "ratnapura",
    "hatton",
    "buttala",
    "monaragala",
    "mannar",
    "talaimannar",
    "kalmunai",
    "tissamaharama",
    "embilipitiya",
    "ella",
    "nuwara eliya",
)


def _normalize_sl_ocr_name(raw_name: str) -> str:
    """
    Normalizes Romanized Sinhala/Tamil place spellings in official NTC bus fare tables
    (e.g., 'Kaegalla' -> 'kegale', 'Kilinochchi 155 Saethapum Kanuva' -> 'kilinochchi').
    """
    s = re.sub(r"\([^)]*\)", "", (raw_name or "").lower()).strip()
    s = re.sub(r"\b\d+\s*(sa?eth?apum\w*|senapum\w*|mile\w*|kanuwa|km)\b.*$", "", s).strip()
    s = re.sub(r"\b(bus stand|stand|junction|jn|bas naevathumpola|new town|town|city|y)\b\.?", "", s).strip()
    for pat, rep in (
        ("aae", "a"),
        ("ae", "e"),
        ("aa", "a"),
        ("ee", "e"),
        ("ii", "i"),
        ("oo", "o"),
        ("uu", "u"),
        ("v", "w"),
        ("th", "t"),
        ("dh", "d"),
        ("ph", "p"),
    ):
        s = s.replace(pat, rep)
    # Collapse doubled consonants from Sinhala transliteration OCR
    s = re.sub(r"([bcdfghjklmnpqrstwxz])\1+", r"\1", s)
    s = re.sub(r"[^a-z0-9\s-]", "", s).strip()
    return _SL_OCR_TOWN_ALIASES.get(s, s)


class BusGraphLoader:
    """
    Dynamically constructs Sri Lanka's all-island NTC bus transit network from
    `data/bus_data/bus_fares_clean.csv` (60,967 stage rows across 629+ routes),
    `road_distance_service` (`sri_lanka_island_wide_distances.csv`), and
    `island_geocoder` (6,234-place gazetteer) with zero hardcoded route lists.
    """

    def __init__(self, data_dir: Optional[str] = None) -> None:
        self.data_dir = data_dir or os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))), "data"
        )
        self._norm_gazetteer: Dict[str, Tuple[str, float, float]] = {}
        self._norm_major_hubs: Dict[str, Tuple[str, float, float]] = {}

    def _build_lookup_tables(self) -> None:
        if self._norm_gazetteer:
            return
        road_distance_service._ensure_loaded()
        for city, (lat, lon) in road_distance_service._hub_coords.items():
            nk = _normalize_sl_ocr_name(city)
            if nk and nk not in self._norm_major_hubs:
                self._norm_major_hubs[nk] = (city.title(), float(lat), float(lon))
        for k, (lat, lon, *_) in geocoder._gazetteer.items():
            nk = _normalize_sl_ocr_name(k)
            if nk and nk not in self._norm_gazetteer:
                self._norm_gazetteer[nk] = (k.title(), float(lat), float(lon))
        # Ensure verified rural regional hubs from island_geocoder are included for intermediate NTC stage linking
        for rhub in _VERIFIED_RURAL_REGIONAL_HUBS:
            nk = _normalize_sl_ocr_name(rhub)
            if nk and nk not in self._norm_major_hubs and nk in self._norm_gazetteer:
                self._norm_major_hubs[nk] = self._norm_gazetteer[nk]

    def _resolve_place(self, raw_name: str, major_only: bool = False) -> Tuple[Optional[float], Optional[float], Optional[str]]:
        if not raw_name:
            return None, None, None
        nk = _normalize_sl_ocr_name(raw_name)
        if not nk:
            return None, None, None

        table = self._norm_major_hubs if major_only else self._norm_gazetteer
        hit = table.get(nk)
        if not hit and nk.endswith(("a", "e", "o", "ya")):
            trimmed = nk[:-2] if nk.endswith("ya") else nk[:-1]
            hit = table.get(trimmed)
        if not hit and major_only and " " in nk:
            first_tok = nk.split()[0]
            if len(first_tok) >= 4:
                hit = table.get(first_tok)
        if hit:
            return hit[1], hit[2], hit[0]

        if not major_only:
            lat, lon, lbl = geocoder.resolve(raw_name, allow_network=False, fuzzy=False)
            if lat is not None and lon is not None:
                return float(lat), float(lon), lbl
        return None, None, None

    def load_into_graph(self, graph: MultimodalGraph) -> int:
        """
        Dynamically extracts verified NTC terminal corridors and consecutive major-city
        intermediate stage hops from `bus_fares_clean.csv` without static route tables.
        """
        bus_csv = os.path.join(self.data_dir, "bus_data", "bus_fares_clean.csv")
        if not os.path.exists(bus_csv):
            logger.warning(f"Bus fares CSV not found at {bus_csv}")
            return 0

        self._build_lookup_tables()
        routes_grouped: Dict[Tuple[str, str, str], List[Tuple[int, float, str, str]]] = {}

        try:
            with open(bus_csv, mode="r", encoding="utf-8", errors="ignore") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    note = str(row.get("Note") or "")
                    if "suspect" in note:
                        continue
                    r_no = str(row.get("Route No") or "").strip()
                    f_loc = str(row.get("From") or "").strip()
                    t_loc = str(row.get("To") or "").strip()
                    via = str(row.get("Via") or "").strip()
                    stop = str(row.get("Stop Name") or "").strip()
                    if not r_no or not f_loc or not t_loc or f_loc.lower() == t_loc.lower():
                        continue
                    try:
                        fare = float(row.get("Fare (LKR)") or 0.0)
                        stg = int(float(row.get("Stage No") or 0))
                    except (TypeError, ValueError):
                        continue
                    if fare <= 0.0 or fare > 2500.0:
                        continue
                    routes_grouped.setdefault((r_no, f_loc, t_loc), []).append((stg, fare, stop, via))
        except Exception as e:
            logger.error(f"Failed loading bus fares CSV: {e}", exc_info=True)
            return 0

        loaded_edges = 0
        seen_edge_keys: Set[Tuple[str, str, str]] = set()
        pair_edge_counts: Dict[Tuple[str, str], int] = {}

        def _add_bus_edge(
            lbl1: str, lat1: float, lon1: float,
            lbl2: str, lat2: float, lon2: float,
            fare_lkr: float, r_no: str, via: str,
            is_estimated_fallback: bool = False,
        ) -> bool:
            nonlocal loaded_edges
            if lbl1.lower() == lbl2.lower() or fare_lkr <= 0.0:
                return False
            d_hav = haversine_km(lat1, lon1, lat2, lon2)
            if d_hav < 4.0 or d_hav > 450.0:
                return False
            if d_hav > 40.0 and fare_lkr < (d_hav * 1.4):
                return False

            n1_id = f"bus_{lbl1.lower().replace(' ', '_')}"
            n2_id = f"bus_{lbl2.lower().replace(' ', '_')}"
            pair_id = (min(n1_id, n2_id), max(n1_id, n2_id))
            edge_key = (pair_id[0], pair_id[1], r_no)
            if edge_key in seen_edge_keys or pair_edge_counts.get(pair_id, 0) >= 2:
                return False

            road_info = road_distance_service.lookup_road_distance_and_time(
                lat1, lon1, lat2, lon2, start_name=lbl1, end_name=lbl2
            )
            road_dist = float(road_info["distance_km"])
            # Buses average ~78% of passenger car speed due to scheduled stage stops
            bus_time_min = round(float(road_info["duration_min"]) / 0.78, 1)

            graph.add_node(Node(n1_id, lat=lat1, lon=lon1, properties={"name": f"{lbl1} Bus Stand", "mode": "bus"}))
            graph.add_node(Node(n2_id, lat=lat2, lon=lon2, properties={"name": f"{lbl2} Bus Stand", "mode": "bus"}))

            edge = Edge(
                from_node=n1_id,
                to_node=n2_id,
                mode=GraphMode.BUS,
                directed=False,
                attributes={
                    "distance_km": round(road_dist, 2),
                    "travel_time_min": max(8.0, bus_time_min),
                    "cost_lkr": round(fare_lkr, 2),
                    "route_no": f"BUS {r_no}",
                    "via": via,
                    "waiting_time_min": 10.0,
                    "source_dataset": "bus_fares_clean",
                    "fare_status": "ESTIMATED_FALLBACK" if is_estimated_fallback else "VERIFIED_OFFICIAL_TABLE",
                    "fare_source": (
                        "NTC_STAGE_DISTANCE_FALLBACK_MODEL" if is_estimated_fallback else "NTC_BUS_FARES_CLEAN_CSV"
                    ),
                    "fare_effective_date": NTC_NORMAL_TARIFF_EFFECTIVE_DATE,
                    "is_estimated_fallback": bool(is_estimated_fallback),
                    "distance_source": road_info["source"],
                },
            )
            try:
                graph.add_edge(edge)
                seen_edge_keys.add(edge_key)
                pair_edge_counts[pair_id] = pair_edge_counts.get(pair_id, 0) + 1
                loaded_edges += 1
                return True
            except ValueError:
                return False

        # Pass 1: Extract major-hub terminal & intermediate consecutive highway segments
        for (r_no, fr, to), stage_rows in routes_grouped.items():
            stage_rows.sort(key=lambda x: (x[0], x[1]))
            via_str = stage_rows[0][3] if stage_rows else ""

            la1, lo1, lb1 = self._resolve_place(fr, major_only=False)
            la2, lo2, lb2 = self._resolve_place(to, major_only=False)
            max_fare = max(r[1] for r in stage_rows)

            if la1 is not None and la2 is not None and lb1 and lb2:
                _add_bus_edge(lb1, la1, lo1, lb2, la2, lo2, max_fare, r_no, via_str)

            # Build consecutive major-city stage segments along long routes
            chain: List[Tuple[float, str, float, float]] = []
            if la1 is not None and lb1:
                chain.append((0.0, lb1, la1, lo1))
            for _, f_val, stop_name, _ in stage_rows:
                sla, slo, slb = self._resolve_place(stop_name, major_only=True)
                if sla is not None and slb and (not chain or chain[-1][1].lower() != slb.lower()):
                    chain.append((f_val, slb, sla, slo))
            if la2 is not None and lb2 and (not chain or chain[-1][1].lower() != lb2.lower()):
                chain.append((max_fare, lb2, la2, lo2))

            for idx in range(len(chain) - 1):
                f_a, lb_a, la_a, lo_a = chain[idx]
                f_b, lb_b, la_b, lo_b = chain[idx + 1]
                if f_b > f_a:
                    seg_fare = max(35.0, round(f_b - f_a, 2))
                    is_fb = False
                else:
                    est = estimate_ntc_bus_fare(haversine_km(la_a, lo_a, la_b, lo_b), service_type="normal")
                    seg_fare = float(est["fare_lkr"] or 35.0)
                    is_fb = True
                _add_bus_edge(lb_a, la_a, lo_a, lb_b, la_b, lo_b, seg_fare, r_no, via_str, is_estimated_fallback=is_fb)

        logger.info(f"Dynamically loaded {loaded_edges} NTC bus edges from {len(routes_grouped)} CSV routes.")
        return loaded_edges


bus_graph_loader = BusGraphLoader()
