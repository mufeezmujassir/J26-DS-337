from __future__ import annotations

from copy import deepcopy
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional

import pytest

from app.onboarding.preference_elicitation.config import load_config
from app.onboarding.preference_elicitation.gap_analysis import (
    CONTRADICTION_CHILDREN_GROUP,
    CONTRADICTION_GROUP_TRIP,
    CONTRADICTION_KEYS,
    CONTRADICTION_SOLO_GROUP,
    analyze_gaps,
    detect_contradictions,
    select_next_question,
)
from app.onboarding.preference_elicitation.llm_client import FakeLLMClient
from app.onboarding.preference_elicitation.models import (
    ChatMessage,
    ExtractedField,
    FieldConflict,
    FieldState,
    SessionState,
)
from app.onboarding.preference_elicitation.question_templates import (
    NATIVE_REVIEW_NOTE,
    TEMPLATES,
    render_question,
)
from app.onboarding.preference_elicitation.session_flow import (
    SessionFlow,
    build_result,
)
from app.onboarding.preference_elicitation.state_store import InMemoryStateStore


CFG = load_config()
REF_DATE = date(2026, 12, 18)


def _msg(
    mid: str,
    text: str,
    *,
    member_id: str = "u1",
    language: str = "en",
) -> ChatMessage:
    return ChatMessage(
        message_id=mid,
        member_id=member_id,
        original_text=text,
        normalised_text=text,
        language=language,
    )


def _fs(
    field_name: str,
    value: Any,
    *,
    member_id: Optional[str] = "u1",
    confidence: float = 0.9,
    extractor: str = "rule",
) -> FieldState:
    return FieldState(
        field_name=field_name,
        value=value,
        confidence=confidence,
        status="confident",
        extractor=extractor,  # type: ignore[arg-type]
        source_extractors=[extractor],  # type: ignore[list-item]
        member_values={member_id: value} if member_id else {},
    )


def _cfg(**overrides: Any) -> Dict[str, Any]:
    cfg = deepcopy(CFG)
    cfg.setdefault("questions", {})["adaptive_phrasing"] = False
    cfg.setdefault("session", {})["store"] = "memory"
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(cfg.get(key), dict):
            cfg[key].update(value)
        else:
            cfg[key] = value
    return cfg


def _seed_flow(
    field_states: Dict[str, FieldState],
    *,
    cfg: Optional[Dict[str, Any]] = None,
    session_id: str = "s1",
    messages: Optional[List[ChatMessage]] = None,
    llm_client: Any = None,
    extra: Optional[Dict[str, Any]] = None,
) -> tuple[SessionFlow, InMemoryStateStore]:
    store = InMemoryStateStore()
    session = SessionState(session_id=session_id)
    session.field_states = dict(field_states)
    if messages:
        session.messages = list(messages)
    for k, v in (extra or {}).items():
        setattr(session, k, v)
    store.save(session)
    flow = SessionFlow(
        config=cfg if cfg is not None else _cfg(),
        store=store,
        llm_client=llm_client,
    )
    return flow, store


def _asked_count(session: SessionState, key: str) -> int:
    return sum(1 for qid in session.asked_question_ids if f":{key}:" in qid)


# -----------------------------------------------------------------------------
# Contradiction detection + fixed templates
# -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "fields,expected",
    [
        (
            {"trip_type": "solo", "group_size": 3},
            [CONTRADICTION_SOLO_GROUP],
        ),
        (
            {"trip_type": "solo", "group_size": 1},
            [],
        ),
        (
            {"trip_type": "friends", "group_size": 1},
            [CONTRADICTION_GROUP_TRIP],
        ),
        (
            {"trip_type": "family", "group_size": 1},
            [CONTRADICTION_GROUP_TRIP],
        ),
        (
            {"trip_type": "honeymoon", "group_size": 1},
            [CONTRADICTION_GROUP_TRIP],
        ),
        (
            {"trip_type": "cultural", "group_size": 1},
            [],
        ),
        (
            {"trip_type": "solo", "group_size": 1, "has_children": True},
            [CONTRADICTION_CHILDREN_GROUP],
        ),
        (
            {"trip_type": "family", "group_size": 2, "has_children": True},
            [],
        ),
        (
            {"trip_type": "solo", "group_size": 2, "has_children": True},
            [CONTRADICTION_SOLO_GROUP],
        ),
        (
            {"trip_type": "solo", "group_size": 1, "has_children": False},
            [],
        ),
        (
            {"trip_type": "family", "group_size": 1, "has_children": True},
            [CONTRADICTION_GROUP_TRIP, CONTRADICTION_CHILDREN_GROUP],
        ),
    ],
)
def test_detect_contradictions_rules(fields: Dict[str, Any], expected: List[str]) -> None:
    session = SessionState(session_id="s")
    for name, value in fields.items():
        session.field_states[name] = _fs(name, value)
    assert detect_contradictions(session, CFG) == expected

    disabled = deepcopy(CFG)
    disabled["consistency_checks"]["enabled"] = False
    assert detect_contradictions(session, disabled) == []


