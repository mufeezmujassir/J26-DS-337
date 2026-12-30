from __future__ import annotations

import logging
import sys
import types
from copy import deepcopy

import pytest

from app.onboarding.preference_elicitation.config import load_config
from app.onboarding.preference_elicitation.llm_client import GeminiLLMClient, LLMClientError


CFG = load_config()


class FakeStatusError(Exception):
    def __init__(self, status_code: int, message: str = "sdk error") -> None:
        super().__init__(message)
        self.status_code = status_code


def _install_fake_genai(monkeypatch, behavior):
    google_pkg = types.ModuleType("google")
    genai_mod = types.ModuleType("google.genai")

    class FakeModels:
        def __init__(self):
            self.calls = []

        def generate_content(self, **kwargs):
            self.calls.append(kwargs)
            return behavior(kwargs)

    class FakeClient:
        instances = []

        def __init__(self, **kwargs):
            self.kwargs = kwargs
            self.models = FakeModels()
            FakeClient.instances.append(self)

    genai_mod.Client = FakeClient
    google_pkg.genai = genai_mod
    monkeypatch.setitem(sys.modules, "google", google_pkg)
    monkeypatch.setitem(sys.modules, "google.genai", genai_mod)
    return FakeClient


def _cfg():
    cfg = deepcopy(CFG)
    cfg["llm"]["api_key_env_name"] = "FAKE_SDK_KEY"
    cfg["llm"]["model"] = "main-model"
    cfg["llm"]["fallback_model"] = "fallback-model"
    cfg["llm"]["timeout_seconds"] = 12
    cfg["llm"]["max_retries"] = 1
    return cfg


def test_retry_503_then_success(monkeypatch) -> None:
    monkeypatch.setenv("FAKE_SDK_KEY", "fake-key")
    monkeypatch.setattr("time.sleep", lambda s: None)
    calls = {"n": 0}

    def behavior(kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise FakeStatusError(503, "busy")
        return types.SimpleNamespace(text='{"ok":true}')

    FakeClient = _install_fake_genai(monkeypatch, behavior)
    client = GeminiLLMClient(_cfg())

    out = client.complete("hello")

    assert out == '{"ok":true}'
    assert calls["n"] == 2
    assert client.llm_calls == 2
    assert client.llm_failures == 0
    assert client.llm_fallback_used == 0
    # SDK retries disabled explicitly; our code handles retries.
    assert FakeClient.instances[0].kwargs["http_options"]["retry_options"]["attempts"] == 1
    assert FakeClient.instances[0].kwargs["http_options"]["retry_options"]["http_status_codes"] == [429, 500, 503]


def test_503_on_main_then_fallback_success(monkeypatch) -> None:
    monkeypatch.setenv("FAKE_SDK_KEY", "fake-key")
    monkeypatch.setattr("time.sleep", lambda s: None)

    def behavior(kwargs):
        if kwargs["model"] == "main-model":
            raise FakeStatusError(503, "busy")
        return types.SimpleNamespace(text='{"fallback":true}')

    FakeClient = _install_fake_genai(monkeypatch, behavior)
    client = GeminiLLMClient(_cfg())

    out = client.complete("hello")

    assert out == '{"fallback":true}'
    models = [c.models.calls[0]["model"] for c in FakeClient.instances if c.models.calls]
    assert models.count("main-model") == 2  # 1 + 1 retry
    assert models.count("fallback-model") == 1
    assert client.llm_calls == 3
    assert client.llm_failures == 0
    assert client.llm_fallback_used == 1


def test_404_is_not_retried(monkeypatch) -> None:
    monkeypatch.setenv("FAKE_SDK_KEY", "fake-key")
    monkeypatch.setattr("time.sleep", lambda s: None)
    calls = {"n": 0}

    def behavior(kwargs):
        calls["n"] += 1
        raise FakeStatusError(404, "not found")

    _install_fake_genai(monkeypatch, behavior)
    client = GeminiLLMClient(_cfg())

    with pytest.raises(LLMClientError) as exc:
        client.complete("hello")

    assert calls["n"] == 1
    assert client.llm_calls == 1
    assert client.llm_failures == 1
    assert "status=404" in str(exc.value)


def test_timeout_reaches_fake_sdk_call(monkeypatch) -> None:
    monkeypatch.setenv("FAKE_SDK_KEY", "fake-key")
    monkeypatch.setattr("time.sleep", lambda s: None)

    def behavior(kwargs):
        return types.SimpleNamespace(text="ok")

    FakeClient = _install_fake_genai(monkeypatch, behavior)
    cfg = _cfg()
    cfg["llm"]["timeout_seconds"] = 7
    client = GeminiLLMClient(cfg)

    client.complete("hello")

    http_options = FakeClient.instances[0].kwargs["http_options"]
    # Confirmed google-genai HttpOptions.timeout is milliseconds.
    assert http_options["timeout"] == 7000


def test_failure_log_has_status_and_no_prompt_or_key(monkeypatch, caplog) -> None:
    key_value = "fake-secret-key"
    prompt = "secret prompt text"
    monkeypatch.setenv("FAKE_SDK_KEY", key_value)
    monkeypatch.setattr("time.sleep", lambda s: None)

    def behavior(kwargs):
        raise FakeStatusError(503, f"boom {prompt} {key_value}")

    _install_fake_genai(monkeypatch, behavior)
    cfg = _cfg()
    cfg["llm"]["fallback_model"] = None
    client = GeminiLLMClient(cfg)

    with caplog.at_level(logging.WARNING):
        with pytest.raises(LLMClientError):
            client.complete(prompt)

    messages = [r.getMessage() for r in caplog.records]
    assert any("status=503" in m and "main-model" in m for m in messages)
    assert key_value not in caplog.text
    assert prompt not in caplog.text
