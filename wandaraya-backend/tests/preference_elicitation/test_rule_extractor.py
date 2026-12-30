from __future__ import annotations

from datetime import date

import pytest

from app.onboarding.preference_elicitation.config import load_config
from app.onboarding.preference_elicitation.models import ChatMessage
from app.onboarding.preference_elicitation.rule_extractor import extract_rules


CFG = load_config()
REF_DATE = date(2026, 12, 18)


def _msg(
    message_id: str,
    text: str,
    *,
    member_id: str = "u1",
    normalised_text: str = "",
    language: str = "en",
) -> ChatMessage:
    return ChatMessage(
        message_id=message_id,
        member_id=member_id,
        original_text=text,
        normalised_text=normalised_text,
        language=language,
    )


def _field_values(result, name: str):
    return [f.value for f in result.fields if f.field_name == name and f.value is not None]


def _field(result, name: str):
    return [f for f in result.fields if f.field_name == name]


@pytest.mark.parametrize(
    "msg,expected_tag",
    [
        (_msg("m1", "We want a beach trip", language="en"), "beach"),
        (_msg("m2", "මුහුද ළඟ trip එකක්", language="si"), "beach"),  # si draft text in test
        (_msg("m3", "beach ekak yamu", language="mixed"), "beach"),
        (_msg("m4", "let's go hiking in the hills", language="en"), "hiking"),
        (_msg("m5", "safari ekak balanna", language="mixed"), "wildlife"),
        (_msg("m6", "tea estate ekak visit karamu", language="mixed"), "tea_country"),
    ],
)
def test_tag_keyword_detection_table(msg, expected_tag) -> None:
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    assert expected_tag in result.member_top_interests.get(msg.member_id, [])
    tag_fields = [f for f in result.fields if f.field_name == "interest_tag" and f.value == expected_tag]
    assert tag_fields, f"expected interest_tag {expected_tag}"
    assert tag_fields[0].evidence_snippet
    assert tag_fields[0].evidence_source in {"original", "normalised"}


@pytest.mark.parametrize(
    "msg,forbidden_tag",
    [
        (_msg("fp1", "we can travel in season", language="en"), "beach"),
        (_msg("fp2", "our team is ready", language="en"), "tea_country"),
        (_msg("fp3", "I will steam the rice", language="en"), "tea_country"),
    ],
)
def test_tag_keyword_false_positives(msg, forbidden_tag) -> None:
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    tags = result.member_top_interests.get(msg.member_id, [])
    assert forbidden_tag not in tags


def test_keyword_match_uses_both_texts_and_records_source() -> None:
    msg = _msg("m1", "we want a relaxing trip", normalised_text="beach holiday", language="mixed")
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    beach = [f for f in result.fields if f.field_name == "interest_tag" and f.value == "beach"][0]
    assert beach.evidence_source == "normalised"
    assert beach.evidence_snippet.lower() == "beach"


def test_area_name_detection_en_si_mixed() -> None:
    msgs = [
        _msg("a1", "Let's go to Ella", language="en"),
        _msg("a2", "ඇල්ල යමු", language="si"),
        _msg("a3", "Arugam Bay eka plan karamu", language="mixed"),
    ]
    result = extract_rules(msgs, CFG, reference_date=REF_DATE)
    areas = _field_values(result, "must_include_areas")
    assert "ella" in areas
    assert "arugam_bay" in areas


def test_group_size_not_confused_with_days_or_money() -> None:
    msg = _msg("g1", "5 days trip, budget 5000 USD, we are 4 people")
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    sizes = _field_values(result, "group_size")
    assert 4 in sizes
    assert 5 not in sizes
    assert 5000 not in sizes


def test_group_size_adults_and_children_sum() -> None:
    msg = _msg("g2", "2 adults and 2 kids going")
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    assert 4 in _field_values(result, "group_size")
    assert True in _field_values(result, "has_children")


def test_budget_per_person_per_day_extracted_exactly() -> None:
    msg = _msg("b1", "Budget is USD 50 per person per day")
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    assert 50.0 in _field_values(result, "budget_per_person_per_day")
    assert "USD" in _field_values(result, "budget_currency")
    assert not result.flagged_budgets


