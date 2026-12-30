"""Configuration loader for the PPE module."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any, Dict

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).with_name("config.yaml")

REQUIRED_TOP_LEVEL_KEYS = {
    "version",
    "input",
    "fields",
    "extraction",
    "llm",
    "evidence_guard",
    "questions",
    "session",
    "areas",
    "tag_keywords",
    "currency",
    "logging",
    "llm_max_confidence",
    "confirm_fields",
}


class PPEConfigError(ValueError):
    """Raised when PPE config is missing required structure."""


def _validate_adaptive_question_config(questions: Dict[str, Any]) -> None:
    """Validate the P6b adaptive-phrasing switch and guard rails."""
    enabled = questions.get("adaptive_phrasing", False)
    if not isinstance(enabled, bool):
        raise PPEConfigError("questions.adaptive_phrasing must be a boolean")

    timeout = questions.get("adaptive_timeout_seconds", 3)
    if (
        not isinstance(timeout, (int, float))
        or isinstance(timeout, bool)
        or not 0 < float(timeout) <= 300
    ):
        raise PPEConfigError("questions.adaptive_timeout_seconds must be a positive number <= 300")

    max_chars = questions.get("adaptive_max_chars", 160)
    if not isinstance(max_chars, int) or isinstance(max_chars, bool) or max_chars < 8:
        raise PPEConfigError("questions.adaptive_max_chars must be an integer >= 8")

    kinds = questions.get("adaptive_kinds", ["ask"])
    if not isinstance(kinds, list) or any(not isinstance(k, str) or k != "ask" for k in kinds):
        # Confirm/conflict are hard-excluded; only open "ask" wording is adaptive.
        raise PPEConfigError("questions.adaptive_kinds may contain only 'ask'")


def load_config(path: Path | None = None) -> Dict[str, Any]:
    """Load and minimally validate PPE YAML config.
    """
    config_path = path or DEFAULT_CONFIG_PATH
    with config_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}

    if not isinstance(data, dict):
        raise PPEConfigError("PPE config must be a YAML mapping")

    missing = REQUIRED_TOP_LEVEL_KEYS - set(data.keys())
    if missing:
        raise PPEConfigError(f"PPE config missing keys: {sorted(missing)}")

    fields = data.get("fields")
    if not isinstance(fields, dict):
        raise PPEConfigError("fields must be a mapping")
    for key in ("required", "optional", "question_priority"):
        if not isinstance(fields.get(key), list):
            raise PPEConfigError(f"fields.{key} must be a list")
    if "allow_vibe_fallback" not in fields:
        raise PPEConfigError("fields.allow_vibe_fallback is required")
    if not isinstance(fields.get("allow_vibe_fallback"), bool):
        raise PPEConfigError("fields.allow_vibe_fallback must be a boolean")

    confirm_cfg = data.get("confirm_fields")
    if not isinstance(confirm_cfg, dict):
        raise PPEConfigError("confirm_fields must be a mapping")
    for key in ("always", "llm_only_required"):
        if not isinstance(confirm_cfg.get(key), list):
            raise PPEConfigError(f"confirm_fields.{key} must be a list")

    llm = data.get("llm")
    if not isinstance(llm, dict):
        raise PPEConfigError("llm must be a mapping")
    if not isinstance(llm.get("api_key_env_name"), str) or not llm.get("api_key_env_name"):
        raise PPEConfigError("llm.api_key_env_name must be a non-empty string")
    if not isinstance(llm.get("model"), str) or not llm.get("model"):
        raise PPEConfigError("llm.model must be a non-empty string")
    if not isinstance(llm.get("paraphrase_templates"), bool):
        raise PPEConfigError("llm.paraphrase_templates must be a boolean")
    window = llm.get("message_window", 50)
    if not isinstance(window, int) or isinstance(window, bool) or window < 1:
        raise PPEConfigError("llm.message_window must be a positive integer")
    max_retries = llm.get("max_retries", 1)
    if not isinstance(max_retries, int) or isinstance(max_retries, bool) or max_retries < 0:
        raise PPEConfigError("llm.max_retries must be a non-negative integer")
    max_input_chars = llm.get("max_input_chars", 6000)
    if (
        not isinstance(max_input_chars, int)
        or isinstance(max_input_chars, bool)
        or max_input_chars < 1
    ):
        raise PPEConfigError("llm.max_input_chars must be a positive integer")
    total_deadline = llm.get("total_deadline_seconds", 8)
    if (
        not isinstance(total_deadline, (int, float))
        or isinstance(total_deadline, bool)
        or not 0 < float(total_deadline) <= 3600
    ):
        raise PPEConfigError("llm.total_deadline_seconds must be a positive number <= 3600")
    fallback_model = llm.get("fallback_model")
    if fallback_model is not None and (
        not isinstance(fallback_model, str) or not fallback_model.strip()
    ):
        raise PPEConfigError("llm.fallback_model must be a non-empty string when set")

    cap = data.get("llm_max_confidence")
    if not isinstance(cap, (int, float)) or isinstance(cap, bool) or not 0.0 <= float(cap) <= 1.0:
        raise PPEConfigError("llm_max_confidence must be between 0 and 1")

    questions = data.get("questions")
    if not isinstance(questions, dict):
        raise PPEConfigError("questions must be a mapping")
    if not isinstance(questions.get("supported_languages"), list):
        raise PPEConfigError("questions.supported_languages must be a list")
    _validate_adaptive_question_config(questions)

    session = data.get("session")
    if not isinstance(session, dict):
        raise PPEConfigError("session must be a mapping")
    mode = session.get("extraction_mode", "passive")
    if mode not in {"passive", "on_trigger"}:
        raise PPEConfigError("session.extraction_mode must be 'passive' or 'on_trigger'")
    purge = session.get("purge_messages_on_complete", True)
    if not isinstance(purge, bool):
        raise PPEConfigError("session.purge_messages_on_complete must be a boolean")
    purge_evidence = session.get("purge_evidence_on_complete", True)
    if not isinstance(purge_evidence, bool):
        raise PPEConfigError("session.purge_evidence_on_complete must be a boolean")
    redis_url_env_name = session.get("redis_url_env_name", "PPE_REDIS_URL")
    if not isinstance(redis_url_env_name, str) or not redis_url_env_name.strip():
        raise PPEConfigError("session.redis_url_env_name must be a non-empty string")

    areas = data.get("areas")
    if not isinstance(areas, list) or not areas:
        raise PPEConfigError("areas must be a non-empty list")
    for item in areas:
        if not isinstance(item, dict):
            raise PPEConfigError("each area must be a mapping")
        for key in ("area_id", "name", "aliases"):
            if key not in item:
                raise PPEConfigError(f"area entry missing '{key}'")
        if not isinstance(item["aliases"], list) or not item["aliases"]:
            raise PPEConfigError(f"area '{item.get('area_id')}' aliases must be a non-empty list")

    tag_keywords = data.get("tag_keywords")
    if not isinstance(tag_keywords, dict) or not tag_keywords:
        raise PPEConfigError("tag_keywords must be a non-empty mapping")

    return deepcopy(data)
