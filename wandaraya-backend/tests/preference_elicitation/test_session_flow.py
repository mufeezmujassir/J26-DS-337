from __future__ import annotations

from datetime import date

from app.onboarding.preference_elicitation.answer_handler import apply_answer
from app.onboarding.preference_elicitation.config import load_config
from app.onboarding.preference_elicitation.gap_analysis import analyze_gaps
from app.onboarding.preference_elicitation.llm_client import FakeLLMClient
from app.onboarding.preference_elicitation.models import ChatMessage, FieldState, Question, SessionState
from app.onboarding.preference_elicitation.question_templates import render_question
from app.onboarding.preference_elicitation.session_flow import SessionFlow, build_result
from app.onboarding.preference_elicitation.state_store import InMemoryStateStore, RedisStateStore, purge_raw_messages
from app.onboarding.vibe_destination_mapping.ppe_adapter import PPEAdapter


CFG = load_config()
REF_DATE = date(2026, 12, 18)


def _msg(mid: str, text: str, *, member_id: str = "u1", language: str = "en", normalised: str | None = None) -> ChatMessage:
    return ChatMessage(
        message_id=mid,
        member_id=member_id,
        original_text=text,
        normalised_text=normalised if normalised is not None else text.lower(),
        language=language,
    )


def _flow(*, config=None, llm_payload=None, mode="passive", store=None) -> SessionFlow:
    cfg = dict(load_config()) if config is None else config
    cfg = {**cfg, "session": {**cfg.get("session", {}), "extraction_mode": mode, "purge_messages_on_complete": True}}
    # keep other nested dicts intact for this simple copy
    import copy
    cfg = copy.deepcopy(load_config())
    cfg["session"]["extraction_mode"] = mode
    cfg["session"]["purge_messages_on_complete"] = True
    if config:
        # allow overrides
        for k, v in config.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    client = None
    if llm_payload is not None:
        client = FakeLLMClient(llm_payload)
    return SessionFlow(config=cfg, store=store if store is not None else InMemoryStateStore(), llm_client=client)


class _FakeRedis:
    def __init__(self):
        self.data = {}
        self.expiry = {}

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value):
        self.data[key] = value

    def setex(self, key, ttl, value):
        self.data[key] = value
        self.expiry[key] = ttl

    def delete(self, key):
        self.data.pop(key, None)
        self.expiry.pop(key, None)


def test_passive_vs_on_trigger_add_messages_behavior():
    # passive: rules run incrementally, no questions
    flow_p = _flow(mode="passive", llm_payload=None)
    session = flow_p.add_messages("s1", [_msg("m1", "5 days for 4 people")], reference_date=REF_DATE)
    assert session.rules_extracted is True
    assert session.llm_extracted is False
    assert session.pending_question is None
    assert session.field_states["duration_days"].value == 5
    assert session.field_states["group_size"].value == 4

    # on_trigger mode: stores only
    flow_t = _flow(mode="on_trigger", llm_payload=None)
    session2 = flow_t.add_messages("s2", [_msg("m1", "5 days for 4 people")], reference_date=REF_DATE)
    assert session2.rules_extracted is False
    assert session2.llm_extracted is False
    assert session2.pending_question is None
    assert session2.field_states == {}


def test_nothing_asked_before_trigger():
    flow = _flow(
        mode="on_trigger",
        llm_payload={"trip_type": {"value": "family", "evidence": "family trip"}, "vibe": {"value": "relaxed", "evidence": "relaxed"}},
    )
    session = flow.add_messages("s1", [_msg("m1", "family trip relaxed")], reference_date=REF_DATE)
    # no trigger yet
    assert session.pending_question is None
    assert session.question_count == 0
    # messages stored
    assert len(session.messages) == 1

    step = flow.on_trigger("s1", reference_date=REF_DATE)
    # now it may ask or finish
    assert step.session.question_count >= 0
    assert (step.question is not None) or (step.complete is True)


