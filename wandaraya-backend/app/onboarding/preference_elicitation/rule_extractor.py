"""Deterministic rule-based extraction for PPE.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .models import ChatMessage, ExtractedField

_LATIN_RE = re.compile(r"[A-Za-z]")
_SINHALA_RE = re.compile(r"[\u0D80-\u0DFF]")


@dataclass
class RuleExtractionResult:
    """Output of rule extraction."""

    fields: List[ExtractedField] = field(default_factory=list)
    member_top_interests: Dict[str, List[str]] = field(default_factory=dict)
    assumptions: List[str] = field(default_factory=list)
    flagged_budgets: List[Dict[str, Any]] = field(default_factory=list)


def _normalize_for_match(text: str) -> str:
    """Normalize for matching only; never alter stored text."""
    return re.sub(r"\s+", " ", text).strip().casefold()


def _is_latin_phrase(phrase: str) -> bool:
    # Treat as Latin/boundary-matchable when it contains Latin and no Sinhala script.
    return bool(_LATIN_RE.search(phrase)) and not bool(_SINHALA_RE.search(phrase))


def _latin_phrase_pattern(phrase: str, *, allow_plural: bool = False) -> str:
    """Build a word-bounded regex for a Latin phrase, optionally allowing simple plurals."""
    words = phrase.split()
    parts = [re.escape(w) for w in words]
    if allow_plural and words:
        last = words[-1]
        variants = [last, last + "s", last + "es"]
        if len(last) > 1 and last.lower().endswith("y") and last[-2].lower() not in "aeiou":
            variants.append(last[:-1] + "ies")
        ordered = sorted(set(variants), key=lambda v: (-len(v), v))
        parts[-1] = "(?:" + "|".join(re.escape(v) for v in ordered) + ")"
    return r"(?<![A-Za-z0-9_])" + r"\s+".join(parts) + r"(?![A-Za-z0-9_])"


def _find_phrase_in_text(
    text: str,
    phrase: str,
    exclude_phrases: Sequence[str] = (),
    *,
    allow_plural: bool = False,
) -> Optional[str]:
    """Return the matched snippet from the original text, or None.

    Latin phrases use word boundaries. Sinhala/non-Latin phrases use simple
    casefold substring matching (no word boundaries).
    """
    if not text or not phrase:
        return None
    hay = text
    needle = phrase.strip()
    if not needle:
        return None

    if _is_latin_phrase(needle):
        pattern = _latin_phrase_pattern(needle, allow_plural=allow_plural)
        flags = re.IGNORECASE
        m = re.search(pattern, hay, flags)
        if not m:
            return None
        # Exclude check in a local window around the match.
        window_start = max(0, m.start() - 30)
        window_end = min(len(hay), m.end() + 30)
        window = hay[window_start:window_end].casefold()
        for ex in exclude_phrases:
            ex_s = str(ex).strip()
            if not ex_s:
                continue
            if _is_latin_phrase(ex_s):
                ex_pat = r"(?<![A-Za-z0-9_])" + re.escape(ex_s) + r"(?![A-Za-z0-9_])"
                if re.search(ex_pat, window, re.IGNORECASE):
                    return None
            else:
                if ex_s.casefold() in window:
                    return None
        return m.group(0)
    else:
        # Sinhala/other: phrase substring match (no word boundaries). Draft lists need native review.
        idx = hay.casefold().find(needle.casefold())
        if idx < 0:
            return None
        snippet = hay[idx : idx + len(needle)]
        window_start = max(0, idx - 20)
        window_end = min(len(hay), idx + len(needle) + 20)
        window = hay[window_start:window_end].casefold()
        for ex in exclude_phrases:
            ex_s = str(ex).strip()
            if ex_s and ex_s.casefold() in window:
                return None
        return snippet


def _match_any_text(
    message: ChatMessage,
    phrase: str,
    exclude_phrases: Sequence[str] = (),
    *,
    allow_plural: bool = False,
) -> Tuple[Optional[str], Optional[str]]:
    """Try original then normalised. Returns (snippet, source)."""
    snippet = _find_phrase_in_text(message.original_text, phrase, exclude_phrases, allow_plural=allow_plural)
    if snippet:
        return snippet, "original"
    snippet = _find_phrase_in_text(message.normalised_text, phrase, exclude_phrases, allow_plural=allow_plural)
    if snippet:
        return snippet, "normalised"
    return None, None


def _clause_for_match(text: str, snippet: str) -> str:
    """Return the clause containing snippet (same-clause window)."""
    if not text or not snippet:
        return text or ""
    idx = text.casefold().find(snippet.casefold())
    if idx < 0:
        return text
    # clause boundaries
    boundaries = ".!?;\n"
    start = 0
    for i in range(idx, -1, -1):
        if text[i] in boundaries:
            start = i + 1
            break
    end = len(text)
    for i in range(idx + len(snippet), len(text)):
        if text[i] in boundaries:
            end = i
            break
    return text[start:end]


def _is_question_text(text: str, config: Dict[str, Any]) -> bool:
    t = text.strip()
    if not t:
        return False
    if "?" in t:
        return True
    first = t.split()[:2]
    first_lower = " ".join(first).casefold()
    cues = config.get("question_cues", {})
    for w in cues.get("en_start", []):
        if first_lower == w or first_lower.startswith(w + " "):
            return True
    # Sinhala/Singlish question markers (draft)
    for w in cues.get("si", []) + cues.get("mixed", []):
        if w and (t.casefold().endswith(w) or first_lower.startswith(str(w).casefold())):
            return True
    return False


_CONTRAST_PIVOTS = (", more", " but ", " however ", " instead ", " rather ", " though ", " prefer ")


def _pivot_clip_bounds(clause: str, snippet: str) -> Tuple[int, int]:
    """Return (start, end) bounds within clause after cutting at contrast pivots."""
    lower = clause.casefold()
    idx = lower.find(snippet.casefold())
    if idx < 0:
        return 0, len(clause)
    end_idx = idx + len(snippet)
    start = 0
    end = len(clause)
    for pivot in _CONTRAST_PIVOTS:
        pidx = lower.rfind(pivot, 0, idx)
        if pidx >= 0:
            start = max(start, pidx + len(pivot))
        aidx = lower.find(pivot, end_idx)
        if aidx >= 0:
            end = min(end, aidx)
    return start, end


def _is_instruction_like_text(text: str) -> bool:
    """Reuse the LLM guard's prompt-injection patterns (local import avoids cycle)."""
    if not text:
        return False
    from .llm_extractor import _is_instruction_like_snippet

    return _is_instruction_like_snippet(text)


