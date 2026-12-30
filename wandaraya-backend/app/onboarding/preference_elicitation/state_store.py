"""Session state stores for PPE..
"""

from __future__ import annotations

import json
from copy import deepcopy
from typing import Any, Dict, Optional, Protocol

from .models import SessionState


class StateStore(Protocol):
    """Minimal session-state store interface."""

    def load(self, session_id: str) -> Optional[SessionState]:
        ...

    def save(self, session: SessionState) -> None:
        ...

    def delete(self, session_id: str) -> None:
        ...


def _session_to_json(session: SessionState) -> str:
    return json.dumps(session.model_dump(mode="json"), ensure_ascii=False)


def _session_from_json(payload: str) -> SessionState:
    data = json.loads(payload)
    if not isinstance(data, dict):
        raise ValueError("SessionState payload must be a JSON object")
    return SessionState.model_validate(data)


def purge_raw_messages(session: SessionState) -> SessionState:
    """Remove raw message text from a finished session, keeping extracted fields."""
    session.messages = []
    return session


def purge_evidence_snippets(session: SessionState) -> SessionState:
    """Remove stored evidence snippet text, keeping source/field/value metadata."""
    for state in session.field_states.values():
        state.evidence_snippet = None
    return session


class InMemoryStateStore:
    """Simple in-memory store (for tests/dev)."""

    def __init__(self) -> None:
        self._data: Dict[str, str] = {}

    def load(self, session_id: str) -> Optional[SessionState]:
        payload = self._data.get(session_id)
        if payload is None:
            return None
        return _session_from_json(payload)

    def save(self, session: SessionState) -> None:
        self._data[session.session_id] = _session_to_json(session)

    def delete(self, session_id: str) -> None:
        self._data.pop(session_id, None)

    def __len__(self) -> int:
        return len(self._data)


class RedisStateStore:
    """Redis-backed store. Client is injected or imported lazily.

    No connection is made at import time. Tests should pass a mock client.
    """

    def __init__(
        self,
        *,
        client: Any = None,
        key_prefix: str = "ppe:session:",
        ttl_seconds: int = 86400,
        redis_url: Optional[str] = None,
    ) -> None:
        self.key_prefix = key_prefix
        self.ttl_seconds = int(ttl_seconds)
        self._client = client
        self._redis_url = redis_url

    def _key(self, session_id: str) -> str:
        return f"{self.key_prefix}{session_id}"

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        # Lazy import: do not import redis unless this store is actually used.
        try:
            import redis  # type: ignore
        except Exception as exc:  # pragma: no cover - depends on environment
            raise RuntimeError(
                "Redis client is not available. Install redis-py or pass a client."
            ) from exc
        if not self._redis_url:
            raise RuntimeError("redis_url is required when no Redis client is provided")
        self._client = redis.Redis.from_url(self._redis_url, decode_responses=True)
        return self._client

    def load(self, session_id: str) -> Optional[SessionState]:
        client = self._get_client()
        payload = client.get(self._key(session_id))
        if payload is None:
            return None
        if isinstance(payload, bytes):
            payload = payload.decode("utf-8")
        return _session_from_json(str(payload))

    def save(self, session: SessionState) -> None:
        client = self._get_client()
        payload = _session_to_json(session)
        key = self._key(session.session_id)
        # Use TTL when configured.
        if self.ttl_seconds > 0:
            client.setex(key, self.ttl_seconds, payload)
        else:
            client.set(key, payload)

    def delete(self, session_id: str) -> None:
        client = self._get_client()
        client.delete(self._key(session_id))
