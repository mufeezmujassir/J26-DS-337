"""Utility helpers for the Vibe-to-Destination Mapping module.

This module contains small, pure helpers used across the mapper. It has no
side effects beyond optional logging configuration.
"""

from __future__ import annotations

import logging
import math
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from .models import PPEProfile

import yaml

LOGGER = logging.getLogger(__name__)

MODULE_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = MODULE_DIR / "config.yaml"


def load_config(path: Optional[str] = None) -> Dict[str, Any]:
    """Load YAML configuration.

    Args:
        path: Optional path to a YAML config file. When omitted, loads the
            module's default `config.yaml`.

    Returns:
        Parsed configuration dictionary.

    Raises:
        FileNotFoundError: If the config file does not exist.
        ValueError: If the YAML content is not a mapping.
    """
    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    if not config_path.is_absolute():
        # Resolve relative paths against the module directory for portability.
        candidate = MODULE_DIR / config_path
        if candidate.exists():
            config_path = candidate
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}

    if not isinstance(data, dict):
        raise ValueError(f"Config must be a YAML mapping, got {type(data).__name__}")
    return data


def resolve_module_path(path_value: str, config_path: Optional[str] = None) -> Path:
    """Resolve a path from config relative to the config/module directory.

    Args:
        path_value: Path string from configuration.
        config_path: The config file path used, if any.

    Returns:
        Absolute resolved path.
    """
    raw = Path(path_value)
    if raw.is_absolute():
        return raw
    base = Path(config_path).resolve().parent if config_path else MODULE_DIR
    return (base / raw).resolve()


