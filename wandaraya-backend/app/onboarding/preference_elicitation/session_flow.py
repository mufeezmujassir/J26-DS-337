"""Session flow for Progressive Preference Elicitation.
"""

from __future__ import annotations

import logging
import re
import time
from copy import deepcopy
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Optional, Sequence, Tuple

from app.onboarding.vibe_destination_mapping.models import PPEProfile
from app.onboarding.vibe_destination_mapping.ppe_adapter import PPEAdapter

from .adaptive_question import AdaptiveCounters, adapt_question_text
from .answer_handler import (
    DONT_KNOW_WORDS,
    NO_WORDS,
    SKIP_WORDS,
    TRIP_TYPE_VALUES,
    YES_WORDS,
    apply_answer,
)
from .gap_analysis import (
    CONTRADICTION_CHILDREN_GROUP,
    CONTRADICTION_KEYS,
    analyze_gaps,
)
from .llm_client import LLMClient, LLMClientError, LLMDeadlineExceededError
from .llm_extractor import (
    LLMExtractionResult,
    compute_messages_hash,
    extract_all,
    extract_llm_fields,
    merge_extraction,
)
from .models import (
    ChatMessage,
    ExtractedField,
    FieldConflict,
    FieldState,
    PPEBuildResult,
    Question,
    SessionState,
)
from .question_templates import choose_language, render_question
from .rule_extractor import RuleExtractionResult, extract_rules
from .state_store import StateStore, purge_evidence_snippets, purge_raw_messages

LOGGER = logging.getLogger(__name__)


@dataclass
class StepResult:
    session: SessionState
    question: Optional[Question] = None
    result: Optional[PPEBuildResult] = None
    complete: bool = False


def _has_value(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, (list, tuple, set, dict, str)):
        return len(value) > 0
    return True


_VIBE_PHRASES_MAX = 5

_GROUP_SIZE_EXPLICIT_RE = re.compile(r"\bgroup\s*size\b[^\d]{0,12}(\d{1,2})\b", re.IGNORECASE)
_GROUP_ALONE_PHRASES = ("just me", "only me", "just myself", "by myself", "alone")
_NO_CHILDREN_PHRASES = (
    "no children",
    "no child",
    "no kids",
    "no kid",
    "children no",
    "kids no",
    "without children",
    "without kids",
    "without child",
    "no lamai",
    "don't have children",
    "do not have children",
)
_YES_CHILDREN_PHRASES = (
    "with children",
    "with kids",
    "children coming",
    "kids coming",
    "children are coming",
    "kids are coming",
)
_TRIP_TYPE_SI_MAP = {
    "හනිමූන්": "honeymoon",
    "මිතුරන්": "friends",
    "පවුල": "family",
    "තනි": "solo",
}


def _as_phrase_list(value: Any) -> List[str]:
    """Normalise a vibe_phrases value (str or list) into valid phrase strings."""
    raw_items: List[Any]
    if isinstance(value, str):
        raw_items = [value]
    elif isinstance(value, (list, tuple)):
        raw_items = list(value)
    else:
        return []
    out: List[str] = []
    for item in raw_items:
        if not isinstance(item, str):
            continue
        cleaned = item.strip()
        if cleaned and 1 <= len(cleaned) <= 80:
            out.append(cleaned)
    return out


def _merge_phrase_lists(*values: Any, cap: int = _VIBE_PHRASES_MAX) -> List[str]:
    """Merge phrase values into a de-duplicated list capped at ``cap`` items."""
    merged: List[str] = []
    for value in values:
        for phrase in _as_phrase_list(value):
            if phrase not in merged:
                merged.append(phrase)
                if len(merged) >= cap:
                    return merged
    return merged


def _collect_vibe_phrases(state: Optional[FieldState]) -> List[str]:
    """Collect merged vibe_phrases from a FieldState without conflict semantics."""
    if state is None:
        return []
    member_lists = list(state.member_values.values()) if isinstance(state.member_values, dict) else []
    return _merge_phrase_lists(state.value, *member_lists)


def _norm_reply_text(text: str) -> str:
    return " ".join((text or "").strip().lower().split())


def _ascii_word_in(word: str, text_norm: str) -> bool:
    pattern = r"(?<![A-Za-z0-9_])" + re.escape(word) + r"(?![A-Za-z0-9_])"
    return re.search(pattern, text_norm, re.IGNORECASE) is not None


def _mark_bucket(session: SessionState, field_name: str, bucket: str) -> None:
    """Record answer/skip/dont_know bucket without re-asking (session_flow local)."""
    if field_name not in session.asked_fields:
        session.asked_fields.append(field_name)
    if bucket == "answered":
        if field_name not in session.answered_fields:
            session.answered_fields.append(field_name)
        session.skipped_fields = [f for f in session.skipped_fields if f != field_name]
        session.dont_know_fields = [f for f in session.dont_know_fields if f != field_name]
    elif bucket == "dont_know":
        if field_name not in session.dont_know_fields:
            session.dont_know_fields.append(field_name)
        session.answered_fields = [f for f in session.answered_fields if f != field_name]
        session.skipped_fields = [f for f in session.skipped_fields if f != field_name]
    else:
        if field_name not in session.skipped_fields:
            session.skipped_fields.append(field_name)
        session.answered_fields = [f for f in session.answered_fields if f != field_name]
        session.dont_know_fields = [f for f in session.dont_know_fields if f != field_name]


