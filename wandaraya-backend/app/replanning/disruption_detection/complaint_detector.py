"""Group-chat complaint detector for disruption detection."""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Tuple

from app.replanning.disruption_detection.utils import load_config

LOGGER = logging.getLogger(__name__)

#: Default category keyword hints (overridable via config complaints.category_keywords).
CATEGORY_KEYWORDS: Dict[str, FrozenSet[str]] = {
    "weather": frozenset(
        {
            "rain", "raining", "flood", "flooded", "hot",
            "cold", "storm", "windy", "sunny", "weather",
        }
    ),
    "attraction": frozenset(
        {
            "closed", "crowded", "boring", "skip", "cancel",
            "expensive", "queue", "packed",
        }
    ),
    "transport": frozenset(
        {
            "late", "stuck", "traffic", "delay", "missed",
            "bus", "train", "taxi", "tuktuk", "tuk", "waiting",
        }
    ),
}

#: Score contribution per matched complaint keyword.
SCORE_PER_KEYWORD = 0.2
#: Extra score when a change request phrase is detected.
CHANGE_REQUEST_BONUS = 0.3
#: Minimum score floor when an explicit report (button) is submitted.
EXPLICIT_SCORE_FLOOR = 0.8
#: Default max message length; longer messages are truncated.
DEFAULT_MAX_MESSAGE_CHARS = 2000

#: Negation words checked immediately before a keyword.
NEGATION_WORDS = frozenset(
    {"not", "no", "never", "dont", "isnt", "arent", "wasnt", "werent"}
)

#: Status vocabulary.
STATUS_OK = "ok"
STATUS_EMPTY = "empty"
STATUS_TRUNCATED = "truncated"


