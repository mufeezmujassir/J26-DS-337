from __future__ import annotations

import sys
import types

import pytest

from app.onboarding.preference_elicitation import factory as ppe_factory
from app.onboarding.preference_elicitation.config import load_config
from app.onboarding.preference_elicitation.llm_client import GeminiLLMClient, LLMConfigurationError, LLMSDKUnavailable


def _install_fake_genai(monkeypatch):
    google_pkg = types.ModuleType("google")
    genai_mod = types.ModuleType("google.genai")

    class FakeModels:
        def __init__(self):
            self.calls = []

        def generate_content(self, **kwargs):
            self.calls.append(kwargs)
            return types.SimpleNamespace(text='{"ok": true}')

    class FakeClient:
        last_instance = None

        def __init__(self, **kwargs):
            self.kwargs = kwargs
            self.models = FakeModels()
            FakeClient.last_instance = self

    genai_mod.Client = FakeClient
    google_pkg.genai = genai_mod
    monkeypatch.setitem(sys.modules, "google", google_pkg)
    monkeypatch.setitem(sys.modules, "google.genai", genai_mod)
    return FakeClient


def test_factory_passes_when_google_genai_is_importable(monkeypatch):
    _install_fake_genai(monkeypatch)
    real_find_spec = ppe_factory.importlib.util.find_spec

    def fake_find_spec(name, *args, **kwargs):
        if name == "google.genai":
            return object()
        return real_find_spec(name, *args, **kwargs)

    monkeypatch.setattr(ppe_factory.importlib.util, "find_spec", fake_find_spec)
    cfg = load_config()
    cfg["llm"]["provider"] = "gemini"
    cfg["llm"]["api_key_env_name"] = "FAKE_GEMINI_KEY"
    cfg["extraction"]["llm_enabled"] = True
    cfg["questions"]["adaptive_phrasing"] = False

    client = ppe_factory._build_llm_client(cfg, llm_client=None, environ={"FAKE_GEMINI_KEY": "fake-value"})

    assert isinstance(client, GeminiLLMClient)


def test_factory_raises_when_google_genai_not_importable(monkeypatch):
    real_find_spec = ppe_factory.importlib.util.find_spec

    def fake_find_spec(name, *args, **kwargs):
        if name == "google.genai":
            return None
        return real_find_spec(name, *args, **kwargs)

    monkeypatch.setattr(ppe_factory.importlib.util, "find_spec", fake_find_spec)
    cfg = load_config()
    cfg["llm"]["provider"] = "gemini"
    cfg["llm"]["api_key_env_name"] = "FAKE_GEMINI_KEY"
    cfg["extraction"]["llm_enabled"] = True
    cfg["questions"]["adaptive_phrasing"] = False

    with pytest.raises(LLMSDKUnavailable) as exc:
        ppe_factory._build_llm_client(cfg, llm_client=None, environ={"FAKE_GEMINI_KEY": "fake-value"})

    assert "google-genai" in str(exc.value)


def test_gemini_client_calls_mocked_google_genai_api(monkeypatch):
    FakeClient = _install_fake_genai(monkeypatch)
    monkeypatch.setenv("FAKE_GEMINI_KEY", "fake-value")
    cfg = load_config()
    cfg["llm"]["api_key_env_name"] = "FAKE_GEMINI_KEY"
    cfg["llm"]["model"] = "gemini-test-model"
    cfg["llm"]["temperature"] = 0.2
    cfg["llm"]["max_output_tokens"] = 321

    client = GeminiLLMClient(cfg)
    text = client.complete("hello")

    assert text == '{"ok": true}'
    assert FakeClient.last_instance.kwargs["api_key"] == "fake-value"
    # Confirmed google-genai HttpOptions.timeout is milliseconds.
    assert FakeClient.last_instance.kwargs["http_options"]["timeout"] == 20000
    assert FakeClient.last_instance.kwargs["http_options"]["retry_options"]["attempts"] == 1
    assert FakeClient.last_instance.kwargs["http_options"]["retry_options"]["http_status_codes"] == [429, 500, 503]
    assert FakeClient.last_instance.models.calls == [
        {
            "model": "gemini-test-model",
            "contents": "hello",
            "config": {"temperature": 0.2, "max_output_tokens": 321},
        }
    ]


def test_gemini_client_reads_key_by_name(monkeypatch):
    _install_fake_genai(monkeypatch)
    monkeypatch.delenv("MISSING_KEY", raising=False)
    cfg = load_config()
    cfg["llm"]["api_key_env_name"] = "MISSING_KEY"
    client = GeminiLLMClient(cfg)

    with pytest.raises(LLMConfigurationError) as exc:
        client.complete("hello")

    assert str(exc.value) == "MISSING_KEY is not set"


