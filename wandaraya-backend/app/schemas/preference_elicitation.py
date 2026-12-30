"""API request/response schemas for PPE endpoints.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class CreateSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    group_id: str = Field(min_length=1)
    session_id: Optional[str] = Field(default=None, min_length=1)


class ChatMessageIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message_id: str = Field(min_length=1)
    member_id: str = Field(min_length=1)
    original_text: str = ""
    normalised_text: str = ""
    language: str = Field(default="unknown", min_length=1)


class AddMessagesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    messages: List[ChatMessageIn] = Field(min_length=1)
    reference_date: Optional[date] = None


class TriggerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reference_date: Optional[date] = None


class AnswerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    member_id: str = Field(min_length=1)
    message_id: str = Field(min_length=1)
    original_text: str = ""
    normalised_text: str = ""
    language: str = Field(default="unknown", min_length=1)
    reference_date: Optional[date] = None


class QuestionOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question_id: str
    field_name: str
    language: str
    text: str
    template_id: str


class FieldConflictOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field_name: str
    values_by_member: Dict[str, Any] = Field(default_factory=dict)
    chosen_value: Any = None
    resolution: str
    assumption: str


class ProfileResultOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profile: Optional[Dict[str, Any]] = None
    field_confidence: Dict[str, float] = Field(default_factory=dict)
    assumptions: List[str] = Field(default_factory=list)
    missing_fields: List[str] = Field(default_factory=list)
    conflicts: List[FieldConflictOut] = Field(default_factory=list)
    member_top_interests: Dict[str, List[str]] = Field(default_factory=dict)


class SessionSummaryOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    status: Literal["active", "complete"]
    complete: bool
    completion_reason: Optional[str] = None
    question_count: int
    questions_left: int
    pending_question: Optional[QuestionOut] = None
    missing_fields: List[str] = Field(default_factory=list)
    answered_fields: List[str] = Field(default_factory=list)
    skipped_fields: List[str] = Field(default_factory=list)
    dont_know_fields: List[str] = Field(default_factory=list)


class SessionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session: SessionSummaryOut
    question: Optional[QuestionOut] = None
    result: Optional[ProfileResultOut] = None


class MessageAcceptedResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    accepted_message_ids: List[str]
    message_count: int


class DeleteResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str
    deleted: bool