class ComplaintDetector:
    """Scores chat messages for complaint signals."""

    def __init__(self, config: Optional[dict] = None) -> None:
        self.config = config or load_config("config.yaml")
        complaints_config = self.config.get("complaints", {})

        self.keywords: List[str] = [
            self._normalize(k)
            for k in complaints_config.get("keywords", [])
        ]
        self.change_request_keywords: List[str] = [
            self._normalize(k)
            for k in complaints_config.get("change_request_keywords", [])
        ]
        self.max_message_chars = int(
            complaints_config.get(
                "max_message_chars", DEFAULT_MAX_MESSAGE_CHARS
            )
        )
        self.explicit_score_floor = float(
            complaints_config.get(
                "explicit_score_floor", EXPLICIT_SCORE_FLOOR
            )
        )
        category_cfg = complaints_config.get("category_keywords") or {}
        if category_cfg:
            self.category_keywords: Dict[str, FrozenSet[str]] = {
                str(cat): frozenset(
                    self._normalize(str(k)) for k in words
                )
                for cat, words in category_cfg.items()
            }
        else:
            self.category_keywords = dict(CATEGORY_KEYWORDS)

        self.stats: Dict[str, int] = {
            "messages_scored": 0,
            "empty_messages": 0,
            "complaints_detected": 0,
            "change_requests": 0,
            "negated_hits": 0,
            "truncated_messages": 0,
        }

    def monitor(
        self,
        message: str = "",
        explicit: bool = False,
        category_hint: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Reduce a chat message into a complaint signal.

        ``explicit`` marks a user-submitted report (button) — the score is
        floored high and the category is trusted from ``category_hint`` when
        provided. Free-chat auto-scan should pass ``explicit=False``.
        """
        status = STATUS_OK

        if not message:
            self.stats["empty_messages"] += 1
            LOGGER.debug("Complaint detector: empty message")
            return self._empty_signal(status=STATUS_EMPTY)

        text = str(message)
        if len(text) > self.max_message_chars:
            text = text[: self.max_message_chars]
            status = STATUS_TRUNCATED
            self.stats["truncated_messages"] += 1
            LOGGER.warning(
                "Complaint detector: message truncated to %d chars",
                self.max_message_chars,
            )

        normalized = self._normalize(text)
        self.stats["messages_scored"] += 1

        keywords_found, negated = self._keyword_hits_with_negation(
            normalized, self.keywords
        )
        if negated:
            self.stats["negated_hits"] += len(negated)
        change_request = bool(
            self._keyword_hits_with_negation(
                normalized, self.change_request_keywords
            )[0]
        )

        complaint_score = min(
            1.0,
            SCORE_PER_KEYWORD * len(keywords_found)
            + (CHANGE_REQUEST_BONUS if change_request else 0.0),
        )
        if explicit:
            complaint_score = max(complaint_score, self.explicit_score_floor)

        if category_hint:
            category = str(category_hint).lower()
        else:
            category = self._classify_category(normalized)

        if complaint_score > 0.0:
            self.stats["complaints_detected"] += 1
        if change_request:
            self.stats["change_requests"] += 1

        LOGGER.info(
            "Complaint signal: length=%d score=%.2f keywords_count=%d "
            "negated=%d category=%s change_request=%s explicit=%s status=%s",
            len(text),
            complaint_score,
            len(keywords_found),
            len(negated),
            category,
            change_request,
            explicit,
            status,
        )

        return {
            "complaint_score": complaint_score,
            "keywords_found": keywords_found,
            "category": category,
            "change_request": change_request,
            "explicit": bool(explicit),
            "status": status,
        }

    # ------------------------------------------------------------------
    # Normalization
    # ------------------------------------------------------------------
    @staticmethod
    def _normalize(text: str) -> str:
        """Lowercase, strip apostrophes, collapse repeats and whitespace."""
        text = text.lower()
        text = text.replace("'", "").replace("’", "")
        text = re.sub(r"(.)\1{2,}", r"\1", text)  # sooo -> so
        text = re.sub(r"\s+", " ", text).strip()
        return text

    # ------------------------------------------------------------------
    # Category classification
    # ------------------------------------------------------------------
    def _classify_category(self, text: str) -> str:
        """Pick the category with the most keyword hits; ties fall back."""
        hits = {
            category: sum(
                1 for keyword in words if self._contains_keyword(text, keyword)
            )
            for category, words in self.category_keywords.items()
        }
        best = max(hits, key=lambda key: (hits[key], key))
        return best if hits[best] > 0 else "other"

    # ------------------------------------------------------------------
    # Keyword matching with negation
    # ------------------------------------------------------------------
    def _keyword_hits_with_negation(
        self, text: str, keywords: Sequence[str]
    ) -> Tuple[List[str], List[str]]:
        """Return (counted_hits, negated_hits) for the text."""
        counted: List[str] = []
        negated: List[str] = []
        for keyword in keywords:
            spans = self._keyword_spans(text, keyword)
            if not spans:
                continue
            positive = False
            neg = False
            for start, _end in spans:
                if self._is_negated(text, start):
                    neg = True
                else:
                    positive = True
            if positive:
                counted.append(keyword)
            elif neg:
                negated.append(keyword)
        return counted, negated

    @staticmethod
    def _keyword_spans(text: str, keyword: str) -> List[Tuple[int, int]]:
        """All match spans for a keyword (word-boundary for alnum)."""
        if keyword.isalnum():
            pattern = rf"\b{re.escape(keyword)}\b"
            return [
                (m.start(), m.end()) for m in re.finditer(pattern, text)
            ]
        spans: List[Tuple[int, int]] = []
        start = 0
        while True:
            idx = text.find(keyword, start)
            if idx < 0:
                break
            spans.append((idx, idx + len(keyword)))
            start = idx + 1
        return spans

    @staticmethod
    def _contains_keyword(text: str, keyword: str) -> bool:
        """Word-boundary match for plain keywords, substring otherwise."""
        if keyword.isalnum():
            return re.search(
                rf"\b{re.escape(keyword)}\b", text
            ) is not None
        return keyword in text

    @staticmethod
    def _is_negated(text: str, span_start: int) -> bool:
        """True if a negation word appears immediately before the match."""
        before = text[:span_start].strip()
        if not before:
            return False
        words = before.split()
        if not words:
            return False
        return words[-1] in NEGATION_WORDS

    # ------------------------------------------------------------------
    # Empty signal
    # ------------------------------------------------------------------
    @staticmethod
    def _empty_signal(status: str = STATUS_EMPTY) -> Dict[str, Any]:
        return {
            "complaint_score": 0.0,
            "keywords_found": [],
            "category": "other",
            "change_request": False,
            "explicit": False,
            "status": status,
        }