def clamp(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    """Clamp a numeric value to a closed interval.

    Args:
        value: Value to clamp.
        lower: Minimum allowed value.
        upper: Maximum allowed value.

    Returns:
        Clamped value.
    """
    return max(lower, min(upper, value))


def month_range(start: Optional[date], end: Optional[date]) -> List[int]:
    """Return the list of 1-based month numbers covered by a date range.

    The range is inclusive of the start and end months. If the range is missing
    or invalid, an empty list is returned. Months are returned in calendar order
    without duplicates.

    Args:
        start: Trip start date.
        end: Trip end date.

    Returns:
        List of month numbers (1=January ... 12=December).
    """
    if start is None or end is None:
        return []
    if end < start:
        return []

    months: List[int] = []
    year = start.year
    month = start.month
    # Guard against pathological ranges; trips longer than 24 months are capped.
    limit = 24
    steps = 0
    while True:
        if month not in months:
            months.append(month)
        if year == end.year and month == end.month:
            break
        month += 1
        if month == 13:
            month = 1
            year += 1
        steps += 1
        if steps >= limit:
            LOGGER.warning("month_range capped at %s months for %s..%s", limit, start, end)
            break
    return months


def month_day_weights(start: Optional[date], end: Optional[date]) -> Dict[int, int]:
    """Return trip-day weights per month for a date range.
    """
    if start is None or end is None:
        return {}
    if end < start:
        return {}

    weights: Dict[int, int] = {}
    current = start
    # Guard against pathological ranges; cap at 366 days.
    max_days = 366
    counted = 0
    while current <= end:
        weights[current.month] = weights.get(current.month, 0) + 1
        counted += 1
        if counted >= max_days:
            if current < end:
                LOGGER.warning("month_day_weights capped at %s days for %s..%s", max_days, start, end)
            break
        current += timedelta(days=1)
    return weights


def budget_to_tier(
    amount: Optional[float],
    currency: Optional[str],
    config: Dict[str, Any],
) -> Tuple[Optional[str], Optional[str]]:
    """Convert a per-person-per-day budget to a tier.
    """
    if amount is None:
        return None, None
    if amount < 0:
        return None, f"Budget amount {amount} is negative; budget tier not derived."

    currency_code = (currency or "").strip().upper()
    assumption: Optional[str] = None
    if not currency_code:
        currency_code = "USD"
        assumption = "Budget currency missing; assumed USD for tier derivation."

    rates = config.get("exchange_rates", {})
    lkr_per_usd = float(rates.get("LKR_per_USD", 300))
    tiers = config.get("budget_tiers_usd_per_day", {})
    budget_max = float(tiers.get("budget_max", 30))
    mid_max = float(tiers.get("mid_max", 80))

    if currency_code == "USD":
        usd_amount = float(amount)
    elif currency_code == "LKR":
        if lkr_per_usd <= 0:
            return "unknown", "Exchange rate missing/invalid; budget tier set to unknown."
        usd_amount = float(amount) / lkr_per_usd
        assumption = (
            assumption or
            f"Budget converted from LKR to USD using placeholder rate {lkr_per_usd} LKR/USD."
        )
    else:
        return "unknown", f"Unsupported budget currency '{currency_code}'; budget tier set to unknown (neutral)."

    if usd_amount <= budget_max:
        tier = "budget"
    elif usd_amount <= mid_max:
        tier = "mid"
    else:
        tier = "luxury"
    return tier, assumption


def cosine_similarity(vec_a: Dict[str, float], vec_b: Dict[str, float]) -> float:
    """Compute cosine similarity between two sparse tag vectors.
    """
    keys = set(vec_a) | set(vec_b)
    if not keys:
        return 0.0
    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for key in keys:
        a_val = float(vec_a.get(key, 0.0))
        b_val = float(vec_b.get(key, 0.0))
        dot += a_val * b_val
        norm_a += a_val * a_val
        norm_b += b_val * b_val
    if norm_a <= 0.0 or norm_b <= 0.0:
        return 0.0
    return dot / (math.sqrt(norm_a) * math.sqrt(norm_b))


def overlap_score(vec_a: Dict[str, float], vec_b: Dict[str, float]) -> float:
    """Compute weighted overlap between two non-negative tag vectors.
    """
    keys = set(vec_a) & set(vec_b)
    score = 0.0
    for key in keys:
        score += min(float(vec_a.get(key, 0.0)), float(vec_b.get(key, 0.0)))
    return score


def normalise_vector(values: Dict[str, float]) -> Dict[str, float]:
    """Normalise vector values to 0..1 by dividing by the maximum value.
    """
    if not values:
        return {}
    max_value = max(float(v) for v in values.values())
    if max_value <= 0:
        return {k: 0.0 for k in values}
    return {k: float(v) / max_value for k, v in values.items()}


def configure_logging(config: Dict[str, Any]) -> None:
    """Configure root logging from config when no handlers are present."""
    logging_config = config.get("logging", {})
    level_name = str(logging_config.get("level", "INFO")).upper()
    level = getattr(logging, level_name, logging.INFO)
    log_format = str(
        logging_config.get(
            "format",
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )
    )
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(level=level, format=log_format)
    else:
        root.setLevel(level)


def format_reason(text: str, max_words: int = 15) -> str:
    """Normalise a reason string to a short, single-line sentence fragment."""
    cleaned = " ".join(str(text).strip().split())
    if not cleaned:
        return ""
    words = cleaned.split(" ")
    if len(words) > max_words:
        cleaned = " ".join(words[:max_words]).rstrip(".,;:") + "..."
    return cleaned


def target_shortlist_size(duration_days: Optional[int], config: Dict[str, Any]) -> int:
    """Return the target primary shortlist size for a trip duration.

    This implements the shortlist sizing rule used by both ShortlistBuilder and
    stay-fit scoring:
      - days is None -> medium size
      - days <= shortlist_size.short_trip_days -> short size
      - days > shortlist_size.long_trip_days -> long size
      - otherwise -> medium size

    Args:
        duration_days: Trip duration in days, or None when unknown.
        config: Loaded configuration.

    Returns:
        Target primary shortlist size (integer >= 1).
    """
    shortlist_cfg = (config or {}).get("shortlist_size", {})
    short_trip_days = int(shortlist_cfg.get("short_trip_days", 3))
    short_trip_size = int(shortlist_cfg.get("short_trip_size", 3))
    medium_trip_size = int(shortlist_cfg.get("medium_trip_size", 5))
    long_trip_days = int(shortlist_cfg.get("long_trip_days", 7))
    long_trip_size = int(shortlist_cfg.get("long_trip_size", 7))

    if duration_days is None:
        return medium_trip_size
    days = int(duration_days)
    if days <= short_trip_days:
        return short_trip_size
    if days > long_trip_days:
        return long_trip_size
    return medium_trip_size


def is_colombo_like_departure(profile: "PPEProfile", config: Dict[str, Any]) -> bool:
    """Return whether travel distance can be treated as Colombo-based.

    Rules:
    - departure explicitly in filters.colombo_like_departure_points -> True
    - otherwise (missing or not Colombo-like) -> practical_fit.assume_colombo_arrival

    Args:
        profile: PPE profile containing departure_point.
        config: Loaded configuration.

    Returns:
        True when Colombo-based travel distance should be used.
    """
    filters_cfg = (config or {}).get("filters", {})
    practical_cfg = (config or {}).get("practical_fit", {})

    colombo_like = filters_cfg.get(
        "colombo_like_departure_points",
        [
            "colombo",
            "colombo airport",
            "cmb",
            "katunayake",
            "bandaranaike international airport",
            "negombo",
        ],
    )
    colombo_like_set = {str(p).strip().lower() for p in colombo_like if str(p).strip()}

    departure = str(getattr(profile, "departure_point", "") or "").strip().lower()
    if departure and departure in colombo_like_set:
        return True

    return bool(practical_cfg.get("assume_colombo_arrival", False))
