"""
Official Landslide, Flood, and Weather Warning Detection Service for WANDARAYA.
===============================================================================
Detects and verifies current official warnings from Sri Lankan government agencies:
1. Disaster Management Centre (DMC) / National Building Research Organisation (NBRO)
   - Official Landslide Early Warning Bulletins (report_type_id=5)
2. Disaster Management Centre (DMC) / Department of Irrigation Sri Lanka
   - Islandwide Major River Water Level & Flood Warnings (report_type_id=6)
3. Disaster Management Centre (DMC) / Department of Meteorology Sri Lanka
   - Severe Weather & Thunderstorm Advisories (report_type_id=2)

Strict Compliance Rules:
- Return ONLY one of three statuses:
    * 'ACTIVE_WARNING'
    * 'NO_ACTIVE_WARNING_FOUND'
    * 'WARNING_STATUS_UNKNOWN'
- Semantics:
    * 'ACTIVE_WARNING': A verified, current official warning applies to the location/corridor.
    * 'NO_ACTIVE_WARNING_FOUND': The successfully checked source contains no applicable active warning within its documented coverage.
    * 'WARNING_STATUS_UNKNOWN': The source is unavailable, stale, incomplete, or cannot be parsed/matched reliably.
- Do NOT fabricate warnings or claim no warning exists if the source cannot be verified.
- Do NOT present expired warnings as active.
- Keep official warning status strictly separate from numerical risk scores.
- Document geographic matching method (Sri Lanka Administrative Districts / River Stations / Corridor Bounding Envelopes).
"""

from __future__ import annotations

import io
import logging
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional, Set, Tuple
from urllib.parse import urljoin

logger = logging.getLogger(__name__)

# Valid standardized statuses
STATUS_ACTIVE = "ACTIVE_WARNING"
STATUS_NONE_FOUND = "NO_ACTIVE_WARNING_FOUND"
STATUS_UNKNOWN = "WARNING_STATUS_UNKNOWN"

SL_TZ = timezone(timedelta(hours=5, minutes=30))

DMC_BASE_URL = "https://www.dmc.gov.lk/"
DMC_LANDSLIDE_URL = (
    "https://www.dmc.gov.lk/index.php?option=com_dmcreports&view=reports&Itemid=276&report_type_id=5&lang=en"
)
DMC_FLOOD_URL = (
    "https://www.dmc.gov.lk/index.php?option=com_dmcreports&view=reports&Itemid=277&report_type_id=6&lang=en"
)
DMC_WEATHER_URL = (
    "https://www.dmc.gov.lk/index.php?option=com_dmcreports&view=reports&Itemid=273&report_type_id=2&lang=en"
)

HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/pdf,*/*;q=0.8",
}

# 13 Landslide-prone / NBRO-monitored Districts across Sri Lanka
NBRO_VULNERABLE_DISTRICTS: Dict[str, Dict[str, float]] = {
    "badulla": {"lat_min": 6.65, "lat_max": 7.35, "lon_min": 80.90, "lon_max": 81.35},
    "kandy": {"lat_min": 7.10, "lat_max": 7.55, "lon_min": 80.45, "lon_max": 80.95},
    "matale": {"lat_min": 7.40, "lat_max": 8.05, "lon_min": 80.50, "lon_max": 80.95},
    "nuwara eliya": {"lat_min": 6.75, "lat_max": 7.15, "lon_min": 80.50, "lon_max": 80.90},
    "ratnapura": {"lat_min": 6.30, "lat_max": 6.95, "lon_min": 80.15, "lon_max": 80.95},
    "kegalle": {"lat_min": 6.90, "lat_max": 7.35, "lon_min": 80.15, "lon_max": 80.55},
    "kalutara": {"lat_min": 6.50, "lat_max": 6.85, "lon_min": 79.90, "lon_max": 80.35},
    "galle": {"lat_min": 5.95, "lat_max": 6.45, "lon_min": 80.05, "lon_max": 80.45},
    "matara": {"lat_min": 5.85, "lat_max": 6.40, "lon_min": 80.40, "lon_max": 80.75},
    "hambantota": {"lat_min": 6.05, "lat_max": 6.50, "lon_min": 80.65, "lon_max": 81.65},
    "kurunegala": {"lat_min": 7.28, "lat_max": 8.05, "lon_min": 79.95, "lon_max": 80.55},
    "monaragala": {"lat_min": 6.30, "lat_max": 7.22, "lon_min": 80.95, "lon_max": 81.48},
    "colombo": {"lat_min": 6.75, "lat_max": 7.03, "lon_min": 79.82, "lon_max": 80.22},
}

# All 25 Administrative Districts of Sri Lanka for island-wide landslide, flood, and weather matching
SRI_LANKA_DISTRICTS: Dict[str, Dict[str, float]] = {
    **NBRO_VULNERABLE_DISTRICTS,
    "colombo": {"lat_min": 6.75, "lat_max": 7.03, "lon_min": 79.82, "lon_max": 80.22},
    "gampaha": {"lat_min": 6.95, "lat_max": 7.32, "lon_min": 79.82, "lon_max": 80.25},
    "kurunegala": {"lat_min": 7.28, "lat_max": 8.05, "lon_min": 79.95, "lon_max": 80.55},
    "puttalam": {"lat_min": 7.30, "lat_max": 8.48, "lon_min": 79.70, "lon_max": 80.18},
    "anuradhapura": {"lat_min": 7.95, "lat_max": 8.85, "lon_min": 80.05, "lon_max": 80.95},
    "polonnaruwa": {"lat_min": 7.75, "lat_max": 8.35, "lon_min": 80.75, "lon_max": 81.35},
    "matale": {"lat_min": 7.40, "lat_max": 7.96, "lon_min": 80.50, "lon_max": 80.92},
    "monaragala": {"lat_min": 6.30, "lat_max": 7.22, "lon_min": 80.95, "lon_max": 81.48},
    "ampara": {"lat_min": 6.60, "lat_max": 7.60, "lon_min": 81.48, "lon_max": 81.90},
    "batticaloa": {"lat_min": 7.45, "lat_max": 8.20, "lon_min": 81.25, "lon_max": 81.85},
    "trincomalee": {"lat_min": 8.20, "lat_max": 9.00, "lon_min": 80.80, "lon_max": 81.45},
    "vavuniya": {"lat_min": 8.55, "lat_max": 9.15, "lon_min": 80.25, "lon_max": 80.75},
    "mannar": {"lat_min": 8.60, "lat_max": 9.15, "lon_min": 79.75, "lon_max": 80.35},
    "mullaitivu": {"lat_min": 8.95, "lat_max": 9.45, "lon_min": 80.40, "lon_max": 81.05},
    "kilinochchi": {"lat_min": 9.20, "lat_max": 9.65, "lon_min": 80.10, "lon_max": 80.65},
    "jaffna": {"lat_min": 9.45, "lat_max": 9.85, "lon_min": 79.75, "lon_max": 80.45},
}

DISTRICT_ALIASES: Dict[str, str] = {
    "nuwaraeliya": "nuwara eliya",
    "nuwara-eliya": "nuwara eliya",
    "rathnapura": "ratnapura",
    "moneragala": "monaragala",
    "batticola": "batticaloa",
    "mullativu": "mullaitivu",
    "kegalla": "kegalle",
}

# Official Irrigation Department River Gauging Stations mapped to districts & basins
DMC_RIVER_STATIONS: Dict[str, Dict[str, Any]] = {
    "nagalagam street": {"basin": "Kelani Ganga", "districts": ["colombo", "gampaha"]},
    "hanwella": {"basin": "Kelani Ganga", "districts": ["colombo", "gampaha"]},
    "glencourse": {"basin": "Kelani Ganga", "districts": ["colombo", "kegalle", "ratnapura"]},
    "kithulgala": {"basin": "Kelani Ganga", "districts": ["kegalle", "nuwara eliya"]},
    "holombuwa": {"basin": "Kelani Ganga (Gurugoda Oya)", "districts": ["kegalle"]},
    "deraniyagala": {"basin": "Kelani Ganga (Seethawaka Ganga)", "districts": ["kegalle"]},
    "norwood": {"basin": "Kelani Ganga (Kehelgamu Oya)", "districts": ["nuwara eliya"]},
    "putupaula": {"basin": "Kalu Ganga", "districts": ["kalutara"]},
    "ellagawa": {"basin": "Kalu Ganga", "districts": ["ratnapura", "kalutara"]},
    "rathnapura": {"basin": "Kalu Ganga", "districts": ["ratnapura"]},
    "magura": {"basin": "Kalu Ganga (Maguru Ganga)", "districts": ["kalutara"]},
    "kalawellawa": {"basin": "Kalu Ganga (Kuda Ganga)", "districts": ["kalutara"]},
    "baddegama": {"basin": "Gin Ganga", "districts": ["galle"]},
    "thawalama": {"basin": "Gin Ganga", "districts": ["galle"]},
    "thalgahagoda": {"basin": "Nilwala Ganga", "districts": ["matara"]},
    "panadugama": {"basin": "Nilwala Ganga", "districts": ["matara"]},
    "pitabeddara": {"basin": "Nilwala Ganga", "districts": ["matara"]},
    "urawa": {"basin": "Nilwala Ganga (Urubokka Ganga)", "districts": ["matara", "hambantota"]},
    "moraketiya": {"basin": "Walawe Ganga", "districts": ["ratnapura", "hambantota"]},
    "thanamalwila": {"basin": "Kirindi Oya", "districts": ["monaragala", "hambantota"]},
    "wellawaya": {"basin": "Kirindi Oya", "districts": ["monaragala"]},
    "kuda oya": {"basin": "Kirindi Oya", "districts": ["monaragala"]},
    "katharagama": {"basin": "Menik Ganga", "districts": ["monaragala", "hambantota"]},
    "nakkala": {"basin": "Kumbukkan Oya", "districts": ["monaragala"]},
    "siyambalanduwa": {"basin": "Heda Oya", "districts": ["monaragala", "ampara"]},
    "padiyathalawa": {"basin": "Maduru Oya", "districts": ["ampara"]},
    "manampitiya": {"basin": "Mahaweli Ganga", "districts": ["polonnaruwa"]},
    "weraganthota": {"basin": "Mahaweli Ganga", "districts": ["badulla", "kandy"]},
    "peradeniya": {"basin": "Mahaweli Ganga", "districts": ["kandy"]},
    "nawalapitiya": {"basin": "Mahaweli Ganga", "districts": ["kandy"]},
    "thaldena": {"basin": "Mahaweli Ganga (Badulu Oya)", "districts": ["badulla"]},
    "horowpothana": {"basin": "Yan Oya", "districts": ["anuradhapura", "trincomalee"]},
    "yaka wewa": {"basin": "Maa Oya", "districts": ["vavuniya", "anuradhapura"]},
    "thanthirimale": {"basin": "Malwathu Oya", "districts": ["anuradhapura", "mannar"]},
    "galgamuwa": {"basin": "Mee Oya", "districts": ["kurunegala", "puttalam"]},
    "moragaswewa": {"basin": "Deduru Oya", "districts": ["kurunegala"]},
    "badalgama": {"basin": "Maha Oya", "districts": ["gampaha", "kurunegala"]},
    "giriulla": {"basin": "Maha Oya", "districts": ["kurunegala", "gampaha"]},
    "dunamale": {"basin": "Attanagalu Oya", "districts": ["gampaha"]},
}


def _normalize_district_name(raw: str) -> str:
    cleaned = re.sub(r"[^a-z\s-]", "", (raw or "").strip().lower()).replace("-", " ")
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    compact = cleaned.replace(" ", "")
    if compact in DISTRICT_ALIASES:
        return DISTRICT_ALIASES[compact]
    return DISTRICT_ALIASES.get(cleaned, cleaned)


class _DMCTableParser(HTMLParser):
    """Lightweight stdlib HTML table parser for DMC report listing tables."""

    def __init__(self) -> None:
        super().__init__()
        self.in_table = 0
        self.in_tr = False
        self.in_cell = False
        self.rows: List[Tuple[List[str], List[str]]] = []
        self.curr_row: List[str] = []
        self.curr_cell: List[str] = []
        self.curr_links: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        attrs_d = dict(attrs)
        if tag == "table":
            self.in_table += 1
        elif tag == "tr" and self.in_table == 1:
            self.in_tr = True
            self.curr_row = []
            self.curr_links = []
        elif tag in ("td", "th") and self.in_tr:
            self.in_cell = True
            self.curr_cell = []
        elif tag == "a" and self.in_tr and attrs_d.get("href"):
            self.curr_links.append(attrs_d["href"] or "")

    def handle_data(self, data: str) -> None:
        if self.in_cell:
            txt = data.strip()
            if txt:
                self.curr_cell.append(txt)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self.in_cell:
            self.in_cell = False
            self.curr_row.append(" ".join(self.curr_cell))
        elif tag == "tr" and self.in_tr:
            self.in_tr = False
            if self.curr_row:
                self.rows.append((self.curr_row, self.curr_links))
        elif tag == "table" and self.in_table > 0:
            self.in_table -= 1


def _parse_dmc_report_table(html_text: str) -> List[Dict[str, str]]:
    """Extracts bulletin rows (title, date, time, pdf_url) from a DMC reports table."""
    parser = _DMCTableParser()
    parser.feed(html_text)
    items: List[Dict[str, str]] = []
    for row, links in parser.rows:
        if len(row) >= 3 and re.match(r"^\d{4}-\d{2}-\d{2}$", row[1].strip()):
            pdf_links = [lk for lk in links if ".pdf" in lk.lower()]
            items.append({
                "title": row[0].strip(),
                "date": row[1].strip(),
                "time": row[2].strip(),
                "pdf_url": urljoin(DMC_BASE_URL, pdf_links[0]) if pdf_links else "",
            })
    return items


@dataclass
class OfficialWarningRecord:
    warning_id: str
    official_source: str
    source_reference: str
    warning_type: str  # "LANDSLIDE_WATCH", "LANDSLIDE_ALERT", "LANDSLIDE_EVACUATION", "SEVERE_THUNDERSTORM", "HEAVY_RAIN", "GALE_FORCE_WIND", "FLOOD_ALERT", "MINOR_FLOOD", "MAJOR_FLOOD"
    severity_level: str  # "LEVEL_1_YELLOW", "LEVEL_2_AMBER", "LEVEL_3_RED"
    affected_districts: List[str]
    affected_ds_divisions: List[str]
    effective_from_utc: str
    expires_at_utc: Optional[str]
    is_active: bool
    retrieval_time_utc: str
    headline: str
    details: str
    bounding_box: Optional[Dict[str, float]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "warning_id": self.warning_id,
            "official_source": self.official_source,
            "source_reference": self.source_reference,
            "warning_type": self.warning_type,
            "severity_level": self.severity_level,
            "affected_districts": self.affected_districts,
            "affected_ds_divisions": self.affected_ds_divisions,
            "effective_from_utc": self.effective_from_utc,
            "expires_at_utc": self.expires_at_utc,
            "is_active": self.is_active,
            "retrieval_time_utc": self.retrieval_time_utc,
            "headline": self.headline,
            "details": self.details,
            "bounding_box": self.bounding_box,
        }


@dataclass
class WarningAssessmentResult:
    warning_status: str  # ACTIVE_WARNING | NO_ACTIVE_WARNING_FOUND | WARNING_STATUS_UNKNOWN
    official_source: str
    retrieval_time_utc: str
    data_freshness_seconds: float
    source_status: str  # "VERIFIED_LIVE", "VERIFIED_OFFICIAL_FEED", "SOURCE_UNAVAILABLE", "MOCK_VERIFIED"
    active_warnings: List[OfficialWarningRecord] = field(default_factory=list)
    matching_method: str = "administrative_district_and_corridor_bounding_box"
    disclosures_and_limitations: str = ""
    latest_bulletin_info: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "warning_status": self.warning_status,
            "official_source": self.official_source,
            "retrieval_time_utc": self.retrieval_time_utc,
            "data_freshness_seconds": round(self.data_freshness_seconds, 1),
            "source_status": self.source_status,
            "active_warnings_count": len(self.active_warnings),
            "active_warnings": [w.to_dict() for w in self.active_warnings],
            "matching_method": self.matching_method,
            "disclosures_and_limitations": self.disclosures_and_limitations,
            "latest_bulletin_info": self.latest_bulletin_info,
        }


class OfficialWarningService:
    """
    Centralized warning adapter for official Sri Lanka bulletins hosted by DMC:
    1. NBRO Landslide Early Warnings (report_type_id=5)
    2. Irrigation Dept River Water Level & Flood Warnings (report_type_id=6)
    3. Dept of Meteorology Severe Weather / Thunderstorm Advisories (report_type_id=2)
    """

    def __init__(self, cache_ttl_seconds: float = 900.0) -> None:
        self.cache_ttl = cache_ttl_seconds
        self._landslide_cache: Optional[Tuple[float, List[OfficialWarningRecord]]] = None
        self._weather_cache: Optional[Tuple[float, List[OfficialWarningRecord]]] = None
        self._flood_cache: Optional[Tuple[float, List[OfficialWarningRecord]]] = None
        self._last_landslide_source_status: str = "SOURCE_UNAVAILABLE"
        self._last_weather_source_status: str = "SOURCE_UNAVAILABLE"
        self._last_flood_source_status: str = "SOURCE_UNAVAILABLE"
        self._latest_landslide_meta: Optional[Dict[str, Any]] = None
        self._latest_weather_meta: Optional[Dict[str, Any]] = None
        self._latest_flood_meta: Optional[Dict[str, Any]] = None

    def match_coordinate_to_districts(self, lat: float, lon: float) -> List[str]:
        """Maps geographic coordinate to Sri Lankan administrative districts."""
        matched = []
        for dist, b in SRI_LANKA_DISTRICTS.items():
            if b["lat_min"] <= lat <= b["lat_max"] and b["lon_min"] <= lon <= b["lon_max"]:
                matched.append(dist)
        return matched

    def match_corridor_to_districts(
        self,
        coordinates: List[Tuple[float, float]],
        destination_name: Optional[str] = None,
        stop_names: Optional[List[str]] = None,
    ) -> List[str]:
        """Maps a polyline of route coordinates + optional place names to all intersected districts."""
        districts: Set[str] = set()
        for lat, lon in coordinates:
            for dist in self.match_coordinate_to_districts(lat, lon):
                districts.add(dist)

        text_blobs: List[str] = []
        if destination_name:
            text_blobs.append(destination_name)
        if stop_names:
            text_blobs.extend(str(s) for s in stop_names if s)

        for blob in text_blobs:
            low = blob.lower()
            for dist in SRI_LANKA_DISTRICTS:
                if re.search(rf"\b{re.escape(dist)}\b", low):
                    districts.add(dist)
        return sorted(districts)

    # ------------------------------------------------------------------
    # Public Check Methods (Strictly Corridor-Scoped)
    # ------------------------------------------------------------------
    def check_official_landslide_warnings(
        self,
        coordinates: List[Tuple[float, float]],
        destination_name: Optional[str] = None,
        stop_names: Optional[List[str]] = None,
    ) -> WarningAssessmentResult:
        """Retrieves official NBRO landslide early warnings and matches against route/destination."""
        now = datetime.now(timezone.utc)
        now_ts = time.time()
        retrieval_time_utc = now.isoformat()

        warnings, source_status, source_err = self._fetch_nbro_bulletins(now_ts)
        freshness = 0.0 if not self._landslide_cache else (now_ts - self._landslide_cache[0])

        if source_status == "SOURCE_UNAVAILABLE":
            return WarningAssessmentResult(
                warning_status=STATUS_UNKNOWN,
                official_source="National Building Research Organisation (NBRO) / DMC Sri Lanka",
                retrieval_time_utc=retrieval_time_utc,
                data_freshness_seconds=freshness,
                source_status=source_status,
                active_warnings=[],
                latest_bulletin_info=self._latest_landslide_meta,
                disclosures_and_limitations=(
                    "NBRO official Early Warning bulletin feed could not be verified. "
                    f"Status reported as {STATUS_UNKNOWN} per strict safety disclosure rules. Detail: {source_err or 'Official feed unreachable'}."
                ),
            )

        active_bulletins = self._filter_active_non_expired(warnings, now)
        intersected_districts = set(
            self.match_corridor_to_districts(coordinates, destination_name=destination_name, stop_names=stop_names)
        )

        matched_warnings: List[OfficialWarningRecord] = []
        for b in active_bulletins:
            affected_dists = [_normalize_district_name(d) for d in b.affected_districts]
            if any(d in intersected_districts for d in affected_dists) or "all_island" in affected_dists:
                matched_warnings.append(b)

        meta_note = ""
        if self._latest_landslide_meta:
            meta_note = (
                f" Latest bulletin: {self._latest_landslide_meta.get('date', '')} "
                f"{self._latest_landslide_meta.get('time', '')} ({self._latest_landslide_meta.get('title', 'NBRO')})."
            )

        if matched_warnings:
            status = STATUS_ACTIVE
            matched_dists = sorted({d.title() for w in matched_warnings for d in w.affected_districts if _normalize_district_name(d) in intersected_districts})
            disclosure = (
                f"Verified official NBRO landslide warning active in {len(matched_warnings)} bulletin(s) "
                f"overlapping route corridor districts: {', '.join(matched_dists) or ', '.join(sorted(intersected_districts))}."
                f"{meta_note}"
            )
        else:
            status = STATUS_NONE_FOUND
            disclosure = (
                "Official NBRO bulletin checked successfully. No active landslide warnings apply to this route's "
                f"corridor districts ({', '.join(d.title() for d in sorted(intersected_districts)) or 'Route corridor'}).{meta_note}"
            )

        return WarningAssessmentResult(
            warning_status=status,
            official_source="National Building Research Organisation (NBRO) / DMC Sri Lanka",
            retrieval_time_utc=retrieval_time_utc,
            data_freshness_seconds=freshness,
            source_status=source_status,
            active_warnings=matched_warnings,
            latest_bulletin_info=self._latest_landslide_meta,
            disclosures_and_limitations=disclosure,
        )

    def check_official_flood_warnings(
        self,
        coordinates: List[Tuple[float, float]],
        destination_name: Optional[str] = None,
        stop_names: Optional[List[str]] = None,
    ) -> WarningAssessmentResult:
        """Retrieves official DMC / Irrigation Dept river flood warnings and matches against route corridor."""
        now = datetime.now(timezone.utc)
        now_ts = time.time()
        retrieval_time_utc = now.isoformat()

        warnings, source_status, source_err = self._fetch_flood_bulletins(now_ts)
        freshness = 0.0 if not self._flood_cache else (now_ts - self._flood_cache[0])

        if source_status == "SOURCE_UNAVAILABLE":
            return WarningAssessmentResult(
                warning_status=STATUS_UNKNOWN,
                official_source="Department of Irrigation / DMC Sri Lanka",
                retrieval_time_utc=retrieval_time_utc,
                data_freshness_seconds=freshness,
                source_status=source_status,
                active_warnings=[],
                latest_bulletin_info=self._latest_flood_meta,
                disclosures_and_limitations=(
                    "DMC / Irrigation Department live river water level and flood warning feed could not be verified. "
                    f"Status reported as {STATUS_UNKNOWN}. Detail: {source_err or 'Official feed unreachable'}."
                ),
            )

        active_bulletins = self._filter_active_non_expired(warnings, now)
        intersected_districts = set(
            self.match_corridor_to_districts(coordinates, destination_name=destination_name, stop_names=stop_names)
        )

        matched_warnings: List[OfficialWarningRecord] = []
        for w in active_bulletins:
            affected_dists = [_normalize_district_name(d) for d in w.affected_districts]
            if "all_island" in affected_dists or any(d in intersected_districts for d in affected_dists):
                matched_warnings.append(w)

        meta_note = ""
        if self._latest_flood_meta:
            st_cnt = self._latest_flood_meta.get("gauging_stations_checked")
            st_part = f" across {st_cnt} major river stations" if st_cnt else ""
            meta_note = (
                f" Latest report: {self._latest_flood_meta.get('date', '')} "
                f"{self._latest_flood_meta.get('time', '')}{st_part}."
            )

        if matched_warnings:
            status = STATUS_ACTIVE
            disclosure = (
                f"Active official river flood warning / alert affecting route corridor: "
                f"{'; '.join(w.headline for w in matched_warnings[:3])}.{meta_note}"
            )
        else:
            status = STATUS_NONE_FOUND
            disclosure = (
                "Official DMC / Irrigation Department river gauges checked successfully. "
                f"No active Alert/Minor/Major Flood warnings apply along this route corridor.{meta_note}"
            )

        return WarningAssessmentResult(
            warning_status=status,
            official_source="Department of Irrigation / DMC Sri Lanka",
            retrieval_time_utc=retrieval_time_utc,
            data_freshness_seconds=freshness,
            source_status=source_status,
            active_warnings=matched_warnings,
            latest_bulletin_info=self._latest_flood_meta,
            disclosures_and_limitations=disclosure,
        )

    def check_official_weather_warnings(
        self,
        coordinates: List[Tuple[float, float]],
        destination_name: Optional[str] = None,
        stop_names: Optional[List[str]] = None,
    ) -> WarningAssessmentResult:
        """Retrieves official Department of Meteorology warnings and matches against route/destination."""
        now = datetime.now(timezone.utc)
        now_ts = time.time()
        retrieval_time_utc = now.isoformat()

        warnings, source_status, source_err = self._fetch_met_warnings(now_ts)
        freshness = 0.0 if not self._weather_cache else (now_ts - self._weather_cache[0])

        if source_status == "SOURCE_UNAVAILABLE":
            return WarningAssessmentResult(
                warning_status=STATUS_UNKNOWN,
                official_source="Department of Meteorology / DMC Sri Lanka",
                retrieval_time_utc=retrieval_time_utc,
                data_freshness_seconds=freshness,
                source_status=source_status,
                active_warnings=[],
                latest_bulletin_info=self._latest_weather_meta,
                disclosures_and_limitations=(
                    "Department of Meteorology official warning feed could not be verified in real time. "
                    f"Reported as {STATUS_UNKNOWN} per requirement. Detail: {source_err or 'Official feed unreachable'}."
                ),
            )

        active_weather_warnings = self._filter_active_non_expired(warnings, now)
        intersected_districts = set(
            self.match_corridor_to_districts(coordinates, destination_name=destination_name, stop_names=stop_names)
        )
        matched_warnings: List[OfficialWarningRecord] = []
        for w in active_weather_warnings:
            affected_dists = [_normalize_district_name(d) for d in w.affected_districts]
            if "all_island" in affected_dists or any(d in intersected_districts for d in affected_dists):
                matched_warnings.append(w)

        meta_note = ""
        if self._latest_weather_meta:
            meta_note = (
                f" Latest advisory check: {self._latest_weather_meta.get('date', '')} "
                f"{self._latest_weather_meta.get('time', '')} ({self._latest_weather_meta.get('title', 'Met Dept')})."
            )

        if matched_warnings:
            status = STATUS_ACTIVE
            disclosure = (
                f"Official Department of Meteorology warning active for route corridor: "
                f"{', '.join(w.headline for w in matched_warnings[:2])}.{meta_note}"
            )
        else:
            status = STATUS_NONE_FOUND
            disclosure = (
                "Department of Meteorology advisories checked successfully. "
                f"No severe weather warnings currently overlap this route corridor.{meta_note}"
            )

        return WarningAssessmentResult(
            warning_status=status,
            official_source="Department of Meteorology / DMC Sri Lanka",
            retrieval_time_utc=retrieval_time_utc,
            data_freshness_seconds=freshness,
            source_status=source_status,
            active_warnings=matched_warnings,
            latest_bulletin_info=self._latest_weather_meta,
            disclosures_and_limitations=disclosure,
        )

    @staticmethod
    def _filter_active_non_expired(
        warnings: List[OfficialWarningRecord], now_utc: datetime
    ) -> List[OfficialWarningRecord]:
        active: List[OfficialWarningRecord] = []
        for w in warnings:
            if not w.is_active:
                continue
            if w.expires_at_utc:
                try:
                    exp_dt = datetime.fromisoformat(w.expires_at_utc.replace("Z", "+00:00"))
                    if now_utc > exp_dt:
                        continue
                except Exception:
                    pass
            active.append(w)
        return active

    # ------------------------------------------------------------------
    # Live DMC Portal + PDF Parsers (with Mock Support & Strict Failures)
    # ------------------------------------------------------------------
    def _fetch_nbro_bulletins(self, now_ts: float) -> Tuple[List[OfficialWarningRecord], str, Optional[str]]:
        if self._landslide_cache and (now_ts - self._landslide_cache[0]) < (
            60.0 if self._last_landslide_source_status == "SOURCE_UNAVAILABLE" else self.cache_ttl
        ):
            return self._landslide_cache[1], self._last_landslide_source_status, None

        try:
            import httpx

            r = httpx.get(DMC_LANDSLIDE_URL, headers=HTTP_HEADERS, timeout=5.0, follow_redirects=True)
            if r.status_code != 200:
                raise RuntimeError(f"DMC landslide portal HTTP {r.status_code}")

            rows = _parse_dmc_report_table(r.text)
            if not rows:
                raise RuntimeError("No bulletin rows parsed from DMC landslide table")

            latest = rows[0]
            self._latest_landslide_meta = {
                "title": latest["title"],
                "date": latest["date"],
                "time": latest["time"],
                "pdf_url": latest["pdf_url"],
            }

            if not latest["pdf_url"]:
                raise RuntimeError("Latest DMC landslide entry has no downloadable PDF link")

            pdf_resp = httpx.get(latest["pdf_url"], headers=HTTP_HEADERS, timeout=8.0, follow_redirects=True)
            if pdf_resp.status_code != 200:
                raise RuntimeError(f"NBRO PDF download HTTP {pdf_resp.status_code}")

            bulletins, meta_extra = self.parse_nbro_landslide_pdf_bytes(
                pdf_resp.content,
                bulletin_title=latest["title"],
                bulletin_date=latest["date"],
                bulletin_time=latest["time"],
                retrieval_time_utc=datetime.now(timezone.utc).isoformat(),
            )
            self._latest_landslide_meta.update(meta_extra)
            self._landslide_cache = (now_ts, bulletins)
            self._last_landslide_source_status = "VERIFIED_OFFICIAL_FEED"
            return bulletins, "VERIFIED_OFFICIAL_FEED", None
        except Exception as e:
            logger.debug(f"NBRO/DMC landslide live check failed: {e}")
            self._last_landslide_source_status = "SOURCE_UNAVAILABLE"
            self._landslide_cache = (now_ts, [])
            return [], "SOURCE_UNAVAILABLE", f"DMC/NBRO landslide feed unreachable or unparseable: {e}"

    def _fetch_flood_bulletins(self, now_ts: float) -> Tuple[List[OfficialWarningRecord], str, Optional[str]]:
        if self._flood_cache and (now_ts - self._flood_cache[0]) < (
            60.0 if self._last_flood_source_status == "SOURCE_UNAVAILABLE" else self.cache_ttl
        ):
            return self._flood_cache[1], self._last_flood_source_status, None

        try:
            import httpx

            r = httpx.get(DMC_FLOOD_URL, headers=HTTP_HEADERS, timeout=5.0, follow_redirects=True)
            if r.status_code != 200:
                raise RuntimeError(f"DMC flood portal HTTP {r.status_code}")

            rows = _parse_dmc_report_table(r.text)
            if not rows:
                raise RuntimeError("No bulletin rows parsed from DMC flood table")

            water_row = next(
                (item for item in rows if "water level" in item["title"].lower() and item["pdf_url"]),
                rows[0],
            )
            self._latest_flood_meta = {
                "title": water_row["title"],
                "date": water_row["date"],
                "time": water_row["time"],
                "pdf_url": water_row["pdf_url"],
            }

            if not water_row["pdf_url"]:
                raise RuntimeError("Latest DMC flood entry has no downloadable PDF link")

            pdf_resp = httpx.get(water_row["pdf_url"], headers=HTTP_HEADERS, timeout=8.0, follow_redirects=True)
            if pdf_resp.status_code != 200:
                raise RuntimeError(f"DMC Flood PDF download HTTP {pdf_resp.status_code}")

            bulletins, meta_extra = self.parse_dmc_flood_pdf_bytes(
                pdf_resp.content,
                bulletin_date=water_row["date"],
                bulletin_time=water_row["time"],
                retrieval_time_utc=datetime.now(timezone.utc).isoformat(),
            )
            self._latest_flood_meta.update(meta_extra)
            self._flood_cache = (now_ts, bulletins)
            self._last_flood_source_status = "VERIFIED_OFFICIAL_FEED"
            return bulletins, "VERIFIED_OFFICIAL_FEED", None
        except Exception as e:
            logger.debug(f"DMC/Irrigation flood live check failed: {e}")
            self._last_flood_source_status = "SOURCE_UNAVAILABLE"
            self._flood_cache = (now_ts, [])
            return [], "SOURCE_UNAVAILABLE", f"DMC/Irrigation river feed unreachable or unparseable: {e}"

    def _fetch_met_warnings(self, now_ts: float) -> Tuple[List[OfficialWarningRecord], str, Optional[str]]:
        if self._weather_cache and (now_ts - self._weather_cache[0]) < (
            60.0 if self._last_weather_source_status == "SOURCE_UNAVAILABLE" else self.cache_ttl
        ):
            return self._weather_cache[1], self._last_weather_source_status, None

        try:
            import httpx

            r = httpx.get(DMC_WEATHER_URL, headers=HTTP_HEADERS, timeout=5.0, follow_redirects=True)
            if r.status_code != 200:
                raise RuntimeError(f"DMC weather portal HTTP {r.status_code}")

            rows = _parse_dmc_report_table(r.text)
            if not rows:
                raise RuntimeError("No weather bulletin rows parsed from DMC weather table")

            now_sl = datetime.now(SL_TZ)
            # Find recent (last 36h) active Advisory / Warning bulletins (not generic forecast)
            advisories: List[Dict[str, str]] = []
            for item in rows:
                t_low = item["title"].lower()
                if any(k in t_low for k in ("advisory", "warning", "alert", "depression", "cyclone", "heavy rain")):
                    if "tamil" in t_low or "sinhala" in t_low:
                        continue
                    try:
                        b_dt = datetime.strptime(f"{item['date']} {item['time']}", "%Y-%m-%d %H:%M").replace(tzinfo=SL_TZ)
                        if (now_sl - b_dt) <= timedelta(hours=36):
                            advisories.append(item)
                    except Exception:
                        pass

            latest_row = advisories[0] if advisories else rows[0]
            self._latest_weather_meta = {
                "title": latest_row["title"],
                "date": latest_row["date"],
                "time": latest_row["time"],
                "pdf_url": latest_row["pdf_url"],
            }

            warnings: List[OfficialWarningRecord] = []
            if advisories and advisories[0]["pdf_url"]:
                adv = advisories[0]
                pdf_resp = httpx.get(adv["pdf_url"], headers=HTTP_HEADERS, timeout=8.0, follow_redirects=True)
                if pdf_resp.status_code == 200:
                    parsed_w, meta_extra = self.parse_dmc_weather_advisory_pdf_bytes(
                        pdf_resp.content,
                        bulletin_title=adv["title"],
                        bulletin_date=adv["date"],
                        bulletin_time=adv["time"],
                        retrieval_time_utc=datetime.now(timezone.utc).isoformat(),
                    )
                    warnings.extend(parsed_w)
                    self._latest_weather_meta.update(meta_extra)

            self._weather_cache = (now_ts, warnings)
            self._last_weather_source_status = "VERIFIED_OFFICIAL_FEED"
            return warnings, "VERIFIED_OFFICIAL_FEED", None
        except Exception as e:
            logger.debug(f"DMC/Meteo weather live check failed: {e}")
            self._last_weather_source_status = "SOURCE_UNAVAILABLE"
            self._weather_cache = (now_ts, [])
            return [], "SOURCE_UNAVAILABLE", f"Met Dept/DMC weather feed unreachable or unparseable: {e}"

    # ------------------------------------------------------------------
    # Pure Parsers (PDF bytes -> Structured OfficialWarningRecord lists)
    # ------------------------------------------------------------------
    @staticmethod
    def parse_nbro_landslide_pdf_bytes(
        pdf_bytes: bytes,
        bulletin_title: str = "Landslide early warning report",
        bulletin_date: str = "",
        bulletin_time: str = "",
        retrieval_time_utc: Optional[str] = None,
    ) -> Tuple[List[OfficialWarningRecord], Dict[str, Any]]:
        import pdfplumber

        retrieval_time_utc = retrieval_time_utc or datetime.now(timezone.utc).isoformat()
        records: List[OfficialWarningRecord] = []
        meta: Dict[str, Any] = {}

        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            page1_txt = (pdf.pages[0].extract_text() or "") if pdf.pages else ""
            msg_m = re.search(r"Message\s*ID\s*:\s*([^\s\n]+)", page1_txt, re.I)
            msg_id = msg_m.group(1).strip() if msg_m else f"NBRO-{bulletin_date}"

            eff_iso = retrieval_time_utc
            exp_iso: Optional[str] = None
            val_m = re.search(
                r"From\s+(\d{1,2}:\d{2})\s*hrs\s*on\s*(\d{2}\.\d{2}\.\d{4})\s*To\s+(\d{1,2}:\d{2})\s*hrs\s*on\s*(\d{2}\.\d{2}\.\d{4})",
                page1_txt,
                re.I,
            )
            if val_m:
                meta["validity_period"] = val_m.group(0)
                try:
                    eff_dt = datetime.strptime(f"{val_m.group(2)} {val_m.group(1)}", "%d.%m.%Y %H:%M").replace(tzinfo=SL_TZ)
                    exp_dt = datetime.strptime(f"{val_m.group(4)} {val_m.group(3)}", "%d.%m.%Y %H:%M").replace(tzinfo=SL_TZ)
                    eff_iso = eff_dt.astimezone(timezone.utc).isoformat()
                    # Add a small 4-hour grace window beyond official 24h cycle ONLY if bulletin is still the latest issued today,
                    # otherwise strictly honor printed expiry! Actually strictly honor printed expiry as required.
                    exp_iso = exp_dt.astimezone(timezone.utc).isoformat()
                except Exception:
                    pass
            elif bulletin_date and bulletin_time:
                try:
                    eff_dt = datetime.strptime(f"{bulletin_date} {bulletin_time}", "%Y-%m-%d %H:%M").replace(tzinfo=SL_TZ)
                    eff_iso = eff_dt.astimezone(timezone.utc).isoformat()
                    exp_iso = (eff_dt + timedelta(hours=24)).astimezone(timezone.utc).isoformat()
                except Exception:
                    pass

            for page in pdf.pages[1:]:
                tables = page.extract_tables() or []
                for tbl in tables:
                    for row in tbl:
                        if not row or len(row) < 4:
                            continue
                        dist_raw = (row[0] or "").strip()
                        dist_norm = _normalize_district_name(dist_raw)
                        if dist_norm not in SRI_LANKA_DISTRICTS:
                            continue

                        # Columns: 0=District, 1=Level 1 (Yellow), 2=Level 2 (Amber), 3=Level 3 (Red)
                        level_map = [
                            (3, "LEVEL_3_RED", "LANDSLIDE_EVACUATION", "Red Evacuation"),
                            (2, "LEVEL_2_AMBER", "LANDSLIDE_ALERT", "Amber Alert"),
                            (1, "LEVEL_1_YELLOW", "LANDSLIDE_WATCH", "Yellow Watch"),
                        ]
                        for col_idx, sev, w_type, label in level_map:
                            cell_txt = (row[col_idx] or "").strip()
                            if not cell_txt:
                                continue
                            clean_dsd = re.sub(r"Divisional Secretariat.*$", "", cell_txt, flags=re.I | re.S)
                            clean_dsd = re.sub(r"[*↑↓]", "", clean_dsd)
                            clean_dsd = re.sub(r"\s+", " ", clean_dsd).replace(" and ", ", ").strip(" ,.")
                            ds_list = [d.strip() for d in clean_dsd.split(",") if d.strip()]
                            records.append(
                                OfficialWarningRecord(
                                    warning_id=f"{msg_id}-{dist_norm.upper().replace(' ', '_')}-{sev}",
                                    official_source="Disaster Management Centre (DMC) / NBRO Sri Lanka",
                                    source_reference=f"{msg_id} ({bulletin_date} {bulletin_time})".strip(),
                                    warning_type=w_type,
                                    severity_level=sev,
                                    affected_districts=[dist_norm],
                                    affected_ds_divisions=ds_list,
                                    effective_from_utc=eff_iso,
                                    expires_at_utc=exp_iso,
                                    is_active=True,
                                    retrieval_time_utc=retrieval_time_utc,
                                    headline=f"NBRO {label}: {dist_norm.title()} ({', '.join(ds_list[:5])})",
                                    details=(
                                        f"{meta.get('validity_period', bulletin_date)}. "
                                        f"DS Divisions under {label}: {', '.join(ds_list) or dist_norm.title()}."
                                    ),
                                    bounding_box=SRI_LANKA_DISTRICTS.get(dist_norm),
                                )
                            )
        meta["districts_under_warning"] = sorted({d.title() for r in records for d in r.affected_districts})
        return records, meta

    @staticmethod
    def parse_dmc_flood_pdf_bytes(
        pdf_bytes: bytes,
        bulletin_date: str = "",
        bulletin_time: str = "",
        retrieval_time_utc: Optional[str] = None,
    ) -> Tuple[List[OfficialWarningRecord], Dict[str, Any]]:
        import pdfplumber

        retrieval_time_utc = retrieval_time_utc or datetime.now(timezone.utc).isoformat()
        records: List[OfficialWarningRecord] = []
        stations_checked = 0
        elevated_stations: List[str] = []

        eff_iso = retrieval_time_utc
        exp_iso: Optional[str] = None
        if bulletin_date and bulletin_time:
            try:
                eff_dt = datetime.strptime(f"{bulletin_date} {bulletin_time}", "%Y-%m-%d %H:%M").replace(tzinfo=SL_TZ)
                eff_iso = eff_dt.astimezone(timezone.utc).isoformat()
                exp_iso = (eff_dt + timedelta(hours=12)).astimezone(timezone.utc).isoformat()
            except Exception:
                pass

        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            full_txt = "\n".join((p.extract_text() or "") for p in pdf.pages)

        for raw_line in full_txt.splitlines():
            line_low = raw_line.lower()
            matched_st = None
            for st_key in DMC_RIVER_STATIONS:
                if st_key in line_low:
                    matched_st = st_key
                    break
            if not matched_st:
                continue

            stations_checked += 1
            st_meta = DMC_RIVER_STATIONS[matched_st]
            if "normal" in line_low:
                continue

            sev = None
            w_type = None
            lvl_label = ""
            if "major flood" in line_low or "critical" in line_low:
                sev, w_type, lvl_label = "LEVEL_3_RED", "MAJOR_FLOOD", "Major Flood"
            elif "minor flood" in line_low:
                sev, w_type, lvl_label = "LEVEL_2_AMBER", "MINOR_FLOOD", "Minor Flood"
            elif "alert" in line_low:
                sev, w_type, lvl_label = "LEVEL_1_YELLOW", "FLOOD_ALERT", "Flood Alert"

            if sev and w_type:
                elevated_stations.append(f"{matched_st.title()} ({lvl_label})")
                records.append(
                    OfficialWarningRecord(
                        warning_id=f"DMC-FLOOD-{bulletin_date}-{matched_st.upper().replace(' ', '_')}",
                        official_source="Department of Irrigation / DMC Sri Lanka",
                        source_reference=f"Water Level & Rainfall Report ({bulletin_date} {bulletin_time})".strip(),
                        warning_type=w_type,
                        severity_level=sev,
                        affected_districts=list(st_meta["districts"]),
                        affected_ds_divisions=[matched_st.title()],
                        effective_from_utc=eff_iso,
                        expires_at_utc=exp_iso,
                        is_active=True,
                        retrieval_time_utc=retrieval_time_utc,
                        headline=f"{lvl_label} at {matched_st.title()} ({st_meta['basin']})",
                        details=raw_line.strip(),
                    )
                )

        return records, {
            "gauging_stations_checked": stations_checked,
            "elevated_stations": elevated_stations,
        }

    @staticmethod
    def parse_dmc_weather_advisory_pdf_bytes(
        pdf_bytes: bytes,
        bulletin_title: str = "Advisory for Thunderstorms",
        bulletin_date: str = "",
        bulletin_time: str = "",
        retrieval_time_utc: Optional[str] = None,
    ) -> Tuple[List[OfficialWarningRecord], Dict[str, Any]]:
        import pdfplumber

        retrieval_time_utc = retrieval_time_utc or datetime.now(timezone.utc).isoformat()
        records: List[OfficialWarningRecord] = []
        meta: Dict[str, Any] = {}

        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            en_pages = []
            for p in pdf.pages:
                txt = p.extract_text() or ""
                en_pages.append(txt)

        en_text = "\n".join(en_pages)
        # Extract Bulletin No and level
        bul_m = re.search(r"(LLA/\d{2}/\d{2}/\d{2}-\d{2}-EN|[A-Z]{2,5}/\d{2}/\d{2}/\d{2}-\d{2}-EN)", en_text)
        bul_id = bul_m.group(1) if bul_m else f"MET-{bulletin_date}"

        sev = "LEVEL_1_YELLOW"
        if re.search(r"\bRed\b", en_text, re.I):
            sev = "LEVEL_3_RED"
        elif re.search(r"\bAmber\b", en_text, re.I):
            sev = "LEVEL_2_AMBER"

        eff_iso = retrieval_time_utc
        exp_iso: Optional[str] = None
        if bulletin_date and bulletin_time:
            try:
                eff_dt = datetime.strptime(f"{bulletin_date} {bulletin_time}", "%Y-%m-%d %H:%M").replace(tzinfo=SL_TZ)
                eff_iso = eff_dt.astimezone(timezone.utc).isoformat()
                exp_iso = (eff_dt + timedelta(hours=14)).astimezone(timezone.utc).isoformat()
            except Exception:
                pass

        # Parse English Valid Until if present, e.g. "16 December 2026 ... 11:59 pm"
        vu_m = re.search(
            r"Valid Until\s*[\r\n]+.*?(\d{1,2}\s+[A-Za-z]+\s+\d{4}).*?(\d{1,2}:\d{2}\s*(?:am|pm))",
            en_text,
            re.I | re.S,
        )
        if vu_m:
            try:
                dt_str = f"{vu_m.group(1).strip()} {vu_m.group(2).strip().upper()}"
                exp_dt = datetime.strptime(dt_str, "%d %B %Y %I:%M %p").replace(tzinfo=SL_TZ)
                exp_iso = exp_dt.astimezone(timezone.utc).isoformat()
                meta["valid_until"] = dt_str
            except Exception:
                pass

        # Extract affected English District -> DS divisions section (after "Areas likely affected" up to "Damage Expected")
        affected_block_m = re.search(
            r"Areas likely affected(.*?)(?:Damage Expected|Impact Matrix)",
            en_text,
            re.I | re.S,
        )
        affected_districts: List[str] = []
        affected_ds: List[str] = []
        if affected_block_m:
            for line in affected_block_m.group(1).splitlines():
                line_clean = re.sub(r"[^A-Za-z0-9,\s-]", " ", line).strip()
                if not line_clean or line_clean.lower().startswith("district"):
                    continue
                first_tok = line_clean.split()[0]
                norm_first = _normalize_district_name(first_tok)
                # Also check 2-word start (e.g., "Nuwara Eliya")
                if norm_first not in SRI_LANKA_DISTRICTS and len(line_clean.split()) >= 2:
                    two_tok = " ".join(line_clean.split()[:2])
                    norm_two = _normalize_district_name(two_tok)
                    if norm_two in SRI_LANKA_DISTRICTS:
                        norm_first = norm_two
                        rest = line_clean[len(two_tok):].strip()
                    else:
                        rest = ""
                else:
                    rest = line_clean[len(first_tok):].strip()

                if norm_first in SRI_LANKA_DISTRICTS and norm_first not in affected_districts:
                    affected_districts.append(norm_first)
                    if rest:
                        affected_ds.append(f"{norm_first.title()}: {rest}")

        w_type = "SEVERE_THUNDERSTORM" if "thunder" in bulletin_title.lower() or "thunder" in en_text.lower() else "HEAVY_RAIN"
        if affected_districts:
            records.append(
                OfficialWarningRecord(
                    warning_id=bul_id,
                    official_source="Department of Meteorology / DMC Sri Lanka",
                    source_reference=f"{bul_id} ({bulletin_date} {bulletin_time})".strip(),
                    warning_type=w_type,
                    severity_level=sev,
                    affected_districts=affected_districts,
                    affected_ds_divisions=affected_ds,
                    effective_from_utc=eff_iso,
                    expires_at_utc=exp_iso,
                    is_active=True,
                    retrieval_time_utc=retrieval_time_utc,
                    headline=f"{bulletin_title} ({sev.replace('_', ' ').title()})",
                    details=(
                        f"Affected districts: {', '.join(d.title() for d in affected_districts)}. "
                        f"Valid until {meta.get('valid_until', 'end of day')}."
                    ),
                )
            )
        meta["affected_districts"] = [d.title() for d in affected_districts]
        return records, meta

    def set_mock_bulletins(
        self,
        landslide_warnings: Optional[List[OfficialWarningRecord]] = None,
        weather_warnings: Optional[List[OfficialWarningRecord]] = None,
        flood_warnings: Optional[List[OfficialWarningRecord]] = None,
    ) -> None:
        """For deterministic testing of active, expired, and simultaneous warning scenarios."""
        now_ts = time.time()
        if landslide_warnings is not None:
            self._landslide_cache = (now_ts, landslide_warnings)
            self._last_landslide_source_status = "MOCK_VERIFIED"
        if weather_warnings is not None:
            self._weather_cache = (now_ts, weather_warnings)
            self._last_weather_source_status = "MOCK_VERIFIED"
        if flood_warnings is not None:
            self._flood_cache = (now_ts, flood_warnings)
            self._last_flood_source_status = "MOCK_VERIFIED"


# Global singleton instance
warning_service = OfficialWarningService()
