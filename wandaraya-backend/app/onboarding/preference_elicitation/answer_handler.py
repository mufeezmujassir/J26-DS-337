"""Answer handling for PPE question replies.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from app.onboarding.vibe_destination_mapping.tags import ALLOWED_TAG_SET

from .adaptive_question import adaptive_enabled
from .llm_client import LLMClient
from .llm_extractor import LLMExtractionResult, LLM_OUTPUT_FIELDS, extract_llm_fields
from .models import ChatMessage, ExtractedField, FieldState, Question, SessionState
from .rule_extractor import extract_rules

SKIP_WORDS = {"skip", "pass", "next"}
DONT_KNOW_WORDS = {
    "don't know", "dont know", "not sure", "no idea", "unknown", "na", "n/a",
    "idk", "dunno",
    # Sinhala/Singlish drafts, needs native review
    "dan ne", "dan na", "danne na", "danne ne", "නොදනිමි", "දන්නෙ නෑ",
}
YES_WORDS = {
    "yes", "y", "yeah", "yep", "sure", "ok", "okay", "correct", "right", "confirm",
    # Sinhala/Singlish drafts, needs native review
    "ow", "ovu", "owu", "hari", "ඔව්", "හරි",
}
NO_WORDS = {
    "no", "n", "nope", "nah", "wrong", "not really",
    # Sinhala/Singlish drafts, needs native review
    "na", "naha", "ne", "නැහැ", "නෑ", "එපා",
}

TRIP_TYPE_VALUES = {"honeymoon", "friends", "family", "solo", "cultural", "pilgrimage"}
VIBE_VALUES = {"relaxed", "active", "adventurous", "mixed", "cultural"}
BUDGET_TIER_VALUES = {"budget", "mid", "luxury", "unknown"}


@dataclass
class AnswerResult:
    session: SessionState
    handled: bool
    action: str  # answered|skipped|dont_know|clarify|rejected
    clarification_question: Optional[Question] = None


def _norm(text: str) -> str:
    return " ".join((text or "").strip().lower().split())


def _is_yes(text: str) -> bool:
    n = _norm(text)
    return n in YES_WORDS


def _is_no(text: str) -> bool:
    n = _norm(text)
    return n in NO_WORDS


def _is_skip(text: str) -> bool:
    return _norm(text) in SKIP_WORDS


def _is_dont_know(text: str) -> bool:
    n = _norm(text)
    return n in DONT_KNOW_WORDS


def _answer_confidence(config: Dict[str, Any]) -> float:
    q = config.get("questions", {}) if isinstance(config, dict) else {}
    try:
        return float(q.get("answer_confidence", 0.9))
    except (TypeError, ValueError):
        return 0.9


def _mark_status(session: SessionState, field_name: str, bucket: str) -> None:
    # never ask again
    for name in ("answered_fields", "skipped_fields", "dont_know_fields", "asked_fields"):
        lst = getattr(session, name)
        if field_name not in lst:
            # only add to asked_fields always; others based on bucket
            pass
    if field_name not in session.asked_fields:
        session.asked_fields.append(field_name)
    if bucket == "answered" and field_name not in session.answered_fields:
        session.answered_fields.append(field_name)
    if bucket == "skipped" and field_name not in session.skipped_fields:
        session.skipped_fields.append(field_name)
    if bucket == "dont_know" and field_name not in session.dont_know_fields:
        session.dont_know_fields.append(field_name)
    # remove from other buckets if changed
    if bucket == "answered":
        session.skipped_fields = [f for f in session.skipped_fields if f != field_name]
        session.dont_know_fields = [f for f in session.dont_know_fields if f != field_name]


def _clear_pending(session: SessionState) -> None:
    session.pending_question = None
    session.clarification_attempts = 0


def _set_field_state(
    session: SessionState,
    *,
    field_name: str,
    value: Any,
    confidence: float,
    source_message_id: Optional[str],
    evidence_snippet: Optional[str],
    evidence_source: Optional[str],
    extractor: str,
    member_id: Optional[str],
    note: Optional[str] = None,
    replace: bool = True,
) -> None:
    existing = session.field_states.get(field_name)
    member_values = dict(existing.member_values) if existing else {}
    if member_id is not None:
        member_values[member_id] = value
    state = FieldState(
        field_name=field_name,
        value=value,
        confidence=confidence,
        status="confident",
        source_message_ids=[source_message_id] if source_message_id else (existing.source_message_ids if existing else []),
        extractor=extractor,  # type: ignore[arg-type]
        source_extractors=[extractor],
        evidence_snippet=evidence_snippet,
        evidence_source=evidence_source,  # type: ignore[arg-type]
        member_values=member_values,
        conflict=None,
    )
    # preserve note? FieldState has no note field; keep in assumption/log not needed
    session.field_states[field_name] = state
    if note:
        # store as assumption text without raw chat
        msg = f"field={field_name}: {note}"
        if msg not in session.assumptions:
            session.assumptions.append(msg)


def _remove_field_value(session: SessionState, field_name: str, *, note: str) -> None:
    session.field_states.pop(field_name, None)
    if note and note not in session.assumptions:
        session.assumptions.append(note)


def _direct_categorical_answer(field_name: str, text: str) -> Optional[Any]:
    n = _norm(text)
    # allow "trip type is family" style simple extraction
    if field_name == "trip_type":
        for v in TRIP_TYPE_VALUES:
            if n == v or f" {v} " in f" {n} ":
                return v
    if field_name == "vibe":
        for v in VIBE_VALUES:
            if n == v or f" {v} " in f" {n} ":
                return v
    if field_name == "budget_tier":
        for v in BUDGET_TIER_VALUES:
            if n == v or f" {v} " in f" {n} ":
                return v
    if field_name in {"has_children", "has_elderly"}:
        if _is_yes(n):
            return True
        if _is_no(n):
            return False
    return None


def _extract_from_reply(
    reply: ChatMessage,
    config: Dict[str, Any],
    *,
    reference_date: date,
) -> List[ExtractedField]:
    result = extract_rules([reply], config, reference_date=reference_date)
    return result.fields


def _apply_rule_fields_to_session(
    session: SessionState,
    fields: List[ExtractedField],
    *,
    target_field: Optional[str],
    config: Dict[str, Any],
    reply: ChatMessage,
) -> List[str]:
    """Apply rule-extracted fields from reply as answer-level fields."""
    updated: List[str] = []
    conf = _answer_confidence(config)
    # group by field_name
    by_name: Dict[str, List[ExtractedField]] = {}
    for f in fields:
        by_name.setdefault(f.field_name, []).append(f)

    # map interest_tag to member_top_interests handling? keep as interest tags in field states not needed.
    # We apply direct fields that map to PPE fields.
    for field_name, items in by_name.items():
        if field_name == "interest_tag":
            continue
        # for target field, accept; for others, also accept (answers more than one field)
        # choose highest-confidence/last
        item = items[-1]
        value = item.value
        # normalize must_include/exclude/avoid tags into lists
        if field_name in {"must_include_areas", "exclude_areas", "avoid_tags"}:
            values = []
            for it in items:
                if isinstance(it.value, list):
                    values.extend(it.value)
                elif it.value is not None:
                    values.append(it.value)
            # dedupe preserve order
            seen = set()
            deduped = []
            for v in values:
                if v not in seen:
                    seen.add(v)
                    deduped.append(v)
            value = deduped
        if field_name == "budget_per_person_per_day" and value is None:
            continue
        _set_field_state(
            session,
            field_name=field_name,
            value=value,
            confidence=max(conf, float(item.confidence)),
            source_message_id=reply.message_id,
            evidence_snippet=item.evidence_snippet,
            evidence_source=item.evidence_source,
            extractor="answer",
            member_id=reply.member_id,
        )
        _mark_status(session, field_name, "answered")
        updated.append(field_name)

    # handle interest tags -> member_top_interests
    tag_items = by_name.get("interest_tag", [])
    if tag_items:
        tags = []
        for it in tag_items:
            if isinstance(it.value, str) and it.value in ALLOWED_TAG_SET and it.value not in tags:
                tags.append(it.value)
        if tags:
            existing = session.field_states.get("member_top_interests")
            merged: Dict[str, Any] = dict(existing.member_values) if existing else {}
            # store by member
            current = merged.get(reply.member_id, [])
            if not isinstance(current, list):
                current = []
            for t in tags:
                if t not in current:
                    current.append(t)
            merged[reply.member_id] = current
            # also keep a flat value as union for convenience
            union: List[str] = []
            for vals in merged.values():
                if isinstance(vals, list):
                    for t in vals:
                        if t not in union:
                            union.append(t)
            _set_field_state(
                session,
                field_name="member_top_interests",
                value=union,
                confidence=conf,
                source_message_id=reply.message_id,
                evidence_snippet=tag_items[-1].evidence_snippet,
                evidence_source=tag_items[-1].evidence_source,
                extractor="answer",
                member_id=reply.member_id,
            )
            session.field_states["member_top_interests"].member_values = merged
            _mark_status(session, "member_top_interests", "answered")
            updated.append("member_top_interests")
    return updated


def _apply_guarded_llm_reply_fields(
    session: SessionState,
    result: LLMExtractionResult,
    *,
    target_field: str,
    reply: ChatMessage,
    config: Dict[str, Any],
) -> List[str]:
    """Apply already-guarded LLM fields from the reply only (P6b fallback).
    """
    updated: List[str] = []
    for field in result.fields:
        if field.field_name not in LLM_OUTPUT_FIELDS:
            continue
        existing = session.field_states.get(field.field_name)
        if existing is not None and (
            existing.extractor == "answer" or "answer" in existing.source_extractors
        ):
            continue
        if (
            existing is not None
            and existing.value not in (None, "", [], {})
            and existing.extractor == "rule"
            and existing.confidence >= float(field.confidence)
        ):
            continue
        _set_field_state(
            session,
            field_name=field.field_name,
            value=field.value,
            confidence=float(field.confidence),
            source_message_id=field.source_message_id or reply.message_id,
            evidence_snippet=field.evidence_snippet,
            evidence_source=field.evidence_source,
            extractor="llm",
            member_id=reply.member_id,
            note="guarded by reply evidence; confidence capped",
        )
        _mark_status(session, field.field_name, "answered")
        updated.append(field.field_name)
    return updated


def _clarification_question(pending: Question) -> Question:
    return Question(
        question_id=f"{pending.question_id}:clarify",
        field_name=pending.field_name,
        language=pending.language,
        text="Sorry, I couldn't understand that. Could you please answer the question simply, or reply with 'skip' or 'don't know'?",
        template_id=f"{pending.template_id}.clarify",
        is_paraphrased=False,
    )


def apply_answer(
    session: SessionState,
    reply: ChatMessage,
    config: Dict[str, Any],
    *,
    reference_date: date,
    llm_client: Optional[LLMClient] = None,
) -> AnswerResult:
    """Apply a reply to the pending question and update session state."""
    pending = session.pending_question
    if pending is None:
        return AnswerResult(session=session, handled=False, action="no_pending")

    text = reply.original_text or reply.normalised_text or ""
    norm = _norm(text)
    field_name = pending.field_name
    conf = _answer_confidence(config)

    # skip / don't know
    if _is_skip(text):
        _mark_status(session, field_name, "skipped")
        _clear_pending(session)
        if pending.question_id and pending.question_id not in session.answered_question_ids:
            session.answered_question_ids.append(pending.question_id)
        return AnswerResult(session=session, handled=True, action="skipped")

    if _is_dont_know(text):
        _mark_status(session, field_name, "dont_know")
        _clear_pending(session)
        if pending.question_id and pending.question_id not in session.answered_question_ids:
            session.answered_question_ids.append(pending.question_id)
        return AnswerResult(session=session, handled=True, action="dont_know")

    # confirm/conflict yes/no
    if pending.template_id.endswith(".confirm") or pending.template_id.endswith(".conflict"):
        if _is_yes(text):
            existing = session.field_states.get(field_name)
            if existing is not None:
                existing.confidence = max(existing.confidence, conf)
                existing.status = "confident"
                existing.extractor = "answer"
                if "answer" not in existing.source_extractors:
                    existing.source_extractors.append("answer")
                existing.conflict = None
                session.field_states[field_name] = existing
            else:
                # no existing value; cannot confirm nothing
                pass
            _mark_status(session, field_name, "answered")
            _clear_pending(session)
            if pending.question_id and pending.question_id not in session.answered_question_ids:
                session.answered_question_ids.append(pending.question_id)
            return AnswerResult(session=session, handled=True, action="answered")
        if _is_no(text):
            _remove_field_value(session, field_name, note=f"field={field_name}: user rejected confirmed value")
            # Required trip_type/vibe get exactly one open ask retry after a "no" confirmation.
            required_retry_fields = {"trip_type", "vibe"}
            if field_name in required_retry_fields and field_name not in session.no_confirm_retry_used:
                session.no_confirm_retry_used.append(field_name)
                # remove from answered/skipped/dont_know so gap analysis can ask once more
                session.answered_fields = [f for f in session.answered_fields if f != field_name]
                session.skipped_fields = [f for f in session.skipped_fields if f != field_name]
                session.dont_know_fields = [f for f in session.dont_know_fields if f != field_name]
                _clear_pending(session)
                if pending.question_id and pending.question_id not in session.answered_question_ids:
                    session.answered_question_ids.append(pending.question_id)
                return AnswerResult(session=session, handled=True, action="rejected_retry")
            _mark_status(session, field_name, "answered")  # optional / retry already used: do not re-ask
            _clear_pending(session)
            if pending.question_id and pending.question_id not in session.answered_question_ids:
                session.answered_question_ids.append(pending.question_id)
            return AnswerResult(session=session, handled=True, action="answered")
        # fall through to try parsing as a replacement answer

    # try direct categorical answer
    direct = _direct_categorical_answer(field_name, text)
    if direct is not None:
        _set_field_state(
            session,
            field_name=field_name,
            value=direct,
            confidence=conf,
            source_message_id=reply.message_id,
            evidence_snippet=(reply.original_text or reply.normalised_text or "")[:80] or None,
            evidence_source="original" if reply.original_text else ("normalised" if reply.normalised_text else None),
            extractor="answer",
            member_id=reply.member_id,
        )
        _mark_status(session, field_name, "answered")
        # also extract any other fields from same reply
        other_fields = _extract_from_reply(reply, config, reference_date=reference_date)
        _apply_rule_fields_to_session(session, other_fields, target_field=field_name, config=config, reply=reply)
        _clear_pending(session)
        if pending.question_id and pending.question_id not in session.answered_question_ids:
            session.answered_question_ids.append(pending.question_id)
        return AnswerResult(session=session, handled=True, action="answered")

    # try rule extractor (numbers/dates/money/tags/areas)
    extracted = _extract_from_reply(reply, config, reference_date=reference_date)
    updated = _apply_rule_fields_to_session(session, extracted, target_field=field_name, config=config, reply=reply)

    # if pending field was a plain text field like departure_point, accept simple text answer
    if field_name not in updated and field_name in {"departure_point"} and norm:
        _set_field_state(
            session,
            field_name=field_name,
            value=reply.original_text.strip() or reply.normalised_text.strip(),
            confidence=conf,
            source_message_id=reply.message_id,
            evidence_snippet=(reply.original_text or reply.normalised_text or "")[:80] or None,
            evidence_source="original" if reply.original_text else "normalised",
            extractor="answer",
            member_id=reply.member_id,
        )
        _mark_status(session, field_name, "answered")
        updated.append(field_name)

    # Optional guarded answer fallback: only when rules failed and the
    # adaptive switch is on. The extractor sees this reply only, never the
    # whole session, and keeps the same evidence guard and confidence cap.
    # This runs before the "other fields answered" clarification branch so a
    # rule-extracted family/member tag cannot suppress a valid LLM answer.
    if llm_client is not None and adaptive_enabled(config) and field_name in LLM_OUTPUT_FIELDS:
        try:
            guarded = extract_llm_fields([reply], config, llm_client)
        except Exception:  # noqa: BLE001 - clarification remains the safe default
            guarded = None
        if guarded is not None:
            updated_llm = _apply_guarded_llm_reply_fields(
                session,
                guarded,
                target_field=field_name,
                reply=reply,
                config=config,
            )
            if field_name in updated_llm:
                _clear_pending(session)
                if pending.question_id and pending.question_id not in session.answered_question_ids:
                    session.answered_question_ids.append(pending.question_id)
                return AnswerResult(session=session, handled=True, action="answered")

    if updated:
        # if target field not updated but others were, treat as handled but keep pending? No - better mark target as dont_know? 
        # The reply answered other fields; if it didn't answer target, ask clarification for target.
        if field_name not in updated:
            session.clarification_attempts += 1
            max_clar = int((config.get("questions", {}) or {}).get("max_clarification_attempts", 1))
            if session.clarification_attempts <= max_clar:
                cq = _clarification_question(pending)
                session.pending_question = cq
                return AnswerResult(session=session, handled=True, action="clarify", clarification_question=cq)
            _mark_status(session, field_name, "dont_know")
            _clear_pending(session)
            return AnswerResult(session=session, handled=True, action="dont_know")
        _clear_pending(session)
        if pending.question_id and pending.question_id not in session.answered_question_ids:
            session.answered_question_ids.append(pending.question_id)
        return AnswerResult(session=session, handled=True, action="answered")

    # unparseable
    session.clarification_attempts += 1
    max_clar = int((config.get("questions", {}) or {}).get("max_clarification_attempts", 1))
    if session.clarification_attempts <= max_clar:
        cq = _clarification_question(pending)
        session.pending_question = cq
        return AnswerResult(session=session, handled=False, action="clarify", clarification_question=cq)

    _mark_status(session, field_name, "dont_know")
    _clear_pending(session)
    if pending.question_id and pending.question_id not in session.answered_question_ids:
        session.answered_question_ids.append(pending.question_id)
    return AnswerResult(session=session, handled=True, action="dont_know")