def _latin_area_aliases_pattern(config: Dict[str, Any]) -> "re.Pattern[str]":
    latin_aliases = {
        str(a).strip()
        for area in config.get("areas", [])
        for a in area.get("aliases", [])
        if str(a).strip() and _is_latin_phrase(str(a).strip())
    }
    ordered = sorted(latin_aliases, key=lambda s: (-len(s), s))
    body = "|".join(re.escape(a) for a in ordered) or r"(?!)"
    return re.compile(r"(?<![A-Za-z0-9_])(?:" + body + r")(?![A-Za-z0-9_])", re.IGNORECASE)


def _is_bare_area_list_text(
    fragment: str,
    config: Dict[str, Any],
    latin_alias_re: Optional["re.Pattern[str]"] = None,
) -> bool:
    """True if fragment contains only area names and list connectors (and/or/&/space)."""
    rest = fragment
    if latin_alias_re is None:
        latin_alias_re = _latin_area_aliases_pattern(config)
    rest = latin_alias_re.sub(" ", rest)
    non_latin_aliases = {
        str(a).strip()
        for area in config.get("areas", [])
        for a in area.get("aliases", [])
        if str(a).strip() and not _is_latin_phrase(str(a).strip())
    }
    for alias in non_latin_aliases:
        rest = re.sub(re.escape(alias), " ", rest, flags=re.IGNORECASE)
    rest = re.sub(r"(?<![A-Za-z0-9_])(?:and|or)(?![A-Za-z0-9_])", " ", rest, flags=re.IGNORECASE)
    rest = rest.replace("&", " ")
    return not rest.strip()


def _area_scope_for_match(
    text: str,
    snippet: str,
    config: Dict[str, Any],
    latin_alias_re: Optional["re.Pattern[str]"] = None,
) -> str:
    """Clause scope around an area match for intent/negation checks.

    Commas act as clause boundaries, except between items of a bare area list
    (e.g. "avoid Ella, Kandy and Galle"), and contrast pivots cut both sides.
    """
    clause = _clause_for_match(text, snippet)
    if latin_alias_re is None:
        latin_alias_re = _latin_area_aliases_pattern(config)
    idx = clause.casefold().find(snippet.casefold())
    if idx < 0:
        s, e = _pivot_clip_bounds(clause, snippet)
        return clause[s:e]
    end_idx = idx + len(snippet)
    left, right = _pivot_clip_bounds(clause, snippet)

    # Walk left across commas only while each segment between is a bare list continuation.
    cursor = idx
    while True:
        rel = clause.rfind(",", left, cursor)
        if rel < 0:
            break
        between = clause[rel + 1 : cursor]
        if _is_bare_area_list_text(between, config, latin_alias_re):
            cursor = rel
            continue
        left = rel + 1
        break

    # Walk right across commas only when the segment after the comma is a bare list item.
    cursor_r = end_idx
    while True:
        rel = clause.find(",", cursor_r, right)
        if rel < 0:
            break
        next_comma = clause.find(",", rel + 1, right)
        seg_end = next_comma if next_comma >= 0 else right
        after_seg = clause[rel + 1 : seg_end]
        if _is_bare_area_list_text(after_seg, config, latin_alias_re):
            cursor_r = rel + 1
            continue
        right = rel
        break

    return clause[left:right]


