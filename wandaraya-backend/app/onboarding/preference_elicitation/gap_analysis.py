"""Pure gap analysis and question selection for PPE.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, List, Literal, Optional, Tuple

from .models import FieldState, SessionState

GapReason = Literal["missing", "low_confidence", "needs_confirmation", "conflict"]
QuestionKind = Literal["answer", "confirm", "conflict"]

# Cross-field consistency contradiction keys (used as template/field identifiers).
CONTRADICTION_SOLO_GROUP = "consistency_solo_group_size"
CONTRADICTION_GROUP_TRIP = "consistency_group_size_trip_type"
CONTRADICTION_CHILDREN_GROUP = "consistency_children_group_size"
CONTRADICTION_KEYS: Tuple[str, ...] = (
    CONTRADICTION_SOLO_GROUP,
    CONTRADICTION_GROUP_TRIP,
    CONTRADICTION_CHILDREN_GROUP,
)


@dataclass(frozen=True)
class GapItem:
    field_name: str
    reason: GapReason
    confirm_value: Any = None


@dataclass(frozen=True)
class QuestionSelection:
    field_name: str
    reason: GapReason
    kind: QuestionKind
    confirm_value: Any = None
    audience: Literal["group"] = "group"


@dataclass
class GapAnalysisResult:
    gaps: List[GapItem]
    next_question: Optional[QuestionSelection]
    missing_fields: List[str]
    unconfirmed_fields: List[str]
    conflict_fields: List[str]
    at_limit: bool

    def as_tuples(self) -> List[Tuple[str, GapReason]]:
        """Return the ordered (field, reason) list described by the contract."""
        return [(gap.field_name, gap.reason) for gap in self.gaps]


def _canon(value: Any) -> str:
    """Canonical string for value comparison (handles lists/dicts)."""
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False, default=str)
    except TypeError:
        return repr(value)


def _has_value(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, (list, tuple, set, dict, str)):
        return len(value) > 0
    return True


def _group_size_int(value: Any) -> Optional[int]:
    """Return group_size as an int when it is a known positive whole number."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.isdigit():
            return int(stripped)
    return None


def detect_contradictions(session: SessionState, config: Optional[Dict[str, Any]] = None) -> List[str]:
    """Detect cross-field contradictions on merged field values, in stable order.

    Rules:
    - trip_type == "solo" and group_size > 1
    - group_size == 1 and trip_type in {"friends", "family", "honeymoon"}
    - has_children is True and group_size == 1
    """
    if isinstance(config, dict):
        cc_cfg = config.get("consistency_checks")
        if isinstance(cc_cfg, dict) and cc_cfg.get("enabled") is False:
            return []

    trip_state = session.field_states.get("trip_type")
    trip_value = trip_state.value if trip_state is not None else None
    trip_norm = trip_value.strip().lower() if isinstance(trip_value, str) else None

    gs_state = session.field_states.get("group_size")
    group_size = _group_size_int(gs_state.value if gs_state is not None else None)

    hc_state = session.field_states.get("has_children")
    has_children = bool(hc_state is not None and hc_state.value is True)

    found: List[str] = []
    if trip_norm == "solo" and group_size is not None and group_size > 1:
        found.append(CONTRADICTION_SOLO_GROUP)
    if group_size == 1 and trip_norm in {"friends", "family", "honeymoon"}:
        found.append(CONTRADICTION_GROUP_TRIP)
    if has_children and group_size == 1:
        found.append(CONTRADICTION_CHILDREN_GROUP)
    return found


def _ordered_fields(config: Dict[str, Any]) -> List[str]:
    fields_cfg = config.get("fields", {}) if isinstance(config, dict) else {}
    required = list(fields_cfg.get("required", []))
    optional = list(fields_cfg.get("optional", []))
    priority = list(fields_cfg.get("question_priority", []))

    ordered: List[str] = []
    for name in [*priority, *required, *optional]:
        if name not in ordered:
            ordered.append(name)
    return ordered


def _source_extractors(state: FieldState) -> List[str]:
    extractors = list(state.source_extractors)
    if state.extractor and state.extractor not in extractors:
        extractors.append(state.extractor)
    return extractors


