"""
Sri Lanka Metro Bus Timetable & Fare Integration Service
======================================================
Integrates public schedules and fares from https://metrobus.lk/ (Colombo Fort,
Makumbura, Kadawatha corridors) into PostgreSQL (`metro_bus_schedules`) and
Component 2 routing/waiting-time estimation.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import settings
from app.models.transport import MetroBusSchedule

logger = logging.getLogger(__name__)

METROBUS_TIMETABLE_URL = "https://metrobus.lk/timetable.php"
METROBUS_FARES_URL = "https://metrobus.lk/fares.php"

DEFAULT_METRO_CORRIDORS: List[Tuple[str, str]] = [
    ("Colombo Fort", "Makumbura"),
    ("Makumbura", "Colombo Fort"),
    ("Makumbura", "Kadawatha"),
    ("Kadawatha", "Makumbura"),
    ("Colombo Fort", "Kadawatha"),
    ("Kadawatha", "Colombo Fort"),
]


class _MetroTableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables: List[List[List[str]]] = []
        self._t: Optional[List[List[str]]] = None
        self._r: Optional[List[str]] = None
        self._c: Optional[List[str]] = None

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        if tag == "table":
            self._t = []
        elif tag == "tr" and self._t is not None:
            self._r = []
        elif tag in ("td", "th") and self._r is not None:
            self._c = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._c is not None and self._r is not None:
            self._r.append(" ".join("".join(self._c).split()))
            self._c = None
        elif tag == "tr" and self._r is not None and self._t is not None:
            if self._r:
                self._t.append(self._r)
            self._r = None
        elif tag == "table" and self._t is not None:
            self.tables.append(self._t)
            self._t = None

    def handle_data(self, data: str) -> None:
        if self._c is not None:
            self._c.append(data)


def _hhmm_to_min(hhmm: str) -> Optional[int]:
    m = re.match(r"^(\d{1,2}):(\d{2})", hhmm.strip())
    if not m:
        return None
    return int(m.group(1)) * 60 + int(m.group(2))


def _parse_lkr(fare_text: str) -> Optional[float]:
    m = re.search(r"(\d+(?:\.\d+)?)", str(fare_text).replace(",", ""))
    return float(m.group(1)) if m else None


class MetroBusService:
    """Fetches, stores, and queries Metro Bus schedules and fares from metrobus.lk + PostgreSQL."""

    def __init__(self) -> None:
        self._cache: List[Dict[str, Any]] = []
        self._data_source: str = "UNLOADED"
        self.load_from_db()

    def load_from_db(self) -> List[Dict[str, Any]]:
        try:
            eng = create_engine(settings.DATABASE_URL, connect_args={"connect_timeout": 1})
            with eng.connect() as conn:
                rows = conn.execute(
                    text(
                        "SELECT route_number, route_name, starting_stop, origin_stop, destination_stop, "
                        "starting_time, departure_time, arrival_time, travel_time_text, fare_lkr, "
                        "source_url, fetched_at FROM metro_bus_schedules ORDER BY departure_time ASC"
                    )
                ).mappings().all()
                if rows:
                    self._cache = [
                        {
                            **dict(r),
                            "fetched_at": r["fetched_at"].isoformat() if r.get("fetched_at") else None,
                        }
                        for r in rows
                    ]
                    self._data_source = "POSTGRES_METRO_BUS_TIMETABLE"
        except Exception as exc:
            logger.debug(f"MetroBusService DB load skipped: {exc}")
        return list(self._cache)

    @staticmethod
    def parse_timetable_html(html: str, origin: str, destination: str) -> List[Dict[str, Any]]:
        parser = _MetroTableParser()
        parser.feed(html)
        records: List[Dict[str, Any]] = []
        for table in parser.tables:
            if len(table) < 2:
                continue
            header = table[0]
            if len(header) < 7:
                continue
            starting_stop = header[0]
            for row in table[1:]:
                if len(row) < 7:
                    continue
                st_time, dep_time, arr_time, dur_txt, fare_txt, route_no, route_name = row[:7]
                records.append(
                    {
                        "route_number": route_no,
                        "route_name": route_name,
                        "starting_stop": starting_stop,
                        "origin_stop": origin,
                        "destination_stop": destination,
                        "starting_time": st_time,
                        "departure_time": dep_time,
                        "arrival_time": arr_time,
                        "travel_time_text": dur_txt,
                        "fare_lkr": _parse_lkr(fare_txt),
                        "source_url": f"{METROBUS_TIMETABLE_URL}?origin={quote(origin)}&destination={quote(destination)}",
                    }
                )
        return records

    def sync_corridors(self, corridors: Optional[List[Tuple[str, str]]] = None) -> Dict[str, Any]:
        """Fetches live timetables from metrobus.lk for key corridors and persists them into PostgreSQL."""
        targets = corridors or DEFAULT_METRO_CORRIDORS
        all_records: List[Dict[str, Any]] = []
        seen = set()
        for orig, dest in targets:
            try:
                url = f"{METROBUS_TIMETABLE_URL}?origin={quote(orig)}&destination={quote(dest)}"
                resp = httpx.get(url, timeout=12.0, follow_redirects=True)
                if resp.status_code == 200:
                    rows = self.parse_timetable_html(resp.text, orig, dest)
                    for r in rows:
                        key = (r["route_number"], r["origin_stop"], r["destination_stop"], r["departure_time"])
                        if key not in seen:
                            seen.add(key)
                            all_records.append(r)
            except Exception as exc:
                logger.warning(f"MetroBus sync error for {orig} -> {dest}: {exc}")

        if not all_records:
            return {"status": "EMPTY", "count": 0}

        now = datetime.now(timezone.utc)
        saved_to_db = False
        try:
            eng = create_engine(settings.DATABASE_URL, connect_args={"connect_timeout": 3})
            MetroBusSchedule.__table__.create(bind=eng, checkfirst=True)
            with Session(eng) as db:
                db.execute(text("DELETE FROM metro_bus_schedules"))
                for rec in all_records:
                    db.add(MetroBusSchedule(**rec, fetched_at=now))
                db.commit()
                saved_to_db = True
        except Exception as exc:
            logger.warning(f"Could not persist metro_bus_schedules to DB: {exc}")

        self._cache = [{**r, "fetched_at": now.isoformat()} for r in all_records]
        self._data_source = "METROBUS_LIVE_AND_POSTGRES" if saved_to_db else "METROBUS_LIVE"
        return {
            "status": "SYNCED",
            "count": len(all_records),
            "saved_to_db": saved_to_db,
            "data_source": self._data_source,
            "fetched_at": now.isoformat(),
        }

    def get_live_fare(self, origin: str, destination: str) -> Dict[str, Any]:
        """Queries metrobus.lk fares.php JSON API directly, falling back to cached DB schedules."""
        try:
            url = f"{METROBUS_FARES_URL}?action=results&origin={quote(origin)}&destination={quote(destination)}"
            resp = httpx.get(url, timeout=8.0, follow_redirects=True)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list) and data:
                    fares = [
                        {
                            "route_no": d.get("routeNo"),
                            "route": d.get("route"),
                            "fare_lkr": _parse_lkr(d.get("fare", "")),
                        }
                        for d in data
                        if _parse_lkr(d.get("fare", "")) is not None
                    ]
                    if fares:
                        return {
                            "status": "VERIFIED",
                            "source": "METROBUS_LIVE_FARES_API",
                            "origin": origin,
                            "destination": destination,
                            "fares": fares,
                        }
        except Exception as exc:
            logger.debug(f"MetroBus live fare lookup failed: {exc}")

        cached = self.get_schedules(origin=origin, destination=destination)
        if cached and cached[0].get("fare_lkr") is not None:
            return {
                "status": "VERIFIED",
                "source": self._data_source,
                "origin": origin,
                "destination": destination,
                "fares": [{"route_no": cached[0]["route_number"], "route": cached[0]["route_name"], "fare_lkr": cached[0]["fare_lkr"]}],
            }
        return {"status": "NOT_FOUND", "origin": origin, "destination": destination, "fares": []}

    def get_schedules(
        self,
        origin: Optional[str] = None,
        destination: Optional[str] = None,
        after_time: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if not self._cache:
            self.load_from_db()
        orig_q = origin.strip().lower() if origin else None
        dest_q = destination.strip().lower() if destination else None
        after_min = _hhmm_to_min(after_time) if after_time else None

        results: List[Dict[str, Any]] = []
        for r in self._cache:
            if orig_q and orig_q not in str(r["origin_stop"]).lower():
                continue
            if dest_q and dest_q not in str(r["destination_stop"]).lower():
                continue
            dep_min = _hhmm_to_min(str(r["departure_time"]))
            if after_min is not None and dep_min is not None and dep_min < after_min:
                continue
            item = dict(r)
            if after_min is not None and dep_min is not None:
                item["wait_minutes"] = dep_min - after_min
            results.append(item)
        results.sort(key=lambda x: _hhmm_to_min(str(x["departure_time"])) or 9999)
        return results

    def compute_waiting_minutes(
        self,
        origin: str,
        destination: str,
        arrival_time_hhmm: str,
    ) -> Optional[Dict[str, Any]]:
        matches = self.get_schedules(origin=origin, destination=destination, after_time=arrival_time_hhmm)
        if not matches:
            return None
        nxt = matches[0]
        return {
            "next_bus": f"{nxt['route_number']} {nxt['route_name']}",
            "departure_time": nxt["departure_time"],
            "arrival_time": nxt["arrival_time"],
            "wait_minutes": nxt.get("wait_minutes"),
            "fare_lkr": nxt.get("fare_lkr"),
            "source_url": nxt["source_url"],
        }


metro_bus_service = MetroBusService()