def _has_negation(clause: str, config: Dict[str, Any], snippet: str = "") -> bool:
    """Detect negation in the same clause, scoped to the region before the snippet.

    This prevents "no beach, more hiking" from negating "hiking".
    """
    c = clause
    if snippet:
        idx = c.casefold().find(snippet.casefold())
        if idx >= 0:
            start, end = _pivot_clip_bounds(c, snippet)
            before = c[start:idx]
            after = c[idx + len(snippet):end]
            c = before + " " + snippet + " " + after[:30]
    hay = " " + c.casefold() + " "
    cues = config.get("negation_cues", {})
    for lang in ("en", "si", "mixed"):
        for cue in cues.get(lang, []):
            cue_s = str(cue).casefold()
            if not cue_s.strip():
                continue
            if _is_latin_phrase(cue_s.strip()):
                pat = r"(?<![A-Za-z0-9_])" + re.escape(cue_s.strip()) + r"(?![A-Za-z0-9_])"
                if re.search(pat, hay, re.IGNORECASE):
                    return True
            else:
                if cue_s.strip() in hay:
                    return True
    return False


def _has_area_intent(clause: str, config: Dict[str, Any], kind: str, snippet: str = "") -> bool:
    if snippet:
        start, end = _pivot_clip_bounds(clause, snippet)
        clause = clause[start:end]
    c = " " + clause.casefold() + " "
    cues = config.get("area_intent_cues", {}).get(kind, {})
    for lang in ("en", "si", "mixed"):
        for phrase in cues.get(lang, []):
            p = str(phrase).casefold().strip()
            if not p:
                continue
            if _is_latin_phrase(p):
                pat = r"(?<![A-Za-z0-9_])" + re.escape(p) + r"(?![A-Za-z0-9_])"
                if re.search(pat, c, re.IGNORECASE):
                    return True
            else:
                if p in c:
                    return True
    return False


def _question_penalty(message: ChatMessage, source: str, config: Dict[str, Any]) -> Tuple[float, bool]:
    """Return (confidence_multiplier, is_question)."""
    text = message.original_text if source == "original" else message.normalised_text
    # check the specific text; also check original as fallback
    if _is_question_text(text, config) or _is_question_text(message.original_text, config):
        return 0.5, True
    return 1.0, False


_QUESTION_START = {"who","what","where","when","why","how","can","could","do","does","is","are","should","would","will","which"}
_REQUIRED_FIELDS = {"trip_type", "vibe"}


def _is_question_simple(text: str) -> bool:
    t = (text or "").strip()
    if not t:
        return False
    if "?" in t:
        return True
    first = t.split()[:1]
    if first and first[0].casefold().rstrip(",.:;") in _QUESTION_START:
        return True
    return False


def _add_field(
    out: List[ExtractedField],
    *,
    field_name: str,
    value: Any,
    confidence: float,
    message: ChatMessage,
    evidence_snippet: str,
    evidence_source: str,
    note: Optional[str] = None,
) -> None:
    # Questions lower confidence and never set required fields.
    src_text = message.original_text if evidence_source == "original" else message.normalised_text
    is_q = _is_question_simple(src_text) or _is_question_simple(message.original_text)
    if is_q and field_name in _REQUIRED_FIELDS:
        return
    final_conf = confidence
    final_note = note
    if is_q:
        # avoid double-penalizing when caller already applied question penalty
        already = bool(final_note and "question lowers confidence" in final_note.lower())
        final_conf = round(min(confidence, confidence * 0.5), 3) if not already else round(confidence, 3)
        if final_note:
            if "question lowers confidence" not in final_note.lower():
                final_note = final_note + "; question lowers confidence"
        else:
            final_note = "question lowers confidence"
    out.append(
        ExtractedField(
            field_name=field_name,
            value=value,
            confidence=final_conf,
            source_message_id=message.message_id,
            evidence_snippet=evidence_snippet,
            evidence_source=evidence_source,  # type: ignore[arg-type]
            extractor="rule",
            member_id=message.member_id,
            note=final_note,
        )
    )