@pytest.mark.parametrize("key", CONTRADICTION_KEYS)
@pytest.mark.parametrize("lang", ["en", "si", "mixed"])
def test_consistency_templates_are_fixed_and_localized(key: str, lang: str) -> None:
    tid = f"{key}.conflict"
    assert tid in TEMPLATES
    template_text = TEMPLATES[tid][lang]
    assert template_text.strip()
    assert "{value}" not in template_text

    q1 = render_question(
        field_name=key,
        reason="conflict",
        language=lang,
        confirm_value=None,
        question_number=1,
        session_id="s1",
    )
    q2 = render_question(
        field_name=key,
        reason="conflict",
        language=lang,
        confirm_value="ignored-value",
        question_number=99,
        session_id="s2",
    )
    assert q1.template_id == tid
    assert q1.language == lang
    assert q1.text == template_text
    assert q2.text == template_text
    assert q1.is_paraphrased is False
    for forbidden in ("True", "False", "None", "{", "}"):
        assert forbidden not in q1.text

    if lang == "si":
        assert any(0x0D80 <= ord(ch) <= 0x0DFF for ch in q1.text)
        for ch in q1.text:
            assert ch == "\u200d" or 0x0D80 <= ord(ch) <= 0x0DFF or ch.isascii()


@pytest.mark.parametrize("key", CONTRADICTION_KEYS)
def test_si_and_mixed_consistency_templates_marked_needs_native_review(key: str) -> None:
    import app.onboarding.preference_elicitation.question_templates as qt

    source = Path(qt.__file__).read_text(encoding="utf-8")
    marker = f'"{key}.conflict": {{'
    assert marker in source
    start = source.index(marker)
    end = source.index("\n    },", start)
    block = source[start:end]
    si_line = next(line for line in block.splitlines() if '"si":' in line)
    mixed_line = next(line for line in block.splitlines() if '"mixed":' in line)
    assert NATIVE_REVIEW_NOTE in si_line
    assert NATIVE_REVIEW_NOTE in mixed_line
    assert NATIVE_REVIEW_NOTE == "needs native review"
    assert CFG["consistency_checks"]["needs_native_review"] == "needs native review"


@pytest.mark.parametrize(
    "lang",
    ["en", "si", "mixed"],
)
def test_flow_asks_fixed_template_never_paraphrased(lang: str) -> None:
    cfg = _cfg(questions={"adaptive_phrasing": True, "default_language": lang})
    # Even if a client tries to supply adaptive text, conflict wording must stay fixed.
    fake = FakeLLMClient({"text": "totally different paraphrased question"})
    flow, _ = _seed_flow(
        {
            "trip_type": _fs("trip_type", "solo"),
            "group_size": _fs("group_size", 4),
            "vibe": _fs("vibe", "relaxed"),
        },
        cfg=cfg,
        llm_client=fake,
        extra={"llm_extracted": True},
    )
    step = flow.on_trigger("s1", reference_date=REF_DATE)
    assert step.question is not None
    assert step.question.field_name == CONTRADICTION_SOLO_GROUP
    assert step.question.language == lang
    assert step.question.text == TEMPLATES[f"{CONTRADICTION_SOLO_GROUP}.conflict"][lang]
    assert step.question.is_paraphrased is False
    assert fake.call_count == 0
    assert step.session.question_count == 1
    assert CONTRADICTION_SOLO_GROUP in step.session.asked_fields


