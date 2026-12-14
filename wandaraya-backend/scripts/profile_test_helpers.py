"""Seeded random valid PPEProfile generator for property tests (dev-only)."""

from __future__ import annotations

import random
from datetime import date, timedelta
from typing import List

from app.onboarding.vibe_destination_mapping.models import PPEProfile
from app.onboarding.vibe_destination_mapping.tags import ALLOWED_TAGS


TRIP_TYPES = ["honeymoon", "friends", "family", "solo", "cultural", "pilgrimage"]
VIBES = ["relaxed", "active", "adventurous", "mixed", "cultural"]
BUDGET_TIERS = ["budget", "mid", "luxury", "unknown", None]
DEPARTURES = ["Colombo", "Negombo", "Kandy", None, "colombo airport"]
CURRENCIES = ["USD", "LKR", "EUR"]
KNOWN_AREA_IDS = [
    "ella", "sigiriya", "kandy", "galle", "mirissa", "yala", "nuwara_eliya",
    "anuradhapura", "polonnaruwa", "trincomalee", "arugam_bay", "bentota",
    "hikkaduwa", "unawatuna", "jaffna", "pasikudah", "tangalle", "weligama",
    "negombo", "sinharaja",
]


def random_valid_ppe_profile(rng: random.Random, idx: int = 0) -> PPEProfile:
    trip_type = rng.choice(TRIP_TYPES)
    vibe = rng.choice(VIBES)
    group_size = rng.randint(1, 8)
    has_children = rng.choice([False, False, True])
    has_elderly = rng.choice([False, False, True])

    # Dates / duration (valid combinations)
    use_dates = rng.random() < 0.7
    start = None
    end = None
    duration = None
    if use_dates:
        start_dt = date(2026, 1, 1) + timedelta(days=rng.randint(0, 364))
        duration = rng.randint(1, 14)
        end_dt = start_dt + timedelta(days=duration - 1)
        start = start_dt.isoformat()
        end = end_dt.isoformat()
        # Sometimes omit end or duration but keep valid
        mode = rng.choice(["all", "start_end", "start_duration", "duration_only"])
        if mode == "start_end":
            duration = None
        elif mode == "start_duration":
            end = None
        elif mode == "duration_only":
            start = None
            end = None
    else:
        if rng.random() < 0.7:
            duration = rng.randint(1, 14)

    budget_tier = rng.choice(BUDGET_TIERS)
    budget_amount = None
    budget_currency = "USD"
    if rng.random() < 0.6:
        budget_amount = float(rng.choice([15, 25, 40, 60, 90, 150, 250]))
        budget_currency = rng.choice(CURRENCIES)

    avoid_tags = []
    if rng.random() < 0.25:
        avoid_tags = rng.sample(ALLOWED_TAGS, k=rng.randint(1, 2))

    exclude_areas = []
    if rng.random() < 0.15:
        exclude_areas = rng.sample(KNOWN_AREA_IDS, k=rng.randint(1, 2))

    must_include_areas = []
    if rng.random() < 0.15:
        must_include_areas = rng.sample(KNOWN_AREA_IDS, k=1)
        # occasionally include an unknown one
        if rng.random() < 0.2:
            must_include_areas = ["unknown_area_xyz"]

    vibe_phrases = []
    if rng.random() < 0.2:
        phrases_pool = ["quiet beach", "sunset views", "wildlife safari", "temples", "tea hills", "surf waves", "local food"]
        vibe_phrases = rng.sample(phrases_pool, k=rng.randint(1, 2))

    field_confidence = {}
    if rng.random() < 0.5:
        field_confidence = {
            "trip_type": round(rng.uniform(0.4, 1.0), 2),
            "vibe": round(rng.uniform(0.4, 1.0), 2),
        }

    payload = {
        "trip_type": trip_type,
        "vibe": vibe,
        "budget_per_person_per_day": budget_amount,
        "budget_currency": budget_currency,
        "budget_tier": budget_tier,
        "start_date": start,
        "end_date": end,
        "duration_days": duration,
        "group_size": group_size,
        "has_children": has_children,
        "has_elderly": has_elderly,
        "departure_point": rng.choice(DEPARTURES),
        "avoid_tags": avoid_tags,
        "must_include_areas": must_include_areas,
        "exclude_areas": exclude_areas,
        "field_confidence": field_confidence,
        "vibe_phrases": vibe_phrases,
    }
    # Remove None dates handled by model? model accepts None; keep as is.
    return PPEProfile.model_validate(payload)


def generate_profiles(n: int = 200, seed: int = 42) -> List[PPEProfile]:
    rng = random.Random(seed)
    return [random_valid_ppe_profile(rng, idx=i) for i in range(n)]