def _field_confidence_map(session: SessionState) -> Dict[str, float]:
    return {name: float(state.confidence) for name, state in session.field_states.items()}


def _raw_member_values(session: SessionState) -> Dict[str, Dict[str, Any]]:
    raw: Dict[str, Dict[str, Any]] = {}
    for field_name, state in session.field_states.items():
        for member_id, value in state.member_values.items():
            raw.setdefault(member_id, {})[field_name] = value
    return raw


def _conservative_conflict_value(field_name: str, values: List[Any]) -> Any:
    if field_name == "budget_per_person_per_day":
        nums = [float(v) for v in values if isinstance(v, (int, float))]
        return min(nums) if nums else values[0]
    if field_name in {"has_children", "has_elderly"}:
        return any(bool(v) for v in values)
    # deterministic fallback: first by string form
    return sorted(values, key=lambda v: str(v))[0]


def _collect_conflicts_for_build(session: SessionState) -> List[FieldConflict]:
    # vibe_phrases are merged across members and never reported as a conflict.
    conflicts: List[FieldConflict] = [c for c in session.conflicts if c.field_name != "vibe_phrases"]
    # also include field-level conflicts
    for name, state in session.field_states.items():
        if name == "vibe_phrases":
            continue
        if state.conflict is not None and all(c.field_name != name for c in conflicts):
            conflicts.append(state.conflict)
    return conflicts


def _resolve_for_profile(field_name: str, state: FieldState, assumptions: List[str]) -> Any:
    """Resolve a field to a conservative profile value."""
    if state.conflict is not None:
        vals = list(state.conflict.values_by_member.values())
        if vals:
            chosen = _conservative_conflict_value(field_name, vals)
            note = f"conflict on {field_name}: conservative value used"
            if note not in assumptions:
                assumptions.append(note)
            return chosen
    # also detect disagreement in member_values when no explicit conflict object
    values = list(state.member_values.values())
    if len(values) > 1:
        canon = {str(v) for v in values}
        if len(canon) > 1:
            chosen = _conservative_conflict_value(field_name, values)
            note = f"conflict on {field_name}: conservative value used"
            if note not in assumptions:
                assumptions.append(note)
            return chosen
    return state.value


