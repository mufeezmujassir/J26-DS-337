"""Service layer for disruption detection API endpoints."""

from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, Optional

from app.replanning.disruption_detection.detector import DisruptionDetector, _slug
from app.replanning.disruption_detection.utils import utc_now
from app.schemas.disruption import (
    AffectedElement,
    DetectedBy,
    Disruption,
    DisruptionBatch,
    DisruptionReason,
)

LOGGER = logging.getLogger(__name__)

# Module-level singleton so monitor caches and dedup state persist across requests.
detector = DisruptionDetector()

# In-memory prompt store for maybe-complaint confirmations (I-6).
_pending_prompts: Dict[str, Disruption] = {}
_false_positive_count: int = 0


def _next_prompt_id() -> str:
    return f"prompt-{uuid.uuid4().hex[:10]}"


def check(trip_context: Dict[str, Any]) -> DisruptionBatch:
    """Run disruption detection for a trip context."""
    context = trip_context or {}
    disruptions = detector.detect(context)
    for disruption in disruptions:
        if disruption.prompt_id and disruption.requires_confirmation:
            store_pending_prompt(disruption, prompt_id=disruption.prompt_id)
    return DisruptionBatch(disruptions=disruptions, detected_at=utc_now())


def report(
    category_chip: Optional[str] = None,
    text: str = "",
    trip_context: Optional[Dict[str, Any]] = None,
    user_id: Optional[str] = None,
) -> Disruption:
    """Create a high-confidence disruption from an explicit user report."""
    context = trip_context or {}
    itinerary = context.get("itinerary") or {}
    place = context.get("place") or {}

    complaint_signal = detector.complaint_detector.monitor(
        text,
        explicit=True,
        category_hint=category_chip,
    )

    affected_element = AffectedElement(
        activity_name=itinerary.get("activity_name", ""),
        time_slot=itinerary.get("time_slot", ""),
        day=itinerary.get("day", ""),
        location=itinerary.get("location", "") or place.get("name", ""),
    )

    category = category_chip or complaint_signal.get("category") or "user_report"
    if category not in {"weather", "attraction", "transport", "user_report"}:
        # Keep schema-compatible category while preserving intent in reason.
        category = "user_report"

    short_text = (text or "User reported issue").strip()
    short = short_text[:60] if short_text else "User reported issue"

    disruption = Disruption(
        disruption_id=(
            f"user-report-{_slug(affected_element.activity_name)}-{_slug(affected_element.day)}-{uuid.uuid4().hex[:6]}"
        ),
        source="user_report",
        category=category,
        severity="step",
        affected_element=affected_element,
        reason=DisruptionReason(
            short=short or "User reported issue",
            description=short_text or "User reported a disruption.",
            details=(
                f"explicit_report category_chip={category_chip!r} "
                f"user_id={user_id!r} complaint_score={complaint_signal.get('complaint_score', 0.0):.2f}"
            ),
        ),
        confidence=max(0.9, float(complaint_signal.get("complaint_score", 0.0) or 0.0)),
        requires_confirmation=False,
        detected_at=utc_now(),
        detected_by=DetectedBy(
            rules=["user_report"],
            ml_classifier=False,
            ml_severity="none",
        ),
    )

    LOGGER.info(
        "Explicit disruption report recorded: id=%s category=%s user_id=%s",
        disruption.disruption_id,
        disruption.category,
        user_id,
    )
    return disruption


def store_pending_prompt(disruption: Disruption, prompt_id: Optional[str] = None) -> str:
    """Store a maybe-disruption and return its prompt_id."""
    resolved_prompt_id = prompt_id or _next_prompt_id()
    _pending_prompts[resolved_prompt_id] = disruption
    return resolved_prompt_id


def get_pending_prompt(prompt_id: str) -> Optional[Disruption]:
    """Return a pending prompt disruption, if any."""
    return _pending_prompts.get(prompt_id)


def confirm(prompt_id: str, answer: str) -> Dict[str, Any]:
    """Resolve a pending maybe-complaint prompt."""
    global _false_positive_count

    disruption = _pending_prompts.pop(prompt_id, None)
    if disruption is None:
        return {"accepted": False, "error": "unknown_prompt_id"}

    if answer == "yes":
        accepted = disruption.model_copy(
            update={"requires_confirmation": False, "confidence": max(disruption.confidence, 0.9)}
        )
        return {"accepted": True, "disruption": accepted}

    _false_positive_count += 1
    LOGGER.info(
        "Disruption prompt rejected: prompt_id=%s false_positive_count=%d",
        prompt_id,
        _false_positive_count,
    )
    return {"accepted": False}


def false_positive_count() -> int:
    """Return the in-memory false-positive counter."""
    return _false_positive_count


def reset_state_for_tests() -> None:
    """Clear in-memory prompt/counter state (test helper)."""
    global _false_positive_count
    _pending_prompts.clear()
    _false_positive_count = 0
