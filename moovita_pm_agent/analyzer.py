from __future__ import annotations

import re
from typing import List, Sequence, Set

from moovita_pm_agent.models import ConflictAssessment, DriveDocument, StakeholderMessage

_STOPWORDS: Set[str] = {
    "a",
    "an",
    "and",
    "or",
    "the",
    "to",
    "for",
    "in",
    "on",
    "of",
    "is",
    "are",
    "be",
    "with",
    "that",
    "this",
    "please",
    "can",
    "we",
    "you",
    "it",
}

_REQUEST_MARKERS = (
    "need",
    "require",
    "request",
    "add",
    "include",
    "provide",
    "support",
    "implement",
    "deliver",
    "change",
)

_URGENT_KEYWORDS = ("urgent", "asap", "immediately", "today", "now", "eod", "critical")

_SCOPE_TERMS = ("scope", "out of scope", "excluded", "exclusion", "budget", "boq", "quotation")

_EXPANSION_TERMS = ("additional", "extra", "new feature", "change request", "outside", "expand")


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def _tokenize(text: str) -> List[str]:
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in _STOPWORDS and len(t) > 2]


class ConflictAnalyzer:
    def assess(self, message: StakeholderMessage, documents: Sequence[DriveDocument]) -> ConflictAssessment:
        message_text = _normalize(message.text)
        doc_text = _normalize("\n".join(f"{doc.name}\n{doc.snippet}\n{doc.content}" for doc in documents))
        reasons: List[str] = []
        matched_documents: List[str] = []

        if documents:
            for doc in documents:
                one_doc_text = _normalize(f"{doc.name}\n{doc.snippet}\n{doc.content}")
                overlap = set(_tokenize(message.text)).intersection(set(_tokenize(one_doc_text)))
                if len(overlap) >= 2:
                    matched_documents.append(doc.name)

        requested_items = self._extract_requested_items(message_text)
        missing_items = [item for item in requested_items if not self._is_item_supported(item, doc_text)]

        no_docs = len(documents) == 0
        if no_docs:
            reasons.append("No relevant Drive documents were found for this stakeholder request.")

        if missing_items:
            reasons.append("One or more requested items are not supported by the retrieved documents.")

        budget_scope_conflict = self._looks_like_scope_or_budget_conflict(message_text, doc_text, missing_items)
        if budget_scope_conflict:
            reasons.append("The request appears to expand scope or budget beyond documented provisions.")

        is_conflict = no_docs or bool(missing_items) or budget_scope_conflict
        confidence = self._score_conflict(no_docs, missing_items, budget_scope_conflict, requested_items)
        urgent = is_conflict and self._is_urgent(message_text)

        return ConflictAssessment(
            is_conflict=is_conflict,
            confidence=confidence,
            reasons=reasons,
            missing_requirements=missing_items,
            matched_documents=matched_documents,
            urgent=urgent,
        )

    def _extract_requested_items(self, message_text: str) -> List[str]:
        chunks = re.split(r"[.;,\n]| and ", message_text)
        candidates: List[str] = []
        for raw_chunk in chunks:
            chunk = raw_chunk.strip()
            if not chunk:
                continue
            if any(marker in chunk for marker in _REQUEST_MARKERS):
                candidates.append(chunk)
        # If there are no explicit request markers, still keep the message as one requirement.
        if not candidates and message_text:
            candidates.append(message_text)
        return candidates

    def _is_item_supported(self, item: str, doc_text: str) -> bool:
        item_tokens = _tokenize(item)
        if not item_tokens:
            return True
        hits = sum(1 for token in item_tokens if token in doc_text)
        return hits / len(item_tokens) >= 0.6

    def _looks_like_scope_or_budget_conflict(
        self,
        message_text: str,
        doc_text: str,
        missing_items: Sequence[str],
    ) -> bool:
        has_expansion_signal = any(term in message_text for term in _EXPANSION_TERMS)
        docs_define_scope = any(term in doc_text for term in _SCOPE_TERMS)
        return has_expansion_signal and docs_define_scope and bool(missing_items)

    def _score_conflict(
        self,
        no_docs: bool,
        missing_items: Sequence[str],
        budget_scope_conflict: bool,
        requested_items: Sequence[str],
    ) -> float:
        score = 0.0
        if no_docs:
            score += 0.55
        if requested_items:
            score += min(0.35, 0.35 * (len(missing_items) / max(1, len(requested_items))))
        if budget_scope_conflict:
            score += 0.2
        return min(1.0, score)

    def _is_urgent(self, message_text: str) -> bool:
        return any(keyword in message_text for keyword in _URGENT_KEYWORDS)

