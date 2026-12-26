"""Regenerate the v1 reference baseline for Vibe-to-Destination mapping.

WARNING: Regenerating this file changes the locked v1 baseline.
Only do this intentionally when the baseline contract changes are approved.
The reference baseline is development/contract data (seed-backed), not final evaluation evidence.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.mapper import VibeToDestinationMapper  # noqa: E402
from app.onboarding.vibe_destination_mapping.models import PPEProfile  # noqa: E402
from app.onboarding.vibe_destination_mapping.repository import SeedProfileRepository  # noqa: E402
from app.onboarding.vibe_destination_mapping.utils import load_config  # noqa: E402


def _profiles() -> List[Tuple[str, PPEProfile]]:
    """Return the fixed v1 reference profiles."""
    near_excludes = [
        "ella",
        "kandy",
        "mirissa",
        "galle",
        "sigiriya",
        "nuwara_eliya",
        "unawatuna",
        "anuradhapura",
        "polonnaruwa",
        "yala",
        "negombo",
        "bentota",
        "hikkaduwa",
        "weligama",
        "tangalle",
        "sinharaja",
    ]
    return [
        (
            "honeymoon_relaxed_luxury",
            PPEProfile(
                trip_type="honeymoon",
                vibe="relaxed",
                budget_per_person_per_day=150,
                budget_currency="USD",
                budget_tier="luxury",
                start_date="2026-01-15",
                end_date="2026-01-20",
                duration_days=6,
                group_size=2,
                departure_point="Colombo",
                field_confidence={
                    "trip_type": 0.9,
                    "vibe": 0.9,
                    "budget_per_person_per_day": 0.8,
                    "start_date": 0.9,
                    "duration_days": 0.9,
                },
            ),
        ),
        (
            "friends_adventurous_mid",
            PPEProfile(
                trip_type="friends",
                vibe="adventurous",
                budget_per_person_per_day=40,
                budget_currency="USD",
                budget_tier="mid",
                start_date="2026-08-10",
                end_date="2026-08-16",
                duration_days=7,
                group_size=4,
                departure_point="Colombo",
                avoid_tags=["nightlife"],
                field_confidence={"trip_type": 0.8, "vibe": 0.8, "budget_per_person_per_day": 0.7},
            ),
        ),
        (
            "family_relaxed_short",
            PPEProfile(
                trip_type="family",
                vibe="relaxed",
                budget_tier="mid",
                duration_days=3,
                group_size=4,
                has_children=True,
                has_elderly=True,
                departure_point="Colombo",
                field_confidence={"trip_type": 0.8, "vibe": 0.7, "group_size": 1.0},
            ),
        ),
        (
            "solo_cultural_budget",
            PPEProfile(
                trip_type="solo",
                vibe="cultural",
                budget_tier="budget",
                budget_per_person_per_day=25,
                budget_currency="USD",
                duration_days=5,
                group_size=1,
                departure_point="Colombo",
                field_confidence={"trip_type": 0.9, "vibe": 0.9, "budget_tier": 0.8},
            ),
        ),
        (
            "pilgrimage_mixed_must_include",
            PPEProfile(
                trip_type="pilgrimage",
                vibe="mixed",
                budget_tier="mid",
                duration_days=6,
                group_size=3,
                departure_point="Colombo",
                must_include_areas=["anuradhapura"],
                start_date="2026-03-01",
                end_date="2026-03-06",
                field_confidence={"trip_type": 0.8, "vibe": 0.7},
            ),
        ),
        (
            "friends_group_interest_conflict",
            PPEProfile(
                trip_type="friends",
                vibe="mixed",
                budget_tier="mid",
                duration_days=5,
                group_size=4,
                departure_point="Colombo",
                interest_vector={"beach": 0.9, "hiking": 0.6, "scenic": 0.5},
                member_top_interests={
                    "m1": ["beach", "surf"],
                    "m2": ["beach", "scenic"],
                    "m3": ["beach", "wildlife"],
                    "m4": ["hiking", "scenic"],
                },
                field_confidence={"trip_type": 0.8, "vibe": 0.7, "interest_vector": 0.8},
            ),
        ),
        (
            "family_short_excludes_force_relaxation",
            PPEProfile(
                trip_type="family",
                vibe="relaxed",
                budget_tier="mid",
                duration_days=3,
                group_size=4,
                has_children=True,
                departure_point="Colombo",
                exclude_areas=near_excludes,
                field_confidence={"trip_type": 0.8, "vibe": 0.7},
            ),
        ),
    ]


def main() -> None:
    print("WARNING: Regenerating wandaraya-backend/app/onboarding/vibe_destination_mapping/data/reference/baseline_v1.json")
    print("WARNING: This changes the locked v1 reference baseline. Do this only intentionally.")
    print("SEED DATA - NOT FINAL EVIDENCE")

    # Pinned to seed: the locked v1 baseline is seed-based and must remain
    # deterministic/database-free regardless of the runtime default backend.
    config = load_config()
    config.setdefault("data", {})["backend"] = "seed"
    mapper = VibeToDestinationMapper(
        repository=SeedProfileRepository(config=config),
    )
    out: Dict[str, Any] = {"version": "v1", "all_v2_features_off": True, "profiles": []}
    for name, profile in _profiles():
        result = mapper.map_to_destinations(profile)
        out["profiles"].append(
            {
                "name": name,
                "profile": profile.model_dump(mode="json"),
                "result": {
                    "area_ids": [i.area_id for i in result.items],
                    "ranks": [i.rank for i in result.items],
                    "totals": [round(i.score, 4) for i in result.items],
                    "confidence": round(result.overall_confidence, 4),
                    "member_coverage": result.member_coverage,
                },
            }
        )

    path = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "data" / "reference" / "baseline_v1.json"
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote: {path.resolve()}")
    print(f"Profiles: {len(out['profiles'])}")
    for p in out["profiles"]:
        print(f" - {p['name']}: {p['result']['area_ids']}")


if __name__ == "__main__":
    main()