# -----------------------------------------------------------------------------
# Contradiction cases: >= 2 per type; right field updated
# -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "case_id,key,initial,reply,expected_updates,expected_kept",
    [
        # 1) solo + group_size > 1 -> update trip_type
        (
            "solo_fix_trip_friends",
            CONTRADICTION_SOLO_GROUP,
            {"trip_type": "solo", "group_size": 3},
            "friends",
            {"trip_type": "friends"},
            {"group_size": 3},
        ),
        # 2) solo + group_size > 1 -> update group_size
        (
            "solo_fix_group_size",
            CONTRADICTION_SOLO_GROUP,
            {"trip_type": "solo", "group_size": 4},
            "group size 1",
            {"group_size": 1},
            {"trip_type": "solo"},
        ),
        # 3) group_size == 1 + friends/family/honeymoon -> update group_size
        (
            "group_trip_fix_size_people",
            CONTRADICTION_GROUP_TRIP,
            {"trip_type": "family", "group_size": 1},
            "we are 4 people",
            {"group_size": 4},
            {"trip_type": "family"},
        ),
        # 4) group_size == 1 + friends/family/honeymoon -> update trip_type
        (
            "group_trip_fix_trip_solo",
            CONTRADICTION_GROUP_TRIP,
            {"trip_type": "honeymoon", "group_size": 1},
            "solo",
            {"trip_type": "solo"},
            {"group_size": 1},
        ),
        # 5) has_children True + group_size == 1 -> update has_children False
        (
            "children_fix_has_children_no",
            CONTRADICTION_CHILDREN_GROUP,
            {"trip_type": "solo", "group_size": 1, "has_children": True},
            "no",
            {"has_children": False},
            {"group_size": 1},
        ),
        # 6) has_children True + group_size == 1 -> update group_size
        (
            "children_fix_group_size_3",
            CONTRADICTION_CHILDREN_GROUP,
            {"trip_type": "cultural", "group_size": 1, "has_children": True},
            "3 people",
            {"group_size": 3},
            {"has_children": True},
        ),
    ],
)
def test_contradiction_answer_updates_right_field(
    case_id: str,
    key: str,
    initial: Dict[str, Any],
    reply: str,
    expected_updates: Dict[str, Any],
    expected_kept: Dict[str, Any],
) -> None:
    states = {
        name: _fs(name, value) for name, value in initial.items()
    }
    states["vibe"] = _fs("vibe", "relaxed")
    flow, _ = _seed_flow(states)

    step = flow.on_trigger("s1", reference_date=REF_DATE)
    assert step.question is not None, case_id
    assert step.question.field_name == key, case_id
    assert step.question.template_id == f"{key}.conflict"
    assert step.question.text == TEMPLATES[f"{key}.conflict"]["en"]

    after = flow.answer("s1", _msg("a1", reply), reference_date=REF_DATE)
    sess = after.session

    # Never re-asked, counted once, pending cleared.
    assert key in sess.asked_fields
    assert _asked_count(sess, key) == 1
    assert key in sess.answered_fields
    assert key not in sess.skipped_fields
    assert key not in sess.dont_know_fields
    assert after.question is None or after.question.field_name != key
    assert detect_contradictions(sess, flow.config) == [], case_id

    for fname, fval in expected_updates.items():
        st = sess.field_states[fname]
        assert st.value == fval, (case_id, fname, st.value)
        assert st.extractor == "answer"
        assert st.conflict is None
    for fname, fval in expected_kept.items():
        assert sess.field_states[fname].value == fval, (case_id, fname, sess.field_states[fname].value)

    # Profile built from kept + updated values.
    result = after.result if after.result is not None else build_result(sess, flow.config)
    assert result.profile is not None, (case_id, result.missing_fields)
    for fname, fval in expected_updates.items():
        assert result.profile[fname] == fval
    for fname, fval in expected_kept.items():
        assert result.profile[fname] == fval


