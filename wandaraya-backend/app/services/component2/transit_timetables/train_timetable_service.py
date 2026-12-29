"""
Sri Lanka Railway Timetable Integration Service
================================================
Fetches, parses, and persists public Sri Lanka train timetables from:
  https://induwara.lk/tools/sri-lanka-train-timetable
into PostgreSQL (`train_timetables`), enabling timetable-based departure lookups
and transfer waiting-time calculation without fabricating live GPS positions.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional, Tuple

import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import settings
from app.models.transport import TrainTimetable

logger = logging.getLogger(__name__)

INDUWARA_TIMETABLE_URL = "https://induwara.lk/tools/sri-lanka-train-timetable"


class _TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables: List[List[List[str]]] = []
        self._cur_table: Optional[List[List[str]]] = None
        self._cur_row: Optional[List[str]] = None
        self._cur_cell: Optional[List[str]] = None

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        if tag == "table":
            self._cur_table = []
        elif tag == "tr" and self._cur_table is not None:
            self._cur_row = []
        elif tag in ("td", "th") and self._cur_row is not None:
            self._cur_cell = []

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._cur_cell is not None and self._cur_row is not None:
            self._cur_row.append(" ".join("".join(self._cur_cell).split()))
            self._cur_cell = None
        elif tag == "tr" and self._cur_row is not None and self._cur_table is not None:
            if self._cur_row:
                self._cur_table.append(self._cur_row)
            self._cur_row = None
        elif tag == "table" and self._cur_table is not None:
            self.tables.append(self._cur_table)
            self._cur_table = None

    def handle_data(self, data: str) -> None:
        if self._cur_cell is not None:
            self._cur_cell.append(data)


def _split_train_label(label: str) -> Tuple[str, str]:
    m = re.match(r"^(\d{3,5})\s*(.+)$", label.strip())
    if m:
        return m.group(1), m.group(2).strip()
    return "0000", label.strip()


def _infer_inbound_origin(train_no: str, train_name: str, dest: str) -> str:
    if dest.lower() != "colombo fort":
        return "Colombo Fort"
    name_l = train_name.lower()
    if train_no in ("1002", "1046") or "kandy" in name_l or "senkadagala" in name_l:
        return "Kandy"
    if train_no in ("1016", "1006", "1036") or "podi menike" in name_l or "udarata" in name_l or "badulla" in name_l:
        return "Badulla"
    if train_no == "8057" or "ruhunu" in name_l:
        return "Matara"
    if train_no == "4018" or "yal devi" in name_l:
        return "Kankesanturai (KKS)"
    if train_no == "6302" or "chilaw" in name_l:
        return "Chilaw"
    return "Regional Station"


def _hhmm_to_minutes(hhmm: str) -> Optional[int]:
    m = re.match(r"^(\d{1,2}):(\d{2})", hhmm.strip())
    if not m:
        return None
    return int(m.group(1)) * 60 + int(m.group(2))


class TrainTimetableService:
    """Fetches, stores, and queries Sri Lanka Railways schedules from induwara.lk + PostgreSQL."""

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
                        "SELECT train_number, train_name, origin_station, destination_station, "
                        "departure_time, arrival_time, runs, source_url, fetched_at "
                        "FROM train_timetables ORDER BY departure_time ASC"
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
                    self._data_source = "POSTGRES_TRAIN_TIMETABLE"
        except Exception as exc:
            logger.debug(f"TrainTimetableService DB load skipped: {exc}")
        return list(self._cache)

    @staticmethod
    def parse_induwara_html(html: str) -> List[Dict[str, Any]]:
        parser = _TableParser()
        parser.feed(html)
        parsed: List[Dict[str, Any]] = []
        seen = set()

        for table in parser.tables:
            if not table or len(table) < 2:
                continue
            header = [h.lower() for h in table[0]]
            if header == ["departs", "train", "to", "arrives", "runs"]:
                for row in table[1:]:
                    if len(row) < 5:
                        continue
                    dep, tr_raw, dest, arr, runs = row[:5]
                    tr_no, tr_name = _split_train_label(tr_raw)
                    orig = _infer_inbound_origin(tr_no, tr_name, dest)
                    key = (tr_no, orig, dest, dep)
                    if key in seen:
                        continue
                    seen.add(key)
                    parsed.append(
                        {
                            "train_number": tr_no,
                            "train_name": tr_name,
                            "origin_station": orig,
                            "destination_station": dest,
                            "departure_time": dep,
                            "arrival_time": arr,
                            "runs": runs,
                            "source_url": INDUWARA_TIMETABLE_URL,
                        }
                    )
        return parsed

    def sync_from_induwara(self) -> Dict[str, Any]:
        """Fetches live schedule tables from induwara.lk and persists them into PostgreSQL."""
        resp = httpx.get(INDUWARA_TIMETABLE_URL, timeout=15.0, follow_redirects=True)
        resp.raise_for_status()
        records = self.parse_induwara_html(resp.text)
        if not records:
            return {"status": "EMPTY", "count": 0, "source_url": INDUWARA_TIMETABLE_URL}

        now = datetime.now(timezone.utc)
        saved_to_db = False
        try:
            eng = create_engine(settings.DATABASE_URL, connect_args={"connect_timeout": 3})
            TrainTimetable.__table__.create(bind=eng, checkfirst=True)
            with Session(eng) as db:
                db.execute(text("DELETE FROM train_timetables"))
                for rec in records:
                    db.add(TrainTimetable(**rec, fetched_at=now))
                db.commit()
                saved_to_db = True
        except Exception as exc:
            logger.warning(f"Could not persist train_timetables to DB: {exc}")

        self._cache = [{**r, "fetched_at": now.isoformat()} for r in records]
        self._data_source = "INDUWARA_LIVE_AND_POSTGRES" if saved_to_db else "INDUWARA_LIVE"
        return {
            "status": "SYNCED",
            "count": len(records),
            "saved_to_db": saved_to_db,
            "data_source": self._data_source,
            "source_url": INDUWARA_TIMETABLE_URL,
            "fetched_at": now.isoformat(),
        }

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
        after_min = _hhmm_to_minutes(after_time) if after_time else None

        results: List[Dict[str, Any]] = []
        for r in self._cache:
            if orig_q and orig_q not in str(r["origin_station"]).lower():
                continue
            if dest_q and dest_q not in str(r["destination_station"]).lower():
                continue
            dep_min = _hhmm_to_minutes(str(r["departure_time"]))
            if after_min is not None and dep_min is not None and dep_min < after_min:
                continue
            item = dict(r)
            if after_min is not None and dep_min is not None:
                item["wait_minutes"] = dep_min - after_min
            results.append(item)

        results.sort(key=lambda x: _hhmm_to_minutes(str(x["departure_time"])) or 9999)
        return results

    def compute_waiting_minutes(
        self,
        origin: str,
        destination: str,
        arrival_time_hhmm: str,
    ) -> Optional[Dict[str, Any]]:
        """Returns the next scheduled train and exact waiting time in minutes."""
        matches = self.get_schedules(origin=origin, destination=destination, after_time=arrival_time_hhmm)
        if not matches:
            return None
        nxt = matches[0]
        return {
            "next_train": f"{nxt['train_number']} {nxt['train_name']}",
            "departure_time": nxt["departure_time"],
            "arrival_time": nxt["arrival_time"],
            "wait_minutes": nxt.get("wait_minutes"),
            "runs": nxt["runs"],
            "source_url": nxt["source_url"],
        }


train_timetable_service = TrainTimetableService()