def _extract_tag_interests(messages: Sequence[ChatMessage], config: Dict[str, Any]) -> Tuple[List[ExtractedField], Dict[str, List[str]]]:
    fields: List[ExtractedField] = []
    member_tags: Dict[str, List[str]] = {}
    tag_keywords = config.get("tag_keywords", {})
    for msg in messages:
        for tag, lang_map in tag_keywords.items():
            if not isinstance(lang_map, dict):
                continue
            matched = False
            matched_snippet = None
            matched_source = None
            matched_lang = None
            for lang_key, spec in lang_map.items():
                # support both old list form and new {phrases, exclude_phrases} form
                if isinstance(spec, dict):
                    phrases = spec.get("phrases", [])
                    excludes = spec.get("exclude_phrases", [])
                elif isinstance(spec, list):
                    phrases = spec
                    excludes = []
                else:
                    continue
                for phrase in phrases:
                    snippet, source = _match_any_text(msg, str(phrase), excludes, allow_plural=True)
                    if snippet and source:
                        cand_text = msg.original_text if source == "original" else msg.normalised_text
                        cand_clause = _clause_for_match(cand_text, snippet)
                        if _is_instruction_like_text(cand_clause):
                            # Skip tag keywords inside prompt-injection / instruction-like sentences.
                            continue
                    if snippet:
                        matched = True
                        matched_snippet = snippet
                        matched_source = source
                        matched_lang = lang_key
                        break
                if matched:
                    break
            if not (matched and matched_snippet and matched_source):
                continue

            text = msg.original_text if matched_source == "original" else msg.normalised_text
            clause = _clause_for_match(text, matched_snippet)
            negated = _has_negation(clause, config, matched_snippet)
            q_mult, is_question = _question_penalty(msg, matched_source, config)

            if negated:
                # Negated tag: do NOT become interest_tag. Emit avoid_tags only for clear avoid.
                # Negation cue in same clause is treated as clear avoid/rejection.
                conf = 0.8 * q_mult
                _add_field(
                    fields,
                    field_name="avoid_tags",
                    value=tag,
                    confidence=round(conf, 3),
                    message=msg,
                    evidence_snippet=matched_snippet,
                    evidence_source=matched_source,
                    note=f"negated tag in same clause ({matched_lang}); clear avoid",
                )
                continue

            # Non-negated interest tag
            conf = 0.75 * q_mult
            note = f"tag keyword match ({matched_lang})"
            if is_question:
                note += "; question lowers confidence"
            tags = member_tags.setdefault(msg.member_id, [])
            if tag not in tags:
                tags.append(tag)
            _add_field(
                fields,
                field_name="interest_tag",
                value=tag,
                confidence=round(conf, 3),
                message=msg,
                evidence_snippet=matched_snippet,
                evidence_source=matched_source,
                note=note,
            )
    # preserve stable order, allowed tags only are enforced by config tests
    return fields, member_tags


def _extract_areas(messages: Sequence[ChatMessage], config: Dict[str, Any]) -> List[ExtractedField]:
    fields: List[ExtractedField] = []
    latin_alias_re = _latin_area_aliases_pattern(config)
    for msg in messages:
        for area in config.get("areas", []):
            area_id = area.get("area_id")
            aliases = area.get("aliases", [])
            ambiguous_aliases = {str(a).casefold() for a in area.get("ambiguous_aliases", [])}
            for alias in aliases:
                snippet, source = _match_any_text(msg, str(alias), [])
                if not snippet:
                    continue

                text = msg.original_text if source == "original" else msg.normalised_text
                clause = _area_scope_for_match(text, snippet, config, latin_alias_re)
                include_intent = _has_area_intent(clause, config, "include", snippet)
                exclude_intent = _has_area_intent(clause, config, "exclude", snippet)
                negated = _has_negation(clause, config, snippet)
                q_mult, is_question = _question_penalty(msg, source, config)
                is_ambiguous_alias = snippet.casefold() in ambiguous_aliases or str(alias).casefold() in ambiguous_aliases

                # Ambiguous alias (e.g. Ella/???? can mean waterfall): plain mention unless intent phrase present.
                if is_ambiguous_alias and not include_intent and not exclude_intent and not negated:
                    _add_field(
                        fields,
                        field_name="mentioned_area",
                        value=area_id,
                        confidence=round(0.25 * q_mult, 3),
                        message=msg,
                        evidence_snippet=snippet,
                        evidence_source=source,
                        note="ambiguous alias; treated as plain mention only (needs native review)",
                    )
                    break

                if exclude_intent or negated:
                    conf = 0.8 * q_mult
                    note = "area rejection/negation in same clause"
                    if is_ambiguous_alias:
                        note += "; ambiguous alias"
                    _add_field(
                        fields,
                        field_name="exclude_areas",
                        value=area_id,
                        confidence=round(conf, 3),
                        message=msg,
                        evidence_snippet=snippet,
                        evidence_source=source,
                        note=note,
                    )
                    break

                if include_intent:
                    conf = 0.85 * q_mult
                    note = "area include intent phrase"
                    if is_ambiguous_alias:
                        conf = min(conf, 0.6 * q_mult)
                        note += "; ambiguous alias but explicit intent present (needs native review)"
                    if is_question:
                        note += "; question lowers confidence"
                    _add_field(
                        fields,
                        field_name="must_include_areas",
                        value=area_id,
                        confidence=round(conf, 3),
                        message=msg,
                        evidence_snippet=snippet,
                        evidence_source=source,
                        note=note,
                    )
                    break

                # Plain mention, no intent
                conf = 0.35 * q_mult
                note = "plain area mention; no include/exclude intent"
                if is_question:
                    note += "; question lowers confidence"
                _add_field(
                    fields,
                    field_name="mentioned_area",
                    value=area_id,
                    confidence=round(conf, 3),
                    message=msg,
                    evidence_snippet=snippet,
                    evidence_source=source,
                    note=note,
                )
                break
    return fields


