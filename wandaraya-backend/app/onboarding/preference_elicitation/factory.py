"""Runtime wiring helpers for PPE.
"""

from __future__ import annotations

import importlib.util
import logging
import os
from typing import Any, Dict, Mapping, Optional

from .config import PPEConfigError
from .llm_client import GeminiLLMClient, LLMClient, LLMConfigurationError, LLMSDKUnavailable
from .session_flow import SessionFlow
from .state_store import InMemoryStateStore, RedisStateStore, StateStore

LOGGER = logging.getLogger(__name__)


def _as_mapping(config: Dict[str, Any], key: str) -> Dict[str, Any]:
    value = config.get(key)
    return value if isinstance(value, dict) else {}


def _llm_feature_enabled(config: Dict[str, Any]) -> bool:
    extraction = _as_mapping(config, "extraction")
    questions = _as_mapping(config, "questions")
    return bool(extraction.get("llm_enabled", False)) or bool(
        questions.get("adaptive_phrasing", False)
    )


def _build_llm_client(
    config: Dict[str, Any],
    *,
    llm_client: Optional[LLMClient],
    environ: Mapping[str, str],
) -> Optional[LLMClient]:
    if llm_client is not None:
        return llm_client

    llm_cfg = _as_mapping(config, "llm")
    provider = str(llm_cfg.get("provider", "gemini")).strip().lower()

    if provider in {"none", "off", "disabled"}:
        LOGGER.info("PPE LLM disabled by provider; running rules-only")
        return None

    if provider != "gemini":
        raise PPEConfigError(f"Unsupported llm.provider: {provider!r}")

    if not _llm_feature_enabled(config):
        # Provider is configured but no LLM feature is enabled; avoid startup
        # side effects while keeping runtime rules-only.
        LOGGER.info("PPE LLM features disabled; running rules-only")
        return None

    key_name = str(llm_cfg.get("api_key_env_name", "GEMINI_API_KEY")).strip()
    if not key_name:
        raise LLMConfigurationError("llm.api_key_env_name must name an environment variable")
    if not environ.get(key_name):
        raise LLMConfigurationError(f"{key_name} is not set")

    if importlib.util.find_spec("google.genai") is None:
        raise LLMSDKUnavailable(
            f"Gemini SDK is not installed (install google-genai; required when LLM is enabled; {key_name} is configured)"
        )

    return GeminiLLMClient(config)


def _build_state_store(
    config: Dict[str, Any],
    *,
    state_store: Optional[StateStore],
    environ: Mapping[str, str],
) -> StateStore:
    if state_store is not None:
        return state_store

    session_cfg = _as_mapping(config, "session")
    store_name = str(session_cfg.get("store", "memory")).strip().lower()

    if store_name == "memory":
        return InMemoryStateStore()

    if store_name == "redis":
        key_prefix = str(session_cfg.get("redis_key_prefix", "ppe:session:"))
        ttl_seconds = int(session_cfg.get("session_ttl_seconds", 86400))
        url_env_name = str(session_cfg.get("redis_url_env_name", "PPE_REDIS_URL")).strip()
        if not url_env_name:
            raise PPEConfigError("session.redis_url_env_name must name an environment variable")
        redis_url = environ.get(url_env_name)
        if not redis_url:
            raise LLMConfigurationError(f"{url_env_name} is not set")
        return RedisStateStore(
            key_prefix=key_prefix,
            ttl_seconds=ttl_seconds,
            redis_url=redis_url,
        )

    raise PPEConfigError(f"Unsupported session.store: {store_name!r}")


def build_session_flow(
    config: Dict[str, Any],
    *,
    llm_client: Optional[LLMClient] = None,
    state_store: Optional[StateStore] = None,
    environ: Optional[Mapping[str, str]] = None,
) -> SessionFlow:
    """Build a SessionFlow from PPE config.

    The environment is read by variable name only; values are never logged.
    """
    env: Mapping[str, str] = os.environ if environ is None else environ
    resolved_store = _build_state_store(config, state_store=state_store, environ=env)
    resolved_llm = _build_llm_client(config, llm_client=llm_client, environ=env)
    flow = SessionFlow(config=config, store=resolved_store, llm_client=resolved_llm)
    LOGGER.info("PPE session flow built llm_active=%s", flow.llm_active)
    return flow