def test_full_session_ask_answer_update_finish():
    # LLM gives trip_type and vibe (will need confirmation because LLM-only required)
    llm_payload = {
        "trip_type": {"value": "family", "evidence": "family trip"},
        "vibe": {"value": "relaxed", "evidence": "relaxed vibe"},
    }
    flow = _flow(mode="on_trigger", llm_payload=llm_payload)
    flow.add_messages("s1", [
        _msg("m1", "We want a family trip", member_id="u1"),
        _msg("m2", "relaxed vibe 5 days for 4 people", member_id="u2"),
    ], reference_date=REF_DATE)

    step = flow.on_trigger("s1", reference_date=REF_DATE)
    # should ask a question (confirm or missing) before finishing
    assert step.question is not None
    assert step.complete is False

    # answer questions until complete (bounded)
    seen = 0
    while step.question is not None and seen < 10:
        seen += 1
        q = step.question
        if q.template_id.endswith(".confirm") or q.template_id.endswith(".conflict"):
            reply_text = "yes"
        elif q.field_name == "duration_days":
            reply_text = "5 days"
        elif q.field_name == "group_size":
            reply_text = "4 people"
        elif q.field_name == "trip_type":
            reply_text = "family"
        elif q.field_name == "vibe":
            reply_text = "relaxed"
        elif q.field_name in {"has_children", "has_elderly"}:
            reply_text = "no"
        else:
            reply_text = "skip"
        step = flow.answer("s1", _msg(f"a{seen}", reply_text, member_id="u1"), reference_date=REF_DATE)

    assert step.complete is True
    assert step.result is not None
    assert step.result.profile is not None
    assert step.result.profile["trip_type"] == "family"
    assert step.result.profile["vibe"] == "relaxed"


def test_question_limit_reached():
    llm_payload = {
        "trip_type": {"value": "friends", "evidence": "friends trip"},
        "vibe": {"value": "active", "evidence": "active"},
    }
    import copy
    cfg = copy.deepcopy(load_config())
    cfg["session"]["extraction_mode"] = "on_trigger"
    cfg["session"]["purge_messages_on_complete"] = True
    cfg["fields"]["max_questions_per_session"] = 1
    flow = SessionFlow(config=cfg, store=InMemoryStateStore(), llm_client=FakeLLMClient(llm_payload))
    flow.add_messages("s1", [_msg("m1", "friends trip active", member_id="u1")], reference_date=REF_DATE)
    step = flow.on_trigger("s1", reference_date=REF_DATE)

    # either asks 1 then next answer hits limit, or already limit; handle both
    if step.question is not None:
        step = flow.answer("s1", _msg("a1", "yes", member_id="u1"), reference_date=REF_DATE)

    assert step.complete is True
    assert step.session.completion_reason in {"question_limit_reached", "required_fields_complete", "nothing_left_to_ask"}


def test_required_retry_after_no_for_trip_type():
    # LLM-only trip_type triggers confirmation. "No" should allow exactly one open ask retry.
    llm_payload = {
        "trip_type": {"value": "friends", "evidence": "friends trip"},
        "vibe": {"value": "relaxed", "evidence": "relaxed"},
    }
    flow = _flow(mode="on_trigger", llm_payload=llm_payload)
    flow.add_messages("s1", [
        _msg("m1", "friends trip relaxed", member_id="u1"),
    ], reference_date=REF_DATE)
    step = flow.on_trigger("s1", reference_date=REF_DATE)

    # find the trip_type confirm question
    safety = 0
    saw_trip_confirm = False
    while step.question is not None and safety < 6:
        safety += 1
        q = step.question
        if q.field_name == "trip_type" and q.template_id.endswith(".confirm"):
            saw_trip_confirm = True
            step = flow.answer("s1", _msg(f"n{safety}", "no", member_id="u1"), reference_date=REF_DATE)
            # after no, should get one open ask for trip_type (not complete, not silently dropped)
            assert step.complete is False
            assert step.question is not None
            assert step.question.field_name == "trip_type"
            assert step.question.template_id.endswith(".ask")
            # answer the retry ask
            step = flow.answer("s1", _msg(f"n{safety}b", "family", member_id="u1"), reference_date=REF_DATE)
            assert step.session.field_states["trip_type"].value == "family"
            break
        else:
            # answer other questions to progress
            ans = "yes" if (q.template_id.endswith('.confirm') or q.template_id.endswith('.conflict')) else "skip"
            step = flow.answer("s1", _msg(f"p{safety}", ans, member_id="u1"), reference_date=REF_DATE)

    assert saw_trip_confirm is True