def _extract_group_size(messages: Sequence[ChatMessage]) -> List[ExtractedField]:
    fields: List[ExtractedField] = []
    # Avoid matching days/nights/money/currency.
    patterns = [
        (re.compile(r"\b(?:we are|we're|group of|party of|family of)\s+(\d{1,2})\b", re.I), 0.9),
        (re.compile(r"\b(\d{1,2})\s*(?:people|persons|pax|adults|travellers|travelers|members)\b", re.I), 0.9),
        (re.compile(r"\b(\d{1,2})\s*(?:kiddos|kids|children)\b", re.I), None),  # handled by children+size hints, not group size alone
    ]
    combined_patterns = [
        re.compile(r"\b(\d{1,2})\s*adults?\s*(?:\band\b|&|\+)\s*(\d{1,2})\s*(?:kids?|children|child|kiddos)\b", re.I),
        re.compile(r"\b(\d{1,2})\s*(?:kids?|children|child|kiddos)\s*(?:\band\b|&|\+)\s*(\d{1,2})\s*adults?\b", re.I),
    ]
    for msg in messages:
        summed = False
        for text, source in ((msg.original_text, "original"), (msg.normalised_text, "normalised")):
            if not text:
                continue
            for cp in combined_patterns:
                m = cp.search(text)
                if not m:
                    continue
                n = int(m.group(1)) + int(m.group(2))
                if 1 <= n <= 30:
                    _add_field(fields, field_name="group_size", value=n, confidence=0.85,
                               message=msg, evidence_snippet=m.group(0), evidence_source=source,
                               note="sum of adults and children")
                # Combined adult+child breakdown present: emit only the sum, never a subcount.
                summed = True
                break
            if summed:
                break
        if summed:
            continue
        for text, source in ((msg.original_text, "original"), (msg.normalised_text, "normalised")):
            if not text:
                continue
            for pat, conf in patterns:
                m = pat.search(text)
                if not m or conf is None:
                    continue
                n = int(m.group(1))
                if n < 1 or n > 30:
                    continue
                # guard: do not treat "5 days" / "5000 usd" etc.
                tail = text[m.end() : m.end() + 12].casefold()
                if re.match(r"\s*(?:days|day|nights|night|usd|lkr|rs|rupees|\$)", tail):
                    continue
                _add_field(fields, field_name="group_size", value=n, confidence=conf,
                           message=msg, evidence_snippet=m.group(0), evidence_source=source)
                break
            else:
                continue
            break
    return fields


def _extract_children_elderly(messages: Sequence[ChatMessage]) -> List[ExtractedField]:
    fields: List[ExtractedField] = []
    child_patterns = [
        r"\b(?:child|children|kid|kids|toddler|baby|infant)\b",
        r"\b(?:ළමයි|දරුවන්|බබා)\b",  # si draft, needs native review
        r"\b(?:lamai|kids la|kidsla)\b",
    ]
    elderly_patterns = [
        r"\b(?:elderly|senior|seniors|grandma|grandpa|grandmother|grandfather|older parents?)\b",
        r"\b(?:වැඩිහිටි|ආච්චි|සීයා)\b",  # si draft, needs native review
        r"\b(?:elderly kenek|aged)\b",
    ]
    for msg in messages:
        for text, source in ((msg.original_text, "original"), (msg.normalised_text, "normalised")):
            if not text:
                continue
            for pat in child_patterns:
                m = re.search(pat, text, re.IGNORECASE)
                if m:
                    _add_field(fields, field_name="has_children", value=True, confidence=0.9,
                               message=msg, evidence_snippet=m.group(0), evidence_source=source)
                    break
            for pat in elderly_patterns:
                m = re.search(pat, text, re.IGNORECASE)
                if m:
                    _add_field(fields, field_name="has_elderly", value=True, confidence=0.9,
                               message=msg, evidence_snippet=m.group(0), evidence_source=source)
                    break
    return fields


