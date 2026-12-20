from __future__ import annotations

from copy import deepcopy

import pytest
from fastapi import FastAPI

from app.onboarding.preference_elicitation.config import load_config
from app.onboarding.preference_elicitation.llm_client import FakeLLMClient
from app.onboarding.preference_elicitation.session_flow import SessionFlow
from app.onboarding.preference_elicitation.state_store import InMemoryStateStore
from app.routers.preference_elicitation import (
    add_messages,
    answer_question,
    create_session,
    delete_session,
    get_ppe_service,
    get_session,
    router,
    trigger_session,
)
from app.schemas.preference_elicitation import (
    AddMessagesRequest,
    AnswerRequest,
    ChatMessageIn,
    CreateSessionRequest,
    TriggerRequest,
)
from app.services.preference_elicitation_service import PPEService


CFG = load_config()


def _make_service() -> PPEService:
    cfg = deepcopy(CFG)
    # Rules-only / deterministic: no live LLM. Fake client is injected only by
    # the test through dependency override-style direct wiring.
    cfg["extraction"]["llm_enabled"] = False
    cfg["questions"]["adaptive_phrasing"] = False
    cfg["session"]["store"] = "memory"
    flow = SessionFlow(
        config=cfg,
        store=InMemoryStateStore(),
        llm_client=FakeLLMClient(""),
    )
    return PPEService(config=cfg, flow=flow)


def _assert_no_raw_text(payload: object, forbidden: list[str]) -> None:
    text = str(payload).lower()
    for item in forbidden:
        assert item.lower() not in text


def test_full_flow_create_messages_trigger_answer_profile() -> None:
    service = _make_service()
    raw_messages = [
        "we want a relaxed family trip",
        "5 days for 4 people",
        "budget 50 usd per person per day",
    ]

    created = create_session(CreateSessionRequest(group_id="g1", session_id="s1"), service=service)
    assert created.session.session_id == "s1"
    assert created.session.status == "active"

    add = add_messages(
        "s1",
        AddMessagesRequest(
            reference_date="2026-12-18",
            messages=[
                ChatMessageIn(message_id="m1", member_id="u1", original_text=raw_messages[0], normalised_text="we want a relaxed family trip", language="en"),
                ChatMessageIn(message_id="m2", member_id="u2", original_text=raw_messages[1], normalised_text="5 days for 4 people", language="en"),
                ChatMessageIn(message_id="m3", member_id="u1", original_text=raw_messages[2], normalised_text="budget 50 usd per person per day", language="en"),
            ],
        ),
        service=service,
    )
    assert add.accepted_message_ids == ["m1", "m2", "m3"]
    _assert_no_raw_text(add.model_dump(), raw_messages)

    body = trigger_session("s1", TriggerRequest(reference_date="2026-12-18"), service=service)
    _assert_no_raw_text(body.model_dump(), raw_messages)

    safety = 0
    current = body
    while current.question is not None and not current.session.complete and safety < 10:
        safety += 1
        q = current.question
        field = q.field_name
        text = "skip"
        if field == "trip_type":
            text = "family"
        elif field == "vibe":
            text = "relaxed"
        elif field == "has_children":
            text = "yes"
        elif field == "has_elderly":
            text = "no"
        elif q.template_id.endswith((".confirm", ".conflict")):
            text = "yes"

        current = answer_question(
            "s1",
            AnswerRequest(
                message_id=f"a{safety}",
                member_id="u1",
                original_text=text,
                normalised_text=text.lower(),
                language="en",
                reference_date="2026-12-18",
            ),
            service=service,
        )
        _assert_no_raw_text(current.model_dump(), raw_messages)

    assert current.session.complete is True
    assert current.result is not None
    assert current.result.profile is not None
    assert current.result.profile["trip_type"] == "family"
    assert current.result.profile["vibe"] == "relaxed"
    assert "m1" not in str(current.result.model_dump())
    _assert_no_raw_text(current.model_dump(), raw_messages)


def test_unknown_session_returns_404() -> None:
    service = _make_service()
    with pytest.raises(Exception) as exc:
        get_session("missing", service=service)
    assert getattr(exc.value, "status_code", None) == 404
    assert exc.value.detail == "Session not found"

    with pytest.raises(Exception) as exc:
        trigger_session("missing", TriggerRequest(reference_date="2026-12-18"), service=service)
    assert exc.value.status_code == 404

    with pytest.raises(Exception) as exc:
        add_messages("missing", AddMessagesRequest(messages=[ChatMessageIn(message_id="m1", member_id="u1", original_text="hi", normalised_text="hi", language="en")]), service=service)
    assert exc.value.status_code == 404

    with pytest.raises(Exception) as exc:
        answer_question("missing", AnswerRequest(message_id="a1", member_id="u1", original_text="yes", normalised_text="yes", language="en"), service=service)
    assert exc.value.status_code == 404

    with pytest.raises(Exception) as exc:
        delete_session("missing", service=service)
    assert exc.value.status_code == 404


def test_invalid_input_returns_422() -> None:
    with pytest.raises(Exception):
        CreateSessionRequest.model_validate({})
    with pytest.raises(Exception):
        ChatMessageIn.model_validate({"message_id": "", "member_id": "u1", "original_text": "hi"})


def test_delete_purges_session_data() -> None:
    service = _make_service()
    create_session(CreateSessionRequest(group_id="g1", session_id="s-del"), service=service)
    add_messages(
        "s-del",
        AddMessagesRequest(messages=[ChatMessageIn(message_id="m1", member_id="u1", original_text="family trip 5 days", normalised_text="family trip 5 days", language="en")]),
        service=service,
    )
    assert service.flow.store.load("s-del") is not None

    deleted = delete_session("s-del", service=service)
    assert deleted.model_dump() == {"session_id": "s-del", "deleted": True}
    assert service.flow.store.load("s-del") is None

    with pytest.raises(Exception) as exc:
        get_session("s-del", service=service)
    assert exc.value.status_code == 404


def test_response_contains_no_raw_text_or_evidence_snippets() -> None:
    service = _make_service()
    secret = "my secret beach plan"
    create_session(CreateSessionRequest(group_id="g1", session_id="s-safe"), service=service)
    add_messages(
        "s-safe",
        AddMessagesRequest(
            reference_date="2026-12-18",
            messages=[ChatMessageIn(message_id="m1", member_id="u1", original_text=secret, normalised_text="beach plan", language="en")],
        ),
        service=service,
    )
    resp = trigger_session("s-safe", TriggerRequest(reference_date="2026-12-18"), service=service)
    body = resp.model_dump()
    text = str(body).lower()
    assert secret not in text
    assert "original_text" not in body
    assert "normalised_text" not in body
    assert "evidence_snippet" not in text


def test_app_starts_with_router_registered() -> None:
    app = FastAPI()
    app.include_router(router)
    schema = app.openapi()
    paths = set(schema.get("paths", {}).keys())
    assert "/ppe/sessions" in paths
    assert "/ppe/sessions/{session_id}/messages" in paths
    assert "/ppe/sessions/{session_id}/trigger" in paths
    assert "/ppe/sessions/{session_id}/answers" in paths
    assert "/ppe/sessions/{session_id}" in paths