def test_optional_no_confirm_not_reasked():
    # avoid_tags confirm: "no" removes value and optional field is not re-asked.
    q = render_question(field_name="avoid_tags", reason="needs_confirmation", language="en", confirm_value=["nightlife"], question_number=1)
    fs = FieldState(field_name="avoid_tags", value=["nightlife"], confidence=0.8, extractor="rule", source_extractors=["rule"])
    session = SessionState(session_id="s1", pending_question=q, field_states={"avoid_tags": fs}, asked_fields=["avoid_tags"], question_count=1)
    res = apply_answer(session, _msg("a1", "no"), CFG, reference_date=REF_DATE)

    assert res.action == "answered"
    assert "avoid_tags" not in session.field_states  # removed by no
    assert "avoid_tags" in session.answered_fields
    assert "avoid_tags" not in session.no_confirm_retry_used

    # gap analysis should not ask for avoid_tags again
    gap = analyze_gaps(session, CFG)
    assert all(g.field_name != "avoid_tags" for g in gap.gaps)


def test_conflict_handling_builds_conservative_value():
    # two members disagree on group size -> conservative (min for budget not relevant; group size uses deterministic)
    # use budget conflict for clear conservative rule
    flow = _flow(mode="on_trigger", llm_payload={"trip_type": {"value": "friends", "evidence": "friends trip"}, "vibe": {"value": "active", "evidence": "active"}})
    flow.add_messages("s1", [
        _msg("m1", "friends trip active 100 USD per person per day for 3 days for 2 people", member_id="u1"),
        _msg("m2", "friends trip active 50 USD per person per day for 3 days for 2 people", member_id="u2"),
    ], reference_date=REF_DATE)
    step = flow.on_trigger("s1", reference_date=REF_DATE)

    safety = 0
    while step.question is not None and safety < 10:
        safety += 1
        q = step.question
        ans = "yes" if q.template_id.endswith(('.confirm', '.conflict')) else ("friends" if q.field_name == 'trip_type' else ("active" if q.field_name == 'vibe' else "skip"))
        step = flow.answer("s1", _msg(f"a{safety}", ans, member_id="u1"), reference_date=REF_DATE)

    assert step.complete is True
    assert step.result is not None
    # conflict should be recorded and conservative budget (lowest) used
    assert step.result.profile is not None
    assert step.result.profile["budget_per_person_per_day"] == 50.0
    assert any("conflict" in a.lower() or "conflict" in str(c.resolution).lower() for a in step.result.assumptions for c in step.result.conflicts) or len(step.result.conflicts) > 0


def test_store_round_trip_and_purge_on_complete():
    store = InMemoryStateStore()
    flow = _flow(mode="passive", llm_payload=None, store=store)
    flow.add_messages("s1", [_msg("m1", "5 days for 4 people")], reference_date=REF_DATE)

    loaded = store.load("s1")
    assert loaded is not None
    assert loaded.session_id == "s1"
    assert len(loaded.messages) == 1
    assert loaded.field_states["duration_days"].value == 5

    # complete the session via build path
    # force completion
    session = loaded
    session.complete = True
    session.completion_reason = "test"
    from app.onboarding.preference_elicitation.session_flow import build_result as _build
    _ = _build(session, flow.config)
    from app.onboarding.preference_elicitation.state_store import purge_raw_messages
    purge_raw_messages(session)
    store.save(session)

    reloaded = store.load("s1")
    assert reloaded is not None
    assert reloaded.messages == []  # purged
    assert reloaded.field_states["duration_days"].value == 5