def _second_member_agrees(state: FieldState) -> bool:
    """True when at least two distinct members hold the chosen value."""
    target = _canon(state.value)
    agreeing = {
        member
        for member, value in state.member_values.items()
        if member and member != "llm" and _canon(value) == target
    }
    return len(agreeing) >= 2


def _needs_confirmation(field_name: str, state: FieldState, config: Dict[str, Any]) -> bool:
    confirm_cfg = config.get("confirm_fields", {}) if isinstance(config, dict) else {}
    always = set(confirm_cfg.get("always", []))
    llm_only_required = set(confirm_cfg.get("llm_only_required", []))
    extractors = _source_extractors(state)

    if state.extractor == "answer" or "answer" in extractors:
        return False

    if field_name in always:
        # Hard-filter fields always confirm unless answered directly by a question.
        return True

    if field_name in llm_only_required:
        if "rule" in extractors:
            return False
        if _second_member_agrees(state):
            return False
        return state.extractor == "llm" or "llm" in extractors

    return False


def _excluded_fields(session: SessionState) -> set[str]:
    """Fields that must never be asked again."""
    excluded = set(session.answered_fields)
    excluded.update(session.skipped_fields)
    excluded.update(session.dont_know_fields)
    if session.pending_question is not None:
        excluded.add(session.pending_question.field_name)
    return excluded


def _question_for_gap(gap: GapItem) -> QuestionSelection:
    if gap.reason == "needs_confirmation":
        kind: QuestionKind = "confirm"
    elif gap.reason == "conflict":
        kind = "conflict"
    else:
        kind = "answer"
    confirm_value = gap.confirm_value if kind in {"confirm", "conflict"} else None
    return QuestionSelection(
        field_name=gap.field_name,
        reason=gap.reason,
        kind=kind,
        confirm_value=confirm_value,
    )


def analyze_gaps(session: SessionState, config: Dict[str, Any]) -> GapAnalysisResult:
    """Compute ordered gaps and the next question selection.
    """
    fields_cfg = config.get("fields", {}) if isinstance(config, dict) else {}
    threshold = float(fields_cfg.get("confidence_threshold", 0.6))
    max_questions = int(fields_cfg.get("max_questions_per_session", 5))
    excluded = _excluded_fields(session)

    gaps: List[GapItem] = []
    # Consistency contradictions are checked after merging and asked once each
    # (never repeated once asked, answered, or skipped), ahead of regular gaps.
    for key in detect_contradictions(session, config):
        if key in excluded or key in session.asked_fields:
            continue
        gaps.append(GapItem(field_name=key, reason="conflict"))

    for field_name in _ordered_fields(config):
        if field_name in excluded:
            continue

        state = session.field_states.get(field_name)
        if state is None:
            gaps.append(GapItem(field_name=field_name, reason="missing"))
            continue

        if state.conflict is not None and field_name != "vibe_phrases":
            gaps.append(
                GapItem(field_name=field_name, reason="conflict", confirm_value=state.value)
            )
            continue

        if not _has_value(state.value):
            gaps.append(GapItem(field_name=field_name, reason="missing"))
            continue

        if state.confidence < threshold:
            gaps.append(
                GapItem(field_name=field_name, reason="low_confidence", confirm_value=state.value)
            )
            continue

        if _needs_confirmation(field_name, state, config):
            gaps.append(
                GapItem(
                    field_name=field_name,
                    reason="needs_confirmation",
                    confirm_value=state.value,
                )
            )

    at_limit = session.question_count >= max_questions
    can_ask = bool(gaps) and not at_limit and session.pending_question is None
    next_question = _question_for_gap(gaps[0]) if can_ask else None

    return GapAnalysisResult(
        gaps=gaps,
        next_question=next_question,
        missing_fields=[
            gap.field_name for gap in gaps if gap.reason in {"missing", "low_confidence"}
        ],
        unconfirmed_fields=[
            gap.field_name for gap in gaps if gap.reason == "needs_confirmation"
        ],
        conflict_fields=[gap.field_name for gap in gaps if gap.reason == "conflict"],
        at_limit=at_limit,
    )


def select_next_question(session: SessionState, config: Dict[str, Any]) -> Optional[QuestionSelection]:
    """Select the first ordered gap, unless the session cannot ask more."""
    return analyze_gaps(session, config).next_question
