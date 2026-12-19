from __future__ import annotations

from copy import deepcopy

import pytest

from app.onboarding.preference_elicitation.config import load_config
from app.onboarding.preference_elicitation.gap_analysis import analyze_gaps, select_next_question
from app.onboarding.preference_elicitation.models import (
    FieldConflict,
    FieldState,
    Question,
    SessionState,
)


CFG = load_config()
THRESHOLD = float(CFG["fields"]["confidence_threshold"])
MAX_Q = int(CFG["fields"]["max_questions_per_session"])


def _state(
    field_name: str,
    value,
    *,
    confidence: float = 0.9,
    extractor: str = "rule",
    source_extractors: list[str] | None = None,
    member_values: dict[str, object] | None = None,
    conflict: bool = False,
) -> FieldState:
    sources = source_extractors if source_extractors is not None else [extractor]
    return FieldState(
        field_name=field_name,
        value=value,
        confidence=confidence,
        status="confident",
        extractor=extractor,  # type: ignore[arg-type]
        source_extractors=sources,  # type: ignore[arg-type]
        member_values=member_values or {},
        conflict=(
            FieldConflict(
                field_name=field_name,
                values_by_member=member_values or {},
                chosen_value=value,
                resolution="pending",
                assumption="Member conflict must be confirmed by the group.",
            )
            if conflict
            else None
        ),
    )


def _session(states: list[FieldState] | None = None, **kwargs) -> SessionState:
    states = states or []
    payload = {
        "session_id": "s1",
        "field_states": {s.field_name: s for s in states},
    }
    payload.update(kwargs)
    return SessionState(**payload)


def test_config_confirm_fields_defaults() -> None:
    assert CFG["confirm_fields"]["always"] == ["avoid_tags", "exclude_areas"]
    assert CFG["confirm_fields"]["llm_only_required"] == ["trip_type", "vibe"]


def test_gap_priority_order() -> None:
    session = _session(
        [_state("duration_days", 5, confidence=THRESHOLD - 0.01)]
    )
    result = analyze_gaps(session, CFG)
    pairs = result.as_tuples()

    assert pairs[:3] == [
        ("trip_type", "missing"),
        ("vibe", "missing"),
        ("duration_days", "low_confidence"),
    ]
    assert result.next_question is not None
    assert result.next_question.field_name == "trip_type"
    assert result.next_question.kind == "answer"


@pytest.mark.parametrize(
    "confidence,expected_reason",
    [
        (THRESHOLD, None),
        (THRESHOLD - 0.01, "low_confidence"),
        (THRESHOLD + 0.01, None),
    ],
)
def test_threshold_edge_cases(confidence: float, expected_reason: str | None) -> None:
    session = _session([_state("duration_days", 5, confidence=confidence)])
    result = analyze_gaps(session, CFG)
    reasons = [g.reason for g in result.gaps if g.field_name == "duration_days"]

    if expected_reason is None:
        assert reasons == []
    else:
        assert reasons == [expected_reason]


@pytest.mark.parametrize(
    "field_name,state,expected_reason",
    [
        (
            "avoid_tags",
            _state("avoid_tags", ["nightlife"], extractor="rule"),
            "needs_confirmation",
        ),
        (
            "avoid_tags",
            _state("avoid_tags", ["nightlife"], extractor="answer"),
            None,
        ),
        (
            "exclude_areas",
            _state("exclude_areas", ["ella"], extractor="llm"),
            "needs_confirmation",
        ),
        (
            "trip_type",
            _state("trip_type", "family", extractor="llm"),
            "needs_confirmation",
        ),
        (
            "trip_type",
            _state(
                "trip_type",
                "family",
                extractor="llm",
                source_extractors=["llm", "rule"],
            ),
            None,
        ),
        (
            "vibe",
            _state(
                "vibe",
                "relaxed",
                extractor="llm",
                member_values={"u1": "relaxed", "u2": "relaxed"},
            ),
            None,
        ),
        (
            "vibe",
            _state("vibe", "relaxed", extractor="llm"),
            "needs_confirmation",
        ),
    ],
)
def test_confirmation_rules_table(field_name, state, expected_reason) -> None:
    session = _session([state])
    result = analyze_gaps(session, CFG)
    reasons = [g.reason for g in result.gaps if g.field_name == field_name]

    if expected_reason is None:
        assert reasons == []
    else:
        assert reasons == [expected_reason]


