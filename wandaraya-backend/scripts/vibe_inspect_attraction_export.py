"""Read-only profiling of the raw attractions dataset.

The script never writes to committed data folders. It prints the profile and writes the same text to
scripts/output/attraction_profile.txt (which is gitignored). No phone numbers, emails, or image URLs
are printed.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Iterable

BACKEND_ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = BACKEND_ROOT / "data_raw" / "attractions.json"
OUT_PATH = BACKEND_ROOT / "scripts" / "output" / "attraction_profile.txt"

JSON_TEXT_FIELDS = (
    "activity_details_json",
    "vibe_tags_json",
    "experience_tags_json",
    "best_visit_months_json",
    "opening_hours_json",
    "enriched_descriptions_json",
)

NON_TOURIST_PATTERNS = (
    "bus stand",
    "bus stop",
    "bus depot",
    "travel agency",
    "junction",
    "bank",
)

URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?<!\d)(?:\+94|0)?\d{2,4}[- ]?\d{3,4}[- ]?\d{3,4}(?!\d)")


def is_filled(value: Any) -> bool:
    """Return True only for non-empty, meaningfully populated values."""
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict, tuple, set)):
        return bool(value)
    return True


def parse_json_text(value: Any, field: str, index: int, warnings: list[str]) -> Any:
    """Parse one JSON-stored-as-text field. Empty/malformed values count as not filled."""
    if not is_filled(value):
        return None
    if isinstance(value, (list, dict)):
        return value if is_filled(value) else None
    try:
        parsed = json.loads(str(value))
    except (TypeError, ValueError, json.JSONDecodeError) as exc:
        warnings.append(f"record {index}: malformed JSON in {field}: {exc}")
        return None
    return parsed if is_filled(parsed) else None


def sanitize(text: Any) -> str:
    """Remove URLs, emails, and phone-like sequences before printing."""
    value = "" if text is None else str(text)
    value = URL_RE.sub("[URL]", value)
    value = EMAIL_RE.sub("[EMAIL]", value)
    value = PHONE_RE.sub("[PHONE]", value)
    return value.replace("\r", " ").replace("\n", " ")


def fmt(value: Any) -> str:
    """Compact JSON formatting for examples."""
    if isinstance(value, str):
        return sanitize(value)
    return sanitize(json.dumps(value, ensure_ascii=False, separators=(",", ":")))


def count_and_percent(records: list[dict[str, Any]], field: str) -> tuple[int, str]:
    count = sum(1 for r in records if is_filled(r.get(field)))
    pct = (100.0 * count / len(records)) if records else 0.0
    return count, f"{pct:.1f}%"


def value_counts(values: Iterable[Any]) -> Counter[str]:
    return Counter(str(v).strip() for v in values if is_filled(v))


def top_counts(counter: Counter[str], limit: int | None = None) -> list[tuple[str, int]]:
    items = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))
    return items if limit is None else items[:limit]


def build_report(records: list[dict[str, Any]], warnings: list[str]) -> str:
    lines: list[str] = []

    def out(line: str = "") -> None:
        lines.append(line)

    out("=== RAW ATTRACTION PROFILE (READ-ONLY) ===")
    out(f"Source: {RAW_PATH}")
    out("WARNING: raw source data; not final evidence. Phone numbers/emails/image URLs are omitted.")
    out()
    out(f"Total records: {len(records)}")

    names = [str(r.get("name") or "").strip() for r in records]
    name_counts = Counter(n for n in names if n)
    duplicate_names = {n: c for n, c in name_counts.items() if c > 1}
    out(f"Duplicate names: {len(duplicate_names)} distinct names appear more than once")
    for name, count in top_counts(Counter(duplicate_names))[:10]:
        out(f"  {sanitize(name)}: {count}")

    triple_counts = Counter(
        (
            str(r.get("name") or "").strip(),
            r.get("latitude"),
            r.get("longitude"),
        )
        for r in records
    )
    duplicate_triples = {k: c for k, c in triple_counts.items() if c > 1}
    out(f"Duplicate (name, latitude, longitude): {len(duplicate_triples)} distinct triples appear more than once")
    for (name, lat, lon), count in top_counts(
        Counter({f"{k[0]} | {k[1]} | {k[2]}": c for k, c in duplicate_triples.items()})
    )[:10]:
        out(f"  {sanitize(name)}: {count}")

    out()
    out("=== FILLED-FIELD COUNTS ===")
    for field in (
        "price_level",
        "best_visit_months_json",
        "opening_hours_json",
        "poya_sensitivity",
        "latitude",
        "longitude",
        "description",
    ):
        count, pct = count_and_percent(records, field)
        out(f"{field}: {count}/{len(records)} ({pct})")

    out()
    out("=== DISTINCT VALUES ===")
    category_counter = value_counts(r.get("categories") for r in records)
    out(f"categories ({len(category_counter)} distinct):")
    for value, count in top_counts(category_counter):
        out(f"  {sanitize(value)}: {count}")

    activity_counter = Counter[str]()
    for r in records:
        raw = r.get("activities")
        if not is_filled(raw):
            continue
        for part in str(raw).split(" | "):
            part = part.strip()
            if part:
                activity_counter[part] += 1
    out(f"activities split on ' | ' ({len(activity_counter)} distinct):")
    for value, count in top_counts(activity_counter):
        out(f"  {sanitize(value)}: {count}")

    vibe_counter = Counter[str]()
    for r in records:
        parsed = r.get("_parsed", {}).get("vibe_tags_json")
        if isinstance(parsed, list):
            for v in parsed:
                if is_filled(v):
                    vibe_counter[str(v).strip()] += 1
        elif is_filled(parsed):
            vibe_counter[str(parsed).strip()] += 1
    out(f"vibe_tags_json values ({len(vibe_counter)} distinct):")
    for value, count in top_counts(vibe_counter):
        out(f"  {sanitize(value)}: {count}")

    out()
    out("=== RECORDS PER LOCATION (TOP 30) ===")
    district_counter = value_counts(r.get("district") for r in records)
    out(f"districts ({len(district_counter)} distinct):")
    for value, count in top_counts(district_counter, 30):
        out(f"  {sanitize(value)}: {count}")

    city_counter = value_counts(r.get("city") for r in records)
    out(f"cities ({len(city_counter)} distinct, top 30):")
    for value, count in top_counts(city_counter, 30):
        out(f"  {sanitize(value)}: {count}")

    out()
    out("=== DESCRIPTION LENGTHS ===")

    def desc_key(r: dict[str, Any]) -> int:
        return len(str(r.get("description") or ""))

    described = [r for r in records if is_filled(r.get("description"))]
    shortest = sorted(described, key=desc_key)[:10]
    longest = sorted(described, key=desc_key, reverse=True)[:10]
    out("10 shortest descriptions (first 120 chars):")
    for r in shortest:
        desc = sanitize(str(r.get("description") or ""))[:120]
        out(f"  {len(str(r.get('description') or ''))} chars | {sanitize(r.get('name'))}: {desc}")
    out("10 longest descriptions (first 120 chars):")
    for r in longest:
        desc = sanitize(str(r.get("description") or ""))[:120]
        out(f"  {len(str(r.get('description') or ''))} chars | {sanitize(r.get('name'))}: {desc}")

    out()
    out("=== NON-TOURIST LOOKING PLACES ===")
    non_tourist: list[tuple[str, str, str]] = []
    for r in records:
        name = str(r.get("name") or "")
        categories = str(r.get("categories") or "")
        haystack = f"{name} | {categories}".lower()
        matched = next((p for p in NON_TOURIST_PATTERNS if p in haystack), None)
        if matched:
            non_tourist.append((matched, name, categories))
    out(f"Matched records: {len(non_tourist)}")
    pattern_counts = Counter(m[0] for m in non_tourist)
    for pattern, count in top_counts(pattern_counts):
        out(f"  {pattern}: {count}")
    out("15 examples:")
    for pattern, name, categories in non_tourist[:15]:
        out(f"  [{pattern}] {sanitize(name)} | categories={sanitize(categories)}")

    out()
    out("=== BEST VISIT MONTHS JSON ===")
    month_values: list[Any] = []
    for r in records:
        parsed = r.get("_parsed", {}).get("best_visit_months_json")
        if parsed is not None:
            month_values.append(parsed)
    out(f"Records with best_visit_months_json: {len(month_values)}")
    if month_values:
        distinct = Counter(fmt(v) for v in month_values)
        out(f"Distinct values ({len(distinct)}):")
        for value, count in top_counts(distinct):
            out(f"  {value}: {count}")
        out("5 raw examples:")
        for value in month_values[:5]:
            out(f"  {fmt(value)}")
    else:
        out("No records have a filled best_visit_months_json value.")

    out()
    out("=== JSON PARSE WARNINGS ===")
    if warnings:
        for warning in warnings[:50]:
            out(f"  {sanitize(warning)}")
        if len(warnings) > 50:
            out(f"  ... and {len(warnings) - 50} more")
    else:
        out("  none")

    return "\n".join(lines) + "\n"


def read_strict_utf8_with_report(path: Path) -> str:
    """Read strict UTF-8 first; report decoding problems and fall back with replacement."""
    try:
        text = path.read_text(encoding="utf-8")
        print(f"strict_utf8=PASS {path}")
        return text
    except UnicodeDecodeError as exc:
        print(f"strict_utf8=FAIL {path}: {exc}")
        print("Falling back to errors='replace'; decoded characters may be corrupted.")
        return path.read_text(encoding="utf-8", errors="replace")


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raw = read_strict_utf8_with_report(RAW_PATH)
    records = json.loads(raw)
    if not isinstance(records, list):
        raise SystemExit("Expected attractions.json to contain a JSON list of records")

    warnings: list[str] = []
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            warnings.append(f"record {index}: not an object")
            continue
        parsed: dict[str, Any] = {}
        for field in JSON_TEXT_FIELDS:
            parsed[field] = parse_json_text(record.get(field), field, index, warnings)
        record["_parsed"] = parsed

    report = build_report(records, warnings)
    print(report, end="")
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(report, encoding="utf-8")
    print(f"Wrote: {OUT_PATH}")


if __name__ == "__main__":
    sys.exit(main())