def _parse_iso_date(text: str) -> Optional[date]:
    m = re.search(r"\b(20\d{2})-(\d{2})-(\d{2})\b", text)
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        return None


def _extract_dates(messages: Sequence[ChatMessage], reference_date: date) -> List[ExtractedField]:
    fields: List[ExtractedField] = []
    for msg in messages:
        for text, source in ((msg.original_text, "original"), (msg.normalised_text, "normalised")):
            if not text:
                continue
            # ISO date
            iso = _parse_iso_date(text)
            if iso:
                m = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
                if m:
                    # if two ISO dates appear, treat as start/end
                    dates = re.findall(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
                    if len(dates) >= 2:
                        try:
                            d1 = date.fromisoformat(dates[0])
                            d2 = date.fromisoformat(dates[1])
                            if d2 >= d1:
                                _add_field(fields, field_name="start_date", value=d1.isoformat(), confidence=0.95,
                                           message=msg, evidence_snippet=dates[0], evidence_source=source)
                                _add_field(fields, field_name="end_date", value=d2.isoformat(), confidence=0.95,
                                           message=msg, evidence_snippet=dates[1], evidence_source=source)
                                break
                        except ValueError:
                            pass
                    _add_field(fields, field_name="start_date", value=iso.isoformat(), confidence=0.9,
                               message=msg, evidence_snippet=m.group(0), evidence_source=source,
                               note="single ISO date; treated as start_date candidate")
                    break

            # numeric dates dd/mm/yyyy or dd-mm-yyyy - ambiguous if both <= 12
            m = re.search(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](20\d{2}))?\b", text)
            if m:
                a, b = int(m.group(1)), int(m.group(2))
                year = int(m.group(3)) if m.group(3) else reference_date.year
                snippet = m.group(0)
                if a > 12 and b <= 12:
                    day, month = a, b
                    try:
                        d = date(year, month, day)
                        _add_field(fields, field_name="start_date", value=d.isoformat(), confidence=0.85,
                                   message=msg, evidence_snippet=snippet, evidence_source=source,
                                   note="interpreted as DD/MM")
                        break
                    except ValueError:
                        pass
                elif b > 12 and a <= 12:
                    # likely MM/DD
                    month, day = a, b
                    try:
                        d = date(year, month, day)
                        _add_field(fields, field_name="start_date", value=d.isoformat(), confidence=0.75,
                                   message=msg, evidence_snippet=snippet, evidence_source=source,
                                   note="interpreted as MM/DD; verify")
                        break
                    except ValueError:
                        pass
                else:
                    # ambiguous (e.g. 03/04) - do not extract as a concrete date
                    _add_field(fields, field_name="start_date", value=None, confidence=0.2,
                               message=msg, evidence_snippet=snippet, evidence_source=source,
                               note="ambiguous numeric date (day/month order unclear); not extracted")
                    break

            # conservative relative handling - do not guess concrete dates
            m = re.search(r"\b(next month|this weekend|next weekend)\b", text, re.I)
            if m:
                _add_field(fields, field_name="start_date", value=None, confidence=0.2,
                           message=msg, evidence_snippet=m.group(0), evidence_source=source,
                           note="relative date is ambiguous without explicit day; not extracted")
                break
    return fields


def _extract_duration(messages: Sequence[ChatMessage]) -> List[ExtractedField]:
    fields: List[ExtractedField] = []
    for msg in messages:
        for text, source in ((msg.original_text, "original"), (msg.normalised_text, "normalised")):
            if not text:
                continue
            m = re.search(r"\b(\d{1,2})\s*(?:days|day)\b", text, re.I)
            if m:
                n = int(m.group(1))
                if 1 <= n <= 60:
                    # avoid matching "day 1" style? rare; keep simple
                    _add_field(fields, field_name="duration_days", value=n, confidence=0.9,
                               message=msg, evidence_snippet=m.group(0), evidence_source=source)
                    break
            m = re.search(r"\b(\d{1,2})\s*(?:nights|night)\b", text, re.I)
            if m:
                n = int(m.group(1))
                if 1 <= n <= 60:
                    # nights -> duration days is an assumption (nights+1); record as note, not silent conversion
                    _add_field(fields, field_name="duration_days", value=n + 1, confidence=0.7,
                               message=msg, evidence_snippet=m.group(0), evidence_source=source,
                               note="derived as nights+1; assumption")
                    break
            m = re.search(r"\b(?:for\s+)?a\s+week\b", text, re.I)
            if m:
                _add_field(fields, field_name="duration_days", value=7, confidence=0.8,
                           message=msg, evidence_snippet=m.group(0), evidence_source=source)
                break
            m = re.search(r"\b(?:for\s+)?a\s+month\b", text, re.I)
            if m:
                _add_field(fields, field_name="duration_days", value=30, confidence=0.4,
                           message=msg, evidence_snippet=m.group(0), evidence_source=source,
                           note="month duration is approximate; low confidence")
                break
    return fields