@pytest.mark.parametrize("trip_type", ["friends", "family", "honeymoon"])
def test_group_trip_contradiction_all_trip_types_and_replies(trip_type: str) -> None:
    states = {
        "trip_type": _fs("trip_type", trip_type),
        "group_size": _fs("group_size", 1),
        "vibe": _fs("vibe", "relaxed"),
    }
    flow, _ = _seed_flow(states)
    step = flow.on_trigger("s1", reference_date=REF_DATE)
    assert step.question is not None and step.question.field_name == CONTRADICTION_GROUP_TRIP
    after = flow.answer("s1", _msg("a1", "4"), reference_date=REF_DATE)
    assert after.session.field_states["group_size"].value == 4
    assert after.session.field_states["trip_type"].value == trip_type
    assert after.complete is True
    assert after.result is not None and after.result.profile is not None
    assert after.result.profile["group_size"] == 4
    assert after.result.profile["trip_type"] == trip_type


@pytest.mark.parametrize(
    "key,initial,reply",
    [
        (CONTRADICTION_SOLO_GROUP, {"trip_type": "solo", "group_size": 5}, "just me"),
        (CONTRADICTION_GROUP_TRIP, {"trip_type": "friends", "group_size": 1}, "maybe somehow unclear"),
        (CONTRADICTION_CHILDREN_GROUP, {"trip_type": "solo", "group_size": 1, "has_children": True}, "no children"),
    ],
)
def test_contradiction_answer_additional_phrasings_and_unmapped_keep_values(
    key: str, initial: Dict[str, Any], reply: str
) -> None:
    states = {name: _fs(name, value) for name, value in initial.items()}
    states["vibe"] = _fs("vibe", "relaxed")
    flow, _ = _seed_flow(states)
    flow.on_trigger("s1", reference_date=REF_DATE)
    after = flow.answer("s1", _msg("a1", reply), reference_date=REF_DATE)
    sess = after.session
    assert _asked_count(sess, key) == 1
    if reply == "just me":
        assert sess.field_states["group_size"].value == 1
        assert sess.field_states["trip_type"].value == "solo"
    elif reply == "no children":
        assert sess.field_states["has_children"].value is False
        assert sess.field_states["group_size"].value == 1
    else:
        # Unmapped text: keeps values and records an assumption, never re-asks.
        for fname, fval in initial.items():
            assert sess.field_states[fname].value == fval
        assert any(key in a for a in sess.assumptions)
        assert key in sess.skipped_fields


def test_contradiction_detected_after_real_merge_from_messages() -> None:
    # group_size from rules + trip_type/vibe from LLM -> post-merge contradiction.
    text = "solo trip, relaxed vibe, we are 4 people"
    fake = FakeLLMClient(
        {
            "trip_type": {"value": "solo", "evidence": "solo"},
            "vibe": {"value": "relaxed", "evidence": "relaxed"},
            "vibe_phrases": [{"value": "calm", "evidence": "relaxed"}],
        }
    )
    cfg = _cfg()
    flow = SessionFlow(config=cfg, store=InMemoryStateStore(), llm_client=fake)
    flow.add_messages("s1", [_msg("m1", text)], reference_date=REF_DATE)
    step = flow.on_trigger("s1", reference_date=REF_DATE)
    assert step.session.field_states["trip_type"].value == "solo"
    assert step.session.field_states["group_size"].value == 4
    assert step.question is not None
    assert step.question.field_name == CONTRADICTION_SOLO_GROUP
    after = flow.answer("s1", _msg("a1", "family"), reference_date=REF_DATE)
    assert after.session.field_states["trip_type"].value == "family"
    assert after.session.field_states["group_size"].value == 4