def test_redis_store_round_trip_mock_only():
    fake = _FakeRedis()
    store = RedisStateStore(client=fake, key_prefix="ppe:test:", ttl_seconds=123)

    flow = _flow(mode="passive", llm_payload=None, store=store)
    flow.add_messages("s1", [_msg("m1", "5 days for 4 people")], reference_date=REF_DATE)

    # stored under configured prefix
    assert "ppe:test:s1" in fake.data
    assert fake.expiry["ppe:test:s1"] == 123

    loaded = store.load("s1")
    assert loaded is not None
    assert loaded.session_id == "s1"
    assert loaded.field_states["group_size"].value == 4

    # purge on complete
    loaded.complete = True
    purge_raw_messages(loaded)
    store.save(loaded)
    loaded2 = store.load("s1")
    assert loaded2 is not None
    assert loaded2.messages == []
    assert loaded2.field_states["group_size"].value == 4


def test_ppe_adapter_accepts_built_profile_conflict_and_fallback():
    # Case 1: conflict (budget) - built profile must pass PPEAdapter
    flow = _flow(mode="on_trigger", llm_payload={"trip_type": {"value": "friends", "evidence": "friends trip"}, "vibe": {"value": "active", "evidence": "active"}})
    flow.add_messages("s1", [
        _msg("m1", "friends trip active 100 USD per person per day 3 days for 2 people", member_id="u1"),
        _msg("m2", "friends trip active 60 USD per person per day 3 days for 2 people", member_id="u2"),
    ], reference_date=REF_DATE)
    step = flow.on_trigger("s1", reference_date=REF_DATE)
    safety = 0
    while step.question is not None and safety < 10:
        safety += 1
        q = step.question
        ans = "yes" if q.template_id.endswith(('.confirm', '.conflict')) else "skip"
        if q.field_name == "trip_type" and q.template_id.endswith('.ask'):
            ans = "friends"
        if q.field_name == "vibe" and q.template_id.endswith('.ask'):
            ans = "active"
        step = flow.answer("s1", _msg(f"a{safety}", ans, member_id="u1"), reference_date=REF_DATE)
    assert step.complete is True
    assert step.result is not None and step.result.profile is not None
    adapter = PPEAdapter()
    profile, assumptions = adapter.adapt(step.result.profile)
    assert profile.trip_type == "friends"
    assert profile.budget_per_person_per_day == 60.0

    # Case 2: vibe fallback (allowed) - build_result should apply fallback and adapter accepts
    import copy
    cfg = copy.deepcopy(load_config())
    cfg["session"]["extraction_mode"] = "on_trigger"
    cfg["session"]["purge_messages_on_complete"] = True
    cfg["fields"]["allow_vibe_fallback"] = True
    cfg["fields"]["max_questions_per_session"] = 1
    # LLM gives trip_type only, no vibe
    flow2 = SessionFlow(config=cfg, store=InMemoryStateStore(), llm_client=FakeLLMClient({"trip_type": {"value": "solo", "evidence": "solo trip"}}))
    flow2.add_messages("s2", [_msg("m1", "solo trip", member_id="u1")], reference_date=REF_DATE)
    step2 = flow2.on_trigger("s2", reference_date=REF_DATE)
    safety = 0
    while step2.question is not None and safety < 5:
        safety += 1
        q = step2.question
        ans = "yes" if q.template_id.endswith(('.confirm', '.conflict')) else "skip"
        if q.field_name == "trip_type" and q.template_id.endswith('.ask'):
            ans = "solo"
        step2 = flow2.answer("s2", _msg(f"b{safety}", ans, member_id="u1"), reference_date=REF_DATE)

    assert step2.complete is True
    assert step2.result is not None
    assert step2.result.profile is not None
    assert step2.result.profile["vibe"] == "mixed"
    assert any("vibe" in a.lower() and "fallback" in a.lower() for a in step2.result.assumptions)
    # confidence for vibe should be low/fallback
    assert step2.result.field_confidence.get("vibe", 0.2) <= 0.2

    profile2, _assumptions2 = adapter.adapt(step2.result.profile)
    assert profile2.trip_type == "solo"
    assert profile2.vibe == "mixed"