def test_budget_lkr_total_not_converted_without_group_and_duration() -> None:
    msg = _msg("b2", "Total budget is Rs 50000")
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    assert "budget_per_person_per_day" not in [f.field_name for f in result.fields if f.value is not None]
    assert "LKR" in _field_values(result, "budget_currency")
    assert result.flagged_budgets
    assert result.flagged_budgets[0]["currency"] == "LKR"
    assert result.flagged_budgets[0]["scope"] in {"total", "unknown", "per_person_trip", "per_day_unspecified"}
    assert any("not converted" in a.lower() for a in result.assumptions)


def test_budget_total_converted_only_when_group_and_duration_known() -> None:
    msgs = [
        _msg("b3a", "We are 4 people"),
        _msg("b3b", "5 days trip"),
        _msg("b3c", "Total budget 40000 LKR"),
    ]
    result = extract_rules(msgs, CFG, reference_date=REF_DATE)
    pppd = _field_values(result, "budget_per_person_per_day")
    assert pppd
    assert pppd[0] == pytest.approx(2000.0)
    assert "LKR" in _field_values(result, "budget_currency")
    assert any("converted from total" in a.lower() for a in result.assumptions)


def test_budget_per_person_total_not_converted_without_duration() -> None:
    msg = _msg("b4", "USD 200 per person for the trip")
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    assert "budget_per_person_per_day" not in [f.field_name for f in result.fields if f.value is not None]
    assert result.flagged_budgets


def test_dates_iso_and_ambiguous() -> None:
    iso = _msg("d1", "We will go on 2026-12-25")
    result = extract_rules([iso], CFG, reference_date=REF_DATE)
    assert "2026-12-25" in _field_values(result, "start_date")

    ambiguous = _msg("d2", "Let's go on 03/04")
    result2 = extract_rules([ambiguous], CFG, reference_date=REF_DATE)
    start_vals = [f for f in result2.fields if f.field_name == "start_date"]
    assert start_vals
    assert start_vals[0].value is None
    assert start_vals[0].confidence <= 0.3
    assert "ambiguous" in (start_vals[0].note or "").lower()


def test_relative_date_not_guessed() -> None:
    msg = _msg("d3", "maybe next month")
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    starts = [f for f in result.fields if f.field_name == "start_date"]
    assert starts
    assert starts[0].value is None
    assert "not extracted" in (starts[0].note or "").lower()


def test_duration_and_nights() -> None:
    msg = _msg("dur1", "3 days in Ella")
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    assert 3 in _field_values(result, "duration_days")

    msg2 = _msg("dur2", "2 nights stay")
    result2 = extract_rules([msg2], CFG, reference_date=REF_DATE)
    dur = [f for f in result2.fields if f.field_name == "duration_days"][0]
    assert dur.value == 3
    assert "assumption" in (dur.note or "").lower()


def test_children_and_elderly_detection() -> None:
    msg = _msg("c1", "family trip with kids and grandma")
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    assert True in _field_values(result, "has_children")
    assert True in _field_values(result, "has_elderly")


def test_member_top_interests_per_member_allowed_tags_only() -> None:
    from app.onboarding.vibe_destination_mapping.tags import ALLOWED_TAG_SET

    msgs = [
        _msg("m1", "beach and surfing", member_id="u1"),
        _msg("m2", "wildlife safari", member_id="u2"),
    ]
    result = extract_rules(msgs, CFG, reference_date=REF_DATE)
    assert "u1" in result.member_top_interests
    assert "u2" in result.member_top_interests
    assert "beach" in result.member_top_interests["u1"]
    assert "surf" in result.member_top_interests["u1"]
    assert "wildlife" in result.member_top_interests["u2"]
    for member, tags in result.member_top_interests.items():
        assert set(tags).issubset(ALLOWED_TAG_SET), (member, tags)


def test_reference_date_is_required_no_datetime_now(tmp_path) -> None:
    # reference_date is a required arg (keyword-only); omitting it is a TypeError.
    msg = _msg("t1", "next month trip")
    with pytest.raises(TypeError):
        extract_rules([msg], CFG)  # type: ignore[call-arg]