# -----------------------------------------------------------------------------
# Never repeated (resolved or skipped), skip keeps values + assumption
# -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "key,initial,resolve_reply",
    [
        (CONTRADICTION_SOLO_GROUP, {"trip_type": "solo", "group_size": 4}, "friends"),
        (CONTRADICTION_GROUP_TRIP, {"trip_type": "friends", "group_size": 1}, "5 people"),
        (CONTRADICTION_CHILDREN_GROUP, {"trip_type": "solo", "group_size": 1, "has_children": True}, "no"),
    ],
)
def test_resolved_contradiction_never_asked_again_even_if_reintroduced(
    key: str, initial: Dict[str, Any], resolve_reply: str
) -> None:
    states = {name: _fs(name, value) for name, value in initial.items()}
    states["vibe"] = _fs("vibe", "relaxed")
    flow, store = _seed_flow(states)
    flow.on_trigger("s1", reference_date=REF_DATE)
    after = flow.answer("s1", _msg("a1", resolve_reply), reference_date=REF_DATE)
    sess = after.session
    assert _asked_count(sess, key) == 1
    assert sess.asked_fields.count(key) == 1

    # Force the same contradiction back into stored state and re-run gap/trigger logic.
    reloaded = store.load("s1")
    assert reloaded is not None
    for fname, fval in initial.items():
        reloaded.field_states[fname] = _fs(fname, fval)
    reloaded.complete = False
    reloaded.pending_question = None
    store.save(reloaded)

    assert key in detect_contradictions(reloaded, flow.config)
    gap = analyze_gaps(reloaded, flow.config)
    assert key not in [g.field_name for g in gap.gaps]
    assert gap.next_question is None or gap.next_question.field_name != key
    assert select_next_question(reloaded, flow.config) is None or select_next_question(reloaded, flow.config).field_name != key

    retrigger = flow.on_trigger("s1", reference_date=REF_DATE)
    assert retrigger.question is None or retrigger.question.field_name != key
    assert _asked_count(retrigger.session, key) == 1


@pytest.mark.parametrize(
    "key,initial",
    [
        (CONTRADICTION_SOLO_GROUP, {"trip_type": "solo", "group_size": 4}),
        (CONTRADICTION_GROUP_TRIP, {"trip_type": "family", "group_size": 1}),
        (CONTRADICTION_CHILDREN_GROUP, {"trip_type": "solo", "group_size": 1, "has_children": True}),
    ],
)
@pytest.mark.parametrize("skip_word", ["skip", "pass"])
def test_skip_contradiction_keeps_values_adds_assumption_never_repeats(
    key: str, initial: Dict[str, Any], skip_word: str
) -> None:
    states = {name: _fs(name, value) for name, value in initial.items()}
    states["vibe"] = _fs("vibe", "relaxed")
    flow, store = _seed_flow(states)

    step = flow.on_trigger("s1", reference_date=REF_DATE)
    assert step.question is not None and step.question.field_name == key

    after = flow.answer("s1", _msg("a1", skip_word), reference_date=REF_DATE)
    sess = after.session
    assert sess.complete is True
    assert after.result is not None and after.result.profile is not None

    # Values kept in field_states and in built profile.
    for fname, fval in initial.items():
        assert sess.field_states[fname].value == fval
        assert after.result.profile[fname] == fval

    # Assumption recorded on session and in result.
    matching_notes = [a for a in sess.assumptions if key in a and "keeping current values" in a]
    assert matching_notes, sess.assumptions
    for note in matching_notes:
        assert note in after.result.assumptions

    assert key in sess.skipped_fields
    assert key not in sess.answered_fields
    assert _asked_count(sess, key) == 1
    assert sess.asked_fields.count(key) == 1

    # Even when forced back to incomplete with the contradiction still present, never asked again.
    reloaded = store.load("s1")
    assert reloaded is not None
    reloaded.complete = False
    reloaded.pending_question = None
    store.save(reloaded)
    again = flow.on_trigger("s1", reference_date=REF_DATE)
    assert again.question is None or again.question.field_name != key
    assert _asked_count(again.session, key) == 1


def test_dont_know_contradiction_keeps_values_and_assumption() -> None:
    initial = {"trip_type": "solo", "group_size": 3}
    states = {name: _fs(name, value) for name, value in initial.items()}
    states["vibe"] = _fs("vibe", "relaxed")
    flow, _ = _seed_flow(states)
    flow.on_trigger("s1", reference_date=REF_DATE)
    after = flow.answer("s1", _msg("a1", "not sure"), reference_date=REF_DATE)
    sess = after.session
    assert CONTRADICTION_SOLO_GROUP in sess.dont_know_fields
    assert any(CONTRADICTION_SOLO_GROUP in a and "keeping current values" in a for a in sess.assumptions)
    for fname, fval in initial.items():
        assert sess.field_states[fname].value == fval
    assert _asked_count(sess, CONTRADICTION_SOLO_GROUP) == 1


