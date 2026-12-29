"""LLM client interface and implementations for PPE.
"""

from __future__ import annotations

import json
import logging
import os
import queue
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Protocol, Sequence, Tuple, TypeVar, Union

LOGGER = logging.getLogger(__name__)

RawResponse = Union[str, Dict[str, Any], List[Union[str, Dict[str, Any]]]]


class LLMClientError(RuntimeError):
    """Base error for LLM client failures."""


class LLMConfigurationError(LLMClientError):
    """Raised when LLM configuration/environment is missing."""


class LLMSDKUnavailable(LLMClientError):
    """Raised when the Gemini SDK is not installed."""


class LLMDeadlineExceededError(LLMClientError):
    """Raised when the total LLM time budget (calls, retries, fallback) is exhausted."""


_T = TypeVar("_T")


def run_with_deadline(func: Callable[[], _T], timeout_s: float) -> _T:
    """Run ``func`` on a daemon thread with a hard wall-clock timeout in seconds.

    Does not block on a slow worker after timeout; the daemon thread is abandoned
    and its eventual result discarded.
    """
    result_queue: "queue.Queue[Tuple[str, Any]]" = queue.Queue(maxsize=1)

    def worker() -> None:
        try:
            result_queue.put(("ok", func()))
        except Exception as exc:  # noqa: BLE001 - re-raised on caller thread
            result_queue.put(("error", exc))

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    thread.join(max(0.0, float(timeout_s)))
    if thread.is_alive():
        raise LLMDeadlineExceededError("llm total deadline exceeded")
    kind, payload = result_queue.get_nowait()
    if kind == "error":
        raise payload
    return payload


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


_RETRYABLE_STATUS_CODES = (429, 500, 503)


