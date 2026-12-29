"""LLM client interface and implementations for PPE.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, List, Optional, Protocol, Sequence, Union

LOGGER = logging.getLogger(__name__)

RawResponse = Union[str, Dict[str, Any], List[Union[str, Dict[str, Any]]]]


class LLMClientError(RuntimeError):
    """Base error for LLM client failures."""


class LLMConfigurationError(LLMClientError):
    """Raised when LLM configuration/environment is missing."""


class LLMSDKUnavailable(LLMClientError):
    """Raised when the Gemini SDK is not installed."""


def _extract_http_status(exc: Exception) -> Optional[int]:
    """Return numeric HTTP status from common SDK error attributes, if present."""
    for candidate in (
        getattr(exc, "status_code", None),
        getattr(exc, "code", None),
        getattr(getattr(exc, "response", None), "status_code", None),
    ):
        if isinstance(candidate, bool):
            continue
        if isinstance(candidate, int):
            if 100 <= candidate <= 599:
                return candidate
        elif isinstance(candidate, str) and candidate.isdigit():
            value = int(candidate)
            if 100 <= value <= 599:
                return value
    return None


class LLMClient(Protocol):
    """Minimal LLM boundary used by PPE extraction."""

    def complete(self, prompt: str) -> str:
        """Return raw model output for a prompt."""
        ...


class FakeLLMClient:
    """Deterministic fake for tests. Never calls a live service."""

    def __init__(self, responses: RawResponse = "") -> None:
        self.responses = responses
        self.prompts: List[str] = []
        self.call_count = 0

    def complete(self, prompt: str) -> str:
        """Record prompt and return the next configured response."""
        self.prompts.append(prompt)
        idx = self.call_count
        self.call_count += 1

        if isinstance(self.responses, list):
            if idx >= len(self.responses):
                raise IndexError("FakeLLMClient has no more responses")
            response = self.responses[idx]
        else:
            response = self.responses

        if isinstance(response, dict):
            return json.dumps(response, ensure_ascii=False)
        if isinstance(response, str):
            return response
        raise TypeError("FakeLLMClient responses must be strings or dicts")

    @property
    def last_prompt(self) -> str:
        """Return the most recent prompt, for tests only."""
        if not self.prompts:
            return ""
        return self.prompts[-1]


class GeminiLLMClient:
    """Real Gemini client. Lazy SDK import; safe by default (not used in tests)."""

    def __init__(self, config: Dict[str, Any]) -> None:
        llm_cfg = config.get("llm", {}) if isinstance(config, dict) else {}
        self.api_key_env_name = str(llm_cfg.get("api_key_env_name", "GEMINI_API_KEY"))
        self.model_name = str(llm_cfg.get("model", "gemini-2.0-flash"))
        self.temperature = float(llm_cfg.get("temperature", 0.0))
        self.max_output_tokens = int(llm_cfg.get("max_output_tokens", 512))
        self.timeout_seconds = float(llm_cfg.get("timeout_seconds", 20))

    def complete(self, prompt: str) -> str:
        """Call Gemini. Imports SDK only here; reads key by name from environment."""
        api_key = os.environ.get(self.api_key_env_name)
        if not api_key:
            # Log the variable NAME only, never the value.
            raise LLMConfigurationError(f"{self.api_key_env_name} is not set")

        try:
            from google import genai  # type: ignore[import-not-found]
        except ImportError as exc:
            raise LLMSDKUnavailable(
                "Gemini SDK is not installed; install google-genai to use PPE LLM features"
            ) from exc

        try:
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={
                    "temperature": self.temperature,
                    "max_output_tokens": self.max_output_tokens,
                },
            )
        except LLMClientError:
            raise
        except Exception as exc:  # noqa: BLE001 - map SDK errors to a safe module error
            http_status = _extract_http_status(exc)
            detail = type(exc).__name__
            if http_status is not None:
                detail = f"{detail} status={http_status}"
            raise LLMClientError(detail) from exc
        LOGGER.info(
            "gemini call completed prompt_chars=%d response_chars=%d",
            len(prompt),
            len(getattr(response, "text", "") or ""),
        )
        return str(getattr(response, "text", "") or "")