def build_result(session: SessionState, config: Dict[str, Any]) -> PPEBuildResult:
    """Build final PPE result. Conservative, no guessing."""
    assumptions = list(session.assumptions)
    conflicts = _collect_conflicts_for_build(session)
    field_conf = _field_confidence_map(session)
    raw = _raw_member_values(session)

    # member top interests
    member_top_interests: Dict[str, List[str]] = {}
    mt_state = session.field_states.get("member_top_interests")
    if mt_state and isinstance(mt_state.member_values, dict):
        for member_id, tags in mt_state.member_values.items():
            if isinstance(tags, list):
                member_top_interests[member_id] = [t for t in tags if isinstance(t, str)]
    # also collect from individual interest_tag evidence in raw? not stored as field_state by name
    # member_top_interests are stored as field_state above when present.

    # required fields
    required = list((config.get("fields", {}) or {}).get("required", []))
    missing_fields: List[str] = []
    for name in required:
        st = session.field_states.get(name)
        if st is None or not _has_value(st.value):
            missing_fields.append(name)

    # determine trip_type
    trip_state = session.field_states.get("trip_type")
    trip_value = None
    if trip_state and _has_value(trip_state.value):
        trip_value = _resolve_for_profile("trip_type", trip_state, assumptions)

    if not trip_value:
        if "trip_type" not in missing_fields:
            missing_fields.append("trip_type")
        return PPEBuildResult(
            profile=None,
            field_confidence=field_conf,
            assumptions=assumptions,
            missing_fields=missing_fields,
            conflicts=conflicts,
            member_top_interests=member_top_interests,
            raw_member_values=raw,
        )

    # vibe
    vibe_state = session.field_states.get("vibe")
    vibe_value = None
    if vibe_state and _has_value(vibe_state.value):
        vibe_value = _resolve_for_profile("vibe", vibe_state, assumptions)

    allow_vibe_fallback = bool((config.get("fields", {}) or {}).get("allow_vibe_fallback", False))
    vibe_fallback_value = str((config.get("fields", {}) or {}).get("vibe_fallback_value", "mixed"))
    vibe_fallback_confidence = float((config.get("fields", {}) or {}).get("vibe_fallback_confidence", 0.2))

    profile_data: Dict[str, Any] = {
        "trip_type": trip_value,
        # vibe may be filled below
    }

    if vibe_value:
        profile_data["vibe"] = vibe_value
    elif allow_vibe_fallback:
        profile_data["vibe"] = vibe_fallback_value
        assumptions.append("vibe missing; fallback applied at session end")
        field_conf["vibe"] = min(field_conf.get("vibe", vibe_fallback_confidence), vibe_fallback_confidence)
        # also record a synthetic state? no, keep field_conf only
        if "vibe" not in missing_fields:
            # it's missing but fallback used; keep as missing? spec says "vibe falls back..." but profile must have vibe.
            # keep missing_fields indicating it was missing originally.
            missing_fields.append("vibe_missing_fallback_used")
    else:
        # vibe missing and no fallback: cannot satisfy required field
        if "vibe" not in missing_fields:
            missing_fields.append("vibe")
        # profile cannot be built without vibe (PPEProfile requires it)
        return PPEBuildResult(
            profile=None,
            field_confidence=field_conf,
            assumptions=assumptions,
            missing_fields=missing_fields,
            conflicts=conflicts,
            member_top_interests=member_top_interests,
            raw_member_values=raw,
        )

    # optional/known fields - only known fields go into profile
    def maybe_set(field_name: str, target: Optional[str] = None) -> None:
        key = target or field_name
        st = session.field_states.get(field_name)
        if st is None or not _has_value(st.value):
            return
        profile_data[key] = _resolve_for_profile(field_name, st, assumptions)

    # simple scalar fields
    for name in [
        "budget_per_person_per_day",
        "budget_currency",
        "budget_tier",
        "start_date",
        "end_date",
        "duration_days",
        "group_size",
        "has_children",
        "has_elderly",
        "departure_point",
    ]:
        maybe_set(name)

    # list fields
    for name in ["avoid_tags", "must_include_areas", "exclude_areas"]:
        st = session.field_states.get(name)
        if st is None or not _has_value(st.value):
            continue
        val = _resolve_for_profile(name, st, assumptions)
        if isinstance(val, list):
            profile_data[name] = val
        elif val is not None:
            profile_data[name] = [val]

    # vibe_phrases: de-duplicated union across members, cap 5, never a conflict
    vp_values = _collect_vibe_phrases(session.field_states.get("vibe_phrases"))
    if vp_values:
        profile_data["vibe_phrases"] = vp_values[:_VIBE_PHRASES_MAX]

    # interest_vector not produced by rules/llm in this module (only tags) - leave absent unless known
    iv = session.field_states.get("interest_vector")
    if iv and isinstance(iv.value, dict) and iv.value:
        profile_data["interest_vector"] = iv.value

    # member_top_interests
    if member_top_interests:
        profile_data["member_top_interests"] = member_top_interests

    # include field_confidence for known fields only
    known_conf = {k: float(v) for k, v in field_conf.items() if k in profile_data or k in {"vibe"}}
    if known_conf:
        profile_data["field_confidence"] = known_conf

    # avoid setting defaults that imply knowledge: only set has_children/has_elderly if known
    # PPEProfile has defaults; but spec says "Only fields the PPE actually knows go into the profile; unknown fields stay absent..."
    # So we must not pass unknown fields. Pydantic defaults will apply - that's model behavior.
    # To avoid guessing, we only include keys we know. Defaults in PPEProfile are harmless (has_children False default) but
    # spec says unknown fields stay absent and never guessed. We'll remove bools unless known.
    for bname in ["has_children", "has_elderly"]:
        st = session.field_states.get(bname)
        if st is None or not _has_value(st.value):
            profile_data.pop(bname, None)

    # group_size has default 1 in PPEProfile; only include if known
    gs = session.field_states.get("group_size")
    if gs is None or not _has_value(gs.value):
        profile_data.pop("group_size", None)

    # budget_currency has default USD in PPEProfile; only include if known
    bc = session.field_states.get("budget_currency")
    if bc is None or not _has_value(bc.value):
        profile_data.pop("budget_currency", None)

    # Validate/build via PPEProfile model (mapper contract). Do not guess.
    try:
        profile_obj = PPEProfile.model_validate(profile_data)
        profile = profile_obj.model_dump(mode="json")
    except Exception as exc:
        # If profile cannot be validated, return no profile and record missing/assumption.
        assumptions.append(f"profile_validation_failed:{type(exc).__name__}")
        return PPEBuildResult(
            profile=None,
            field_confidence=field_conf,
            assumptions=assumptions,
            missing_fields=missing_fields,
            conflicts=conflicts,
            member_top_interests=member_top_interests,
            raw_member_values=raw,
        )

    return PPEBuildResult(
        profile=profile,
        field_confidence=field_conf,
        assumptions=assumptions,
        missing_fields=missing_fields,
        conflicts=conflicts,
        member_top_interests=member_top_interests,
        raw_member_values=raw,
    )


