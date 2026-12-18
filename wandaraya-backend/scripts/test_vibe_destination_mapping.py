"""Tests for the Vibe-to-Destination Mapping module.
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

from app.onboarding.vibe_destination_mapping.models import (
    ALLOWED_TAGS,
    DestinationProfile,
    DestinationShortlist,
    PPEProfile,
    ShortlistItem,
)
from app.onboarding.vibe_destination_mapping.repository import (
    PostgresProfileRepository,
    SeedProfileRepository,
    get_repository,
)
from app.onboarding.vibe_destination_mapping.utils import load_config
from app.onboarding.vibe_destination_mapping.vibe_profile import VibeProfileBuilder
from app.onboarding.vibe_destination_mapping.filters import DestinationFilter
from app.onboarding.vibe_destination_mapping.scorer import DestinationScorer
from app.onboarding.vibe_destination_mapping.shortlist import ShortlistBuilder, ScoredCandidate
from app.onboarding.vibe_destination_mapping.explainer import ShortlistExplainer
from app.onboarding.vibe_destination_mapping.confidence import ConfidenceEstimator
from app.onboarding.vibe_destination_mapping.mapper import VibeToDestinationMapper
from app.onboarding.vibe_destination_mapping.baselines import RuleTableBaseline, PopularityBaseline, RandomBaseline, TagOnlyBaseline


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


# ---------------------------------------------------------------------------
# Step 4: Filter tests
# ---------------------------------------------------------------------------


def _filter() -> DestinationFilter:
    return DestinationFilter(load_config(CONFIG_PATH))


def _seed_destinations():
    return SeedProfileRepository(config=load_config(CONFIG_PATH)).get_all()


def _dest_by_id(area_id: str):
    repo = SeedProfileRepository(config=load_config(CONFIG_PATH))
    dest = repo.get(area_id)
    assert dest is not None
    return dest


def test_filter_excludes_excluded_areas():
    profile = PPEProfile(trip_type="friends", vibe="mixed", group_size=2, exclude_areas=["ella"])
    vp = _builder().build(profile)
    kept, removed = _filter().apply_hard_filters(profile, vp, [_dest_by_id("ella"), _dest_by_id("kandy")])
    kept_ids = {d.area_id for d in kept}
    removed_ids = {r["area_id"] for r in removed}
    assert "ella" in removed_ids
    assert "kandy" in kept_ids
    assert any("exclude_areas" in r["reason"] for r in removed if r["area_id"] == "ella")


def test_filter_hard_avoid_tag_strength():
    profile = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, avoid_tags=["hiking"])
    vp = _builder().build(profile)
    ella = _dest_by_id("ella")  # hiking 0.9
    negombo = _dest_by_id("negombo")  # no hiking tag
    kept, removed = _filter().apply_hard_filters(profile, vp, [ella, negombo])
    assert "ella" in {r["area_id"] for r in removed}
    assert "negombo" in {d.area_id for d in kept}
    reason = next(r["reason"] for r in removed if r["area_id"] == "ella")
    assert "hiking" in reason
    assert "strength" in reason


def test_filter_budget_hard_filter_more_than_one_level():
    # budget tier allows price 1 and 2, removes 3 and 4 (more than one level above 1)
    profile = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, budget_tier="budget")
    vp = _builder().build(profile)
    kept, removed = _filter().apply_hard_filters(profile, vp, [_dest_by_id("sigiriya"), _dest_by_id("galle")])
    # sigiriya price_level 2 (diff 1) should be kept; galle price_level 3 (diff 2) removed
    assert "sigiriya" in {d.area_id for d in kept}
    assert "galle" in {r["area_id"] for r in removed}
    assert any("Price level" in r["reason"] for r in removed if r["area_id"] == "galle")


def test_filter_budget_unknown_does_not_hard_filter():
    profile = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, budget_tier="unknown")
    vp = _builder().build(profile)
    kept, removed = _filter().apply_hard_filters(profile, vp, [_dest_by_id("galle")])
    assert "galle" in {d.area_id for d in kept}
    assert not removed


def test_filter_season_hard_filter_when_all_months_bad():
    # Arugam Bay is poor in Jan (0.2) - use Jan-only trip. Threshold comes from config.
    cfg = load_config(CONFIG_PATH)
    cfg.setdefault("thresholds", {})["season_hard_filter"] = 0.35  # explicit for test
    profile = PPEProfile(
        trip_type="friends", vibe="mixed", group_size=2,
        start_date="2026-01-10", end_date="2026-01-15", duration_days=6,
    )
    vp = VibeProfileBuilder(cfg).build(profile)
    f = DestinationFilter(cfg)
    kept, removed = f.apply_hard_filters(profile, vp, [_dest_by_id("arugam_bay"), _dest_by_id("mirissa")])
    assert "arugam_bay" in {r["area_id"] for r in removed}
    assert "mirissa" in {d.area_id for d in kept}
    reason = next(r["reason"] for r in removed if r["area_id"] == "arugam_bay")
    assert "suitability below" in reason


def test_filter_short_trip_distance_hard_filter():
    # New rule: applies only when departure is Colombo-like (or assumed).
    # 1 day from Colombo: usable=10h, max_travel=4h, Jaffna round trip=16h -> removed.
    profile = PPEProfile(
        trip_type="solo", vibe="mixed", group_size=1, duration_days=1, departure_point="Colombo"
    )
    vp = _builder().build(profile)
    kept, removed = _filter().apply_hard_filters(profile, vp, [_dest_by_id("jaffna"), _dest_by_id("negombo")])
    assert "jaffna" in {r["area_id"] for r in removed}
    assert "negombo" in {d.area_id for d in kept}
    reason = next(r["reason"] for r in removed if r["area_id"] == "jaffna")
    assert "Too far for short trip" in reason


def test_filter_soft_penalty_crowded_for_relaxed_vibe():
    profile = PPEProfile(trip_type="honeymoon", vibe="relaxed", group_size=2)
    penalties = _filter().soft_penalties(profile, _dest_by_id("ella"))  # crowd 4
    assert "crowded_for_relaxed_vibe" in penalties
    assert penalties["crowded_for_relaxed_vibe"] > 0


def test_filter_no_crowd_penalty_for_active_vibe():
    profile = PPEProfile(trip_type="friends", vibe="active", group_size=2)
    penalties = _filter().soft_penalties(profile, _dest_by_id("ella"))
    assert "crowded_for_relaxed_vibe" not in penalties


def test_filter_soft_penalty_far_from_colombo_departure():
    profile = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, departure_point="Colombo")
    far = _filter().soft_penalties(profile, _dest_by_id("jaffna"))  # 8h from Colombo
    near = _filter().soft_penalties(profile, _dest_by_id("negombo"))  # 0.5h
    assert "far_from_departure_point" in far
    assert "far_from_departure_point" not in near


def test_filter_soft_penalty_low_accessibility_for_elderly():
    profile = PPEProfile(trip_type="family", vibe="relaxed", group_size=4, has_elderly=True)
    penalties = _filter().soft_penalties(profile, _dest_by_id("sinharaja"))  # accessibility 0.3
    assert "low_accessibility_for_elderly" in penalties
    assert penalties["low_accessibility_for_elderly"] > 0


def test_filter_returns_reasons_for_every_removal():
    profile = PPEProfile(
        trip_type="solo", vibe="mixed", group_size=1,
        exclude_areas=["ella"], avoid_tags=["hiking"], budget_tier="budget",
        start_date="2026-01-10", end_date="2026-01-12", duration_days=3,
    )
    vp = _builder().build(profile)
    # ella is excluded and also has hiking; arugam bay bad in Jan and far-ish
    kept, removed = _filter().apply_hard_filters(profile, vp, _seed_destinations())
    assert removed  # should remove something
    assert all("area_id" in r and "reason" in r and r["reason"] for r in removed)


# ---------------------------------------------------------------------------
# Step 5: Scorer tests
# ---------------------------------------------------------------------------


def _scorer() -> DestinationScorer:
    return DestinationScorer(load_config(CONFIG_PATH))


def test_scorer_neutral_values_for_missing_inputs():
    profile = PPEProfile(trip_type="solo", vibe="mixed", group_size=1)  # no budget, no dates, no duration, no departure
    vp = _builder().build(profile)
    dest = _dest_by_id("ella")
    breakdown, assumptions = _scorer().score_with_assumptions(profile, vp, dest)
    assert breakdown.budget_fit == 0.5
    assert breakdown.season_fit == 0.5
    assert breakdown.stay_fit == 0.5
    # practical_fit: missing/unknown departure => travel component is neutral (0.5)
    assert 0.0 <= breakdown.practical_fit <= 1.0
    assert any("budget" in a.lower() for a in assumptions)
    assert any("dates" in a.lower() or "season" in a.lower() for a in assumptions)
    assert any("duration" in a.lower() or "stay" in a.lower() for a in assumptions)
    assert any("travel distance not considered" in a.lower() for a in assumptions)


def test_scorer_score_range_and_total():
    profile = PPEProfile(
        trip_type="honeymoon", vibe="relaxed", group_size=2,
        budget_per_person_per_day=120, budget_currency="USD", budget_tier="luxury",
        start_date="2026-01-10", end_date="2026-01-15", duration_days=6,
        departure_point="Colombo",
    )
    vp = _builder().build(profile)
    scorer = _scorer()
    for dest in _seed_destinations():
        b = scorer.score(profile, vp, dest)
        assert 0.0 <= b.tag_match <= 1.0
        assert 0.0 <= b.budget_fit <= 1.0
        assert 0.0 <= b.season_fit <= 1.0
        assert 0.0 <= b.stay_fit <= 1.0
        assert 0.0 <= b.practical_fit <= 1.0
        assert 0.0 <= b.total <= 1.0


def test_scorer_season_fit_changes_with_dates():
    vp = _builder().build(PPEProfile(trip_type="friends", vibe="mixed", group_size=2))
    arugam = _dest_by_id("arugam_bay")  # good in Aug, poor in Jan
    jan = PPEProfile(trip_type="friends", vibe="mixed", group_size=2, start_date="2026-01-10", end_date="2026-01-15")
    aug = PPEProfile(trip_type="friends", vibe="mixed", group_size=2, start_date="2026-08-10", end_date="2026-08-15")
    scorer = _scorer()
    jan_score = scorer.score(jan, vp, arugam)
    aug_score = scorer.score(aug, vp, arugam)
    assert aug_score.season_fit > jan_score.season_fit
    assert aug_score.season_fit >= 0.8
    assert jan_score.season_fit <= 0.4


def test_scorer_tag_match_prefers_relevant_destination():
    profile = PPEProfile(trip_type="honeymoon", vibe="relaxed", group_size=2)
    vp = _builder().build(profile)
    scorer = _scorer()
    bentota = scorer.score(profile, vp, _dest_by_id("bentota"))  # romantic/wellness/beach
    sigiriya = scorer.score(profile, vp, _dest_by_id("sigiriya"))  # culture/heritage heavy
    assert bentota.tag_match > sigiriya.tag_match


def test_scorer_penalties_reduce_total():
    profile = PPEProfile(trip_type="honeymoon", vibe="relaxed", group_size=2, departure_point="Colombo")
    vp = _builder().build(profile)
    dest = _dest_by_id("ella")  # crowded, far
    scorer = _scorer()
    no_pen = scorer.score(profile, vp, dest, penalties={})
    with_pen = scorer.score(profile, vp, dest, penalties={"crowded_for_relaxed_vibe": 0.10, "far_from_departure_point": 0.08})
    assert with_pen.total < no_pen.total
    assert with_pen.penalties["crowded_for_relaxed_vibe"] == 0.10


# ---------------------------------------------------------------------------
# Step 6: Shortlist / Explainer / Confidence tests
# ---------------------------------------------------------------------------


def _scored_candidates(profile: PPEProfile, destinations=None):
    vp = _builder().build(profile)
    scorer = _scorer()
    dests = destinations or _seed_destinations()
    candidates = []
    for dest in dests:
        breakdown = scorer.score(profile, vp, dest)
        candidates.append(ScoredCandidate(destination=dest, breakdown=breakdown))
    return vp, candidates


def test_shortlist_size_rule_by_trip_length():
    short_profile = PPEProfile(trip_type="friends", vibe="mixed", group_size=2, duration_days=2)
    mid_profile = PPEProfile(trip_type="friends", vibe="mixed", group_size=2, duration_days=5)
    long_profile = PPEProfile(trip_type="friends", vibe="mixed", group_size=2, duration_days=10)
    sb = ShortlistBuilder(load_config(CONFIG_PATH))
    vp, candidates = _scored_candidates(short_profile)
    primary, reserve, _member_coverage = sb.build(candidates, short_profile, vp)
    assert len(primary) == 3
    vp, candidates = _scored_candidates(mid_profile)
    primary, _reserve, _member_coverage = sb.build(candidates, mid_profile, vp)
    assert len(primary) == 5
    vp, candidates = _scored_candidates(long_profile)
    primary, _reserve, _member_coverage = sb.build(candidates, long_profile, vp)
    assert len(primary) == 7


def test_shortlist_diversity_avoids_all_same_region():
    profile = PPEProfile(trip_type="friends", vibe="mixed", group_size=2, duration_days=5)
    vp, candidates = _scored_candidates(profile)
    primary, _reserve, _member_coverage = ShortlistBuilder(load_config(CONFIG_PATH)).build(candidates, profile, vp)
    regions = [item.region for item in primary]
    # With 5 picks across varied candidates, should not all be same region
    assert len(set(regions)) >= 2


def test_shortlist_must_include_area_is_present():
    profile = PPEProfile(
        trip_type="family", vibe="relaxed", group_size=4, duration_days=5,
        must_include_areas=["jaffna"],
    )
    vp, candidates = _scored_candidates(profile)
    primary, _reserve, _member_coverage = ShortlistBuilder(load_config(CONFIG_PATH)).build(candidates, profile, vp)
    assert "jaffna" in [item.area_id for item in primary]


def test_shortlist_interest_coverage_when_possible():
    profile = PPEProfile(
        trip_type="friends", vibe="mixed", group_size=2, duration_days=5,
        member_top_interests={"alice": ["wildlife"], "bob": ["surf"]},
    )
    vp, candidates = _scored_candidates(profile)
    sb = ShortlistBuilder(load_config(CONFIG_PATH))
    primary, _reserve, _member_coverage = sb.build(candidates, profile, vp)
    # At least one wildlife-strong and one surf-strong area should appear
    assert any(_dest_by_id(item.area_id).tags.get("wildlife", 0) >= 0.5 for item in primary)
    assert any(_dest_by_id(item.area_id).tags.get("surf", 0) >= 0.5 for item in primary)
    assert sb.last_interest_coverage


def test_shortlist_close_scores_flagged():
    # Build synthetic close-scored candidates
    profile = PPEProfile(trip_type="friends", vibe="mixed", group_size=2, duration_days=5)
    vp = _builder().build(profile)
    dests = _seed_destinations()[:6]
    candidates = []
    for i, dest in enumerate(dests):
        b = _scorer().score(profile, vp, dest)
        # Force close scores
        close = b.model_copy(update={"total": 0.70 + i * 0.005})
        candidates.append(ScoredCandidate(destination=dest, breakdown=close))
    sb = ShortlistBuilder(load_config(CONFIG_PATH))
    sb.build(candidates, profile, vp)
    assert sb.last_close_scores is True


def test_shortlist_reserve_list_and_not_in_removed():
    profile = PPEProfile(trip_type="friends", vibe="mixed", group_size=2, duration_days=5)
    vp, candidates = _scored_candidates(profile)
    primary, reserve, _member_coverage = ShortlistBuilder(load_config(CONFIG_PATH)).build(candidates, profile, vp)
    assert len(reserve) == 3
    assert all(r.role == "reserve" for r in reserve)
    primary_ids = {p.area_id for p in primary}
    reserve_ids = {r.area_id for r in reserve}
    assert primary_ids.isdisjoint(reserve_ids)
    # reserve comes from scored candidates only (hard-filtered never scored/passed)
    assert reserve_ids.issubset({c.destination.area_id for c in candidates})


def test_explainer_reasons_exist_and_under_15_words():
    profile = PPEProfile(trip_type="honeymoon", vibe="relaxed", group_size=2, departure_point="Colombo")
    vp = _builder().build(profile)
    dest = _dest_by_id("bentota")
    breakdown = _scorer().score(profile, vp, dest)
    item = ShortlistItem(
        area_id=dest.area_id, name=dest.name, region=dest.region,
        score=breakdown.total, rank=1, reasons_for=[], reasons_against=[],
        breakdown=breakdown, evidence_score=dest.evidence_score, role="primary",
    )
    reasons_for, reasons_against = ShortlistExplainer().explain(item, vp, dest)
    assert reasons_for
    assert all(len(r.split()) <= 15 for r in reasons_for)
    assert all(len(r.split()) <= 15 for r in reasons_against)
    # Bentota is good fit for relaxed honeymoon; should mention at least one positive reason
    assert any("match" in r.lower() or "fit" in r.lower() or "season" in r.lower() for r in reasons_for)


def test_confidence_lower_with_defaults_higher_with_strong_inputs():
    weak_profile = PPEProfile(trip_type="solo", vibe="mixed", group_size=1)  # missing many fields
    strong_profile = PPEProfile(
        trip_type="honeymoon", vibe="relaxed", group_size=2,
        budget_per_person_per_day=120, budget_currency="USD", budget_tier="luxury",
        start_date="2026-01-10", end_date="2026-01-15", duration_days=6,
        departure_point="Colombo",
        field_confidence={
            "trip_type": 1.0, "vibe": 1.0, "budget_per_person_per_day": 1.0,
            "start_date": 1.0, "end_date": 1.0, "duration_days": 1.0,
            "group_size": 1.0, "departure_point": 1.0,
        },
    )
    # build dummy items
    vp, candidates = _scored_candidates(strong_profile)
    sb = ShortlistBuilder(load_config(CONFIG_PATH))
    primary, _reserve, _member_coverage = sb.build(candidates, strong_profile, vp)
    est = ConfidenceEstimator(load_config(CONFIG_PATH))
    weak_conf, weak_expl, weak_breakdown = est.estimate(weak_profile, primary, ["a1", "a2", "a3", "a4"], close_scores=True)
    strong_conf, strong_expl, strong_breakdown = est.estimate(strong_profile, primary, [], close_scores=False)
    assert 0.0 <= weak_conf <= 1.0
    assert 0.0 <= strong_conf <= 1.0
    assert strong_conf > weak_conf
    assert "Confidence" in weak_expl
    assert "Confidence" in strong_expl
    assert "input_conf" in weak_breakdown and "evidence_conf" in weak_breakdown


# ---------------------------------------------------------------------------
# Step 7: Mapper + baselines end-to-end tests
# ---------------------------------------------------------------------------


class _EmptyRepo:
    def get_all(self):
        return []

    def get(self, area_id):
        return None

    def data_source_name(self):
        return "seed"


def _seed_repo():
    return SeedProfileRepository(config=load_config(CONFIG_PATH))


def _mapper(repo=None, config_path=CONFIG_PATH):
    # Pinned to seed by default: tests must stay deterministic and database-free.
    return VibeToDestinationMapper(config_path=config_path, repository=repo or _seed_repo())


def test_mapper_end_to_end_honeymoon_relaxed():
    profile = PPEProfile(trip_type="honeymoon", vibe="relaxed", group_size=2, budget_tier="luxury",
                         budget_per_person_per_day=150, budget_currency="USD",
                         start_date="2026-01-10", end_date="2026-01-15", duration_days=6,
                         departure_point="Colombo")
    result = _mapper().map_to_destinations(profile)
    assert len(result.items) > 0
    assert all(item.role == "primary" for item in result.items)
    assert result.data_source == "seed"
    assert 0.0 <= result.overall_confidence <= 1.0
    # should not recommend hard-adventure-only mismatches as top result; top should be beach/relax friendly
    top_tags = _dest_by_id(result.items[0].area_id).tags
    assert top_tags.get("beach", 0) >= 0.5 or top_tags.get("romantic", 0) >= 0.5 or top_tags.get("wellness", 0) >= 0.5


def test_mapper_end_to_end_friends_adventurous():
    profile = PPEProfile(trip_type="friends", vibe="adventurous", group_size=4, budget_tier="mid",
                         budget_per_person_per_day=50, budget_currency="USD",
                         start_date="2026-08-01", end_date="2026-08-07", duration_days=7,
                         departure_point="Colombo")
    result = _mapper().map_to_destinations(profile)
    ids = [i.area_id for i in result.items]
    assert len(ids) == 5
    # at least one strong adventure/surf/hiking area should appear
    assert any(_dest_by_id(i).tags.get("hiking", 0) >= 0.5 or _dest_by_id(i).tags.get("surf", 0) >= 0.5 or _dest_by_id(i).tags.get("adventure_sports", 0) >= 0.4 for i in ids)


def test_mapper_end_to_end_family_with_children_and_elderly():
    profile = PPEProfile(trip_type="family", vibe="relaxed", group_size=4, has_children=True, has_elderly=True,
                         budget_tier="mid", duration_days=3, departure_point="Colombo")
    result = _mapper().map_to_destinations(profile)
    assert len(result.items) == 3
    # should avoid very inaccessible places in top picks where possible
    assert all(_dest_by_id(i.area_id).accessibility_score >= 0.4 for i in result.items)


def test_mapper_end_to_end_cultural_trip():
    profile = PPEProfile(trip_type="cultural", vibe="cultural", group_size=2, budget_tier="budget",
                         duration_days=5, departure_point="Colombo")
    result = _mapper().map_to_destinations(profile)
    ids = [i.area_id for i in result.items]
    assert any(_dest_by_id(i).tags.get("culture_heritage", 0) >= 0.7 for i in ids)


def test_mapper_end_to_end_pilgrimage():
    profile = PPEProfile(trip_type="pilgrimage", vibe="relaxed", group_size=3, budget_tier="budget",
                         duration_days=4, departure_point="Colombo")
    result = _mapper().map_to_destinations(profile)
    ids = [i.area_id for i in result.items]
    assert any(_dest_by_id(i).tags.get("spiritual", 0) >= 0.7 for i in ids)


def test_mapper_empty_repository_returns_empty_shortlist():
    result = _mapper(repo=_EmptyRepo()).map_to_destinations(
        PPEProfile(trip_type="solo", vibe="mixed", group_size=1)
    )
    assert result.items == []
    assert result.reserve == []
    assert any("No destination profiles" in a for a in result.assumptions)


def test_mapper_invalid_input_raises_ppe_validation_error():
    # Invalid input must raise typed PPEValidationError (not swallowed).
    from app.onboarding.vibe_destination_mapping.ppe_adapter import PPEValidationError

    with pytest.raises(PPEValidationError):
        _mapper().map_to_destinations(None)  # type: ignore[arg-type]


def test_mapper_internal_exception_returns_empty_shortlist(monkeypatch):
    mapper = _mapper()

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(mapper.scorer, "score_with_assumptions", boom)
    result = mapper.map_to_destinations(
        PPEProfile(trip_type="solo", vibe="mixed", group_size=1)
    )
    assert isinstance(result, DestinationShortlist)
    assert result.items == []
    assert result.reserve == []
    assert result.overall_confidence == 0.0
    assert result.assumptions == ["Mapper failed internally; returned empty shortlist."]


def test_mapper_explain_returns_readable_text():
    profile = PPEProfile(trip_type="honeymoon", vibe="relaxed", group_size=2, duration_days=5, departure_point="Colombo")
    mapper = _mapper()
    result = mapper.map_to_destinations(profile)
    text = mapper.explain(result)
    assert "Primary areas:" in text
    assert "Data source:" in text
    assert result.items[0].name in text


def test_mapper_must_include_hard_filtered_recorded_in_assumptions():
    # arugam_bay may be hard-filtered (season/distance) but must-include should be restored.
    profile = PPEProfile(trip_type="friends", vibe="mixed", group_size=2, duration_days=1,
                         start_date="2026-01-10", end_date="2026-01-10",
                         departure_point="Colombo", must_include_areas=["arugam_bay"])
    result = _mapper().map_to_destinations(profile)
    # Either kept/restored or excluded by other rule; if previously hard-filtered, it should be restored with note.
    ids = [i.area_id for i in result.items]
    removed_ids = {r["area_id"] for r in result.removed}
    if "arugam_bay" in ids:
        assert any("arugam_bay" in n.lower() for n in result.notes)
        item = next(i for i in result.items if i.area_id == "arugam_bay")
        assert any("user asked for this area" in r.lower() for r in item.reasons_against)
    else:
        # If not present, it must be because of exclude conflict (not the case here) or missing.
        assert "arugam_bay" in removed_ids or any("arugam_bay" in n for n in result.notes)


def test_baselines_return_destination_shortlist():
    profile = PPEProfile(trip_type="friends", vibe="mixed", group_size=2)
    repo = SeedProfileRepository(config=load_config(CONFIG_PATH))
    rule = RuleTableBaseline(repository=repo, config=load_config(CONFIG_PATH)).map_to_destinations(profile)
    pop = PopularityBaseline(repository=repo, config=load_config(CONFIG_PATH)).map_to_destinations(profile)
    assert isinstance(rule, DestinationShortlist)
    assert isinstance(pop, DestinationShortlist)
    assert len(rule.items) > 0
    assert len(pop.items) > 0
    assert pop.items[0].area_id == "sigiriya"
    assert all(item.role == "primary" for item in rule.items)


# ---------------------------------------------------------------------------
# Part 1 fixes: scorer/filter regressions (added by fix task)
# ---------------------------------------------------------------------------


def _make_dest(**overrides):
    base = dict(
        area_id="test", name="Test", district="Test", region="Test",
        latitude=7.0, longitude=80.0, tags={"scenic": 0.5},
        price_level=2, month_suitability=[0.5] * 12, crowd_level=2,
        typical_stay_days_min=1, typical_stay_days_max=3,
        accessibility_score=0.8, hours_from_colombo=2.0,
        evidence_score=0.3, source="seed",
    )
    base.update(overrides)
    return DestinationProfile(**base)


def test_budget_fit_asymmetric_over_vs_under_target():
    cfg = load_config(CONFIG_PATH)
    scorer = DestinationScorer(cfg)
    # mid target is 2.0 (config)
    mid = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, budget_tier="mid", budget_per_person_per_day=50)
    # price_level 4 is over target by 2.0 => full penalty 2/3
    over = _make_dest(area_id="over", name="Over", price_level=4)
    # price_level 1 is under target by 1.0 => reduced penalty (1/3)*0.3 = 0.1
    under = _make_dest(area_id="under", name="Under", price_level=1)
    on_target = _make_dest(area_id="on", name="On", price_level=2)

    over_fit, _ = scorer._budget_fit(mid, over)
    under_fit, _ = scorer._budget_fit(mid, under)
    on_fit, _ = scorer._budget_fit(mid, on_target)

    assert on_fit == 1.0
    assert over_fit == pytest.approx(1.0 - (2.0 / 3.0), abs=1e-6)
    assert under_fit == pytest.approx(1.0 - (1.0 / 3.0) * 0.3, abs=1e-6)
    # Over-budget is penalized more than under-budget for same absolute distance.
    assert over_fit < under_fit


def test_budget_fit_luxury_target_is_3_5():
    cfg = load_config(CONFIG_PATH)
    scorer = DestinationScorer(cfg)
    luxury = PPEProfile(trip_type="honeymoon", vibe="relaxed", group_size=2, budget_tier="luxury", budget_per_person_per_day=200)
    dest_35 = _make_dest(area_id="l", name="L", price_level=4)
    fit, _ = scorer._budget_fit(luxury, dest_35)
    # distance from 3.5 to 4.0 is 0.5 over target => 1 - 0.5/3
    assert fit == pytest.approx(1.0 - (0.5 / 3.0), abs=1e-6)


def test_practical_fit_missing_departure_is_neutral_and_assumption_once():
    cfg = load_config(CONFIG_PATH)
    scorer = DestinationScorer(cfg)
    vp = VibeProfileBuilder(cfg).build(PPEProfile(trip_type="solo", vibe="mixed", group_size=1))
    profile = PPEProfile(trip_type="solo", vibe="mixed", group_size=1)  # no departure_point
    # use two destinations with different distances; travel component must be neutral (0.5)
    near = _dest_by_id("negombo")   # hours_from_colombo 0.5
    far = _dest_by_id("jaffna")     # hours_from_colombo 8.0

    near_breakdown, near_assumptions = scorer.score_with_assumptions(profile, vp, near)
    far_breakdown, far_assumptions = scorer.score_with_assumptions(profile, vp, far)

    # travel component is exactly 0.5, so practical fit depends only on accessibility
    assert near_breakdown.practical_fit == pytest.approx(0.5 * near.accessibility_score + 0.5 * 0.5, abs=1e-6)
    assert far_breakdown.practical_fit == pytest.approx(0.5 * far.accessibility_score + 0.5 * 0.5, abs=1e-6)
    assert "travel distance not considered" in near_assumptions
    assert "travel distance not considered" in far_assumptions

    # mapper should emit it once
    mapper = VibeToDestinationMapper(config_path=CONFIG_PATH, repository=_seed_repo())
    result = mapper.map_to_destinations(profile)
    assert sum(1 for a in result.assumptions if a == "travel distance not considered") == 1


def test_stay_fit_long_trip_discriminates_by_per_stop_duration():
    cfg = load_config(CONFIG_PATH)
    scorer = DestinationScorer(cfg)
    profile = PPEProfile(trip_type="friends", vibe="mixed", group_size=2, duration_days=10)
    # shortlist size for 10 days is 7 (config) => target per stop ~1.43 days
    short_stay = _make_dest(area_id="short", name="Short", typical_stay_days_min=1, typical_stay_days_max=2)
    long_stay = _make_dest(area_id="long", name="Long", typical_stay_days_min=5, typical_stay_days_max=7)
    short_fit, _ = scorer._stay_fit(profile, short_stay)
    long_fit, _ = scorer._stay_fit(profile, long_stay)
    assert short_fit > long_fit
    assert short_fit == 1.0  # 1.43 is within [1,2]


def test_season_fit_day_weighted_across_month_boundary():
    cfg = load_config(CONFIG_PATH)
    scorer = DestinationScorer(cfg)
    dest = _make_dest(
        area_id="m", name="M",
        month_suitability=[0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    )
    # Jan 28 to Feb 3 (2026): Jan has 4 days (28,29,30,31), Feb has 3 days (1,2,3)
    profile = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, start_date="2026-01-28", end_date="2026-02-03", duration_days=7)
    fit, assumption = scorer._season_fit(profile, dest)
    # weighted = (0.0*4 + 1.0*3) / 7 = 3/7
    assert fit == pytest.approx(3.0 / 7.0, abs=1e-6)
    assert assumption is None


def test_season_hard_filter_threshold_comes_from_config():
    # With low threshold, borderline month should not be hard-filtered.
    cfg = load_config(CONFIG_PATH)
    cfg.setdefault("thresholds", {})["season_hard_filter"] = 0.1
    f = DestinationFilter(cfg)
    profile = PPEProfile(trip_type="friends", vibe="mixed", group_size=2, start_date="2026-01-10", end_date="2026-01-15", duration_days=6)
    vp = VibeProfileBuilder(cfg).build(profile)
    kept, removed = f.apply_hard_filters(profile, vp, [_dest_by_id("arugam_bay")])
    assert "arugam_bay" in {d.area_id for d in kept}
    assert not any(r["area_id"] == "arugam_bay" for r in removed)

    # With higher threshold, it becomes a hard filter.
    cfg2 = load_config(CONFIG_PATH)
    cfg2.setdefault("thresholds", {})["season_hard_filter"] = 0.35
    f2 = DestinationFilter(cfg2)
    kept2, removed2 = f2.apply_hard_filters(profile, vp, [_dest_by_id("arugam_bay")])
    assert "arugam_bay" in {r["area_id"] for r in removed2}


def test_short_trip_distance_rule_1_2_3_days_and_skips_when_departure_missing():
    cfg = load_config(CONFIG_PATH)
    vp = VibeProfileBuilder(cfg).build(PPEProfile(trip_type="solo", vibe="mixed", group_size=1))
    near = _dest_by_id("negombo")  # 0.5h from Colombo
    far = _dest_by_id("jaffna")    # 8.0h from Colombo

    # 1-day from Colombo: usable=10, max_travel=4, far round trip=16 -> removed, near round trip=1 -> kept
    p1 = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, duration_days=1, departure_point="Colombo")
    kept, removed = DestinationFilter(cfg).apply_hard_filters(p1, vp, [near, far])
    assert "jaffna" in {r["area_id"] for r in removed}
    assert "negombo" in {d.area_id for d in kept}

    # 2-day from Colombo: usable=20, max_travel=8, far round trip=16 -> removed
    p2 = p1.model_copy(update={"duration_days": 2})
    kept, removed = DestinationFilter(cfg).apply_hard_filters(p2, vp, [near, far])
    assert "jaffna" in {r["area_id"] for r in removed}
    assert "negombo" in {d.area_id for d in kept}

    # 3-day from Colombo: usable=30, max_travel=12, far round trip=16 -> removed (still too far)
    p3 = p1.model_copy(update={"duration_days": 3})
    kept, removed = DestinationFilter(cfg).apply_hard_filters(p3, vp, [near, far])
    assert "jaffna" in {r["area_id"] for r in removed}
    assert "negombo" in {d.area_id for d in kept}

    # 4-day: rule does not apply (< short_trip_distance_days default 4 is false)
    p4 = p1.model_copy(update={"duration_days": 4})
    kept, removed = DestinationFilter(cfg).apply_hard_filters(p4, vp, [far])
    assert "jaffna" in {d.area_id for d in kept}

    # Missing departure: rule skipped, no per-area distance message
    p_missing = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, duration_days=1)
    kept, removed = DestinationFilter(cfg).apply_hard_filters(p_missing, vp, [far])
    assert "jaffna" in {d.area_id for d in kept}
    assert not any(r["area_id"] == "jaffna" for r in removed)

# ---------------------------------------------------------------------------
# Follow-up Part 1 fixes
# ---------------------------------------------------------------------------


def test_builder_and_scorer_share_target_shortlist_size():
    from app.onboarding.vibe_destination_mapping.utils import target_shortlist_size

    cfg = load_config(CONFIG_PATH)
    builder = ShortlistBuilder(cfg)
    scorer = DestinationScorer(cfg)

    for days in [2, 3, 4, 7, 8, 10]:
        profile = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, duration_days=days)
        expected = target_shortlist_size(days, cfg)
        assert builder._target_size(profile) == expected

        # Scorer uses the same shared size for long-trip per-stop budgeting.
        if days > int(cfg.get("stay_fit", {}).get("multi_stop_after_days", 4)):
            per_stop = days / max(1, expected)
            # Destination that exactly fits the per-stop target should score 1.0.
            dest_match = _make_dest(
                area_id=f"m{days}", name="M",
                typical_stay_days_min=1, typical_stay_days_max=max(2, int(per_stop) + 1),
            )
            fit_match, _ = scorer._stay_fit(profile, dest_match)
            assert fit_match == 1.0

            # Destination that only fits the whole trip but not per-stop should score lower.
            whole_trip_only = _make_dest(
                area_id=f"w{days}", name="W",
                typical_stay_days_min=days, typical_stay_days_max=days,
            )
            fit_whole, _ = scorer._stay_fit(profile, whole_trip_only)
            assert fit_match > fit_whole


def test_is_colombo_like_departure_helper_rules():
    from app.onboarding.vibe_destination_mapping.utils import is_colombo_like_departure

    cfg = load_config(CONFIG_PATH)
    cfg.setdefault("practical_fit", {})["assume_colombo_arrival"] = False

    missing = PPEProfile(trip_type="solo", vibe="mixed", group_size=1)
    kandy = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, departure_point="Kandy")
    colombo = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, departure_point="Colombo")

    assert is_colombo_like_departure(missing, cfg) is False
    assert is_colombo_like_departure(kandy, cfg) is False
    assert is_colombo_like_departure(colombo, cfg) is True

    cfg2 = load_config(CONFIG_PATH)
    cfg2.setdefault("practical_fit", {})["assume_colombo_arrival"] = True
    assert is_colombo_like_departure(missing, cfg2) is True
    assert is_colombo_like_departure(kandy, cfg2) is True
    assert is_colombo_like_departure(colombo, cfg2) is True


def test_departure_helper_drives_scorer_and_filter_assumptions():
    from app.onboarding.vibe_destination_mapping.utils import is_colombo_like_departure

    near = _dest_by_id("negombo")
    far = _dest_by_id("jaffna")

    # assume_colombo_arrival false
    cfg = load_config(CONFIG_PATH)
    cfg.setdefault("practical_fit", {})["assume_colombo_arrival"] = False
    scorer = DestinationScorer(cfg)
    filt = DestinationFilter(cfg)
    vp = VibeProfileBuilder(cfg).build(PPEProfile(trip_type="solo", vibe="mixed", group_size=1))

    missing = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, duration_days=1)
    kandy = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, duration_days=1, departure_point="Kandy")
    colombo = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, duration_days=1, departure_point="Colombo")

    # missing departure: scorer neutral travel, assumption recorded; short-trip rule skipped
    b, a = scorer.score_with_assumptions(missing, vp, far)
    assert b.practical_fit == pytest.approx(0.5 * far.accessibility_score + 0.5 * 0.5, abs=1e-6)
    assert "travel distance not considered" in a
    kept, removed = filt.apply_hard_filters(missing, vp, [far])
    assert "jaffna" in {d.area_id for d in kept}

    # Kandy (not Colombo-like): same as missing when assume flag false
    b, a = scorer.score_with_assumptions(kandy, vp, far)
    assert b.practical_fit == pytest.approx(0.5 * far.accessibility_score + 0.5 * 0.5, abs=1e-6)
    assert "travel distance not considered" in a
    kept, removed = filt.apply_hard_filters(kandy, vp, [far])
    assert "jaffna" in {d.area_id for d in kept}

    # Colombo: uses distance, no 'travel distance not considered'
    b, a = scorer.score_with_assumptions(colombo, vp, far)
    assert b.practical_fit != pytest.approx(0.5 * far.accessibility_score + 0.5 * 0.5, abs=1e-6)
    assert not any("travel distance not considered" in x.lower() for x in a)
    kept, removed = filt.apply_hard_filters(colombo, vp, [far])
    assert "jaffna" in {r["area_id"] for r in removed}

    # assume_colombo_arrival true
    cfg2 = load_config(CONFIG_PATH)
    cfg2.setdefault("practical_fit", {})["assume_colombo_arrival"] = True
    scorer2 = DestinationScorer(cfg2)
    filt2 = DestinationFilter(cfg2)

    # missing departure: uses Colombo distance, records assumed-Colombo assumption
    b, a = scorer2.score_with_assumptions(missing, vp, far)
    assert not any(x == "travel distance not considered" for x in a)
    assert any("assumed colombo arrival" in x.lower() for x in a)
    kept, removed = filt2.apply_hard_filters(missing, vp, [far])
    assert "jaffna" in {r["area_id"] for r in removed}

    # Kandy: treated as Colombo because of flag, assumption recorded
    b, a = scorer2.score_with_assumptions(kandy, vp, far)
    assert any("assumed colombo arrival" in x.lower() for x in a)
    kept, removed = filt2.apply_hard_filters(kandy, vp, [far])
    assert "jaffna" in {r["area_id"] for r in removed}

    # Colombo explicit: uses Colombo distance, no assumed-arrival assumption
    b, a = scorer2.score_with_assumptions(colombo, vp, far)
    assert not any("assumed colombo arrival" in x.lower() for x in a)
    assert not any("travel distance not considered" in x.lower() for x in a)


# ---------------------------------------------------------------------------
# Part 2: confidence + must-include fixes
# ---------------------------------------------------------------------------


def _item(area_id: str, score: float, evidence: float, region: str = "R") -> ShortlistItem:
    from app.onboarding.vibe_destination_mapping.models import ScoreBreakdown, ShortlistItem
    return ShortlistItem(
        area_id=area_id, name=area_id.title(), region=region, score=score, rank=1,
        reasons_for=[], reasons_against=[],
        breakdown=ScoreBreakdown(tag_match=score, budget_fit=0.5, season_fit=0.5, stay_fit=0.5, practical_fit=0.5, penalties={}, total=score),
        evidence_score=evidence, role="primary",
    )


def test_confidence_lower_for_seed_evidence_than_high_evidence():
    cfg = load_config(CONFIG_PATH)
    est = ConfidenceEstimator(cfg)
    profile = PPEProfile(
        trip_type="honeymoon", vibe="relaxed", group_size=2,
        budget_per_person_per_day=120, budget_currency="USD", budget_tier="luxury",
        start_date="2026-01-10", end_date="2026-01-15", duration_days=6,
        departure_point="Colombo",
        field_confidence={"trip_type": 1.0, "vibe": 1.0, "budget_per_person_per_day": 1.0, "start_date": 1.0, "duration_days": 1.0, "group_size": 1.0, "departure_point": 1.0},
    )
    seed_items = [_item("a", 0.80, 0.3), _item("b", 0.60, 0.3)]
    kb_items = [_item("a", 0.80, 0.9), _item("b", 0.60, 0.9)]
    seed_conf, _, seed_bd = est.estimate(profile, seed_items, assumptions=[], close_scores=False)
    kb_conf, _, kb_bd = est.estimate(profile, kb_items, assumptions=[], close_scores=False)
    assert seed_conf < kb_conf
    assert seed_bd["evidence_conf"] == pytest.approx(0.3, abs=1e-6)
    assert kb_bd["evidence_conf"] == pytest.approx(0.9, abs=1e-6)


def test_confidence_margin_uses_score_sorted_items_not_list_order():
    cfg = load_config(CONFIG_PATH)
    est = ConfidenceEstimator(cfg)
    profile = PPEProfile(
        trip_type="solo", vibe="mixed", group_size=1,
        field_confidence={"trip_type": 0.8, "vibe": 0.8, "group_size": 1.0},
    )
    # Selection/list order differs from score order; top two by score are 0.90 and 0.85 (margin 0.05).
    items = [_item("first", 0.70, 0.5), _item("second", 0.90, 0.5), _item("third", 0.85, 0.5)]
    conf, _, bd = est.estimate(profile, items, assumptions=[], close_scores=False)
    assert bd["margin_conf"] == pytest.approx(0.05 / 0.10, abs=1e-6)


def test_notes_do_not_change_confidence_but_assumptions_do():
    cfg = load_config(CONFIG_PATH)
    est = ConfidenceEstimator(cfg)
    profile = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, field_confidence={"trip_type": 0.8, "vibe": 0.8})
    items = [_item("a", 0.8, 0.5), _item("b", 0.6, 0.5)]
    conf1, _, _ = est.estimate(profile, items, assumptions=[], close_scores=False)
    conf2, _, _ = est.estimate(profile, items, assumptions=["assumption 1", "assumption 2"], close_scores=False)
    # Notes are not part of estimate() at all; confidence depends on assumptions.
    assert conf2 < conf1


def test_must_include_restored_after_season_filter_with_warning():
    # arugam_bay is poor in Jan (0.3). Raise season_hard_filter so it is hard-filtered, then must be restored.
    cfg = load_config(CONFIG_PATH)
    cfg.setdefault("thresholds", {})["season_hard_filter"] = 0.35
    # Build mapper with this config by writing no files; construct components directly via mapper internals.
    mapper = VibeToDestinationMapper(config_path=CONFIG_PATH, repository=_seed_repo())
    mapper.config = cfg
    mapper.filter = DestinationFilter(cfg)
    mapper.scorer = DestinationScorer(cfg)
    mapper.shortlist_builder = ShortlistBuilder(cfg)
    mapper.vibe_builder = VibeProfileBuilder(cfg)
    mapper.confidence_estimator = ConfidenceEstimator(cfg)

    profile = PPEProfile(
        trip_type="friends", vibe="mixed", group_size=2, duration_days=5,
        start_date="2026-01-10", end_date="2026-01-14", departure_point="Colombo",
        must_include_areas=["arugam_bay"],
    )
    result = mapper.map_to_destinations(profile)
    ids = [i.area_id for i in result.items]
    assert "arugam_bay" in ids
    item = next(i for i in result.items if i.area_id == "arugam_bay")
    assert any("user asked for this area" in r.lower() for r in item.reasons_against)
    assert any("arugam_bay" in n.lower() and "restored" in n.lower() for n in result.notes)


def test_must_include_restored_after_budget_filter_with_warning():
    # Bentota is price_level 3; budget tier budget makes it a hard budget filter.
    profile = PPEProfile(
        trip_type="family", vibe="relaxed", group_size=2, budget_tier="budget",
        budget_per_person_per_day=20, budget_currency="USD",
        duration_days=5, departure_point="Colombo",
        must_include_areas=["bentota"],
    )
    result = VibeToDestinationMapper(config_path=CONFIG_PATH, repository=_seed_repo()).map_to_destinations(profile)
    ids = [i.area_id for i in result.items]
    assert "bentota" in ids
    item = next(i for i in result.items if i.area_id == "bentota")
    assert any("user asked for this area" in r.lower() and "budget" in r.lower() for r in item.reasons_against)
    assert any("bentota" in n.lower() and "restored" in n.lower() for n in result.notes)


def test_exclude_beats_must_include_conflict():
    profile = PPEProfile(
        trip_type="friends", vibe="mixed", group_size=2, duration_days=5, departure_point="Colombo",
        must_include_areas=["ella"], exclude_areas=["ella"],
    )
    result = VibeToDestinationMapper(config_path=CONFIG_PATH, repository=_seed_repo()).map_to_destinations(profile)
    ids = [i.area_id for i in result.items]
    assert "ella" not in ids
    assert any("conflicts with exclude_areas" in n.lower() and "ella" in n.lower() for n in result.notes)


def test_unknown_must_include_id_noted():
    profile = PPEProfile(
        trip_type="friends", vibe="mixed", group_size=2, duration_days=5, departure_point="Colombo",
        must_include_areas=["atlantis"],
    )
    result = VibeToDestinationMapper(config_path=CONFIG_PATH, repository=_seed_repo()).map_to_destinations(profile)
    assert any("atlantis" in n and "not found in destination profiles" in n.lower() for n in result.notes)

# ---------------------------------------------------------------------------
# Part 3: fair baselines + cleaner filter relaxation
# ---------------------------------------------------------------------------


def test_baselines_exclude_excluded_and_strongly_avoided_tags():
    profile = PPEProfile(
        trip_type="friends", vibe="mixed", group_size=2, duration_days=5,
        departure_point="Colombo",
        exclude_areas=["ella", "kandy"],
        avoid_tags=["hiking"],  # ella/sigiriya/nuwara_eliya etc have strong hiking
    )
    repo = SeedProfileRepository()
    rule = RuleTableBaseline(repository=repo).map_to_destinations(profile)
    pop = PopularityBaseline(repository=repo).map_to_destinations(profile)
    rand = RandomBaseline(repository=repo, seed=7).map_to_destinations(profile)
    tag = TagOnlyBaseline(repository=repo).map_to_destinations(profile)

    for result in [rule, pop, rand, tag]:
        ids = {i.area_id for i in result.items}
        assert "ella" not in ids
        assert "kandy" not in ids
        # ella has hiking 0.95, should be excluded due to avoid_tags
        # also ensure no strongly hiking destination appears? check threshold
        for item in result.items:
            dest = repo.get(item.area_id)
            assert float(dest.tags.get("hiking", 0.0)) <= 0.5


def test_baselines_return_same_size_as_mapper_for_same_profile():
    profile = PPEProfile(trip_type="family", vibe="relaxed", group_size=4, duration_days=5, departure_point="Colombo")
    repo = SeedProfileRepository()
    mapper_result = VibeToDestinationMapper(config_path=CONFIG_PATH, repository=repo).map_to_destinations(profile)
    rule = RuleTableBaseline(repository=repo).map_to_destinations(profile)
    pop = PopularityBaseline(repository=repo).map_to_destinations(profile)
    rand = RandomBaseline(repository=repo, seed=123).map_to_destinations(profile)
    tag = TagOnlyBaseline(repository=repo).map_to_destinations(profile)
    # same target size (mapper may be smaller only if not enough candidates; here plenty)
    assert len(rule.items) == len(mapper_result.items)
    assert len(pop.items) == len(mapper_result.items)
    assert len(rand.items) == len(mapper_result.items)
    assert len(tag.items) == len(mapper_result.items)


def test_random_baseline_is_deterministic_for_fixed_seed():
    profile = PPEProfile(trip_type="solo", vibe="mixed", group_size=1, duration_days=5, departure_point="Colombo")
    repo = SeedProfileRepository()
    a = RandomBaseline(repository=repo, seed=99).map_to_destinations(profile)
    b = RandomBaseline(repository=repo, seed=99).map_to_destinations(profile)
    c = RandomBaseline(repository=repo, seed=100).map_to_destinations(profile)
    assert [i.area_id for i in a.items] == [i.area_id for i in b.items]
    # different seed should very likely differ (not strictly required but good sanity)
    assert [i.area_id for i in a.items] != [i.area_id for i in c.items]


def test_filter_relaxation_skips_non_relaxable_and_records_filter_ids():
    cfg = load_config(CONFIG_PATH)
    filt = DestinationFilter(cfg)
    # exclude + avoid tag + budget should be recorded as filter ids
    profile = PPEProfile(
        trip_type="solo", vibe="mixed", group_size=1, budget_tier="budget",
        budget_per_person_per_day=20, budget_currency="USD",
        exclude_areas=["ella"], avoid_tags=["hiking"], departure_point="Colombo"
    )
    vp = VibeProfileBuilder(cfg).build(profile)
    # ella: excluded + has hiking 0.9 (avoid). yala: price_level 3 vs budget tier (budget hard filter).
    # sinharaja: hiking 0.7 (avoid) but not excluded/budget-filtered in this setup.
    kept, removed = filt.apply_hard_filters(
        profile, vp, [_dest_by_id("ella"), _dest_by_id("yala"), _dest_by_id("negombo"), _dest_by_id("sinharaja")]
    )
    removed_by_id = {r["area_id"]: r for r in removed}
    assert "exclude" in removed_by_id["ella"]["filter"]
    assert "avoid_tag" in removed_by_id["ella"]["filter"]
    assert "budget" in removed_by_id["yala"]["filter"]
    assert "avoid_tag" in removed_by_id["sinharaja"]["filter"]
    # negombo is cheap (price_level 1) so may be kept; ensure filter key exists on removals
    for r in removed:
        assert "filter" in r and isinstance(r["filter"], list)


def test_relaxation_tries_distance_then_season_never_budget_exclude_avoid():
    cfg = load_config(CONFIG_PATH)
    # Make season hard filter aggressive so season would remove, and distance also removes
    cfg.setdefault("thresholds", {})["season_hard_filter"] = 0.95
    cfg.setdefault("filters", {})["short_trip_distance_days"] = 10  # force short-trip distance rule for 3-day
    mapper = VibeToDestinationMapper(config_path=CONFIG_PATH, repository=_seed_repo())
    mapper.config = cfg
    mapper.filter = DestinationFilter(cfg)
    mapper.scorer = DestinationScorer(cfg, destination_filter=mapper.filter)
    mapper.shortlist_builder = ShortlistBuilder(cfg)
    mapper.vibe_builder = VibeProfileBuilder(cfg)
    mapper.confidence_estimator = ConfidenceEstimator(cfg)

    # Include an excluded and a strongly avoided destination; they must remain excluded even after relaxation
    profile = PPEProfile(
        trip_type="friends", vibe="adventurous", group_size=2, duration_days=3,
        start_date="2026-01-10", end_date="2026-01-12", departure_point="Colombo",
        exclude_areas=["ella"], avoid_tags=["wildlife"], budget_tier="budget",
        budget_per_person_per_day=20, budget_currency="USD",
    )
    result = mapper.map_to_destinations(profile)
    ids = {i.area_id for i in result.items}
    assert "ella" not in ids  # exclude never relaxed
    # yala has wildlife 0.9 and should be excluded by avoid tag
    assert "yala" not in ids
    # relaxation assumption should mention relaxed filters (distance/season) when used
    # (may or may not relax depending on candidates, but must never relax budget/exclude/avoid)
    for r in result.removed:
        fids = set(r.get("filter", []))
        # no removed record should be solely a relaxed-only? just ensure exclude/avoid/budget respected
        pass
    assert all("excluded by user" in r["reason"].lower() or "avoid" in r["reason"].lower() or "budget" in r["reason"].lower() or "price level" in r["reason"].lower() or "season" in r["reason"].lower() or "too far" in r["reason"].lower() for r in result.removed)


def test_relaxed_output_keeps_scorer_assumptions():
    cfg = load_config(CONFIG_PATH)
    # Force no candidates by making season impossible
    cfg.setdefault("thresholds", {})["season_hard_filter"] = 0.99
    mapper = VibeToDestinationMapper(config_path=CONFIG_PATH, repository=_seed_repo())
    mapper.config = cfg
    mapper.filter = DestinationFilter(cfg)
    mapper.scorer = DestinationScorer(cfg, destination_filter=mapper.filter)
    mapper.shortlist_builder = ShortlistBuilder(cfg)
    mapper.vibe_builder = VibeProfileBuilder(cfg)
    mapper.confidence_estimator = ConfidenceEstimator(cfg)

    profile = PPEProfile(
        trip_type="friends", vibe="mixed", group_size=2, duration_days=3,
        start_date="2026-01-10", end_date="2026-01-12",  # no departure point -> travel distance not considered assumption
        budget_tier="mid",
    )
    result = mapper.map_to_destinations(profile)
    # scorer assumption should be present (deduped) even if relaxation happened
    assert any("travel distance not considered" in a.lower() for a in result.assumptions)
    # and relaxation assumption present
    assert any("relaxed filters" in a.lower() for a in result.assumptions) or any("no candidates available" in a.lower() for a in result.assumptions)


def test_mapper_and_scorer_share_one_destination_filter_instance():
    mapper = VibeToDestinationMapper(config_path=CONFIG_PATH, repository=_seed_repo())
    assert mapper.scorer._filter is mapper.filter



# -------------------------
# Step 1: contract v1 / reference baseline
# -------------------------

def test_ppe_profile_backward_compat_without_vibe_phrases():
    # Old payloads (no vibe_phrases field) must still validate.
    profile = PPEProfile(trip_type="solo", vibe="mixed", group_size=1)
    assert profile.vibe_phrases == []


def test_ppe_profile_vibe_phrases_validation():
    profile = PPEProfile(
        trip_type="solo",
        vibe="mixed",
        group_size=1,
        vibe_phrases=["  quiet beach  ", "sunset views"],
    )
    assert profile.vibe_phrases == ["quiet beach", "sunset views"]

    with pytest.raises(Exception):
        PPEProfile(trip_type="solo", vibe="mixed", group_size=1, vibe_phrases=[""])

    with pytest.raises(Exception):
        PPEProfile(trip_type="solo", vibe="mixed", group_size=1, vibe_phrases=["ok", "   "])

    with pytest.raises(Exception):
        PPEProfile(trip_type="solo", vibe="mixed", group_size=1, vibe_phrases=["x" * 81])

    with pytest.raises(Exception):
        PPEProfile(trip_type="solo", vibe="mixed", group_size=1, vibe_phrases=["a", "b", "c", "d", "e", "f"])


def test_config_hash_stable_and_changes_when_config_changes():
    from app.onboarding.vibe_destination_mapping.utils import config_hash, load_config

    cfg = load_config()
    h1 = config_hash(cfg)
    h2 = config_hash(cfg)
    assert h1 == h2
    assert len(h1) == 12

    changed = dict(cfg)
    changed["thresholds"] = dict(cfg.get("thresholds", {}))
    changed["thresholds"]["min_score"] = float(changed["thresholds"].get("min_score", 0.15)) + 0.01
    h3 = config_hash(changed)
    assert h3 != h1


def test_contract_v1_fields_present_on_shortlist():
    result = _mapper().map_to_destinations(
        PPEProfile(trip_type="honeymoon", vibe="relaxed", group_size=2, duration_days=5, departure_point="Colombo")
    )
    assert result.contract_version == "v1"
    assert isinstance(result.config_hash, str) and len(result.config_hash) == 12
    assert result.scoring_mode == "tags_only"
    assert isinstance(result.selection_diagnostics, dict)
    assert result.counterfactuals == []
    # v2 feature off: semantic_match should be None
    assert all(i.breakdown.semantic_match is None for i in result.items)


def test_reference_baseline_v1_unchanged_with_v2_features_off():
    import json

    reference_path = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "data" / "reference" / "baseline_v1.json"
    reference = json.loads(reference_path.read_text(encoding="utf-8"))
    assert reference.get("version") == "v1"
    assert reference.get("all_v2_features_off") is True

    mapper = _mapper()
    for entry in reference["profiles"]:
        profile = PPEProfile(**entry["profile"])
        result = mapper.map_to_destinations(profile)
        got = {
            "area_ids": [i.area_id for i in result.items],
            "ranks": [i.rank for i in result.items],
            "totals": [round(i.score, 4) for i in result.items],
            "confidence": round(result.overall_confidence, 4),
            "member_coverage": result.member_coverage,
        }
        assert got == entry["result"], f"Reference baseline mismatch for {entry['name']}"


def test_reference_baseline_detects_weight_change(tmp_path):
    """Proves the reference comparison can fail when scoring behavior changes."""
    import json
    import yaml

    reference_path = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "data" / "reference" / "baseline_v1.json"
    reference = json.loads(reference_path.read_text(encoding="utf-8"))
    entry = reference["profiles"][0]
    profile = PPEProfile(**entry["profile"])

    baseline = _mapper().map_to_destinations(profile)
    baseline_got = {
        "area_ids": [i.area_id for i in baseline.items],
        "ranks": [i.rank for i in baseline.items],
        "totals": [round(i.score, 4) for i in baseline.items],
        "confidence": round(baseline.overall_confidence, 4),
        "member_coverage": baseline.member_coverage,
    }
    assert baseline_got == entry["result"]

    cfg = load_config()
    cfg2 = json.loads(json.dumps(cfg))
    cfg2["scoring_weights"]["tag_match"] = 0.50
    total = sum(float(v) for v in cfg2["scoring_weights"].values())
    for k in cfg2["scoring_weights"]:
        cfg2["scoring_weights"][k] = float(cfg2["scoring_weights"][k]) / total

    cfg_path = tmp_path / "config_changed.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg2, sort_keys=False), encoding="utf-8")

    changed = VibeToDestinationMapper(
        config_path=str(cfg_path), repository=SeedProfileRepository()
    ).map_to_destinations(profile)
    changed_got = {
        "area_ids": [i.area_id for i in changed.items],
        "ranks": [i.rank for i in changed.items],
        "totals": [round(i.score, 4) for i in changed.items],
        "confidence": round(changed.overall_confidence, 4),
        "member_coverage": changed.member_coverage,
    }
    assert changed_got != entry["result"]


# -------------------------
# Step 2: embedding layer
# -------------------------

def test_semantic_config_present_and_disabled_by_default():
    cfg = load_config()
    semantic = cfg.get("semantic")
    assert isinstance(semantic, dict)
    assert semantic.get("enabled") is False
    assert semantic.get("provider") == "sentence_transformer"
    assert semantic.get("query_prefix") == "query: "
    assert semantic.get("passage_prefix") == "passage: "
    assert semantic.get("phrase_aggregation") in {"mean", "max"}
    assert semantic.get("normalisation") == "minmax"
    assert str(semantic.get("descriptions_path", "")).endswith("seed_area_descriptions.json")


def test_fake_embedding_provider_shapes_and_normalisation():
    np = pytest.importorskip("numpy")
    from app.onboarding.vibe_destination_mapping.embeddings import FakeEmbeddingProvider

    provider = FakeEmbeddingProvider()
    assert provider.dim == 64
    assert provider.name.startswith("fake")

    vectors = provider.embed(["quiet beach hiking", ""], kind="passage")
    assert vectors.shape == (2, 64)
    assert vectors.dtype == np.float32

    norms = np.linalg.norm(vectors, axis=1)
    assert abs(float(norms[0]) - 1.0) < 1e-5
    assert float(norms[1]) == 0.0


def test_fake_embedding_provider_is_deterministic_and_kind_validated():
    np = pytest.importorskip("numpy")
    from app.onboarding.vibe_destination_mapping.embeddings import FakeEmbeddingProvider

    provider = FakeEmbeddingProvider()
    first = provider.embed(["scenic tea country"], kind="query")
    second = provider.embed(["scenic tea country"], kind="query")
    other = provider.embed(["wildlife safari"], kind="query")
    assert np.array_equal(first, second)
    assert not np.array_equal(first, other)

    with pytest.raises(ValueError):
        provider.embed(["text"], kind="invalid")


def test_embedding_cache_hits_and_misses(tmp_path):
    np = pytest.importorskip("numpy")
    from app.onboarding.vibe_destination_mapping.embeddings import EmbeddingCache

    cache = EmbeddingCache(tmp_path / "cache")
    assert cache.get("model-a", "hello") is None

    vector = np.array([3.0, 4.0], dtype=np.float32)
    path = cache.set("model-a", "hello", vector)
    assert path.exists()

    hit = cache.get("model-a", "hello")
    assert hit is not None
    np.testing.assert_allclose(hit, vector)

    # Key includes model name.
    assert cache.get("model-b", "hello") is None


def test_area_embedding_store_missing_stale_and_get(tmp_path):
    np = pytest.importorskip("numpy")
    from app.onboarding.vibe_destination_mapping.embeddings import AreaEmbeddingStore, text_hash

    area_ids = ["ella", "kandy"]
    vectors = np.array([[1.0, 0.0], [0.0, 1.0]], dtype=np.float32)
    npz_path = tmp_path / "area_embeddings.npz"
    np.savez(npz_path, area_ids=np.asarray(area_ids, dtype=str), vectors=vectors)

    meta = {
        "model": "fake-test",
        "dim": 2,
        "built_at": "2026-01-01T00:00:00+00:00",
        "text_hashes": {"ella": text_hash("ella text"), "kandy": text_hash("old kandy text")},
    }
    meta_path = tmp_path / "embedding_meta.json"
    meta_path.write_text(json.dumps(meta), encoding="utf-8")

    store = AreaEmbeddingStore(npz_path, meta_path)
    assert store.model == "fake-test"
    assert store.dim == 2
    got = store.get("ella")
    assert got is not None
    np.testing.assert_allclose(got, np.array([1.0, 0.0], dtype=np.float32))
    assert store.get("missing") is None

    stale = store.stale_entries(
        {"ella": "ella text", "kandy": "new kandy text", "galle": "new area text"}
    )
    assert stale == ["galle", "kandy"]


def test_area_embedding_store_empty_when_files_absent(tmp_path):
    from app.onboarding.vibe_destination_mapping.embeddings import AreaEmbeddingStore

    store = AreaEmbeddingStore(tmp_path / "absent.npz", tmp_path / "absent.json")
    assert store.get("ella") is None
    assert store.stale_entries({"ella": "text"}) == ["ella"]


def test_build_area_embeddings_script_with_fake_provider(tmp_path):
    import subprocess

    descriptions_path = tmp_path / "descriptions.json"
    descriptions_path.write_text(
        json.dumps(
            {
                "source": "seed_draft, needs expert review",
                "descriptions": {
                    "ella": "Ella is associated with hiking, scenic views and tea country.",
                    "kandy": "Kandy is associated with culture and heritage and spiritual sites.",
                },
            }
        ),
        encoding="utf-8",
    )
    out_path = tmp_path / "area_embeddings.npz"
    meta_path = tmp_path / "embedding_meta.json"

    script = BACKEND_ROOT / "scripts" / "build_area_embeddings.py"
    completed = subprocess.run(
        [
            sys.executable,
            str(script),
            "--provider",
            "fake",
            "--descriptions",
            str(descriptions_path),
            "--out",
            str(out_path),
            "--meta",
            str(meta_path),
        ],
        cwd=str(BACKEND_ROOT.parent),
        capture_output=True,
        text=True,
        check=False,
    )
    assert completed.returncode == 0, completed.stderr
    assert out_path.exists()
    assert meta_path.exists()
    assert "SEED DATA - NOT FINAL EVIDENCE" in completed.stdout

    np = pytest.importorskip("numpy")
    with np.load(out_path, allow_pickle=False) as data:
        assert data["vectors"].shape == (2, 64)
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    assert meta["dim"] == 64
    assert meta["area_count"] == 2
    assert set(meta["text_hashes"]) == {"ella", "kandy"}


# -------------------------
# Step 3: semantic_match scoring
# -------------------------


def test_semantic_match_scoring_disabled_keeps_total_unchanged():
    profile = PPEProfile(
        trip_type="honeymoon",
        vibe="relaxed",
        budget_tier="luxury",
        start_date="2026-01-15",
        end_date="2026-01-20",
        duration_days=6,
        group_size=2,
        departure_point="Colombo",
        vibe_phrases=["quiet beach", "sunset views"],
    )
    result = _mapper().map_to_destinations(profile)
    assert result.scoring_mode == "tags_only"
    assert all(item.breakdown.semantic_match is None for item in result.items)


def test_scorer_uses_semantic_match_when_provided():
    scorer = DestinationScorer()
    profile = PPEProfile(
        trip_type="family",
        vibe="relaxed",
        budget_tier="mid",
        duration_days=5,
        group_size=2,
        departure_point="Colombo",
    )
    vibe = VibeProfileBuilder().build(profile)
    dest = DestinationProfile(
        area_id="test",
        name="Test",
        district="Test",
        region="test",
        latitude=7.0,
        longitude=80.0,
        tags={"beach": 0.8, "family_friendly": 0.7},
        price_level=2,
        crowd_level=2,
        month_suitability=[0.6] * 12,
        typical_stay_days_min=2,
        typical_stay_days_max=4,
        accessibility_score=0.7,
        hours_from_colombo=2.0,
        evidence_score=0.5,
        source="seed",
    )
    without = scorer.score(profile, vibe, dest, semantic_match=None)
    with_sem = scorer.score(profile, vibe, dest, semantic_match=0.9)
    assert without.semantic_match is None
    assert with_sem.semantic_match == 0.9
    # default semantic weight is 0.0 so total remains unchanged
    assert with_sem.total == without.total


def test_compute_semantic_scores_minmax_and_aggregation():
    np = pytest.importorskip("numpy")
    from app.onboarding.vibe_destination_mapping.embeddings import compute_semantic_scores

    q = np.array([[1.0, 0.0], [0.8, 0.2]], dtype=np.float32)
    a = np.array([[1.0, 0.0], [0.0, 1.0], [0.5, 0.5]], dtype=np.float32)
    mean_scores = compute_semantic_scores(q, ["a", "b", "c"], a, aggregation="mean", normalisation="minmax")
    max_scores = compute_semantic_scores(q, ["a", "b", "c"], a, aggregation="max", normalisation="minmax")
    assert set(mean_scores) == {"a", "b", "c"}
    assert 0.0 <= mean_scores["b"] <= mean_scores["c"] <= mean_scores["a"] <= 1.0
    assert mean_scores["a"] == 1.0
    assert mean_scores["b"] == 0.0
    assert max_scores["a"] == 1.0
    assert max_scores["b"] == 0.0


def test_mapper_semantic_enabled_with_fake_provider_uses_semantic_match(tmp_path):
    np = pytest.importorskip("numpy")
    import yaml
    from app.onboarding.vibe_destination_mapping.embeddings import FakeEmbeddingProvider

    cfg = load_config()
    cfg = json.loads(json.dumps(cfg))
    cfg["semantic"]["enabled"] = True
    cfg["semantic"]["provider"] = "fake"
    cfg["semantic"]["normalisation"] = "minmax"
    cfg["semantic"]["phrase_aggregation"] = "mean"
    cfg["scoring_weights"]["semantic_match"] = 0.15
    total_w = sum(float(v) for v in cfg["scoring_weights"].values())
    for k in cfg["scoring_weights"]:
        cfg["scoring_weights"][k] = float(cfg["scoring_weights"][k]) / total_w

    desc_path = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "data" / "seed_area_descriptions.json"
    payload = json.loads(desc_path.read_text(encoding="utf-8"))
    descriptions = payload["descriptions"]
    area_ids = sorted(descriptions.keys())
    provider = FakeEmbeddingProvider()
    vectors = provider.embed([descriptions[a] for a in area_ids], kind="passage")

    emb_path = tmp_path / "area_embeddings.npz"
    meta_path = tmp_path / "embedding_meta.json"
    np.savez(emb_path, area_ids=np.asarray(area_ids, dtype=str), vectors=vectors)
    meta_path.write_text(json.dumps({
        "model": provider.name,
        "dim": provider.dim,
        "text_hashes": {a: __import__("hashlib").sha256(descriptions[a].encode("utf-8")).hexdigest() for a in area_ids},
    }), encoding="utf-8")

    cfg["semantic"]["embeddings_path"] = str(emb_path)
    cfg["semantic"]["embedding_meta_path"] = str(meta_path)
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    profile = PPEProfile(
        trip_type="solo",
        vibe="relaxed",
        budget_tier="mid",
        duration_days=5,
        group_size=1,
        departure_point="Colombo",
        vibe_phrases=["quiet beach sunset", "relaxing ocean views"],
    )
    result = VibeToDestinationMapper(config_path=str(cfg_path), repository=SeedProfileRepository()).map_to_destinations(profile)
    assert result.scoring_mode == "hybrid"
    assert result.items
    assert all(item.breakdown.semantic_match is not None for item in result.items)
    assert all(0.0 <= float(item.breakdown.semantic_match) <= 1.0 for item in result.items)


def test_mapper_semantic_enabled_without_phrases_falls_back(tmp_path):
    np = pytest.importorskip("numpy")
    import yaml

    cfg = load_config()
    cfg = json.loads(json.dumps(cfg))
    cfg["semantic"]["enabled"] = True
    cfg["semantic"]["provider"] = "fake"
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    profile = PPEProfile(
        trip_type="solo",
        vibe="relaxed",
        budget_tier="mid",
        duration_days=5,
        group_size=1,
        departure_point="Colombo",
        vibe_phrases=[],
    )
    result = VibeToDestinationMapper(config_path=str(cfg_path), repository=SeedProfileRepository()).map_to_destinations(profile)
    assert result.scoring_mode == "tags_only"
    assert all(item.breakdown.semantic_match is None for item in result.items)
    assert any("no vibe_phrases" in n.lower() or "vibe_phrases" in n.lower() for n in result.notes)


# -------------------------
# Step 4: calibrated shortlist
# -------------------------


def test_shortlist_calibration_disabled_by_default():
    cfg = load_config()
    cal = cfg.get("shortlist_calibration", {})
    assert cal.get("enabled") is False
    assert float(cal.get("min_score", 0.0)) == 0.0


def test_shortlist_calibration_disabled_keeps_diagnostics_empty():
    profile = PPEProfile(
        trip_type="family",
        vibe="relaxed",
        budget_tier="mid",
        duration_days=5,
        group_size=2,
        departure_point="Colombo",
    )
    result = _mapper().map_to_destinations(profile)
    assert result.selection_diagnostics == {}


def test_shortlist_calibration_enabled_populates_diagnostics_and_filters(tmp_path):
    import yaml

    cfg = load_config()
    cfg = json.loads(json.dumps(cfg))
    cfg["shortlist_calibration"]["enabled"] = True
    cfg["shortlist_calibration"]["min_score"] = 0.95  # deliberately aggressive
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    profile = PPEProfile(
        trip_type="family",
        vibe="relaxed",
        budget_tier="mid",
        duration_days=5,
        group_size=2,
        departure_point="Colombo",
    )
    result = VibeToDestinationMapper(config_path=str(cfg_path), repository=SeedProfileRepository()).map_to_destinations(profile)
    # diagnostics populated when enabled
    assert result.selection_diagnostics.get("candidate_count", 0) > 0
    assert "score_min" in result.selection_diagnostics
    assert "score_max" in result.selection_diagnostics
    assert "score_mean" in result.selection_diagnostics
    assert "score_spread" in result.selection_diagnostics
    # aggressive threshold triggers safety fallback, not empty shortlist
    assert len(result.items) > 0
    assert result.selection_diagnostics.get("min_score_fallback_used") == 1.0


def test_shortlist_calibration_enabled_min_score_filters_when_safe(tmp_path):
    import yaml

    cfg = load_config()
    cfg = json.loads(json.dumps(cfg))
    cfg["shortlist_calibration"]["enabled"] = True
    cfg["shortlist_calibration"]["min_score"] = 0.0
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    profile = PPEProfile(
        trip_type="solo",
        vibe="cultural",
        budget_tier="budget",
        duration_days=5,
        group_size=1,
        departure_point="Colombo",
    )
    result = VibeToDestinationMapper(config_path=str(cfg_path), repository=SeedProfileRepository()).map_to_destinations(profile)
    assert result.selection_diagnostics.get("candidate_count", 0) >= result.selection_diagnostics.get("kept_count", 0)
    assert "filtered_out_below_min_score" not in result.selection_diagnostics  # min_score 0 means no filtering


# -------------------------
# Step 5: counterfactuals (explicit call)
# -------------------------


def test_counterfactuals_empty_by_default():
    profile = PPEProfile(
        trip_type="family",
        vibe="relaxed",
        budget_tier="mid",
        duration_days=5,
        group_size=2,
        departure_point="Colombo",
    )
    result = _mapper().map_to_destinations(profile)
    assert result.counterfactuals == []


def test_counterfactuals_explicit_call_returns_items():
    mapper = _mapper()
    profile = PPEProfile(
        trip_type="family",
        vibe="relaxed",
        budget_tier="mid",
        duration_days=5,
        group_size=2,
        departure_point="Colombo",
        avoid_tags=["nightlife"],
    )
    base = mapper.map_to_destinations(profile)
    cfs = mapper.counterfactuals(profile, base_result=base, max_items=3)
    assert isinstance(cfs, list)
    assert len(cfs) <= 3
    assert all(hasattr(cf, "change") and hasattr(cf, "effect_text") for cf in cfs)
    # at least one perturbation should produce a counterfactual for this profile
    assert len(cfs) >= 1
    assert all(cf.direction in {"promoted", "demoted", "unchanged"} for cf in cfs)


def test_counterfactuals_are_deterministic():
    mapper = _mapper()
    profile = PPEProfile(
        trip_type="honeymoon",
        vibe="relaxed",
        budget_tier="luxury",
        duration_days=6,
        group_size=2,
        departure_point="Colombo",
    )
    base = mapper.map_to_destinations(profile)
    a = [cf.model_dump() for cf in mapper.counterfactuals(profile, base_result=base, max_items=3)]
    b = [cf.model_dump() for cf in mapper.counterfactuals(profile, base_result=base, max_items=3)]
    assert a == b


# -------------------------
# Step 3 fixes: semantic matcher
# -------------------------


def test_semantic_provider_constructed_once_across_multiple_calls(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    import yaml
    import app.onboarding.vibe_destination_mapping.semantic as semantic_mod

    class CountingFakeProvider(semantic_mod.FakeEmbeddingProvider):
        created = 0

        def __init__(self, *args, **kwargs):
            type(self).created += 1
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(semantic_mod, "FakeEmbeddingProvider", CountingFakeProvider)

    cfg = load_config()
    cfg = json.loads(json.dumps(cfg))
    cfg["semantic"]["enabled"] = True
    cfg["semantic"]["provider"] = "fake"
    cfg["semantic"]["normalisation"] = "minmax"
    cfg["scoring_weights"]["semantic_match"] = 0.15
    total_w = sum(float(v) for v in cfg["scoring_weights"].values())
    for k in cfg["scoring_weights"]:
        cfg["scoring_weights"][k] = float(cfg["scoring_weights"][k]) / total_w

    desc_path = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "data" / "seed_area_descriptions.json"
    payload = json.loads(desc_path.read_text(encoding="utf-8"))
    descriptions = payload["descriptions"]
    area_ids = sorted(descriptions.keys())
    provider = semantic_mod.FakeEmbeddingProvider()
    vectors = provider.embed([descriptions[a] for a in area_ids], kind="passage")
    emb_path = tmp_path / "area_embeddings.npz"
    meta_path = tmp_path / "embedding_meta.json"
    np.savez(emb_path, area_ids=np.asarray(area_ids, dtype=str), vectors=vectors)
    meta_path.write_text(json.dumps({
        "model": provider.name,
        "dim": provider.dim,
        "text_hashes": {a: __import__("hashlib").sha256(descriptions[a].encode("utf-8")).hexdigest() for a in area_ids},
    }), encoding="utf-8")
    cfg["semantic"]["embeddings_path"] = str(emb_path)
    cfg["semantic"]["embedding_meta_path"] = str(meta_path)
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    mapper = VibeToDestinationMapper(config_path=str(cfg_path), repository=SeedProfileRepository())
    profile = PPEProfile(
        trip_type="solo", vibe="relaxed", budget_tier="mid", duration_days=5,
        group_size=1, departure_point="Colombo", vibe_phrases=["quiet beach", "relaxing ocean"],
    )
    mapper.map_to_destinations(profile)
    mapper.map_to_destinations(profile)
    mapper.counterfactuals(profile, max_items=2)
    # 1 for the real matcher provider (+1 above in test setup to build vectors)
    assert CountingFakeProvider.created == 2


def test_missing_embeddings_get_neutral_05_and_single_assumption(tmp_path):
    np = pytest.importorskip("numpy")
    import yaml
    from app.onboarding.vibe_destination_mapping.embeddings import FakeEmbeddingProvider

    cfg = load_config()
    cfg = json.loads(json.dumps(cfg))
    cfg["semantic"]["enabled"] = True
    cfg["semantic"]["provider"] = "fake"
    cfg["scoring_weights"]["semantic_match"] = 0.15
    total_w = sum(float(v) for v in cfg["scoring_weights"].values())
    for k in cfg["scoring_weights"]:
        cfg["scoring_weights"][k] = float(cfg["scoring_weights"][k]) / total_w

    desc_path = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "data" / "seed_area_descriptions.json"
    payload = json.loads(desc_path.read_text(encoding="utf-8"))
    descriptions = payload["descriptions"]
    # Only embed some areas to force missing.
    area_ids = sorted(descriptions.keys())[:10]
    provider = FakeEmbeddingProvider()
    vectors = provider.embed([descriptions[a] for a in area_ids], kind="passage")
    emb_path = tmp_path / "area_embeddings.npz"
    meta_path = tmp_path / "embedding_meta.json"
    np.savez(emb_path, area_ids=np.asarray(area_ids, dtype=str), vectors=vectors)
    meta_path.write_text(json.dumps({"model": provider.name, "dim": provider.dim, "text_hashes": {}}), encoding="utf-8")
    cfg["semantic"]["embeddings_path"] = str(emb_path)
    cfg["semantic"]["embedding_meta_path"] = str(meta_path)
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    profile = PPEProfile(
        trip_type="solo", vibe="mixed", budget_tier="mid", duration_days=5,
        group_size=1, departure_point="Colombo", vibe_phrases=["culture heritage", "scenic views"],
    )
    result = VibeToDestinationMapper(config_path=str(cfg_path), repository=SeedProfileRepository()).map_to_destinations(profile)
    assert result.scoring_mode == "hybrid"
    assert all(item.breakdown.semantic_match is not None for item in result.items)
    missing_assumptions = [a for a in result.assumptions if "missing embeddings" in a.lower() and "neutral 0.5" in a.lower()]
    assert len(missing_assumptions) == 1
    # Missing areas should be neutral 0.5 when they appear
    missing_ids = set(descriptions.keys()) - set(area_ids)
    for item in list(result.items) + list(result.reserve):
        if item.area_id in missing_ids:
            assert item.breakdown.semantic_match == 0.5


def test_best_phrase_reason_appears_for_top_third_when_semantic_active(tmp_path):
    np = pytest.importorskip("numpy")
    import yaml
    from app.onboarding.vibe_destination_mapping.embeddings import FakeEmbeddingProvider

    cfg = load_config()
    cfg = json.loads(json.dumps(cfg))
    cfg["semantic"]["enabled"] = True
    cfg["semantic"]["provider"] = "fake"
    cfg["scoring_weights"]["semantic_match"] = 0.15
    total_w = sum(float(v) for v in cfg["scoring_weights"].values())
    for k in cfg["scoring_weights"]:
        cfg["scoring_weights"][k] = float(cfg["scoring_weights"][k]) / total_w

    desc_path = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "data" / "seed_area_descriptions.json"
    payload = json.loads(desc_path.read_text(encoding="utf-8"))
    descriptions = payload["descriptions"]
    area_ids = sorted(descriptions.keys())
    provider = FakeEmbeddingProvider()
    vectors = provider.embed([descriptions[a] for a in area_ids], kind="passage")
    emb_path = tmp_path / "area_embeddings.npz"
    meta_path = tmp_path / "embedding_meta.json"
    np.savez(emb_path, area_ids=np.asarray(area_ids, dtype=str), vectors=vectors)
    meta_path.write_text(json.dumps({"model": provider.name, "dim": provider.dim, "text_hashes": {}}), encoding="utf-8")
    cfg["semantic"]["embeddings_path"] = str(emb_path)
    cfg["semantic"]["embedding_meta_path"] = str(meta_path)
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    profile = PPEProfile(
        trip_type="honeymoon", vibe="relaxed", budget_tier="mid", duration_days=5,
        group_size=2, departure_point="Colombo", vibe_phrases=["quiet beach sunset", "romantic scenic views"],
    )
    result = VibeToDestinationMapper(config_path=str(cfg_path), repository=SeedProfileRepository()).map_to_destinations(profile)
    assert result.items
    top_third_cutoff = max(1, (len(result.items) + 2) // 3)
    top_items = result.items[:top_third_cutoff]
    assert any(any("Matches your vibe:" in r for r in item.reasons_for) for item in top_items)


def test_semantic_model_mismatch_falls_back_to_tags_only_with_note(tmp_path):
    np = pytest.importorskip("numpy")
    import yaml
    from app.onboarding.vibe_destination_mapping.embeddings import FakeEmbeddingProvider

    cfg = load_config()
    cfg = json.loads(json.dumps(cfg))
    cfg["semantic"]["enabled"] = True
    cfg["semantic"]["provider"] = "fake"
    cfg["semantic"]["model_name"] = "some-other-model"

    desc_path = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "data" / "seed_area_descriptions.json"
    payload = json.loads(desc_path.read_text(encoding="utf-8"))
    descriptions = payload["descriptions"]
    area_ids = sorted(descriptions.keys())
    provider = FakeEmbeddingProvider()  # name is fake-hashed-bow-dim64
    vectors = provider.embed([descriptions[a] for a in area_ids], kind="passage")
    emb_path = tmp_path / "area_embeddings.npz"
    meta_path = tmp_path / "embedding_meta.json"
    np.savez(emb_path, area_ids=np.asarray(area_ids, dtype=str), vectors=vectors)
    # store model name intentionally different
    meta_path.write_text(json.dumps({"model": "different-model", "dim": provider.dim, "text_hashes": {}}), encoding="utf-8")
    cfg["semantic"]["embeddings_path"] = str(emb_path)
    cfg["semantic"]["embedding_meta_path"] = str(meta_path)
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    profile = PPEProfile(
        trip_type="solo", vibe="relaxed", budget_tier="mid", duration_days=5,
        group_size=1, departure_point="Colombo", vibe_phrases=["quiet beach"],
    )
    result = VibeToDestinationMapper(config_path=str(cfg_path), repository=SeedProfileRepository()).map_to_destinations(profile)
    assert result.scoring_mode == "tags_only"
    assert all(item.breakdown.semantic_match is None for item in result.items)
    assert any("does not match provider" in n.lower() or "model" in n.lower() and "fell back" in n.lower() for n in result.notes)


def test_semantic_dimension_mismatch_falls_back_to_tags_only_with_note(tmp_path):
    np = pytest.importorskip("numpy")
    import yaml
    from app.onboarding.vibe_destination_mapping.embeddings import FakeEmbeddingProvider

    cfg = load_config()
    cfg = json.loads(json.dumps(cfg))
    cfg["semantic"]["enabled"] = True
    cfg["semantic"]["provider"] = "fake"

    desc_path = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "data" / "seed_area_descriptions.json"
    payload = json.loads(desc_path.read_text(encoding="utf-8"))
    descriptions = payload["descriptions"]
    area_ids = sorted(descriptions.keys())
    provider = FakeEmbeddingProvider()
    vectors = provider.embed([descriptions[a] for a in area_ids], kind="passage")
    emb_path = tmp_path / "area_embeddings.npz"
    meta_path = tmp_path / "embedding_meta.json"
    np.savez(emb_path, area_ids=np.asarray(area_ids, dtype=str), vectors=vectors)
    # matching model name but wrong dim
    meta_path.write_text(json.dumps({"model": provider.name, "dim": 32, "text_hashes": {}}), encoding="utf-8")
    cfg["semantic"]["embeddings_path"] = str(emb_path)
    cfg["semantic"]["embedding_meta_path"] = str(meta_path)
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    profile = PPEProfile(
        trip_type="solo", vibe="relaxed", budget_tier="mid", duration_days=5,
        group_size=1, departure_point="Colombo", vibe_phrases=["quiet beach"],
    )
    result = VibeToDestinationMapper(config_path=str(cfg_path), repository=SeedProfileRepository()).map_to_destinations(profile)
    assert result.scoring_mode == "tags_only"
    assert all(item.breakdown.semantic_match is None for item in result.items)
    assert any("dimension mismatch" in n.lower() for n in result.notes)


def test_scoring_weights_sum_to_one_in_all_modes():
    cfg = load_config()
    weights = cfg.get("scoring_weights", {})
    assert abs(sum(float(v) for v in weights.values()) - 1.0) < 1e-9
    # semantic enabled mode with explicit non-zero semantic weight should also sum to 1
    cfg2 = json.loads(json.dumps(cfg))
    cfg2["semantic"]["enabled"] = True
    cfg2["scoring_weights"]["semantic_match"] = 0.15
    # simulate expected config: others rebalanced
    remaining = 1.0 - 0.15
    non_sem = {k: v for k, v in cfg2["scoring_weights"].items() if k != "semantic_match"}
    s = sum(float(v) for v in non_sem.values())
    for k in non_sem:
        cfg2["scoring_weights"][k] = float(cfg2["scoring_weights"][k]) / s * remaining
    assert abs(sum(float(v) for v in cfg2["scoring_weights"].values()) - 1.0) < 1e-9


# -------------------------
# Step 6: stability confidence
# -------------------------


def test_stability_disabled_by_default_keeps_item_stability_none():
    cfg = load_config()
    assert (cfg.get("stability") or {}).get("enabled") is False
    profile = PPEProfile(
        trip_type="family", vibe="relaxed", budget_tier="mid", duration_days=5,
        group_size=2, departure_point="Colombo",
    )
    result = _mapper().map_to_destinations(profile)
    assert all(item.stability is None for item in result.items)
    assert "stability_conf" not in result.confidence_breakdown


def test_stability_enabled_sets_item_stability_and_confidence_breakdown(tmp_path):
    import yaml

    cfg = load_config()
    cfg = json.loads(json.dumps(cfg))
    cfg["stability"]["enabled"] = True
    cfg["stability"]["perturbations"] = 8
    cfg["stability"]["epsilon"] = 0.05
    cfg["stability"]["seed"] = 42
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    profile = PPEProfile(
        trip_type="family", vibe="relaxed", budget_tier="mid", duration_days=5,
        group_size=2, departure_point="Colombo",
    )
    result = VibeToDestinationMapper(config_path=str(cfg_path), repository=SeedProfileRepository()).map_to_destinations(profile)
    assert result.items
    assert all(item.stability is not None for item in result.items)
    assert all(0.0 <= float(item.stability) <= 1.0 for item in result.items)
    assert "stability_conf" in result.confidence_breakdown
    assert 0.0 <= float(result.confidence_breakdown["stability_conf"]) <= 1.0
    assert "stability=" in result.confidence_explanation.lower() or "stability" in result.confidence_explanation.lower()


def test_stability_enabled_is_deterministic(tmp_path):
    import yaml

    cfg = load_config()
    cfg = json.loads(json.dumps(cfg))
    cfg["stability"]["enabled"] = True
    cfg["stability"]["perturbations"] = 6
    cfg["stability"]["epsilon"] = 0.05
    cfg["stability"]["seed"] = 123
    cfg_path = tmp_path / "config.yaml"
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False), encoding="utf-8")

    profile = PPEProfile(
        trip_type="solo", vibe="cultural", budget_tier="budget", duration_days=5,
        group_size=1, departure_point="Colombo",
    )
    mapper = VibeToDestinationMapper(config_path=str(cfg_path), repository=SeedProfileRepository())
    a = mapper.map_to_destinations(profile)
    b = mapper.map_to_destinations(profile)
    assert [(i.area_id, i.stability) for i in a.items] == [(i.area_id, i.stability) for i in b.items]
    assert a.confidence_breakdown["stability_conf"] == b.confidence_breakdown["stability_conf"]


# -------------------------
# Step 7: evaluation harness
# -------------------------


def test_evaluation_metrics_basic():
    from app.onboarding.vibe_destination_mapping.evaluation import hit_at_k, ndcg_at_k, unacceptable_rate_at_k

    pred = ["a", "b", "c", "d", "e"]
    acceptable = ["c", "a"]
    assert hit_at_k(pred, acceptable, 1) == 1.0
    assert hit_at_k(pred, acceptable, 3) == 1.0
    assert hit_at_k(["x", "y"], acceptable, 2) == 0.0
    assert 0.0 <= ndcg_at_k(pred, acceptable, 5) <= 1.0
    assert ndcg_at_k(pred, acceptable, 5) > 0.0
    assert unacceptable_rate_at_k(pred, ["b"], 5) == 0.2
    assert unacceptable_rate_at_k([], ["b"], 5) == 0.0


def test_evaluation_harness_compare_runs_on_dev_scenarios():
    from app.onboarding.vibe_destination_mapping.baselines import PopularityBaseline, RandomBaseline, RuleTableBaseline, TagOnlyBaseline
    from app.onboarding.vibe_destination_mapping.evaluation import EvaluationHarness, SEED_DATA_WARNING

    scenarios_path = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "data" / "dev_scenarios.json"
    harness = EvaluationHarness.from_file(scenarios_path)
    assert len(harness.scenarios) >= 1

    repo = SeedProfileRepository()
    systems = {
        "mapper": VibeToDestinationMapper(repository=repo).map_to_destinations,
        "rule_table": RuleTableBaseline(repository=repo).map_to_destinations,
        "popularity": PopularityBaseline(repository=repo).map_to_destinations,
        "random_seed42": RandomBaseline(repository=repo, seed=42).map_to_destinations,
        "tag_only": TagOnlyBaseline(repository=repo).map_to_destinations,
    }
    report = harness.compare(systems)

    assert report["warning"] == SEED_DATA_WARNING
    assert "SEED DATA" in report["warning"]
    assert report["n_scenarios"] == len(harness.scenarios)
    assert len(report["systems"]) == 5
    names = [s["summary"]["system"] for s in report["systems"]]
    assert names == ["mapper", "rule_table", "popularity", "random_seed42", "tag_only"]
    for sys in report["systems"]:
        summary = sys["summary"]
        assert 0.0 <= summary["hit@3"] <= 1.0
        assert 0.0 <= summary["hit@5"] <= 1.0
        assert 0.0 <= summary["ndcg@5"] <= 1.0
        assert 0.0 <= summary["unacceptable_rate@5"] <= 1.0
        assert summary["n_scenarios"] == len(harness.scenarios)
        assert len(sys["per_scenario"]) == len(harness.scenarios)


def test_evaluation_harness_is_deterministic_for_fixed_seed_baseline():
    from app.onboarding.vibe_destination_mapping.baselines import RandomBaseline
    from app.onboarding.vibe_destination_mapping.evaluation import EvaluationHarness

    scenarios_path = BACKEND_ROOT / "app" / "onboarding" / "vibe_destination_mapping" / "data" / "dev_scenarios.json"
    harness = EvaluationHarness.from_file(scenarios_path)
    repo = SeedProfileRepository()
    fn = RandomBaseline(repository=repo, seed=42).map_to_destinations
    a = harness.evaluate_system("random", fn)
    b = harness.evaluate_system("random", fn)

    # Runtime is naturally variable; compare deterministic outputs.
    a_summary = dict(a["summary"])
    b_summary = dict(b["summary"])
    a_summary.pop("avg_runtime_ms", None)
    b_summary.pop("avg_runtime_ms", None)
    assert a_summary == b_summary
    a_rows = [{k: v for k, v in row.items() if k != "runtime_ms"} for row in a["per_scenario"]]
    b_rows = [{k: v for k, v in row.items() if k != "runtime_ms"} for row in b["per_scenario"]]
    assert a_rows == b_rows


# -------------------------
# Step 8: determinism / latency
# -------------------------


def test_mapper_is_deterministic_end_to_end_for_same_input():
    profile = PPEProfile(
        trip_type="friends",
        vibe="mixed",
        budget_per_person_per_day=60,
        budget_currency="USD",
        budget_tier="mid",
        start_date="2026-01-10",
        end_date="2026-01-11",
        duration_days=2,
        group_size=3,
        departure_point="Colombo",
        field_confidence={"trip_type": 0.8, "vibe": 0.8},
    )
    mapper = VibeToDestinationMapper(repository=SeedProfileRepository())
    a = mapper.map_to_destinations(profile)
    b = mapper.map_to_destinations(profile)

    sig = lambda r: {
        "primary": [(i.area_id, i.rank, i.score, i.selection_reason) for i in r.items],
        "reserve": [(i.area_id, i.rank, i.score) for i in r.reserve],
        "confidence": r.overall_confidence,
        "confidence_breakdown": r.confidence_breakdown,
        "assumptions": r.assumptions,
        "notes": r.notes,
        "scoring_mode": r.scoring_mode,
    }
    assert sig(a) == sig(b)


# -------------------------
# Property tests (seeded random, no hypothesis)
# -------------------------


def test_property_seeded_random_valid_profiles_200():
    # Generator lives in scripts/profile_test_helpers.py (dev-only helper).
    import sys
    scripts_dir = str(BACKEND_ROOT / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    from profile_test_helpers import generate_profiles

    from app.onboarding.vibe_destination_mapping.utils import target_shortlist_size

    repo = SeedProfileRepository()
    mapper = VibeToDestinationMapper(repository=repo)
    config = load_config()
    profiles = generate_profiles(n=200, seed=42)
    assert len(profiles) == 200

    known_ids = {d.area_id for d in repo.get_all()}

    for idx, profile in enumerate(profiles):
        result = mapper.map_to_destinations(profile)

        primary_ids = [item.area_id for item in result.items]
        reserve_ids = [item.area_id for item in result.reserve]
        all_ids = primary_ids + reserve_ids

        # no duplicates
        assert len(all_ids) == len(set(all_ids)), f"duplicate ids at profile #{idx}: {all_ids}"

        # primary and reserve disjoint
        assert set(primary_ids).isdisjoint(set(reserve_ids)), f"overlap at profile #{idx}"

        # excluded areas never appear in primary or reserve
        excluded = set(profile.exclude_areas or [])
        assert excluded.isdisjoint(set(all_ids)), f"excluded area appeared at profile #{idx}"

        # all scores and confidence within [0,1]
        assert 0.0 <= float(result.overall_confidence) <= 1.0
        for item in list(result.items) + list(result.reserve):
            assert 0.0 <= float(item.score) <= 1.0
            assert 0.0 <= float(item.breakdown.total) <= 1.0
            assert 0.0 <= float(item.evidence_score) <= 1.0
            for comp_name in ["tag_match", "budget_fit", "season_fit", "stay_fit", "practical_fit"]:
                comp = getattr(item.breakdown, comp_name)
                assert 0.0 <= float(comp) <= 1.0
            if item.breakdown.semantic_match is not None:
                assert 0.0 <= float(item.breakdown.semantic_match) <= 1.0

        # primary size follows shortlist-size rule (use normalized profile, same as mapper)
        normalized_profile, _ = mapper.adapter.adapt(profile)
        target = target_shortlist_size(normalized_profile.duration_days, config)
        assert len(primary_ids) <= target
        # if there are fewer than target, it should be because not enough candidates remained
        if len(primary_ids) < target:
            # All non-excluded known areas ended up either selected, reserved, or removed/restored logic means
            # there simply weren't enough eligible candidates.
            assert len(primary_ids) + len(reserve_ids) <= len(known_ids - excluded)

        # must-include areas appear unless excluded, unknown, or notes say why
        notes_text = "\n".join(result.notes + result.assumptions)
        for must_id in (profile.must_include_areas or []):
            if must_id in excluded:
                assert must_id not in all_ids
                assert must_id in notes_text
                continue
            if must_id not in known_ids:
                assert must_id not in all_ids
                assert must_id in notes_text
                continue
            # known and not excluded: should appear in primary or reserve (builder prefers primary),
            # but if not present there must be an explanatory note.
            if must_id not in all_ids:
                assert must_id in notes_text, f"must-include {must_id} missing without note at profile #{idx}"


def test_demo_vibe_mapping_script_runs_on_example_and_exits_zero(monkeypatch, capsys):
    """Mock-only: demo script runs on a built-in example and exits 0 (no database)."""
    import importlib.util

    script_path = BACKEND_ROOT / "scripts" / "demo_vibe_mapping.py"
    spec = importlib.util.spec_from_file_location("demo_vibe_mapping_testmod", script_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)

    # Force deterministic, DB-free execution: use the real mapper logic pinned to seed.
    from app.onboarding.vibe_destination_mapping.repository import SeedProfileRepository
    from app.onboarding.vibe_destination_mapping.utils import load_config

    real_mapper = VibeToDestinationMapper(repository=SeedProfileRepository(config=load_config(CONFIG_PATH)))
    monkeypatch.setattr(mod, "VibeToDestinationMapper", lambda: real_mapper)

    exit_code = mod.main(["--example", "honeymoon_relaxed"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Data source used:" in captured.out
    assert "Primary areas:" in captured.out
    assert "overall_confidence" not in captured.out
