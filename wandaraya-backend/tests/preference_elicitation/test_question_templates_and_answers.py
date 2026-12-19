from __future__ import annotations

from datetime import date

import pytest

from app.onboarding.preference_elicitation.answer_handler import apply_answer
from app.onboarding.preference_elicitation.config import load_config
from app.onboarding.preference_elicitation.models import ChatMessage, FieldState, Question, SessionState
from app.onboarding.preference_elicitation.question_templates import (
    TEMPLATES,
    choose_language,
    render_question,
    template_id_for,
)


CFG = load_config()
REF_DATE = date(2026, 12, 18)


def _msg(mid: str, text: str, *, member_id: str = "u1", language: str = "en", normalised: str = "") -> ChatMessage:
    return ChatMessage(message_id=mid, member_id=member_id, original_text=text, normalised_text=normalised, language=language)


def _session_with_pending(question: Question, *, field_state: FieldState | None = None) -> SessionState:
    fs = {field_state.field_name: field_state} if field_state else {}
    return SessionState(
        session_id="s1",
        pending_question=question,
        field_states=fs,
        asked_fields=[question.field_name],
        asked_question_ids=[question.question_id],
        question_count=1,
    )


# ---------------- Template tests ----------------


def test_all_template_ids_exist_in_three_languages_and_no_unfilled_placeholders() -> None:
    required_kinds = ["ask", "confirm", "conflict"]
    fields = list(CFG["fields"]["required"]) + list(CFG["fields"]["optional"])
    for field in fields:
        for kind in required_kinds:
            tid = f"{field}.{kind}"
            assert tid in TEMPLATES, tid
            for lang in ("en", "si", "mixed"):
                text = TEMPLATES[tid][lang]
                assert isinstance(text, str) and text.strip()
                # confirm/conflict have {value}; ask must not
                if kind in {"confirm", "conflict"}:
                    assert "{value}" in text, (tid, lang)
                else:
                    assert "{value}" not in text, (tid, lang)


def test_render_question_quotes_canonical_value_only() -> None:
    q = render_question(
        field_name="avoid_tags",
        reason="needs_confirmation",
        language="en",
        confirm_value=["nightlife", "crowds"],
        question_number=1,
    )
    assert q.template_id == "avoid_tags.confirm"
    assert "nightlife, crowds" in q.text
    assert "{" not in q.text
    assert "}" not in q.text
    assert q.is_paraphrased is False


@pytest.mark.parametrize(
    "messages,expected",
    [
        ([_msg("1", "hi", language="en"), _msg("2", "ok", language="en")], "en"),
        ([_msg("1", "හරි", language="si"), _msg("2", "ඔව්", language="si"), _msg("3", "ok", language="en")], "si"),
        ([_msg("1", "hari", language="mixed"), _msg("2", "ok", language="mixed")], "mixed"),
        ([], "en"),
    ],
)
def test_language_selection(messages, expected) -> None:
    assert choose_language(messages, CFG) == expected


# ---------------- Answer handler tests ----------------


def test_yes_confirm_raises_confidence_and_marks_answered() -> None:
    q = render_question(field_name="avoid_tags", reason="needs_confirmation", language="en", confirm_value=["nightlife"])
    fs = FieldState(field_name="avoid_tags", value=["nightlife"], confidence=0.6, extractor="rule", source_extractors=["rule"])
    session = _session_with_pending(q, field_state=fs)
    res = apply_answer(session, _msg("a1", "yes"), CFG, reference_date=REF_DATE)
    assert res.action == "answered"
    assert session.pending_question is None
    assert session.field_states["avoid_tags"].confidence >= 0.9
    assert "avoid_tags" in session.answered_fields
    assert "avoid_tags" not in session.skipped_fields


def test_no_confirm_removes_value() -> None:
    q = render_question(field_name="exclude_areas", reason="needs_confirmation", language="en", confirm_value=["ella"])
    fs = FieldState(field_name="exclude_areas", value=["ella"], confidence=0.8, extractor="rule", source_extractors=["rule"])
    session = _session_with_pending(q, field_state=fs)
    res = apply_answer(session, _msg("a1", "no"), CFG, reference_date=REF_DATE)
    assert res.action == "answered"
    assert "exclude_areas" not in session.field_states
    assert session.pending_question is None
    assert "exclude_areas" in session.answered_fields


