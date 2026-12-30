from __future__ import annotations

from datetime import date
from pathlib import Path

import yaml

from app.onboarding.preference_elicitation.config import load_config
from app.onboarding.preference_elicitation.models import ChatMessage, FieldState, Question, SessionState
from app.onboarding.preference_elicitation.question_templates import TEMPLATES, format_canonical_value, render_question
from app.onboarding.preference_elicitation.session_flow import SessionFlow
from app.onboarding.preference_elicitation.state_store import InMemoryStateStore
from app.onboarding.preference_elicitation.llm_client import FakeLLMClient


CFG = load_config()
REF_DATE = date(2026, 12, 18)


def _is_allowed_si_char(ch: str) -> bool:
    # Sinhala-script characters, ASCII, digits, whitespace, common punctuation and ZWJ.
    code = ord(ch)
    if ch == "\u200d":  # zero-width joiner
        return True
    if 0x0D80 <= code <= 0x0DFF:  # Sinhala block
        return True
    if ch.isascii():
        return True
    return False


def _assert_allowed_si_text(text: str, *, location: str) -> None:
    for idx, ch in enumerate(text):
        if not _is_allowed_si_char(ch):
            raise AssertionError(
                f"Disallowed char in Sinhala/si text at {location}: index={idx} char={ch!r} codepoint=U+{ord(ch):04X}"
            )


def _walk_si_strings(value, *, location: str, under_si_key: bool = False):
    if isinstance(value, dict):
        for k, v in value.items():
            key_is_si = (k == "si") or (isinstance(k, str) and k.lower() == "si")
            _walk_si_strings(v, location=f"{location}.{k}", under_si_key=under_si_key or key_is_si)
    elif isinstance(value, list):
        for i, item in enumerate(value):
            _walk_si_strings(item, location=f"{location}[{i}]", under_si_key=under_si_key)
    elif isinstance(value, str):
        has_sinhala = any(0x0D80 <= ord(ch) <= 0x0DFF for ch in value)
        if under_si_key or has_sinhala:
            _assert_allowed_si_text(value, location=location)


def test_si_templates_and_config_sinhala_strings_use_allowed_chars_only():
    # every "si" template
    for tid, langs in TEMPLATES.items():
        assert "si" in langs, tid
        _assert_allowed_si_text(langs["si"], location=f"template:{tid}.si")

    # every Sinhala string in config.yaml (including strings under si keys)
    config_path = Path("app/onboarding/preference_elicitation/config.yaml")
    data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    _walk_si_strings(data, location="config.yaml")


def _realistic_value(field_name: str):
    values = {
        "trip_type": "family",
        "vibe": "relaxed",
        "duration_days": 5,
        "budget_per_person_per_day": 120.0,
        "group_size": 4,
        "has_children": True,
        "has_elderly": False,
        "avoid_tags": ["nightlife", "crowds"],
        "must_include_areas": ["ella", "kandy"],
        "exclude_areas": ["colombo"],
        "departure_point": "Colombo",
        "start_date": "2026-12-20",
        "end_date": "2026-12-25",
        "budget_currency": "USD",
        "budget_tier": "mid",
        "interest_vector": {"beach": 0.8, "culture_heritage": 0.6},
        "member_top_interests": {"u1": ["beach", "food"]},
        "vibe_phrases": ["calm", "scenic"],
    }
    return values.get(field_name, "sample")


def test_render_every_template_no_true_false_none_or_braces():
    for tid, langs in TEMPLATES.items():
        field_name = tid.rsplit(".", 1)[0]
        kind = tid.rsplit(".", 1)[1]
        for lang in ("en", "si", "mixed"):
            value = _realistic_value(field_name)
            rendered = render_question(
                field_name=field_name,
                reason="needs_confirmation" if kind == "confirm" else ("conflict" if kind == "conflict" else "missing"),
                language=lang,
                confirm_value=value,
                question_number=1,
                session_id="s1",
            ).text
            assert "True" not in rendered, (tid, lang, rendered)
            assert "False" not in rendered, (tid, lang, rendered)
            assert "None" not in rendered, (tid, lang, rendered)
            assert "{" not in rendered, (tid, lang, rendered)
            assert "}" not in rendered, (tid, lang, rendered)

    # boolean rendering is plain yes/no wording per language
    assert format_canonical_value(True, language="en") == "yes"
    assert format_canonical_value(False, language="en") == "no"
    assert format_canonical_value(True, language="si") == "ඔව්"
    assert format_canonical_value(False, language="si") == "ගැහැ"
    assert format_canonical_value(True, language="mixed") == "ow"
    assert format_canonical_value(False, language="mixed") == "naha"


def test_purge_evidence_on_complete_clears_snippets_keeps_source_and_value():
    import copy

    cfg = copy.deepcopy(load_config())
    cfg["session"]["extraction_mode"] = "on_trigger"
    cfg["session"]["purge_messages_on_complete"] = True
    cfg["session"]["purge_evidence_on_complete"] = True
    cfg["fields"]["max_questions_per_session"] = 1

    llm_payload = {
        "trip_type": {"value": "family", "evidence": "family trip"},
        "vibe": {"value": "relaxed", "evidence": "relaxed"},
    }
    store = InMemoryStateStore()
    flow = SessionFlow(config=cfg, store=store, llm_client=FakeLLMClient(llm_payload))
    flow.add_messages("s1", [ChatMessage(message_id="m1", member_id="u1", original_text="family trip relaxed", normalised_text="family trip relaxed", language="en")], reference_date=REF_DATE)
    step = flow.on_trigger("s1", reference_date=REF_DATE)

    # drive to completion
    safety = 0
    while step.question is not None and safety < 5:
        safety += 1
        q = step.question
        ans = "yes" if q.template_id.endswith((".confirm", ".conflict")) else "skip"
        step = flow.answer("s1", ChatMessage(message_id=f"a{safety}", member_id="u1", original_text=ans, normalised_text=ans, language="en"), reference_date=REF_DATE)

    assert step.complete is True
    saved = store.load("s1")
    assert saved is not None
    assert saved.messages == []  # raw messages purged
    # evidence snippets purged but source/value kept
    assert saved.field_states  # still has extracted fields
    for name, st in saved.field_states.items():
        assert st.evidence_snippet is None, name
        # source/value may be present; if it had evidence source before, it's kept
        # value must still exist for known fields
    # at least one field should retain evidence_source and a value
    has_source = any(st.evidence_source is not None for st in saved.field_states.values())
    has_value = any(st.value is not None for st in saved.field_states.values())
    assert has_source
    assert has_value