def _detect_currency(text_window: str) -> Optional[str]:
    w = text_window
    if re.search(r"\b(?:lkr|rs\.?|rupees?)\b", w, re.I):
        return "LKR"
    if re.search(r"\b(?:usd|dollars?)\b", w, re.I) or "$" in w:
        return "USD"
    return None


def _detect_budget_scope(text_window: str) -> str:
    w = text_window.casefold()
    has_per_person = bool(re.search(r"\b(?:per\s*person|per\s*pax|pp|each|per\s*head)\b", w))
    has_per_day = bool(re.search(r"\b(?:per\s*day|/day|daily|a\s*day|per\s*night|/night)\b", w))
    has_total = bool(re.search(r"\b(?:total|for\s*all|whole\s*trip|overall|budget\s*is|budget)\b", w))
    if has_per_person and has_per_day:
        return "per_person_per_day"
    if has_per_person:
        return "per_person_trip"
    if has_total:
        return "total"
    # "5000 per day" without person marker is ambiguous
    if has_per_day:
        return "per_day_unspecified"
    return "unknown"


def _extract_budget(messages: Sequence[ChatMessage]) -> Tuple[List[ExtractedField], List[Dict[str, Any]]]:
    fields: List[ExtractedField] = []
    flagged: List[Dict[str, Any]] = []
    amount_pat = re.compile(
        r"(?P<cur1>rs\.?|lkr|usd|\$)?\s*(?P<amt>\d[\d,]*(?:\.\d+)?)\s*(?P<cur2>rs\.?|lkr|usd|dollars?|rupees?)?",
        re.I,
    )
    for msg in messages:
        for text, source in ((msg.original_text, "original"), (msg.normalised_text, "normalised")):
            if not text:
                continue
            for m in amount_pat.finditer(text):
                # Skip counts with unit nouns right after the number (e.g. "4 people", "5 days").
                tail = text[m.end(): min(len(text), m.end() + 20)]
                if re.match(r"\s*(?:people|persons|pax|days?|nights?)\b", tail, re.I):
                    continue
                raw_amt = m.group("amt").replace(",", "")
                try:
                    amount = float(raw_amt)
                except ValueError:
                    continue
                # Currency comes from the matched amount itself, not a neighbouring amount.
                currency = _detect_currency((m.group("cur1") or "") + " " + (m.group("cur2") or ""))
                if currency is None:
                    continue
                # skip obvious non-budget numbers (years, small day counts with no currency)
                window = text[max(0, m.start() - 20): min(len(text), m.end() + 60)]
                # skip dates/years
                if 1900 <= amount <= 2100 and re.search(r"\b(19|20)\d{2}\b", m.group(0)):
                    continue
                scope = _detect_budget_scope(window)
                snippet = m.group(0).strip()
                # Keep amount and currency exactly as stated.
                if scope == "per_person_per_day":
                    _add_field(fields, field_name="budget_per_person_per_day", value=amount, confidence=0.9,
                               message=msg, evidence_snippet=snippet, evidence_source=source,
                               note=f"currency={currency}; scope=per_person_per_day")
                    _add_field(fields, field_name="budget_currency", value=currency, confidence=0.95,
                               message=msg, evidence_snippet=snippet, evidence_source=source)
                    break
                else:
                    # Do not fill budget_per_person_per_day. Flag it.
                    flagged.append({
                        "amount": amount,
                        "currency": currency,
                        "scope": scope,
                        "source_message_id": msg.message_id,
                        "member_id": msg.member_id,
                        "evidence_snippet": snippet,
                        "evidence_source": source,
                    })
                    # still capture currency as a fact if stated
                    _add_field(fields, field_name="budget_currency", value=currency, confidence=0.8,
                               message=msg, evidence_snippet=snippet, evidence_source=source,
                               note=f"currency stated; budget scope={scope}; not converted")
                    break
            else:
                continue
            break
    return fields, flagged