def test_multiple_contradictions_each_asked_once_and_skip_never_loops() -> None:
    # trip_type=family, group_size=1, has_children=True -> two contradiction types active.
    states = {
        "trip_type": _fs("trip_type", "family"),
        "group_size": _fs("group_size", 1),
        "has_children": _fs("has_children", True),
        "vibe": _fs("vibe", "relaxed"),
    }
    flow, _ = _seed_flow(states)
    seen = []
    step = flow.on_trigger("s1", reference_date=REF_DATE)
    for i in range(10):
        if step.complete or step.question is None:
            break
        seen.append(step.question.field_name)
        step = flow.answer(
            "s1",
            _msg(f"a{i}", "skip" if i == 0 else "no"),
            reference_date=REF_DATE,
        )
    assert seen.count(CONTRADICTION_GROUP_TRIP) <= 1
    assert seen.count(CONTRADICTION_CHILDREN_GROUP) <= 1
    assert seen.count(CONTRADICTION_SOLO_GROUP) == 0
    for key in (CONTRADICTION_GROUP_TRIP, CONTRADICTION_CHILDREN_GROUP):
        assert step.session.asked_fields.count(key) <= 1


# -----------------------------------------------------------------------------
# Question limit
# -----------------------------------------------------------------------------


def test_contradiction_counted_in_question_limit_and_capped() -> None:
    cfg = _cfg(fields={"max_questions_per_session": 1})
    states = {
        "trip_type": _fs("trip_type", "family"),
        "group_size": _fs("group_size", 1),
        "has_children": _fs("has_children", True),
        "vibe": _fs("vibe", "relaxed"),
    }
    flow, _ = _seed_flow(states, cfg=cfg)
    step = flow.on_trigger("s1", reference_date=REF_DATE)
    assert step.question is not None
    assert step.question.field_name in CONTRADICTION_KEYS
    assert step.session.question_count == 1

    after = flow.answer("s1", _msg("a1", "skip"), reference_date=REF_DATE)
    assert after.session.question_count == 1
    assert after.session.question_count <= cfg["fields"]["max_questions_per_session"]
    # Second contradiction never pushed the session over the limit.
    asked_consistency = [f for f in after.session.asked_fields if f in CONTRADICTION_KEYS]
    assert len(asked_consistency) == 1


def test_contradiction_not_asked_when_already_at_limit() -> None:
    max_q = int(CFG["fields"]["max_questions_per_session"])
    states = {
        "trip_type": _fs("trip_type", "solo"),
        "group_size": _fs("group_size", 4),
    }
    flow, _ = _seed_flow(states, extra={"question_count": max_q})
    step = flow.on_trigger("s1", reference_date=REF_DATE)
    assert step.complete is True
    assert step.question is None
    assert step.session.completion_reason == "question_limit_reached"
    assert step.session.question_count == max_q
    assert CONTRADICTION_SOLO_GROUP not in step.session.asked_fields


# -----------------------------------------------------------------------------
# vibe_phrases merge: dedup list, cap 5, never conflict
# -----------------------------------------------------------------------------


def test_vibe_phrases_llm_multi_member_dedup_list_no_conflict() -> None:
    messages = [
        _msg("m1", "calm beach and quiet hills", member_id="u1"),
        _msg("m2", "wild rafting and golden sunset", member_id="u2"),
    ]
    fake = FakeLLMClient(
        {
            "vibe_phrases": [
                {"value": "calm", "evidence": "calm beach"},
                {"value": "quiet", "evidence": "quiet hills"},
                {"value": "wild", "evidence": "wild rafting"},
                {"value": "golden sunset", "evidence": "golden sunset"},
                # duplicate value across a different member's evidence
                {"value": "calm", "evidence": "wild rafting"},
            ]
        }
    )
    cfg = _cfg()
    cfg["extraction"]["llm_enabled"] = True
    flow = SessionFlow(config=cfg, store=InMemoryStateStore(), llm_client=fake)
    flow.add_messages("s1", messages, reference_date=REF_DATE)
    flow.on_trigger("s1", reference_date=REF_DATE)
    sess = flow.store.load("s1")
    assert sess is not None

    st = sess.field_states["vibe_phrases"]
    assert st.value == ["calm", "quiet", "wild", "golden sunset"]
    assert isinstance(st.value, list) and len(st.value) == len(set(st.value))
    assert st.conflict is None
    assert not any(c.field_name == "vibe_phrases" for c in sess.conflicts)

    gap = analyze_gaps(sess, cfg)
    assert not any(g.field_name == "vibe_phrases" and g.reason == "conflict" for g in gap.gaps)
    assert "vibe_phrases" not in gap.conflict_fields

    result = build_result(sess, cfg)
    assert result.profile is not None or result.missing_fields  # profile may lack trip_type/vibe
    # Give required fields so profile builds, then verify profile list too.
    sess.field_states["trip_type"] = _fs("trip_type", "friends")
    sess.field_states["vibe"] = _fs("vibe", "relaxed")
    result = build_result(sess, cfg)
    assert result.profile is not None
    assert result.profile["vibe_phrases"] == ["calm", "quiet", "wild", "golden sunset"]
    assert all(c.field_name != "vibe_phrases" for c in result.conflicts)
    assert not any("conflict on vibe_phrases" in a for a in result.assumptions)