def test_confirm_question_quotes_value_and_counts_to_limit() -> None:
    cfg = deepcopy(CFG)
    cfg["fields"]["question_priority"] = ["avoid_tags"]
    states = [
        _state("trip_type", "family", extractor="rule"),
        _state("vibe", "relaxed", extractor="rule"),
        _state("avoid_tags", ["nightlife"], extractor="rule"),
    ]
    session = _session(states, question_count=MAX_Q - 1)

    result = analyze_gaps(session, cfg)
    assert result.next_question is not None
    assert result.next_question.field_name == "avoid_tags"
    assert result.next_question.kind == "confirm"
    assert result.next_question.confirm_value == ["nightlife"]


def test_never_reask_answered_skipped_or_dont_know() -> None:
    session = _session(
        [],
        answered_fields=["trip_type"],
        skipped_fields=["vibe"],
        dont_know_fields=["duration_days"],
    )
    result = analyze_gaps(session, CFG)
    asked_again = {"trip_type", "vibe", "duration_days"} & {
        gap.field_name for gap in result.gaps
    }
    assert asked_again == set()


def test_question_limit_stops_asking_but_lists_gaps() -> None:
    session = _session([_state("trip_type", "family", confidence=0.2)], question_count=MAX_Q)

    result = analyze_gaps(session, CFG)
    assert result.at_limit is True
    assert result.next_question is None
    assert "trip_type" in result.missing_fields
    assert any(gap.field_name == "trip_type" for gap in result.gaps)


def test_pending_question_prevents_another_selection() -> None:
    pending = Question(
        question_id="q1",
        field_name="trip_type",
        text="What kind of trip?",
        template_id="trip_type_basic",
    )
    session = _session([], pending_question=pending)
    result = analyze_gaps(session, CFG)

    assert result.gaps
    assert result.next_question is None


def test_conflict_handling_asks_one_group_question() -> None:
    state = _state(
        "trip_type",
        "family",
        extractor="rule",
        member_values={"u1": "family", "u2": "honeymoon"},
        conflict=True,
    )
    session = _session([state])
    result = analyze_gaps(session, CFG)

    conflict_gaps = [gap for gap in result.gaps if gap.field_name == "trip_type"]
    assert len(conflict_gaps) == 1
    assert conflict_gaps[0].reason == "conflict"
    assert result.conflict_fields == ["trip_type"]
    assert result.next_question is not None
    assert result.next_question.kind == "conflict"
    assert result.next_question.confirm_value == "family"
    assert result.next_question.audience == "group"


def test_select_next_question_matches_first_gap() -> None:
    session = _session([])
    result = analyze_gaps(session, CFG)
    selected = select_next_question(session, CFG)

    assert selected is not None
    assert selected.field_name == result.gaps[0].field_name
    assert selected.reason == result.gaps[0].reason


def test_nothing_missing_returns_empty_list() -> None:
    names = list(CFG["fields"]["required"]) + list(CFG["fields"]["optional"])
    states = []
    for name in names:
        extractor = "answer" if name in CFG["confirm_fields"]["always"] else "rule"
        states.append(_state(name, "known-value", extractor=extractor))

    result = analyze_gaps(_session(states), CFG)
    assert result.gaps == []
    assert result.next_question is None
    assert result.missing_fields == []
    assert result.unconfirmed_fields == []
    assert result.conflict_fields == []
