"""Thin PPE API router.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.preference_elicitation import (
    AddMessagesRequest,
    AnswerRequest,
    CreateSessionRequest,
    DeleteResponse,
    FieldConflictOut,
    MessageAcceptedResponse,
    ProfileResultOut,
    QuestionOut,
    SessionResponse,
    SessionSummaryOut,
    TriggerRequest,
)
from app.onboarding.preference_elicitation.config import PPEConfigError
from app.onboarding.preference_elicitation.llm_client import LLMClientError
from app.onboarding.preference_elicitation.models import ChatMessage, SessionState
from app.services.preference_elicitation_service import PPEService, PPESessionNotFoundError
from app.onboarding.preference_elicitation.session_flow import StepResult

LOGGER = logging.getLogger(__name__)

router = APIRouter(prefix="/ppe", tags=["PPE"])

_service: Optional[PPEService] = None


def get_ppe_service() -> PPEService:
    """Return the cached PPE service (built once per app)."""
    global _service
    if _service is None:
        try:
            _service = PPEService()
        except Exception as exc:
            _log_safe_503(exc, fallback_step="config load")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="PPE service unavailable",
            ) from exc
    return _service


def _question_out(question: Any) -> Optional[QuestionOut]:
    if question is None:
        return None
    return QuestionOut(
        question_id=question.question_id,
        field_name=question.field_name,
        language=question.language,
        text=question.text,
        template_id=question.template_id,
    )


def _result_out(result: Any) -> Optional[ProfileResultOut]:
    if result is None:
        return None
    return ProfileResultOut(
        profile=result.profile,
        field_confidence=dict(result.field_confidence),
        assumptions=list(result.assumptions),
        missing_fields=list(result.missing_fields),
        conflicts=[
            FieldConflictOut(
                field_name=c.field_name,
                values_by_member=dict(c.values_by_member),
                chosen_value=c.chosen_value,
                resolution=c.resolution,
                assumption=c.assumption,
            )
            for c in result.conflicts
        ],
        member_top_interests={
            k: list(v) for k, v in result.member_top_interests.items()
        },
    )


def _summary_out(session: SessionState, service: PPEService) -> SessionSummaryOut:
    result = service.build_summary_result(session)
    missing = list(result.missing_fields) if result is not None else []
    return SessionSummaryOut(
        session_id=session.session_id,
        status="complete" if session.complete else "active",
        complete=session.complete,
        completion_reason=session.completion_reason,
        question_count=session.question_count,
        questions_left=service.questions_left(session),
        pending_question=_question_out(session.pending_question),
        missing_fields=missing,
        answered_fields=list(session.answered_fields),
        skipped_fields=list(session.skipped_fields),
        dont_know_fields=list(session.dont_know_fields),
    )


def _session_response(session: SessionState, service: PPEService, *, step: Optional[StepResult] = None) -> SessionResponse:
    result = step.result if step is not None else service.build_summary_result(session)
    question = step.question if step is not None else session.pending_question
    return SessionResponse(
        session=_summary_out(session, service),
        question=_question_out(question),
        result=_result_out(result),
    )


def _log_safe_503(exc: Exception, *, fallback_step: str = "ppe request") -> None:
    """Log one safe line for a 503: step, exception class and message only."""
    LOGGER.error(
        "ppe 503 step=%s exception=%s message=%s",
        getattr(exc, "ppe_step", fallback_step),
        type(exc).__name__,
        str(exc),
    )


def _http_error(exc: Exception) -> HTTPException:
    if isinstance(exc, PPESessionNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    if isinstance(exc, (PPEConfigError, LLMClientError, PPESessionNotFoundError)):
        _log_safe_503(exc)
        return HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="PPE service unavailable")
    if isinstance(exc, ValueError):
        return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid PPE request")
    LOGGER.exception("ppe request failed")
    return HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="PPE request failed")


@router.post("/sessions", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    payload: CreateSessionRequest,
    service: PPEService = Depends(get_ppe_service),
) -> SessionResponse:
    try:
        session = service.create_session(group_id=payload.group_id, session_id=payload.session_id)
        return _session_response(session, service)
    except Exception as exc:
        raise _http_error(exc) from exc


@router.post("/sessions/{session_id}/messages", response_model=MessageAcceptedResponse)
def add_messages(
    session_id: str,
    payload: AddMessagesRequest,
    service: PPEService = Depends(get_ppe_service),
) -> MessageAcceptedResponse:
    try:
        messages = [ChatMessage.model_validate(m.model_dump()) for m in payload.messages]
        session = service.add_messages(session_id, messages, reference_date=payload.reference_date)
        return MessageAcceptedResponse(
            session_id=session.session_id,
            accepted_message_ids=[m.message_id for m in payload.messages],
            message_count=len(session.messages),
        )
    except PPESessionNotFoundError as exc:
        raise _http_error(exc) from exc
    except Exception as exc:
        raise _http_error(exc) from exc


@router.post("/sessions/{session_id}/trigger", response_model=SessionResponse)
def trigger_session(
    session_id: str,
    payload: TriggerRequest = TriggerRequest(),
    service: PPEService = Depends(get_ppe_service),
) -> SessionResponse:
    try:
        step = service.trigger(session_id, reference_date=payload.reference_date)
        return _session_response(step.session, service, step=step)
    except PPESessionNotFoundError as exc:
        raise _http_error(exc) from exc
    except Exception as exc:
        raise _http_error(exc) from exc


@router.post("/sessions/{session_id}/answers", response_model=SessionResponse)
def answer_question(
    session_id: str,
    payload: AnswerRequest,
    service: PPEService = Depends(get_ppe_service),
) -> SessionResponse:
    try:
        reply = ChatMessage(
            message_id=payload.message_id,
            member_id=payload.member_id,
            original_text=payload.original_text,
            normalised_text=payload.normalised_text,
            language=payload.language,
        )
        step = service.answer(session_id, reply, reference_date=payload.reference_date)
        return _session_response(step.session, service, step=step)
    except PPESessionNotFoundError as exc:
        raise _http_error(exc) from exc
    except Exception as exc:
        raise _http_error(exc) from exc


@router.get("/sessions/{session_id}", response_model=SessionResponse)
def get_session(
    session_id: str,
    service: PPEService = Depends(get_ppe_service),
) -> SessionResponse:
    try:
        session = service.get_session(session_id)
        return _session_response(session, service)
    except PPESessionNotFoundError as exc:
        raise _http_error(exc) from exc
    except Exception as exc:
        raise _http_error(exc) from exc


@router.delete("/sessions/{session_id}", response_model=DeleteResponse)
def delete_session(
    session_id: str,
    service: PPEService = Depends(get_ppe_service),
) -> DeleteResponse:
    try:
        service.delete_session(session_id)
        return DeleteResponse(session_id=session_id, deleted=True)
    except PPESessionNotFoundError as exc:
        raise _http_error(exc) from exc
    except Exception as exc:
        raise _http_error(exc) from exc