def test_vibe_phrases_merge_across_members_caps_at_5_and_ignores_conflict() -> None:
    cfg = _cfg()
    flow = SessionFlow(config=cfg, store=InMemoryStateStore(), llm_client=None)
    session = SessionState(session_id="vibe-s")

    contributions = [
        ("u1", "beach sunset"),
        ("u2", "hiking trails"),
        ("u1", "beach sunset"),  # exact duplicate from same member
        ("u2", "tea country"),  # same member second phrase
        ("u3", "wildlife safari"),
        ("u1", "spicy food tour"),
        ("u3", "nightlife bars"),  # 6th unique -> beyond cap
        ("u2", "beach sunset"),  # cross-member duplicate
    ]
    for idx, (member, phrase) in enumerate(contributions):
        flow._merge_field_state(
            session,
            ExtractedField(
                field_name="vibe_phrases",
                value=phrase,
                confidence=0.7,
                extractor="llm",
                member_id=member,
                source_message_id=f"m{idx}",
            ),
        )

    st = session.field_states["vibe_phrases"]
    assert st.value == [
        "beach sunset",
        "hiking trails",
        "tea country",
        "wildlife safari",
        "spicy food tour",
    ]
    assert len(st.value) == 5 and len(set(st.value)) == 5
    assert st.conflict is None
    assert session.conflicts == []

    # Hand-inject a legacy conflict on vibe_phrases and disagreeing member_values:
    # never surfaces as a conflict or conflict assumption, still merged list capped at 5.
    legacy_conflict = FieldConflict(
        field_name="vibe_phrases",
        values_by_member={"u1": "beach sunset", "u2": "nightlife bars"},
        chosen_value="beach sunset",
        resolution="conservative",
        assumption="conflict on vibe_phrases: conservative value used",
    )
    st.conflict = legacy_conflict
    st.status = "conflicted"
    session.conflicts = [legacy_conflict]
    session.field_states["vibe_phrases"] = st

    # Even before normalization, build_result never reports vibe_phrases conflict.
    session.field_states["trip_type"] = _fs("trip_type", "friends")
    session.field_states["vibe"] = _fs("vibe", "relaxed")
    pre_result = build_result(session, cfg)
    assert pre_result.profile is not None
    assert pre_result.profile["vibe_phrases"] == st.value
    assert all(c.field_name != "vibe_phrases" for c in pre_result.conflicts)
    assert not any("conflict on vibe_phrases" in a for a in pre_result.assumptions)
    gap = analyze_gaps(session, cfg)
    assert all(not (g.field_name == "vibe_phrases" and g.reason == "conflict") for g in gap.gaps)

    flow._normalize_vibe_phrases_state(session)
    assert st.conflict is None
    assert st.status == "confident"
    assert isinstance(st.value, list) and len(st.value) == 5


