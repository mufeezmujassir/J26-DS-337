from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.onboarding.preference_elicitation.config import PPEConfigError, load_config
from app.onboarding.preference_elicitation.models import (
    ChatMessage,
    ExtractedField,
    FieldConflict,
    PPEBuildResult,
    Question,
    QuestionAnswer,
    SessionState,
)


# -----------------------------------------------------------------------------
# Models
# -----------------------------------------------------------------------------


def test_chat_message_accepts_original_only() -> None:
    msg = ChatMessage(
        message_id="m1",
        member_id="u1",
        original_text="beach trip",
        normalised_text="",
        language="en",
    )
    assert msg.original_text == "beach trip"
    assert msg.normalised_text == ""


def test_chat_message_accepts_normalised_only() -> None:
    msg = ChatMessage(
        message_id="m2",
        member_id="u2",
        original_text="",
        normalised_text="beach trip",
        language="mixed",
    )
    assert msg.normalised_text == "beach trip"


def test_chat_message_rejects_missing_both_texts() -> None:
    with pytest.raises(ValidationError):
        ChatMessage(
            message_id="m3",
            member_id="u1",
            original_text="",
            normalised_text="",
            language="en",
        )


def test_extracted_field_requires_evidence_source_when_snippet_present() -> None:
    with pytest.raises(ValidationError):
        ExtractedField(
            field_name="trip_type",
            value="family",
            confidence=0.9,
            source_message_id="m1",
            evidence_snippet="family trip",
            evidence_source=None,
            extractor="rule",
        )


def test_extracted_field_accepts_valid_evidence() -> None:
    field = ExtractedField(
        field_name="vibe",
        value="relaxed",
        confidence=0.8,
        source_message_id="m1",
        evidence_snippet="relaxing",
        evidence_source="original",
        extractor="llm",
        member_id="u1",
    )
    assert field.evidence_source == "original"
    assert field.extractor == "llm"


def test_extracted_field_rejects_confidence_out_of_range() -> None:
    with pytest.raises(ValidationError):
        ExtractedField(
            field_name="group_size",
            value=4,
            confidence=1.2,
            extractor="rule",
        )


def test_question_answer_kind_validation() -> None:
    ans = QuestionAnswer(
        question_id="q1",
        field_name="budget_per_person_per_day",
        member_id="u1",
        raw_text="skip",
        kind="skip",
    )
    assert ans.kind == "skip"


def test_session_state_rejects_empty_identifiers() -> None:
    with pytest.raises(ValidationError):
        SessionState(session_id="s1", member_ids=["u1", " "])


def test_session_state_defaults() -> None:
    state = SessionState(session_id="s1")
    assert state.question_count == 0
    assert state.complete is False
    assert state.pending_question is None
    assert state.messages == []


def test_ppe_build_result_allows_none_profile() -> None:
    result = PPEBuildResult(
        profile=None,
        missing_fields=["trip_type"],
        assumptions=["trip_type missing; profile not built"],
    )
    assert result.profile is None
    assert "trip_type" in result.missing_fields


# -----------------------------------------------------------------------------
# Config
# -----------------------------------------------------------------------------


def test_load_config_has_required_sections() -> None:
    cfg = load_config()
    assert cfg["version"] == 1
    assert cfg["fields"]["allow_vibe_fallback"] is False
    assert cfg["llm"]["api_key_env_name"] == "GEMINI_API_KEY"
    assert cfg["llm"]["paraphrase_templates"] is False
    assert cfg["questions"]["never_reask_answered"] is True
    assert "trip_type" in cfg["fields"]["required"]
    assert "vibe" in cfg["fields"]["required"]


def test_load_config_model_name_marked_placeholder_in_file() -> None:
    # Read-only check of config text for the placeholder marker comment.
    config_path = Path("app/onboarding/preference_elicitation/config.yaml")
    text = config_path.read_text(encoding="utf-8")
    assert "UNVERIFIED PLACEHOLDER" in text
    assert "gemini-3.5-flash-lite" in text
    assert load_config()["llm"]["model"] == "gemini-3.5-flash-lite"


def test_load_config_rejects_missing_top_level_key(tmp_path: Path) -> None:
    cfg = load_config()
    cfg.pop("fields")
    p = tmp_path / "bad.yaml"
    p.write_text(json.dumps(cfg), encoding="utf-8")  # JSON is valid YAML
    with pytest.raises(PPEConfigError, match="missing keys"):
        load_config(p)


def test_load_config_rejects_allow_vibe_fallback_non_bool(tmp_path: Path) -> None:
    cfg = load_config()
    cfg["fields"]["allow_vibe_fallback"] = "false"
    p = tmp_path / "bad.yaml"
    p.write_text(json.dumps(cfg), encoding="utf-8")
    with pytest.raises(PPEConfigError, match="allow_vibe_fallback"):
        load_config(p)


def test_ppe_tag_keywords_are_mapper_allowed_tags() -> None:
    """Read-only contract test: PPE-owned tags must be mapper-allowed tags."""
    cfg = load_config()
    from app.onboarding.vibe_destination_mapping.tags import ALLOWED_TAG_SET

    ppe_tags = set(cfg["tag_keywords"].keys())
    unknown = sorted(ppe_tags - ALLOWED_TAG_SET)
    assert not unknown, f"PPE tag_keywords contain tags not allowed by mapper: {unknown}"


def test_ppe_area_ids_exist_in_mapper_area_definitions() -> None:
    """Read-only contract test: PPE-owned area IDs must exist in mapper area definitions."""
    cfg = load_config()
    area_defs_path = Path("app/onboarding/vibe_destination_mapping/data/area_definitions.json")
    data = json.loads(area_defs_path.read_text(encoding="utf-8"))
    mapper_area_ids = {a["area_id"] for a in data["areas"]}

    ppe_area_ids = {a["area_id"] for a in cfg["areas"]}
    missing = sorted(ppe_area_ids - mapper_area_ids)
    extra = sorted(mapper_area_ids - ppe_area_ids)

    assert not missing, f"PPE area ids not found in mapper area_definitions: {missing}"
    assert not extra, f"Mapper area ids missing from PPE config: {extra}"

