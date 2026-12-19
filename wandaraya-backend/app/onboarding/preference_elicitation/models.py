"""Pydantic models for the Progressive Preference Elicitation (PPE) module.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TextSource = Literal["original", "normalised"]
ExtractorName = Literal["rule", "llm", "answer", "fallback", "system"]
QuestionLanguage = Literal["en", "si", "mixed"]
FieldStatus = Literal["missing", "tentative", "confident", "conflicted"]


def utc_now() -> datetime:
    """Return current UTC time (deterministic wrapper point for tests)."""
    return datetime.now(timezone.utc)


class ChatMessage(BaseModel):
    """Input chat message contract.
    """

    model_config = ConfigDict(extra="forbid")

    message_id: str = Field(min_length=1)
    member_id: str = Field(min_length=1)
    original_text: str = ""
    normalised_text: str = ""
    language: str = Field(default="unknown", min_length=1)
    timestamp: Optional[datetime] = None

    @model_validator(mode="after")
    def validate_has_text(self) -> "ChatMessage":
        """Require at least one text form so extraction has something to read."""
        if not self.original_text and not self.normalised_text:
            raise ValueError("ChatMessage must have original_text or normalised_text")
        return self


class ExtractedField(BaseModel):
    """A single extracted field value with provenance."""

    model_config = ConfigDict(extra="forbid")

    field_name: str = Field(min_length=1)
    value: Any = None
    confidence: float = Field(ge=0.0, le=1.0)
    source_message_id: Optional[str] = None
    evidence_snippet: Optional[str] = None
    evidence_source: Optional[TextSource] = None
    extractor: ExtractorName
    member_id: Optional[str] = None
    note: Optional[str] = None

    @model_validator(mode="after")
    def validate_evidence_source_pair(self) -> "ExtractedField":
        """Keep evidence snippet/source consistent."""
        if self.evidence_snippet and self.evidence_source is None:
            raise ValueError("evidence_source is required when evidence_snippet is present")
        if self.evidence_source and not self.evidence_snippet:
            raise ValueError("evidence_snippet is required when evidence_source is present")
        return self


class FieldConflict(BaseModel):
    """Recorded disagreement for a field across members or extractors."""

    model_config = ConfigDict(extra="forbid")

    field_name: str = Field(min_length=1)
    values_by_member: Dict[str, Any] = Field(default_factory=dict)
    chosen_value: Any = None
    resolution: str = Field(min_length=1)
    assumption: str = Field(min_length=1)


class FieldState(BaseModel):
    """Current merged state for one PPE field."""

    model_config = ConfigDict(extra="forbid")

    field_name: str = Field(min_length=1)
    value: Any = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    status: FieldStatus = "missing"
    source_message_ids: List[str] = Field(default_factory=list)
    extractor: Optional[ExtractorName] = None
    source_extractors: List[ExtractorName] = Field(default_factory=list)
    evidence_snippet: Optional[str] = None
    evidence_source: Optional[TextSource] = None
    member_values: Dict[str, Any] = Field(default_factory=dict)
    conflict: Optional[FieldConflict] = None


class Question(BaseModel):
    """A clarification question to ask the group."""

    model_config = ConfigDict(extra="forbid")

    question_id: str = Field(min_length=1)
    field_name: str = Field(min_length=1)
    language: QuestionLanguage = "en"
    text: str = Field(min_length=1)
    template_id: str = Field(min_length=1)
    is_paraphrased: bool = False


class QuestionAnswer(BaseModel):
    """A user's answer to a question."""

    model_config = ConfigDict(extra="forbid")

    question_id: str = Field(min_length=1)
    field_name: str = Field(min_length=1)
    member_id: str = Field(min_length=1)
    raw_text: str = ""
    kind: Literal["answer", "skip", "dont_know"] = "answer"


class SessionState(BaseModel):
    """Serializable PPE session state."""

    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    messages: List[ChatMessage] = Field(default_factory=list)
    member_ids: List[str] = Field(default_factory=list)
    field_states: Dict[str, FieldState] = Field(default_factory=dict)
    conflicts: List[FieldConflict] = Field(default_factory=list)
    assumptions: List[str] = Field(default_factory=list)
    asked_question_ids: List[str] = Field(default_factory=list)
    asked_fields: List[str] = Field(default_factory=list)
    answered_question_ids: List[str] = Field(default_factory=list)
    answered_fields: List[str] = Field(default_factory=list)
    skipped_fields: List[str] = Field(default_factory=list)
    dont_know_fields: List[str] = Field(default_factory=list)
    pending_question: Optional[Question] = None
    clarification_attempts: int = Field(default=0, ge=0)
    question_count: int = Field(default=0, ge=0)
    no_confirm_retry_used: List[str] = Field(default_factory=list)
    rules_extracted: bool = False
    llm_extracted: bool = False
    complete: bool = False
    completion_reason: Optional[str] = None

    @field_validator(
        "member_ids",
        "asked_question_ids",
        "asked_fields",
        "answered_question_ids",
        "answered_fields",
        "skipped_fields",
        "dont_know_fields",
        "no_confirm_retry_used",
    )
    @classmethod
    def validate_string_items(cls, value: List[str]) -> List[str]:
        """Reject empty identifiers."""
        for item in value:
            if not isinstance(item, str) or not item.strip():
                raise ValueError("list items must be non-empty strings")
        return value


class PPEBuildResult(BaseModel):
    """Result of building the final PPE output.
    """

    model_config = ConfigDict(extra="forbid")

    profile: Optional[Dict[str, Any]] = None
    field_confidence: Dict[str, float] = Field(default_factory=dict)
    assumptions: List[str] = Field(default_factory=list)
    missing_fields: List[str] = Field(default_factory=list)
    conflicts: List[FieldConflict] = Field(default_factory=list)
    member_top_interests: Dict[str, List[str]] = Field(default_factory=dict)
    raw_member_values: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
