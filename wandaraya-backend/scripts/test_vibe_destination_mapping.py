"""Tests for the Vibe-to-Destination Mapping module.

Run from repo root:
    pytest scripts/test_vibe_destination_mapping.py -q

These tests are development checks over seed data and rule logic.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

# Ensure wandaraya-backend is importable when running from repo root.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.onboarding.vibe_destination_mapping.models import ALLOWED_TAGS, DestinationProfile, PPEProfile
from app.onboarding.vibe_destination_mapping.repository import (
    PostgresProfileRepository,
    SeedProfileRepository,
    get_repository,
)
from app.onboarding.vibe_destination_mapping.utils import load_config
from app.onboarding.vibe_destination_mapping.vibe_profile import VibeProfileBuilder


CONFIG_PATH = str(
    BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "config.yaml"
)


def _load_seed_rows() -> list[dict]:
    seed_path = (
        BACKEND_ROOT
        / "app"
        / "onboarding"
        / "vibe_destination_mapping"
        / "data"
        / "seed_destination_profiles.json"
    )
    return json.loads(seed_path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Step 2: Repository tests
# ---------------------------------------------------------------------------


def test_seed_repository_loads_all_profiles():
    repo = SeedProfileRepository(config=load_config(CONFIG_PATH))
    profiles = repo.get_all()
    assert len(profiles) >= 20
    assert all(isinstance(p, DestinationProfile) for p in profiles)
    assert repo.data_source_name() == "seed"


def test_seed_repository_get_by_area_id():
    repo = SeedProfileRepository(config=load_config(CONFIG_PATH))
    ella = repo.get("ella")
    assert ella is not None
    assert ella.name == "Ella"
    assert ella.region == "hill_country"
    assert repo.get("does_not_exist") is None


def test_seed_repository_profiles_use_allowed_tags_and_seed_metadata():
    repo = SeedProfileRepository(config=load_config(CONFIG_PATH))
    for profile in repo.get_all():
        assert profile.source == "seed"
        assert profile.evidence_score == 0.3
        assert profile.notes == "estimate – needs local expert review"
        assert len(profile.month_suitability) == 12
        assert set(profile.tags.keys()).issubset(set(ALLOWED_TAGS))


def test_seed_repository_rejects_invalid_tag(tmp_path: Path):
    rows = _load_seed_rows()
    rows[0] = dict(rows[0])
    rows[0]["tags"] = dict(rows[0]["tags"])
    rows[0]["tags"]["night_clubs"] = 0.8  # invalid tag
    bad = tmp_path / "bad_seed.json"
    bad.write_text(json.dumps(rows), encoding="utf-8")

    with pytest.raises((ValueError, Exception)):
        SeedProfileRepository(seed_path=str(bad), config=load_config(CONFIG_PATH))


def test_seed_repository_rejects_duplicate_area_id(tmp_path: Path):
    rows = _load_seed_rows()
    rows = [rows[0], dict(rows[0])]
    bad = tmp_path / "dup_seed.json"
    bad.write_text(json.dumps(rows), encoding="utf-8")

    with pytest.raises(ValueError, match="Duplicate area_id"):
        SeedProfileRepository(seed_path=str(bad), config=load_config(CONFIG_PATH))


def test_get_repository_returns_seed_backend():
    cfg = load_config(CONFIG_PATH)
    cfg["data"] = dict(cfg.get("data", {}))
    cfg["data"]["backend"] = "seed"
    repo = get_repository(cfg)
    assert isinstance(repo, SeedProfileRepository)
    assert repo.data_source_name() == "seed"


def test_postgres_repository_stub_raises_not_implemented():
    repo = PostgresProfileRepository()
    with pytest.raises(NotImplementedError, match="stub"):
        repo.get_all()
    with pytest.raises(NotImplementedError, match="stub"):
        repo.get("ella")
    assert repo.data_source_name() == "postgres"


# ---------------------------------------------------------------------------
# Step 3: VibeProfileBuilder tests
# ---------------------------------------------------------------------------


def _builder() -> VibeProfileBuilder:
    return VibeProfileBuilder(load_config(CONFIG_PATH))


def test_vibe_builder_honeymoon_relaxed():
    profile = PPEProfile(trip_type="honeymoon", vibe="relaxed", group_size=2)
    vp = _builder().build(profile)
    assert vp.weights["romantic"] > 0.8
    assert vp.weights["wellness"] > 0.5
    assert vp.weights["adventure_sports"] < 0.2
    assert "trip_type" in vp.sources["romantic"]


def test_vibe_builder_friends_active():
    profile = PPEProfile(trip_type="friends", vibe="active", group_size=4)
    vp = _builder().build(profile)
    assert vp.weights["hiking"] > 0.7
    assert vp.weights["adventure_sports"] >= 0.5
    assert "vibe:active" in vp.sources["hiking"]


def test_vibe_builder_family_relaxed():
    profile = PPEProfile(trip_type="family", vibe="relaxed", group_size=4)
    vp = _builder().build(profile)
    assert vp.weights["family_friendly"] >= 0.8
    assert vp.weights["wildlife"] >= 0.5
    assert vp.weights["nightlife"] < 0.2


def test_vibe_builder_solo_adventurous():
    profile = PPEProfile(trip_type="solo", vibe="adventurous", group_size=1)
    vp = _builder().build(profile)
    # solo base gives hiking/surf/scenic/culture_heritage/food/spiritual;
    # adventurous shift boosts adventure_sports/hiking/surf/wildlife.
    assert vp.weights["adventure_sports"] >= 0.4
    assert vp.weights["hiking"] > 0.7
    assert vp.weights["surf"] > 0.6
    assert vp.weights["wildlife"] >= 0.2


def test_vibe_builder_cultural_vibe():
    profile = PPEProfile(trip_type="cultural", vibe="cultural", group_size=2)
    vp = _builder().build(profile)
    assert vp.weights["culture_heritage"] > 0.9
    assert vp.weights["spiritual"] > 0.8
    assert "vibe:cultural" in vp.sources["culture_heritage"]


def test_vibe_builder_pilgrimage_relaxed():
    profile = PPEProfile(trip_type="pilgrimage", vibe="relaxed", group_size=3)
    vp = _builder().build(profile)
    assert vp.weights["spiritual"] >= 0.9
    assert vp.weights["culture_heritage"] >= 0.7
    assert vp.weights["adventure_sports"] == 0.0


def test_vibe_builder_mixed_blends_relaxed_and_active():
    relaxed = _builder().build(PPEProfile(trip_type="solo", vibe="relaxed", group_size=1))
    active = _builder().build(PPEProfile(trip_type="solo", vibe="active", group_size=1))
    mixed = _builder().build(PPEProfile(trip_type="solo", vibe="mixed", group_size=1))
    # Mixed should land between relaxed and active for hiking (active boosts, relaxed reduces)
    assert mixed.weights["hiking"] > relaxed.weights["hiking"]
    assert mixed.weights["hiking"] < active.weights["hiking"]
    assert "vibe:mixed(relaxed)" in mixed.sources["beach"]
    assert "vibe:mixed(active)" in mixed.sources["hiking"]


def test_vibe_builder_avoid_tags_zeroed_and_recorded():
    profile = PPEProfile(trip_type="friends", vibe="active", group_size=3, avoid_tags=["nightlife", "surf"])
    vp = _builder().build(profile)
    assert vp.weights["nightlife"] == 0.0
    assert vp.weights["surf"] == 0.0
    assert "nightlife" in vp.hard_avoid
    assert "surf" in vp.hard_avoid
    assert "avoid" in vp.sources["nightlife"]


def test_vibe_builder_children_and_elderly_adjustments():
    profile = PPEProfile(
        trip_type="family",
        vibe="active",
        group_size=5,
        has_children=True,
        has_elderly=True,
    )
    vp = _builder().build(profile)
    assert vp.weights["family_friendly"] >= 0.9
    assert vp.weights["nightlife"] == 0.0  # family base has none; children penalty clamps at 0
    assert vp.weights["hiking"] < 0.6  # active boost but elderly penalty lowers it
    assert vp.weights["adventure_sports"] < 0.3
    assert vp.weights["surf"] < 0.2
    assert "context:has_children" in vp.sources["family_friendly"]
    assert "context:has_elderly" in vp.sources["hiking"]


def test_vibe_builder_luxury_boosts_wellness_and_romantic():
    base = _builder().build(PPEProfile(trip_type="solo", vibe="relaxed", group_size=1, budget_tier="mid"))
    luxury = _builder().build(PPEProfile(trip_type="solo", vibe="relaxed", group_size=1, budget_tier="luxury"))
    assert luxury.weights["wellness"] > base.weights["wellness"]
    assert luxury.weights["romantic"] > base.weights["romantic"]
    assert "context:luxury" in luxury.sources["wellness"]


def test_vibe_builder_interest_vector_boost_capped():
    profile = PPEProfile(
        trip_type="solo",
        vibe="mixed",
        group_size=1,
        interest_vector={"wildlife": 1.0, "food": 0.5},
    )
    vp = _builder().build(profile)
    no_interest = _builder().build(PPEProfile(trip_type="solo", vibe="mixed", group_size=1))
    # boost capped at interest_boost_max (0.15)
    assert vp.weights["wildlife"] == pytest.approx(min(1.0, no_interest.weights["wildlife"] + 0.15), abs=0.01)
    assert vp.weights["food"] == pytest.approx(min(1.0, no_interest.weights["food"] + 0.075), abs=0.01)
    assert "component3_interest" in vp.sources["wildlife"]


def test_vibe_builder_clamps_weights_to_0_1():
    # Stacked boosts should never exceed 1.0; penalties never below 0.0
    profile = PPEProfile(
        trip_type="honeymoon",
        vibe="relaxed",
        group_size=2,
        budget_tier="luxury",
        interest_vector={"romantic": 1.0, "wellness": 1.0},
    )
    vp = _builder().build(profile)
    assert all(0.0 <= w <= 1.0 for w in vp.weights.values())
    assert vp.weights["romantic"] <= 1.0
    assert vp.weights["wellness"] <= 1.0