def test_vibe_phrases_member_values_only_still_merged_deduped_capped() -> None:
    cfg = _cfg()
    session = SessionState(session_id="vibe-mv")
    session.field_states["trip_type"] = _fs("trip_type", "friends")
    session.field_states["vibe"] = _fs("vibe", "relaxed")
    session.field_states["vibe_phrases"] = FieldState(
        field_name="vibe_phrases",
        value=["calm"],
        confidence=0.8,
        status="conflicted",
        extractor="answer",
        source_extractors=["answer"],
        member_values={
            "u1": ["calm", "sea breeze", "calm"],
            "u2": ["sea breeze", "forest air", "sunrise", "mountains", "extra sixth"],
        },
        conflict=FieldConflict(
            field_name="vibe_phrases",
            values_by_member={"u1": "calm", "u2": "forest air"},
            chosen_value="calm",
            resolution="conservative",
            assumption="conflicting values for vibe_phrases",
        ),
    )
    result = build_result(session, cfg)
    assert result.profile is not None
    phrases = result.profile["vibe_phrases"]
    assert phrases == ["calm", "sea breeze", "forest air", "sunrise", "mountains"]
    assert len(phrases) == 5 and len(set(phrases)) == 5
    assert all(c.field_name != "vibe_phrases" for c in result.conflicts)
    assert not any("conflict on vibe_phrases" in a for a in result.assumptions)


def test_vibe_phrases_conflict_template_still_exists_for_template_contract() -> None:
    # Non-consistency field templates keep their {value} contract untouched.
    assert "{value}" in TEMPLATES["vibe_phrases.conflict"]["en"]


def test_vibe_phrases_answer_via_flow_merges_with_existing_no_conflict() -> None:
    from app.onboarding.preference_elicitation.question_templates import render_question

    cfg = _cfg(questions={"adaptive_phrasing": True})
    cfg["extraction"]["llm_enabled"] = True
    fake = FakeLLMClient({"vibe_phrases": [{"value": "mountain air", "evidence": "mountain air"}]})
    flow = SessionFlow(config=cfg, store=InMemoryStateStore(), llm_client=fake)
    session = SessionState(session_id="vp-ans")
    session.field_states["trip_type"] = _fs("trip_type", "friends")
    session.field_states["vibe"] = _fs("vibe", "relaxed")
    flow._merge_vibe_phrases_field(
        session,
        ExtractedField(
            field_name="vibe_phrases",
            value="calm coast",
            confidence=0.7,
            extractor="llm",
            member_id="u1",
        ),
    )
    flow._merge_vibe_phrases_field(
        session,
        ExtractedField(
            field_name="vibe_phrases",
            value="green hills",
            confidence=0.7,
            extractor="llm",
            member_id="u2",
        ),
    )
    pending = render_question(
        field_name="vibe_phrases",
        reason="missing",
        language="en",
        question_number=1,
        session_id="vp-ans",
    )
    session.pending_question = pending
    session.asked_fields.append("vibe_phrases")
    session.question_count = 1
    flow.store.save(session)

    reply = _msg("a-vp", "mountain air please", member_id="u2")
    step = flow.answer("vp-ans", reply, reference_date=REF_DATE)
    sess = step.session
    st = sess.field_states["vibe_phrases"]
    assert isinstance(st.value, list)
    assert st.value == ["calm coast", "green hills", "mountain air"]
    assert st.conflict is None
    assert all(c.field_name != "vibe_phrases" for c in sess.conflicts)
    assert "vibe_phrases" in sess.answered_fields
    result = build_result(sess, cfg)
    assert result.profile is not None
    assert result.profile["vibe_phrases"] == ["calm coast", "green hills", "mountain air"]
    assert not any("conflict on vibe_phrases" in a for a in result.assumptions)


def test_children_contradiction_reply_with_children_and_size_updates_both() -> None:
    states = {
        "trip_type": _fs("trip_type", "cultural"),
        "group_size": _fs("group_size", 1),
        "has_children": _fs("has_children", True),
        "vibe": _fs("vibe", "relaxed"),
    }
    flow, _ = _seed_flow(states)
    step = flow.on_trigger("s1", reference_date=REF_DATE)
    assert step.question is not None and step.question.field_name == CONTRADICTION_CHILDREN_GROUP
    after = flow.answer("s1", _msg("a1", "yes, 3 people"), reference_date=REF_DATE)
    assert after.session.field_states["has_children"].value is True
    assert after.session.field_states["group_size"].value == 3
    assert detect_contradictions(after.session, flow.config) == []
    assert _asked_count(after.session, CONTRADICTION_CHILDREN_GROUP) == 1