class SessionFlow:
    """Owns PPE session progression."""

    def __init__(
        self,
        *,
        config: Dict[str, Any],
        store: StateStore,
        llm_client: Optional[LLMClient] = None,
    ) -> None:
        self.config = config
        self.store = store
        self.llm_client = llm_client
        # Phrasing counters only: calls, fallback reasons, and durations.
        self.adaptive_counters = AdaptiveCounters()
        # Extraction failure count only (no prompt or message text).
        self.llm_failure_count = 0
        # LLM call counters (counts only; no prompt or message text).
        self.llm_calls = 0
        self.llm_failures = 0
        self.llm_fallback_used = 0
        # LLM efficiency/safety counters (numbers only; never prompt or message text).
        self.llm_skipped_unchanged = 0
        self.llm_input_chars = 0
        self.llm_latency_ms = 0.0
        self.llm_latency_ms_last = 0.0
        self.llm_latency_ms_total = 0.0
        self.llm_deadline_exceeded = 0
        # session_id -> (messages_hash, last LLM result); never stores message text.
        self._llm_last_runs: Dict[str, Tuple[str, LLMExtractionResult]] = {}

    def llm_counters(self) -> Dict[str, Any]:
        """Return numbers-only LLM extraction counters for reporting."""
        last_ms = round(float(self.llm_latency_ms_last), 3)
        total_ms = round(float(self.llm_latency_ms_total), 3)
        return {
            "llm_calls": int(self.llm_calls),
            "llm_skipped_unchanged": int(self.llm_skipped_unchanged),
            "llm_input_chars": int(self.llm_input_chars),
            "llm_latency_ms": {"last": last_ms, "total": total_ms},
            "llm_latency_ms_last": last_ms,
            "llm_latency_ms_total": total_ms,
            "llm_deadline_exceeded": int(self.llm_deadline_exceeded),
        }

    @property
    def llm_active(self) -> bool:
        """True when an LLM client is configured and an LLM feature is enabled."""
        if self.llm_client is None:
            return False
        extraction_cfg = self.config.get("extraction", {}) if isinstance(self.config, dict) else {}
        questions_cfg = self.config.get("questions", {}) if isinstance(self.config, dict) else {}
        return bool(extraction_cfg.get("llm_enabled", False)) or bool(
            questions_cfg.get("adaptive_phrasing", False)
        )

    def _mode(self) -> str:
        return str((self.config.get("session", {}) or {}).get("extraction_mode", "passive"))

    def _purge_on_complete(self) -> bool:
        return bool((self.config.get("session", {}) or {}).get("purge_messages_on_complete", True))

    def _purge_evidence_on_complete(self) -> bool:
        return bool((self.config.get("session", {}) or {}).get("purge_evidence_on_complete", True))

    def _apply_completion_purge(self, session: SessionState) -> None:
        if self._purge_on_complete():
            purge_raw_messages(session)
        if self._purge_evidence_on_complete():
            purge_evidence_snippets(session)

    def _get_or_create(self, session_id: str) -> SessionState:
        session = self.store.load(session_id)
        if session is None:
            session = SessionState(session_id=session_id)
        return session

    def _save(self, session: SessionState) -> None:
        self.store.save(session)

    def _ensure_member_ids(self, session: SessionState, messages: Sequence[ChatMessage]) -> None:
        for msg in messages:
            if msg.member_id not in session.member_ids:
                session.member_ids.append(msg.member_id)

    def _merge_vibe_phrases_field(self, session: SessionState, field: ExtractedField) -> None:
        """Merge vibe_phrases across members into a de-duplicated list capped at 5.

        Never sets a conflict for vibe_phrases.
        """
        existing = session.field_states.get("vibe_phrases")
        incoming = _as_phrase_list(field.value)
        member_values: Dict[str, Any] = (
            dict(existing.member_values) if existing and isinstance(existing.member_values, dict) else {}
        )
        if field.member_id:
            member_values[field.member_id] = _merge_phrase_lists(
                member_values.get(field.member_id), incoming
            )

        if existing is None:
            merged_value = _merge_phrase_lists(incoming)
            status = "missing"
            if merged_value:
                status = "confident" if field.confidence >= 0.6 else "tentative"
            session.field_states["vibe_phrases"] = FieldState(
                field_name="vibe_phrases",
                value=merged_value,
                confidence=field.confidence if merged_value else 0.0,
                status=status,
                source_message_ids=[field.source_message_id] if field.source_message_id else [],
                extractor=field.extractor,
                source_extractors=[field.extractor] if field.extractor else [],
                evidence_snippet=field.evidence_snippet,
                evidence_source=field.evidence_source,
                member_values=member_values,
                conflict=None,
            )
        else:
            if field.source_message_id and field.source_message_id not in existing.source_message_ids:
                existing.source_message_ids.append(field.source_message_id)
            if field.extractor and field.extractor not in existing.source_extractors:
                existing.source_extractors.append(field.extractor)
            if field.extractor and not existing.extractor:
                existing.extractor = field.extractor
            merged_value = _merge_phrase_lists(existing.value, incoming)
            existing.value = merged_value
            existing.member_values = member_values
            existing.conflict = None
            if merged_value:
                existing.confidence = max(float(existing.confidence), float(field.confidence))
                existing.status = "confident" if existing.confidence >= 0.6 else "tentative"
            session.field_states["vibe_phrases"] = existing

        session.conflicts = [c for c in session.conflicts if c.field_name != "vibe_phrases"]

    def _normalize_vibe_phrases_state(
        self,
        session: SessionState,
        *,
        prior_phrases: Optional[List[str]] = None,
        prior_member_values: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Ensure stored vibe_phrases state is a de-duplicated list capped at 5, no conflict."""
        st = session.field_states.get("vibe_phrases")
        if st is None:
            return
        if prior_phrases or prior_member_values:
            combined_members: Dict[str, Any] = {}
            current_members = st.member_values if isinstance(st.member_values, dict) else {}
            for source in (prior_member_values or {}, current_members):
                for member_id, vals in source.items():
                    combined_members[member_id] = _merge_phrase_lists(
                        combined_members.get(member_id), vals
                    )
            st.member_values = combined_members
            st.value = _merge_phrase_lists(prior_phrases or [], st.value, *combined_members.values())
        st.value = _collect_vibe_phrases(st)
        st.conflict = None
        if st.status == "conflicted":
            st.status = "confident" if st.confidence >= 0.6 and st.value else ("tentative" if st.value else "missing")
        session.field_states["vibe_phrases"] = st
        session.conflicts = [c for c in session.conflicts if c.field_name != "vibe_phrases"]

    def _merge_field_state(self, session: SessionState, field: ExtractedField) -> None:
        """Merge a single extracted field into session state (non-answer source)."""
        if field.field_name == "vibe_phrases":
            self._merge_vibe_phrases_field(session, field)
            return

        existing = session.field_states.get(field.field_name)
        # Do not overwrite answer-provided values.
        if existing and (existing.extractor == "answer" or "answer" in existing.source_extractors):
            # still record member value
            if field.member_id:
                existing.member_values[field.member_id] = field.value
            session.field_states[field.field_name] = existing
            return

        if existing is None:
            session.field_states[field.field_name] = FieldState(
                field_name=field.field_name,
                value=field.value,
                confidence=field.confidence,
                status="confident" if field.confidence >= 0.6 else "tentative",
                source_message_ids=[field.source_message_id] if field.source_message_id else [],
                extractor=field.extractor,
                source_extractors=[field.extractor] if field.extractor else [],
                evidence_snippet=field.evidence_snippet,
                evidence_source=field.evidence_source,
                member_values={field.member_id: field.value} if field.member_id else {},
                conflict=None,
            )
            return

        # merge
        if field.source_message_id and field.source_message_id not in existing.source_message_ids:
            existing.source_message_ids.append(field.source_message_id)
        if field.extractor and field.extractor not in existing.source_extractors:
            existing.source_extractors.append(field.extractor)
        if field.member_id:
            existing.member_values[field.member_id] = field.value

        # conflict detection
        if _has_value(existing.value) and _has_value(field.value) and str(existing.value) != str(field.value):
            # record conflict
            values_by_member = dict(existing.member_values)
            chosen = _conservative_conflict_value(field.field_name, list(values_by_member.values()))
            conflict = FieldConflict(
                field_name=field.field_name,
                values_by_member=values_by_member,
                chosen_value=chosen,
                resolution="conservative",
                assumption=f"conflicting values for {field.field_name}; conservative value selected",
            )
            existing.conflict = conflict
            existing.value = chosen
            existing.status = "conflicted"
            existing.confidence = min(existing.confidence, field.confidence)
            # keep conflict in session.conflicts too
            session.conflicts = [c for c in session.conflicts if c.field_name != field.field_name] + [conflict]
        else:
            # same value or existing missing: prefer higher confidence
            if not _has_value(existing.value) or field.confidence > existing.confidence:
                existing.value = field.value
                existing.confidence = field.confidence
                existing.evidence_snippet = field.evidence_snippet
                existing.evidence_source = field.evidence_source
                existing.extractor = field.extractor
            existing.status = "confident" if existing.confidence >= 0.6 else "tentative"
        session.field_states[field.field_name] = existing

    def _apply_rule_result(self, session: SessionState, rule_result: RuleExtractionResult) -> None:
        for field in rule_result.fields:
            # skip internal/placeholder fields that are not PPE profile fields except member_top_interests
            if field.field_name == "interest_tag":
                continue
            if field.field_name == "mentioned_area":
                # do not promote plain mentions to must_include_areas
                continue
            # normalize list-valued fields by merging
            if field.field_name in {"must_include_areas", "exclude_areas", "avoid_tags"}:
                existing = session.field_states.get(field.field_name)
                if existing and (existing.extractor == "answer" or "answer" in existing.source_extractors):
                    continue
                values = list(existing.value) if existing and isinstance(existing.value, list) else []
                if isinstance(field.value, str) and field.value not in values:
                    values.append(field.value)
                elif isinstance(field.value, list):
                    for v in field.value:
                        if v not in values:
                            values.append(v)
                merged = ExtractedField(
                    field_name=field.field_name,
                    value=values,
                    confidence=field.confidence,
                    source_message_id=field.source_message_id,
                    evidence_snippet=field.evidence_snippet,
                    evidence_source=field.evidence_source,
                    extractor=field.extractor,
                    member_id=field.member_id,
                    note=field.note,
                )
                self._merge_field_state(session, merged)
                continue
            self._merge_field_state(session, field)

        # member_top_interests
        if rule_result.member_top_interests:
            existing = session.field_states.get("member_top_interests")
            if not (existing and (existing.extractor == "answer" or "answer" in existing.source_extractors)):
                merged_members: Dict[str, Any] = dict(existing.member_values) if existing else {}
                for member_id, tags in rule_result.member_top_interests.items():
                    cur = merged_members.get(member_id, [])
                    if not isinstance(cur, list):
                        cur = []
                    for t in tags:
                        if t not in cur:
                            cur.append(t)
                    merged_members[member_id] = cur
                union: List[str] = []
                for vals in merged_members.values():
                    if isinstance(vals, list):
                        for t in vals:
                            if t not in union:
                                union.append(t)
                st = FieldState(
                    field_name="member_top_interests",
                    value=union,
                    confidence=0.75,
                    status="confident" if union else "missing",
                    source_message_ids=list(existing.source_message_ids) if existing else [],
                    extractor="rule",
                    source_extractors=["rule"],
                    member_values=merged_members,
                    conflict=None,
                )
                session.field_states["member_top_interests"] = st

        for assumption in rule_result.assumptions:
            if assumption not in session.assumptions:
                session.assumptions.append(assumption)

    def _run_rules(self, session: SessionState, reference_date: date) -> None:
        rule_result = extract_rules(session.messages, self.config, reference_date=reference_date)
        self._apply_rule_result(session, rule_result)
        session.rules_extracted = True

    def _apply_llm_result(
        self,
        session: SessionState,
        reference_date: date,
        llm_result: LLMExtractionResult,
    ) -> None:
        """Merge a (fresh or cached) guarded LLM result into session state."""
        rule_result = extract_rules(session.messages, self.config, reference_date=reference_date)
        merged = merge_extraction(rule_result, llm_result, self.config)

        # Apply merged LLM-origin fuzzy fields only (rules already applied).
        for field in merged.fields:
            if field.extractor == "llm" and field.field_name != "vibe_phrases":
                self._merge_field_state(session, field)
        # vibe_phrases: merge every guarded LLM phrase item across members without
        # conflict semantics (merge_extraction keeps only one per field name).
        for field in llm_result.fields:
            if field.field_name == "vibe_phrases":
                self._merge_field_state(session, field)
        for conflict in merged.conflicts:
            if conflict.field_name == "vibe_phrases":
                continue
            # record but do not overwrite answer/rule states beyond merge logic
            session.conflicts = [c for c in session.conflicts if c.field_name != conflict.field_name] + [conflict]
            st = session.field_states.get(conflict.field_name)
            if st and not (st.extractor == "answer" or "answer" in st.source_extractors):
                st.conflict = conflict
                st.confidence = max(0.0, min(1.0, st.confidence))
                session.field_states[conflict.field_name] = st
        self._normalize_vibe_phrases_state(session)

    def _run_llm(self, session: SessionState, reference_date: date) -> None:
        if self.llm_client is None:
            # No LLM client configured; skip silently (no live call).
            session.llm_extracted = True
            return

        messages_hash = compute_messages_hash(session.messages)
        cached = self._llm_last_runs.get(session.session_id)
        if cached is not None and cached[0] == messages_hash:
            # Unchanged chat: reuse stored LLM result and make no call.
            self.llm_skipped_unchanged += 1
            self._apply_llm_result(session, reference_date, deepcopy(cached[1]))
            session.llm_extracted = True
            return
        if session.llm_extracted and cached is None:
            # Already extracted outside this flow instance (e.g. restored state).
            return

        # Run over configured recent window and input cap (llm_extractor selects).
        start = time.perf_counter()
        try:
            llm_result = extract_llm_fields(session.messages, self.config, self.llm_client)
        except LLMDeadlineExceededError:
            llm_result = LLMExtractionResult(deadline_exceeded=True, calls_made=1)
            calls_made = 1
        except LLMClientError as exc:
            self.llm_failure_count += 1
            model_name = getattr(self.llm_client, "last_model_used", None) or getattr(self.llm_client, "model_name", None)
            LOGGER.warning(
                "session llm extraction failed exception=%s error=%s model=%s; continuing rules-only",
                type(exc).__name__,
                str(exc),
                model_name,
            )
            llm_result = LLMExtractionResult(skipped=True, error_failed=True, failure_count=1, calls_made=1)
            calls_made = 1
        else:
            self.llm_failure_count += int(llm_result.failure_count or 0)
            calls_made = int(llm_result.calls_made or 0) or (0 if llm_result.skipped else 1)

        elapsed_ms = float(llm_result.latency_ms or 0.0)
        if elapsed_ms <= 0.0:
            elapsed_ms = (time.perf_counter() - start) * 1000.0

        # Update numbers-only counters.
        self.llm_calls += calls_made
        self.llm_input_chars = int(llm_result.input_chars or 0)
        self.llm_latency_ms = elapsed_ms
        self.llm_latency_ms_last = elapsed_ms
        self.llm_latency_ms_total += elapsed_ms
        if llm_result.deadline_exceeded:
            self.llm_deadline_exceeded += 1
        self.llm_failures = int(getattr(self.llm_client, "llm_failures", self.llm_failures) or 0)
        self.llm_fallback_used = int(getattr(self.llm_client, "llm_fallback_used", self.llm_fallback_used) or 0)

        # Store only the hash and result, never message or prompt text.
        if calls_made > 0:
            self._llm_last_runs[session.session_id] = (messages_hash, deepcopy(llm_result))

        self._apply_llm_result(session, reference_date, llm_result)
        session.llm_extracted = True

    def _finalize_if_needed(self, session: SessionState) -> Optional[PPEBuildResult]:
        if not session.complete:
            return None
        self._apply_completion_purge(session)
        result = build_result(session, self.config)
        self._save(session)
        return result

    def _complete(self, session: SessionState, reason: str) -> PPEBuildResult:
        session.complete = True
        session.completion_reason = reason
        self._apply_completion_purge(session)
        result = build_result(session, self.config)
        self._save(session)
        return result

    def _required_complete(self, session: SessionState, gaps: List[Any]) -> bool:
        required = list((self.config.get("fields", {}) or {}).get("required", []))
        threshold = float((self.config.get("fields", {}) or {}).get("confidence_threshold", 0.6))
        for name in required:
            st = session.field_states.get(name)
            if st is None or not _has_value(st.value) or float(st.confidence) < threshold:
                return False
            if any(g.field_name == name for g in gaps):
                return False
        return True

    def _next_step(self, session: SessionState) -> StepResult:
        gap = analyze_gaps(session, self.config)
        next_is_contradiction = (
            gap.next_question is not None
            and gap.next_question.field_name in CONTRADICTION_KEYS
        )

        # Stop when required fields are known and confirmed (unless a consistency
        # contradiction still needs its single clarifying question first).
        if not next_is_contradiction and self._required_complete(session, gap.gaps):
            result = self._complete(session, "required_fields_complete")
            return StepResult(session=session, question=None, result=result, complete=True)

        # Question limit reached -> stop.
        if gap.at_limit and gap.gaps:
            result = self._complete(session, "question_limit_reached")
            return StepResult(session=session, question=None, result=result, complete=True)

        if gap.next_question is not None:
            selection = gap.next_question
            language = choose_language(session.messages, self.config)
            q = render_question(
                field_name=selection.field_name,
                reason=selection.reason,
                language=language,
                confirm_value=selection.confirm_value,
                question_number=session.question_count + 1,
                session_id=session.session_id,
            )
            # Adaptive phrasing may only replace the text of this already-chosen
            # ask question. Field, template, id, order, and count are untouched.
            adapted = adapt_question_text(
                question=q,
                session=session,
                config=self.config,
                client=self.llm_client,
                counters=self.adaptive_counters,
                reason=selection.reason,
            )
            q.text = adapted.text
            q.is_paraphrased = adapted.used
            session.pending_question = q
            session.question_count += 1
            if q.field_name not in session.asked_fields:
                session.asked_fields.append(q.field_name)
            if q.question_id not in session.asked_question_ids:
                session.asked_question_ids.append(q.question_id)
            self._save(session)
            return StepResult(session=session, question=q, complete=False)

        # Nothing left to ask.
        result = self._complete(session, "nothing_left_to_ask")
        return StepResult(session=session, question=None, result=result, complete=True)

    def add_messages(
        self,
        session_id: str,
        messages: Sequence[ChatMessage],
        *,
        reference_date: Optional[date] = None,
    ) -> SessionState:
        """Store messages.

        Passive mode: runs rule extractor incrementally (no LLM, no questions).
        on_trigger mode: stores only.
        """
        session = self._get_or_create(session_id)
        if session.complete:
            return session
        for msg in messages:
            # avoid duplicates by message_id
            if not any(m.message_id == msg.message_id for m in session.messages):
                session.messages.append(msg)
        self._ensure_member_ids(session, messages)

        if self._mode() == "passive":
            # Run rules incrementally when a reference_date is available.
            # (Rules require reference_date; no datetime.now() is used.)
            if reference_date is not None:
                self._run_rules(session, reference_date)
            else:
                # Mark as not extracted so on_trigger will run rules.
                session.rules_extracted = False
        # on_trigger mode stores only.
        self._save(session)
        return session

    def on_trigger(self, session_id: str, *, reference_date: date) -> StepResult:
        """Run extraction (rules if needed + LLM once) and return first question or result."""
        session = self._get_or_create(session_id)
        if session.complete:
            result = build_result(session, self.config)
            return StepResult(session=session, question=None, result=result, complete=True)

        # Run rules if not already done (or run to ensure up-to-date)
        self._run_rules(session, reference_date)

        # Run LLM once over configured recent window
        self._run_llm(session, reference_date)

        return self._next_step(session)

    def _contradiction_answer_updates(
        self,
        session: SessionState,
        key: str,
        reply: ChatMessage,
        reference_date: date,
    ) -> Dict[str, Any]:
        """Parse a consistency clarification reply into target field updates."""
        text = reply.original_text or reply.normalised_text or ""
        n = _norm_reply_text(text)
        updates: Dict[str, Any] = {}

        group_size_val: Optional[int] = None
        m_gs = _GROUP_SIZE_EXPLICIT_RE.search(text)
        if m_gs:
            group_size_val = int(m_gs.group(1))
        elif n.isdigit():
            group_size_val = int(n)
        elif any(p in n for p in _GROUP_ALONE_PHRASES):
            group_size_val = 1
        else:
            rule_result = extract_rules([reply], self.config, reference_date=reference_date)
            for rf in rule_result.fields:
                if rf.field_name == "group_size" and isinstance(rf.value, int) and not isinstance(rf.value, bool):
                    group_size_val = int(rf.value)

        if group_size_val is not None and not (1 <= group_size_val <= 99):
            group_size_val = None

        trip_type_val: Optional[str] = None
        for candidate in sorted(TRIP_TYPE_VALUES):
            if _ascii_word_in(candidate, n):
                trip_type_val = candidate
                break
        if trip_type_val is None:
            for si_word, canonical in _TRIP_TYPE_SI_MAP.items():
                if si_word in n:
                    trip_type_val = canonical
                    break

        has_children_val: Optional[bool] = None
        if any(p in n for p in _NO_CHILDREN_PHRASES) or n in NO_WORDS:
            has_children_val = False
        elif key == CONTRADICTION_CHILDREN_GROUP and n in YES_WORDS:
            has_children_val = True
        elif any(p in n for p in _YES_CHILDREN_PHRASES):
            has_children_val = True

        if key == CONTRADICTION_CHILDREN_GROUP:
            if has_children_val is not None:
                updates["has_children"] = has_children_val
            if group_size_val is not None:
                updates["group_size"] = group_size_val
        else:
            if group_size_val is not None:
                updates["group_size"] = group_size_val
            if trip_type_val is not None:
                updates["trip_type"] = trip_type_val

        return updates

    def _set_contradiction_field_answer(
        self,
        session: SessionState,
        field_name: str,
        value: Any,
        reply: ChatMessage,
    ) -> None:
        """Store an explicit user correction for a profile field from a consistency reply."""
        q_cfg = self.config.get("questions", {}) if isinstance(self.config, dict) else {}
        try:
            conf = float(q_cfg.get("answer_confidence", 0.9))
        except (TypeError, ValueError):
            conf = 0.9
        conf = max(0.0, min(1.0, conf))
        existing = session.field_states.get(field_name)
        msg_ids = list(existing.source_message_ids) if existing else []
        if reply.message_id and reply.message_id not in msg_ids:
            msg_ids.append(reply.message_id)
        member_values = {reply.member_id: value} if reply.member_id else {}
        session.field_states[field_name] = FieldState(
            field_name=field_name,
            value=value,
            confidence=conf,
            status="confident",
            source_message_ids=msg_ids,
            extractor="answer",
            source_extractors=["answer"],
            evidence_snippet=None,
            evidence_source=None,
            member_values=member_values,
            conflict=None,
        )
        session.conflicts = [c for c in session.conflicts if c.field_name != field_name]

    def _answer_contradiction(self, session: SessionState, reply: ChatMessage, reference_date: date) -> None:
        """Apply a reply to a pending consistency question (never re-asked)."""
        pending = session.pending_question
        if pending is None:
            return
        key = pending.field_name
        text = reply.original_text or reply.normalised_text or ""
        n = _norm_reply_text(text)

        def _current_summary() -> str:
            trip_st = session.field_states.get("trip_type")
            gs_st = session.field_states.get("group_size")
            hc_st = session.field_states.get("has_children")
            return (
                f"trip_type={trip_st.value if trip_st else None}, "
                f"group_size={gs_st.value if gs_st else None}, "
                f"has_children={hc_st.value if hc_st else None}"
            )

        def _keep_values_note(reason: str) -> None:
            note = f"assumption: consistency check {reason} ({key}); keeping current values ({_current_summary()})"
            if note not in session.assumptions:
                session.assumptions.append(note)

        if n in SKIP_WORDS or not n:
            _keep_values_note("skipped")
            _mark_bucket(session, key, "skipped")
        elif n in DONT_KNOW_WORDS:
            _keep_values_note("dont_know")
            _mark_bucket(session, key, "dont_know")
        else:
            updates = self._contradiction_answer_updates(session, key, reply, reference_date)
            if updates:
                for field_name, value in updates.items():
                    self._set_contradiction_field_answer(session, field_name, value, reply)
                    _mark_bucket(session, field_name, "answered")
                _mark_bucket(session, key, "answered")
            else:
                _keep_values_note("answer_not_mapped")
                _mark_bucket(session, key, "skipped")

        session.pending_question = None
        session.clarification_attempts = 0
        if pending.question_id and pending.question_id not in session.answered_question_ids:
            session.answered_question_ids.append(pending.question_id)

    def answer(self, session_id: str, reply: ChatMessage, *, reference_date: date) -> StepResult:
        """Apply answer to pending question, then return next question or result."""
        session = self._get_or_create(session_id)
        if session.complete:
            result = build_result(session, self.config)
            return StepResult(session=session, question=None, result=result, complete=True)

        # store reply message in session messages? (it's a message) - but be mindful of purge later
        if not any(m.message_id == reply.message_id for m in session.messages):
            session.messages.append(reply)
        self._ensure_member_ids(session, [reply])

        pending = session.pending_question
        if pending is not None and pending.field_name in CONTRADICTION_KEYS:
            self._answer_contradiction(session, reply, reference_date)
            self._normalize_vibe_phrases_state(session)
            self._save(session)
            return self._next_step(session)

        prior_vp = session.field_states.get("vibe_phrases")
        prior_vp_phrases = _collect_vibe_phrases(prior_vp) if prior_vp is not None else []
        prior_vp_members = (
            dict(prior_vp.member_values)
            if prior_vp is not None and isinstance(prior_vp.member_values, dict)
            else {}
        )
        apply_answer(
            session,
            reply,
            self.config,
            reference_date=reference_date,
            llm_client=self.llm_client,
        )
        self._normalize_vibe_phrases_state(
            session,
            prior_phrases=prior_vp_phrases,
            prior_member_values=prior_vp_members,
        )
        self._save(session)
        return self._next_step(session)
