from __future__ import annotations

import logging
import sys
import types
from copy import deepcopy
from datetime import date

import pytest
from fastapi import HTTPException, status

from app.onboarding.preference_elicitation.config import load_config
from app.onboarding.preference_elicitation.llm_client import FakeLLMClient, GeminiLLMClient, LLMClientError
from app.onboarding.preference_elicitation.llm_extractor import extract_llm_fields
from app.onboarding.preference_elicitation.models import ChatMessage
from app.onboarding.preference_elicitation.session_flow import SessionFlow
from app.onboarding.preference_elicitation.state_store import InMemoryStateStore
from app.routers.preference_elicitation import add_messages, answer_question
from app.schemas.preference_elicitation import AddMessagesRequest, AnswerRequest, ChatMessageIn
from app.services.preference_elicitation_service import PPEService


CFG = load_config()


def _install_sdk_that_raises(monkeypatch, exc_factory):
    google_pkg = types.ModuleType("google")
    genai_mod = types.ModuleType("google.genai")

    class FakeModels:
        def generate_content(self, **kwargs):
            raise exc_factory(kwargs["contents"], kwargs)

    class FakeClient:
        def __init__(self, **kwargs):
            self.api_key = kwargs.get("api_key")
            self.models = FakeModels()

    genai_mod.Client = FakeClient
    google_pkg.genai = genai_mod
    monkeypatch.setitem(sys.modules, "google", google_pkg)
    monkeypatch.setitem(sys.modules, "google.genai", genai_mod)


class FakeClientError(Exception):
    def __init__(self, message: str, code: int) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = code


class FakeCodeOnlyError(Exception):
    def __init__(self, message: str, code: str) -> None:
        super().__init__(message)
        self.code = code


def _client_cfg(key_name: str = "FAKE_SDK_KEY") -> dict:
    cfg = deepcopy(CFG)
    cfg["llm"]["api_key_env_name"] = key_name
    return cfg


def test_sdk_client_error_becomes_safe_llm_client_error(monkeypatch) -> None:
    key_value = "fake-secret-key-abc123"
    prompt = "private user trip prompt text"
    monkeypatch.setenv("FAKE_SDK_KEY", key_value)
    _install_sdk_that_raises(
        monkeypatch,
        lambda p, kw: FakeClientError(f"bad request prompt={p} key={key_value}", 429),
    )
    client = GeminiLLMClient(_client_cfg())

    with pytest.raises(LLMClientError) as exc_info:
        client.complete(prompt)

    msg = str(exc_info.value)
    assert type(exc_info.value) is LLMClientError
    assert "FakeClientError" in msg
    assert "429" in msg
    assert key_value not in msg
    assert prompt not in msg
    assert isinstance(exc_info.value.__cause__, FakeClientError)


def test_sdk_error_without_status_uses_class_name_only(monkeypatch) -> None:
    key_value = "fake-key-xyz"
    prompt = "another secret prompt"
    monkeypatch.setenv("FAKE_SDK_KEY", key_value)
    _install_sdk_that_raises(
        monkeypatch,
        lambda p, kw: RuntimeError(f"transport failure prompt={p} key={key_value}"),
    )
    client = GeminiLLMClient(_client_cfg())

    with pytest.raises(LLMClientError) as exc_info:
        client.complete(prompt)

    assert str(exc_info.value) == "RuntimeError"


def test_sdk_error_numeric_code_string_extracted(monkeypatch) -> None:
    monkeypatch.setenv("FAKE_SDK_KEY", "fake-key-xyz")
    _install_sdk_that_raises(
        monkeypatch,
        lambda p, kw: FakeCodeOnlyError("failure with body", "404"),
    )
    client = GeminiLLMClient(_client_cfg())

    with pytest.raises(LLMClientError) as exc_info:
        client.complete("hello")

    assert "FakeCodeOnlyError" in str(exc_info.value)
    assert "404" in str(exc_info.value)


class _RaisingClient:
    def __init__(self, exc: Exception) -> None:
        self.exc = exc
        self.calls = 0

    def complete(self, prompt: str) -> str:
        self.calls += 1
        raise self.exc


def test_extract_llm_fields_handles_llm_client_error_only(monkeypatch, caplog) -> None:
    msg = ChatMessage(message_id="m1", member_id="u1", original_text="relaxed family trip", normalised_text="relaxed family trip", language="en")
    client = _RaisingClient(LLMClientError("SDKError status=503"))

    with caplog.at_level(logging.WARNING):
        result = extract_llm_fields([msg], CFG, client)

    assert result.fields == []
    assert result.error_failed is True
    assert result.failure_count == 1
    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    assert "LLMClientError" in warnings[0]
    assert "relaxed family trip" not in caplog.text

    bad_client = _RaisingClient(RuntimeError("non-llm bug"))
    with pytest.raises(RuntimeError):
        extract_llm_fields([msg], CFG, bad_client)


def _cfg_for_flow() -> dict:
    cfg = deepcopy(CFG)
    cfg["extraction"]["llm_enabled"] = True
    cfg["questions"]["adaptive_phrasing"] = False
    cfg["session"]["store"] = "memory"
    return cfg