@pytest.mark.parametrize("text", ["yes", "ow", "ඔව්", "hari"])  # en/si/mixed drafts
def test_yes_multilingual(text) -> None:
    q = render_question(field_name="vibe", reason="needs_confirmation", language="en", confirm_value="relaxed")
    fs = FieldState(field_name="vibe", value="relaxed", confidence=0.5, extractor="llm", source_extractors=["llm"])
    session = _session_with_pending(q, field_state=fs)
    res = apply_answer(session, _msg("a1", text), CFG, reference_date=REF_DATE)
    assert res.action == "answered"
    assert session.field_states["vibe"].value == "relaxed"


@pytest.mark.parametrize("text", ["no", "naha", "නැහැ"])  # en/si/mixed drafts
def test_no_multilingual_required_field_allows_one_retry(text) -> None:
    # P6: required field (vibe) gets exactly one open ask after "no" confirmation.
    q = render_question(field_name="vibe", reason="needs_confirmation", language="en", confirm_value="relaxed")
    fs = FieldState(field_name="vibe", value="relaxed", confidence=0.5, extractor="llm", source_extractors=["llm"])
    session = _session_with_pending(q, field_state=fs)
    res = apply_answer(session, _msg("a1", text), CFG, reference_date=REF_DATE)
    assert res.action == "rejected_retry"
    assert "vibe" not in session.field_states
    assert "vibe" not in session.answered_fields
    assert "vibe" in session.no_confirm_retry_used
    assert session.pending_question is None


def test_skip_and_dont_know() -> None:
    q = render_question(field_name="duration_days", reason="missing", language="en")
    session = _session_with_pending(q)
    res = apply_answer(session, _msg("a1", "skip"), CFG, reference_date=REF_DATE)
    assert res.action == "skipped"
    assert "duration_days" in session.skipped_fields
    assert session.pending_question is None

    q2 = render_question(field_name="budget_per_person_per_day", reason="missing", language="en")
    session2 = _session_with_pending(q2)
    res2 = apply_answer(session2, _msg("a2", "not sure"), CFG, reference_date=REF_DATE)
    assert res2.action == "dont_know"
    assert "budget_per_person_per_day" in session2.dont_know_fields


def test_direct_answer_updates_field_with_answer_confidence() -> None:
    q = render_question(field_name="duration_days", reason="missing", language="en")
    session = _session_with_pending(q)
    res = apply_answer(session, _msg("a1", "5 days"), CFG, reference_date=REF_DATE)
    assert res.action == "answered"
    assert session.field_states["duration_days"].value == 5
    assert session.field_states["duration_days"].confidence >= 0.9
    assert session.field_states["duration_days"].extractor == "answer"
    assert "duration_days" in session.answered_fields


def test_reply_answers_two_fields() -> None:
    # pending asks duration but user gives duration and group size
    q = render_question(field_name="duration_days", reason="missing", language="en")
    session = _session_with_pending(q)
    res = apply_answer(session, _msg("a1", "5 days for 4 people"), CFG, reference_date=REF_DATE)
    assert res.action == "answered"
    assert session.field_states["duration_days"].value == 5
    assert session.field_states["group_size"].value == 4
    assert "duration_days" in session.answered_fields
    assert "group_size" in session.answered_fields


def test_changed_answer_replaces_previous() -> None:
    q = render_question(field_name="duration_days", reason="missing", language="en")
    session = _session_with_pending(q)
    apply_answer(session, _msg("a1", "5 days"), CFG, reference_date=REF_DATE)

    # ask again later (simulate new pending question) and change answer
    q2 = render_question(field_name="duration_days", reason="low_confidence", language="en", question_number=2)
    session.pending_question = q2
    session.asked_question_ids.append(q2.question_id)
    session.clarification_attempts = 0
    res = apply_answer(session, _msg("a2", "7 days"), CFG, reference_date=REF_DATE)
    assert res.action == "answered"
    assert session.field_states["duration_days"].value == 7


def test_unparseable_reply_clarifies_then_dont_know() -> None:
    q = render_question(field_name="duration_days", reason="missing", language="en")
    session = _session_with_pending(q)

    res1 = apply_answer(session, _msg("a1", "hmm maybe"), CFG, reference_date=REF_DATE)
    assert res1.action == "clarify"
    assert session.pending_question is not None
    assert "duration_days" not in session.dont_know_fields

    res2 = apply_answer(session, _msg("a2", "still not saying"), CFG, reference_date=REF_DATE)
    assert res2.action == "dont_know"
    assert "duration_days" in session.dont_know_fields
    assert session.pending_question is None
