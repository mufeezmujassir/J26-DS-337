from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from app.onboarding.preference_elicitation.config import load_config
from app.onboarding.preference_elicitation.factory import build_session_flow
from app.onboarding.preference_elicitation.llm_client import (
    FakeLLMClient,
    GeminiLLMClient,
    LLMConfigurationError,
    LLMSDKUnavailable,
)
from app.onboarding.preference_elicitation.session_flow import SessionFlow
from app.onboarding.preference_elicitation.state_store import InMemoryStateStore, RedisStateStore


def _cfg() -> dict:
    return load_config()


def test_gemini_config_with_key_present_builds_real_client_class(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = _cfg()
    cfg["llm"]["provider"] = "gemini"
    cfg["extraction"]["llm_enabled"] = True
    cfg["llm"]["api_key_env_name"] = "PPE_TEST_GEMINI_KEY"

    monkeypatch.setattr(importlib.util, "find_spec", lambda name: object())

    flow = build_session_flow(cfg, environ={"PPE_TEST_GEMINI_KEY": "present"})

    assert isinstance(flow, SessionFlow)
    assert isinstance(flow.llm_client, GeminiLLMClient)
    assert not isinstance(flow.llm_client, FakeLLMClient)
    assert flow.llm_active is True
    # No LLM call was made during build; constructor only stores config.
    assert flow.llm_client.api_key_env_name == "PPE_TEST_GEMINI_KEY"


def test_gemini_config_missing_key_raises_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = _cfg()
    cfg["llm"]["provider"] = "gemini"
    cfg["extraction"]["llm_enabled"] = True
    cfg["llm"]["api_key_env_name"] = "PPE_MISSING_KEY"

    monkeypatch.setattr(importlib.util, "find_spec", lambda name: object())

    with pytest.raises(LLMConfigurationError) as exc:
        build_session_flow(cfg, environ={})

    assert "PPE_MISSING_KEY" in str(exc.value)
    assert "present" not in str(exc.value)


def test_gemini_config_missing_sdk_raises_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = _cfg()
    cfg["llm"]["provider"] = "gemini"
    cfg["extraction"]["llm_enabled"] = True
    cfg["llm"]["api_key_env_name"] = "PPE_TEST_GEMINI_KEY"

    monkeypatch.setattr(importlib.util, "find_spec", lambda name: None)

    with pytest.raises(LLMSDKUnavailable) as exc:
        build_session_flow(cfg, environ={"PPE_TEST_GEMINI_KEY": "present"})

    assert "PPE_TEST_GEMINI_KEY" in str(exc.value)


def test_provider_none_gives_rules_only_flow() -> None:
    cfg = _cfg()
    cfg["llm"]["provider"] = "none"

    flow = build_session_flow(cfg, environ={})

    assert flow.llm_client is None
    assert flow.llm_active is False
    assert isinstance(flow.store, InMemoryStateStore)


def test_memory_store_selection() -> None:
    cfg = _cfg()
    cfg["session"]["store"] = "memory"
    cfg["llm"]["provider"] = "none"

    flow = build_session_flow(cfg, environ={})

    assert isinstance(flow.store, InMemoryStateStore)


def test_redis_store_selection_reads_url_by_name() -> None:
    cfg = _cfg()
    cfg["session"]["store"] = "redis"
    cfg["session"]["redis_url_env_name"] = "PPE_REDIS_URL"
    cfg["session"]["redis_key_prefix"] = "ppe:test:"
    cfg["session"]["session_ttl_seconds"] = 123
    cfg["llm"]["provider"] = "none"

    flow = build_session_flow(
        cfg,
        environ={"PPE_REDIS_URL": "redis://example.invalid:6379/0"},
    )

    assert isinstance(flow.store, RedisStateStore)
    assert flow.store.key_prefix == "ppe:test:"
    assert flow.store.ttl_seconds == 123
    # URL is stored for lazy client creation; no Redis connection is made.
    assert flow.store._redis_url == "redis://example.invalid:6379/0"


def test_redis_store_missing_url_raises_clear_error() -> None:
    cfg = _cfg()
    cfg["session"]["store"] = "redis"
    cfg["session"]["redis_url_env_name"] = "PPE_REDIS_URL"
    cfg["llm"]["provider"] = "none"

    with pytest.raises(Exception) as exc:
        build_session_flow(cfg, environ={})

    assert "PPE_REDIS_URL" in str(exc.value)


def test_factory_source_does_not_import_fake_llm_client() -> None:
    source = Path(
        "app/onboarding/preference_elicitation/factory.py"
    ).read_text(encoding="utf-8")
    assert "FakeLLMClient" not in source
    assert "fake_llm" not in source.lower()


def test_explicit_client_is_used_without_provider_checks() -> None:
    cfg = _cfg()
    cfg["llm"]["provider"] = "gemini"
    cfg["extraction"]["llm_enabled"] = True
    cfg["llm"]["api_key_env_name"] = "MISSING_KEY"
    fake = FakeLLMClient("{}")

    flow = build_session_flow(cfg, llm_client=fake, environ={})

    assert flow.llm_client is fake
    assert flow.llm_active is True
