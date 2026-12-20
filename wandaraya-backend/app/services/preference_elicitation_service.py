"""Thin PPE service layer for API endpoints.
"""

from __future__ import annotations

import logging
from datetime import date
from threading import Lock
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.onboarding.preference_elicitation.config import PPEConfigError, load_config
from app.onboarding.preference_elicitation.factory import build_session_flow
from app.onboarding.preference_elicitation.models import ChatMessage, SessionState
from app.onboarding.preference_elicitation.session_flow import SessionFlow, StepResult, build_result

LOGGER = logging.getLogger(__name__)


class PPESessionNotFoundError(KeyError):
    """Raised when a PPE session id does not exist."""


class PPEServiceError(ValueError):
    """Raised for safe service-level PPE errors."""


def _default_reference_date(reference_date: Optional[date]) -> date:
    # Runtime default only; callers/tests can pass an explicit date.
    return reference_date if reference_date is not None else date.today()


def _questions_left(session: SessionState, config: Dict[str, Any]) -> int:
    fields_cfg = config.get("fields", {}) if isinstance(config, dict) else {}
    max_questions = fields_cfg.get("max_questions_per_session", 0)
    if not isinstance(max_questions, int) or isinstance(max_questions, bool) or max_questions < 0:
        max_questions = 0
    return max(0, max_questions - int(session.question_count))


class PPEService:
    """Small adapter around a cached SessionFlow instance."""

    def __init__(
        self,
        *,
        config: Optional[Dict[str, Any]] = None,
        flow: Optional[SessionFlow] = None,
    ) -> None:
        self.config = config or load_config()
        self._flow = flow
        self._lock = Lock()

    @property
    def flow(self) -> SessionFlow:
        if self._flow is None:
            with self._lock:
                if self._flow is None:
                    # Built once per service/app; no test double is constructed here.
                    self._flow = build_session_flow(self.config)
        return self._flow

    def _load_existing(self, session_id: str) -> SessionState:
        session = self.flow.store.load(session_id)
        if session is None:
            raise PPESessionNotFoundError(session_id)
        return session

    def create_session(self, *, group_id: str, session_id: Optional[str] = None) -> SessionState:
        resolved_id = session_id or f"ppe-{group_id}-{uuid4().hex}"
        existing = self.flow.store.load(resolved_id)
        if existing is not None:
            return existing
        session = SessionState(session_id=resolved_id)
        if group_id not in session.member_ids:
            # Store group id as a neutral member marker? No - member_ids mean members.
            # Keep session creation minimal; group id is tracked by caller/session id.
            pass
        self.flow.store.save(session)
        LOGGER.info("ppe session created session_id=%s", resolved_id)
        return session

    def add_messages(
        self,
        session_id: str,
        messages: List[ChatMessage],
        *,
        reference_date: Optional[date] = None,
    ) -> SessionState:
        self._load_existing(session_id)
        return self.flow.add_messages(session_id, messages, reference_date=reference_date)

    def trigger(
        self,
        session_id: str,
        *,
        reference_date: Optional[date] = None,
    ) -> StepResult:
        self._load_existing(session_id)
        return self.flow.on_trigger(
            session_id,
            reference_date=_default_reference_date(reference_date),
        )

    def answer(
        self,
        session_id: str,
        reply: ChatMessage,
        *,
        reference_date: Optional[date] = None,
    ) -> StepResult:
        self._load_existing(session_id)
        return self.flow.answer(
            session_id,
            reply,
            reference_date=_default_reference_date(reference_date),
        )

    def get_session(self, session_id: str) -> SessionState:
        return self._load_existing(session_id)

    def delete_session(self, session_id: str) -> None:
        self._load_existing(session_id)
        # Remove persisted session data. Raw messages/evidence are inside the
        # session payload, so deleting the record purges them.
        self.flow.store.delete(session_id)
        LOGGER.info("ppe session deleted session_id=%s", session_id)

    def questions_left(self, session: SessionState) -> int:
        return _questions_left(session, self.config)

    def build_summary_result(self, session: SessionState):
        if session.complete:
            return build_result(session, self.config)
        return None