def _known_value(fields: List[ExtractedField], name: str) -> Optional[Any]:
    for f in fields:
        if f.field_name == name and f.value is not None and f.confidence >= 0.6:
            return f.value
    return None


def extract_rules(
    messages: Sequence[ChatMessage],
    config: Dict[str, Any],
    *,
    reference_date: date,
) -> RuleExtractionResult:
    """Extract structured PPE fields using deterministic rules.
    """
    result = RuleExtractionResult()
    if not isinstance(reference_date, date):
        raise ValueError("reference_date must be a datetime.date")

    tag_fields, member_tags = _extract_tag_interests(messages, config)
    result.fields.extend(tag_fields)
    result.member_top_interests = member_tags

    result.fields.extend(_extract_areas(messages, config))
    result.fields.extend(_extract_group_size(messages))
    result.fields.extend(_extract_children_elderly(messages))
    result.fields.extend(_extract_dates(messages, reference_date))
    result.fields.extend(_extract_duration(messages))

    budget_fields, flagged = _extract_budget(messages)
    result.fields.extend(budget_fields)
    result.flagged_budgets = flagged

    # Conservative total->per-person-per-day conversion: only when group size and
    # duration are both known from chat with sufficient confidence.
    group_size = _known_value(result.fields, "group_size")
    duration_days = _known_value(result.fields, "duration_days")
    has_pppd = _known_value(result.fields, "budget_per_person_per_day") is not None

    if not has_pppd and flagged:
        # use first flagged budget only (deterministic, conservative)
        fb = flagged[0]
        amount = fb.get("amount")
        currency = fb.get("currency")
        scope = fb.get("scope")
        can_convert_total = (
            isinstance(amount, (int, float)) and amount > 0
            and isinstance(group_size, int) and group_size > 0
            and isinstance(duration_days, int) and duration_days > 0
            and scope == "total"
        )
        can_convert_per_person_trip = (
            isinstance(amount, (int, float)) and amount > 0
            and isinstance(duration_days, int) and duration_days > 0
            and scope == "per_person_trip"
        )
        can_convert_per_day_unspecified = (
            isinstance(amount, (int, float)) and amount > 0
            and isinstance(group_size, int) and group_size > 0
            and scope == "per_day_unspecified"
        )
        if can_convert_total or can_convert_per_person_trip or can_convert_per_day_unspecified:
            if scope == "total":
                pp_pd = float(amount) / float(group_size) / float(duration_days)
                assumption = (
                    f"Budget converted from total ({amount} {currency}) to per-person-per-day "
                    f"using group_size={group_size} and duration_days={duration_days}; "
                    "amount/currency kept as stated, no rate guessing."
                )
            elif scope == "per_person_trip":
                pp_pd = float(amount) / float(duration_days)
                assumption = (
                    f"Budget converted from per-person total ({amount} {currency}) to per-person-per-day "
                    f"using duration_days={duration_days}; amount/currency kept as stated, no rate guessing."
                )
            else:  # per_day_unspecified
                pp_pd = float(amount) / float(group_size)
                assumption = (
                    f"Budget converted from per-day unspecified ({amount} {currency}) to per-person-per-day "
                    f"using group_size={group_size}; amount/currency kept as stated, no rate guessing."
                )

            # find source message for evidence
            src_msg = None
            for m in messages:
                if m.message_id == fb.get("source_message_id"):
                    src_msg = m
                    break
            if src_msg is not None:
                result.fields.append(
                    ExtractedField(
                        field_name="budget_per_person_per_day",
                        value=round(pp_pd, 2),
                        confidence=0.6,
                        source_message_id=src_msg.message_id,
                        evidence_snippet=str(fb.get("evidence_snippet")),
                        evidence_source=fb.get("evidence_source"),
                        extractor="rule",
                        member_id=src_msg.member_id,
                        note=assumption,
                    )
                )
                # ensure currency field exists
                if not any(f.field_name == "budget_currency" and f.value == currency for f in result.fields):
                    result.fields.append(
                        ExtractedField(
                            field_name="budget_currency",
                            value=currency,
                            confidence=0.8,
                            source_message_id=src_msg.message_id,
                            evidence_snippet=str(fb.get("evidence_snippet")),
                            evidence_source=fb.get("evidence_source"),
                            extractor="rule",
                            member_id=src_msg.member_id,
                            note="currency stated with budget",
                        )
                    )
                result.assumptions.append(assumption)
        elif fb.get("scope") in {"total", "per_person_trip", "per_day_unspecified", "unknown"}:
            result.assumptions.append(
                f"Budget amount ({fb.get('amount')} {fb.get('currency')}) flagged as {fb.get('scope')}; "
                "not converted to budget_per_person_per_day without known group size and duration."
            )

    return result