def _drive_session_to_completion(flow: SessionFlow, session_id: str) -> object:
    step = flow.on_trigger(session_id, reference_date=date(2026, 12, 18))
    current = step
    safety = 0
    while current.question is not None and not current.session.complete and safety < 20:
        safety += 1
        q = current.question
        text = "skip"
        if q.field_name == "trip_type":
            text = "family"
        elif q.field_name == "vibe":
            text = "relaxed"
        elif q.field_name == "has_children":
            text = "yes"
        elif q.field_name == "has_elderly":
            text = "no"
        elif q.template_id.endswith((".confirm", ".conflict")):
            text = "yes"
        current = flow.answer(
            session_id,
            ChatMessage(message_id=f"a{safety}", member_id="u1", original_text=text, normalised_text=text, language="en"),
            reference_date=date(2026, 12, 18),
        )
    assert current.session.complete is True
    assert current.result is not None
    return current


def test_flow_continues_rules_only_when_client_raises_llm_error(caplog) -> None:
    cfg = _cfg_for_flow()
    flow = SessionFlow(
        config=cfg,
        store=InMemoryStateStore(),
        llm_client=_RaisingClient(LLMClientError("ClientError status=500")),
    )
    flow.add_messages(
        "s1",
        [
            ChatMessage(message_id="m1", member_id="u1", original_text="relaxed family trip", normalised_text="relaxed family trip", language="en"),
            ChatMessage(message_id="m2", member_id="u2", original_text="5 days for 4 people", normalised_text="5 days for 4 people", language="en"),
        ],
        reference_date=date(2026, 12, 18),
    )

    with caplog.at_level(logging.WARNING):
        step = flow.on_trigger("s1", reference_date=date(2026, 12, 18))

    assert step.question is not None or step.result is not None
    assert flow.llm_failure_count == 1
    _drive_session_to_completion(flow, "s1")
    assert flow.llm_failure_count == 1  # llm ran once for the session
    assert "relaxed family trip" not in caplog.text


def test_flow_run_llm_catches_llm_error_and_finishes(monkeypatch) -> None:
    cfg = _cfg_for_flow()
    flow = SessionFlow(
        config=cfg,
        store=InMemoryStateStore(),
        llm_client=FakeLLMClient("{}"),
    )
    flow.add_messages(
        "s2",
        [ChatMessage(message_id="m1", member_id="u1", original_text="relaxed trip", normalised_text="relaxed trip", language="en")],
        reference_date=date(2026, 12, 18),
    )

    import app.onboarding.preference_elicitation.session_flow as sf_module

    def raise_llm_error(*args, **kwargs):
        raise LLMClientError("429")

    monkeypatch.setattr(sf_module, "extract_llm_fields", raise_llm_error)
    result = _drive_session_to_completion(flow, "s2")
    assert flow.llm_failure_count == 1
    assert result is not None


def test_flow_does_not_swallow_non_llm_errors(monkeypatch) -> None:
    cfg = _cfg_for_flow()
    flow = SessionFlow(
        config=cfg,
        store=InMemoryStateStore(),
        llm_client=FakeLLMClient("{}"),
    )
    flow.add_messages(
        "s3",
        [ChatMessage(message_id="m1", member_id="u1", original_text="relaxed trip", normalised_text="relaxed trip", language="en")],
        reference_date=date(2026, 12, 18),
    )
    import app.onboarding.preference_elicitation.session_flow as sf_module

    def raise_runtime(*args, **kwargs):
        raise RuntimeError("unexpected bug")

    monkeypatch.setattr(sf_module, "extract_llm_fields", raise_runtime)
    with pytest.raises(RuntimeError):
        flow.on_trigger("s3", reference_date=date(2026, 12, 18))


def _make_api_service() -> PPEService:
    cfg = deepcopy(CFG)
    cfg["extraction"]["llm_enabled"] = False
    cfg["questions"]["adaptive_phrasing"] = False
    flow = SessionFlow(config=cfg, store=InMemoryStateStore(), llm_client=None)
    return PPEService(config=cfg, flow=flow)


def test_empty_message_returns_422_not_500(monkeypatch) -> None:
    # Ensure behavior does not depend on HTTP_422_UNPROCESSABLE_CONTENT existing.
    monkeypatch.delattr(status, "HTTP_422_UNPROCESSABLE_CONTENT", raising=False)
    service = _make_api_service()
    service.create_session(group_id="g1", session_id="s-empty")

    with pytest.raises(HTTPException) as exc_add:
        add_messages(
            "s-empty",
            AddMessagesRequest(
                messages=[ChatMessageIn(message_id="m-empty", member_id="u1", original_text="", normalised_text="", language="en")]
            ),
            service=service,
        )
    assert exc_add.value.status_code == 422

    with pytest.raises(HTTPException) as exc_ans:
        answer_question(
            "s-empty",
            AnswerRequest(message_id="a-empty", member_id="u1", original_text="", normalised_text="", language="en"),
            service=service,
        )
    assert exc_ans.value.status_code == 422


def test_config_llm_model_value() -> None:
    cfg = load_config()
    assert cfg["llm"]["model"] == "gemini-3.5-flash-lite"
    assert cfg["llm"]["fallback_model"] == "gemini-3.5-flash"

