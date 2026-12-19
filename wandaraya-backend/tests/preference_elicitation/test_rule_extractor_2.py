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


def _values(result, name: str):
    return [f.value for f in result.fields if f.field_name == name and f.value is not None]


def _fields(result, name: str):
    return [f for f in result.fields if f.field_name == name]


# 1) Negation

@pytest.mark.parametrize(
    "msg,expected_avoid,forbidden_interest",
    [
        (_msg("n1", "I don't like beach trips", language="en"), "beach", "beach"),
        (_msg("n2", "no wildlife please", language="en"), "wildlife", "wildlife"),
        (_msg("n3", "avoid nightlife", language="en"), "nightlife", "nightlife"),
        (_msg("n4", "beach epa", language="mixed"), "beach", "beach"),  # singlish draft
        (_msg("n5", "මුහුද එපා", language="si"), "beach", "beach"),  # si draft
    ],
)
def test_negated_tag_becomes_avoid_not_interest(msg, expected_avoid, forbidden_interest) -> None:
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    avoids = _values(result, "avoid_tags")
    interests = _values(result, "interest_tag")
    assert expected_avoid in avoids
    assert forbidden_interest not in interests


def test_no_beach_more_hiking_gives_avoid_and_interest() -> None:
    # explicit case from review: "no beach, more hiking"
    msg = _msg("n6", "no beach, more hiking", language="en")
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    assert "beach" in _values(result, "avoid_tags")
    assert "beach" not in _values(result, "interest_tag")
    assert "hiking" in _values(result, "interest_tag")
    assert "hiking" not in _values(result, "avoid_tags")


def test_negated_area_becomes_exclude_not_must_include() -> None:
    msgs = [
        _msg("na1", "we don't want to go to Ella", language="en"),
        _msg("na2", "Ella epa", language="mixed"),  # singlish draft
        _msg("na3", "ඇල්ල යන්න එපා", language="si"),  # si draft, needs native review
    ]
    for msg in msgs:
        result = extract_rules([msg], CFG, reference_date=REF_DATE)
        assert "ella" not in _values(result, "must_include_areas"), msg.original_text
        assert "ella" in _values(result, "exclude_areas") or "ella" in _values(result, "mentioned_area"), msg.original_text


# 2) Area intent

@pytest.mark.parametrize(
    "msg,field_name",
    [
        (_msg("ai1", "We want to visit Kandy", language="en"), "must_include_areas"),
        (_msg("ai2", "Ella yamu", language="mixed"), "must_include_areas"),
        (_msg("ai3", "ගාල්ල යමු", language="si"), "must_include_areas"),  # si draft
        (_msg("ai4", "I heard about Kandy", language="en"), "mentioned_area"),
        (_msg("ai5", "avoid Galle", language="en"), "exclude_areas"),
    ],
)
def test_area_intent_controls_field(msg, field_name) -> None:
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    assert _values(result, field_name), (msg.original_text, [(f.field_name, f.value) for f in result.fields])


def test_plain_area_mention_is_low_confidence_not_must_include() -> None:
    msg = _msg("ai6", "Someone mentioned Kandy yesterday", language="en")
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    assert "kandy" not in _values(result, "must_include_areas")
    mentioned = [f for f in result.fields if f.field_name == "mentioned_area" and f.value == "kandy"]
    assert mentioned
    assert mentioned[0].confidence <= 0.4


# 3) Questions lower confidence and never set required fields

@pytest.mark.parametrize(
    "msg",
    [
        _msg("q1", "Do you like beach?", language="en"),
        _msg("q2", "beach ekak kamathida?", language="mixed"),
        _msg("q3", "මුහුදට යමුද?", language="si"),  # si draft
    ],
)
def test_question_lowers_confidence(msg) -> None:
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    # should still detect the tag but with lowered confidence
    tags = _fields(result, "interest_tag")
    avoids = _fields(result, "avoid_tags")
    mentions = _fields(result, "mentioned_area")
    all_fields = tags + avoids + mentions + _fields(result, "must_include_areas") + _fields(result, "exclude_areas")
    assert all_fields, "expected some extraction"
    for f in all_fields:
        assert f.confidence <= 0.5
        assert "question lowers confidence" in (f.note or "").lower()


def test_question_never_sets_required_fields() -> None:
    # Rules don't extract trip_type/vibe today, but guard must hold.
    msg = _msg("q4", "Is this a honeymoon trip?", language="en")
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    required = {"trip_type", "vibe"}
    assert not any(f.field_name in required for f in result.fields)


# 6) Ella ambiguous alias (ඇල්ල can mean waterfall)

def test_ella_ambiguous_alias_waterfall_not_selected_as_must_include() -> None:
    # Sinhala sentence about a waterfall elsewhere; should NOT select area Ella.
    msg = _msg("e1", "දිඹුලාගල ඇල්ල ලස්සනයි", language="si")  # "Dimbulagala waterfall is beautiful" (draft)
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    assert "ella" not in _values(result, "must_include_areas")
    # should be at most a low-confidence mention
    mentions = [f for f in result.fields if f.field_name == "mentioned_area" and f.value == "ella"]
    excludes = [f for f in result.fields if f.field_name == "exclude_areas" and f.value == "ella"]
    assert not excludes
    assert mentions
    assert mentions[0].confidence <= 0.3
    assert "ambiguous" in (mentions[0].note or "").lower()


def test_ella_ambiguous_alias_with_intent_is_cautious() -> None:
    # With explicit intent phrase, allow must_include but keep confidence cautious.
    msg = _msg("e2", "ඇල්ල යමු", language="si")  # "let's go to Ella" (draft)
    result = extract_rules([msg], CFG, reference_date=REF_DATE)
    must = [f for f in result.fields if f.field_name == "must_include_areas" and f.value == "ella"]
    assert must
    assert must[0].confidence <= 0.7
    assert "ambiguous" in (must[0].note or "").lower()