class GeminiLLMClient:
    """Real Gemini client. Lazy SDK import; safe by default (not used in tests)."""

    def __init__(self, config: Dict[str, Any]) -> None:
        llm_cfg = config.get("llm", {}) if isinstance(config, dict) else {}
        self.api_key_env_name = str(llm_cfg.get("api_key_env_name", "GEMINI_API_KEY"))
        self.model_name = str(llm_cfg.get("model", "gemini-2.0-flash"))
        fallback = llm_cfg.get("fallback_model")
        self.fallback_model_name = (
            str(fallback).strip() if isinstance(fallback, str) and fallback.strip() else None
        )
        self.temperature = float(llm_cfg.get("temperature", 0.0))
        self.max_output_tokens = int(llm_cfg.get("max_output_tokens", 512))
        self.timeout_seconds = float(llm_cfg.get("timeout_seconds", 20))
        max_retries = llm_cfg.get("max_retries", 1)
        self.max_retries = int(max_retries) if isinstance(max_retries, int) and not isinstance(max_retries, bool) else 1
        deadline_raw = llm_cfg.get("total_deadline_seconds", 8)
        try:
            deadline_val = float(deadline_raw)
        except (TypeError, ValueError):
            deadline_val = 8.0
        self.total_deadline_seconds = deadline_val if deadline_val > 0 else 8.0
        # Counters only (no prompt/key/text).
        self.llm_calls = 0
        self.llm_failures = 0
        self.llm_fallback_used = 0
        self.last_model_used: Optional[str] = None
        self.last_error_message: Optional[str] = None

    def _http_options(self) -> Dict[str, Any]:
        """Build HttpOptions dict for google-genai.

        Confirmed from installed google-genai types.py (HttpOptions):
        - timeout: Optional[int], milliseconds.
        - retry_options.attempts: Optional[int], includes the original request
          (0 or 1 means no retries).
        - retry_options.http_status_codes: defaults include 408/429/500/502/503/504/529.
        We disable SDK-internal retries (attempts=1) and handle retries ourselves
        so retryable status filtering and total waiting stay explicit.
        """
        return {
            "timeout": int(self.timeout_seconds * 1000),
            "retry_options": {
                "attempts": 1,
                "initial_delay": 0.1,
                "max_delay": 0.2,
                "exp_base": 1.0,
                "jitter": 0.0,
                "http_status_codes": list(_RETRYABLE_STATUS_CODES),
            },
        }

    def _safe_error(self, exc: Exception, model_name: str) -> LLMClientError:
        http_status = _extract_http_status(exc)
        detail = type(exc).__name__
        if http_status is not None:
            detail = f"{detail} status={http_status}"
        err = LLMClientError(detail)
        err.status_code = http_status  # type: ignore[attr-defined]
        err.model_name = model_name  # type: ignore[attr-defined]
        err.safe_message = detail  # type: ignore[attr-defined]
        return err

    def _is_retryable_status(self, exc: Exception) -> bool:
        status = _extract_http_status(exc)
        return status in _RETRYABLE_STATUS_CODES

    def _call_model_once(
        self,
        prompt: str,
        *,
        model_name: str,
        genai: Any,
        deadline: Optional[float] = None,
    ) -> str:
        if deadline is not None and time.perf_counter() >= deadline:
            raise LLMDeadlineExceededError("gemini total deadline exceeded")
        self.llm_calls += 1
        self.last_model_used = model_name
        api_key = os.environ.get(self.api_key_env_name)
        if not api_key:
            # Log the variable NAME only, never the value.
            raise LLMConfigurationError(f"{self.api_key_env_name} is not set")
        try:
            client = genai.Client(api_key=api_key, http_options=self._http_options())

            def _invoke() -> Any:
                return client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config={
                        "temperature": self.temperature,
                        "max_output_tokens": self.max_output_tokens,
                    },
                )

            if deadline is not None:
                remaining = deadline - time.perf_counter()
                if remaining <= 0:
                    raise LLMDeadlineExceededError("gemini total deadline exceeded")
                response = run_with_deadline(_invoke, remaining)
            else:
                response = _invoke()
        except LLMClientError:
            raise
        except Exception as exc:  # noqa: BLE001 - map SDK errors to a safe module error
            safe_err = self._safe_error(exc, model_name)
            self.last_error_message = str(safe_err)
            raise safe_err from exc
        LOGGER.info(
            "gemini call completed prompt_chars=%d response_chars=%d",
            len(prompt),
            len(getattr(response, "text", "") or ""),
        )
        return str(getattr(response, "text", "") or "")

    def _call_with_retries(
        self,
        prompt: str,
        *,
        model_name: str,
        max_retries: int,
        genai: Any,
        deadline: Optional[float] = None,
    ) -> str:
        attempts = max(1, int(max_retries) + 1)
        for attempt in range(1, attempts + 1):
            if deadline is not None and time.perf_counter() >= deadline:
                raise LLMDeadlineExceededError("gemini total deadline exceeded")
            try:
                return self._call_model_once(
                    prompt, model_name=model_name, genai=genai, deadline=deadline
                )
            except LLMDeadlineExceededError:
                raise
            except LLMClientError as exc:
                status = getattr(exc, "status_code", None)
                retryable = status in _RETRYABLE_STATUS_CODES
                if not retryable or attempt >= attempts:
                    raise
                # Short backoff; capped so retries share one total budget.
                delay = min(0.5, max(0.1, self.timeout_seconds * 0.01))
                LOGGER.warning(
                    "gemini call retrying model=%s attempt=%d/%d error=%s",
                    model_name,
                    attempt,
                    attempts,
                    str(exc),
                )
                if deadline is not None:
                    remaining = deadline - time.perf_counter()
                    if remaining <= 0:
                        raise LLMDeadlineExceededError("gemini total deadline exceeded") from exc
                    time.sleep(min(delay, remaining))
                    if time.perf_counter() >= deadline:
                        raise LLMDeadlineExceededError("gemini total deadline exceeded") from exc
                else:
                    time.sleep(delay)
        raise LLMClientError("Gemini call failed")  # pragma: no cover

    def complete(self, prompt: str) -> str:
        """Call Gemini within one total deadline covering main call, retries, and fallback."""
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

        deadline = time.perf_counter() + self.total_deadline_seconds
        try:
            return self._call_with_retries(
                prompt,
                model_name=self.model_name,
                max_retries=self.max_retries,
                genai=genai,
                deadline=deadline,
            )
        except LLMDeadlineExceededError:
            LOGGER.warning("gemini total deadline exceeded on primary model; stopping")
            raise
        except LLMClientError as exc:
            status = getattr(exc, "status_code", None)
            can_fallback = (
                self.fallback_model_name
                and self.fallback_model_name != self.model_name
                and status in _RETRYABLE_STATUS_CODES
                and time.perf_counter() < deadline
            )
            if not can_fallback:
                self.llm_failures += 1
                raise
            LOGGER.warning(
                "gemini call failed on primary model; trying fallback model=%s error=%s",
                self.fallback_model_name,
                str(exc),
            )
            try:
                result = self._call_with_retries(
                    prompt,
                    model_name=self.fallback_model_name,
                    max_retries=0,
                    genai=genai,
                    deadline=deadline,
                )
            except LLMDeadlineExceededError:
                LOGGER.warning("gemini total deadline exceeded during fallback; stopping")
                raise
            except LLMClientError:
                self.llm_failures += 1
                raise
            self.llm_fallback_used += 1
            return result
