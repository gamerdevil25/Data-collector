from __future__ import annotations

import re
from typing import Iterable, List

try:
    from bs4 import BeautifulSoup
except Exception:
    BeautifulSoup = None

from app.domain.models import CollectedDocument
from app.utils.hashing import stable_hash
from app.utils.text import (
    has_enough_text,
    normalize_whitespace,
    repeated_token_ratio,
    sentence_count,
    unique_token_ratio,
)


class CleaningService:
    def clean_html(self, html: str) -> str:
        if BeautifulSoup is not None:
            soup = BeautifulSoup(html, "html.parser")
            for tag in soup(["script", "style", "noscript", "nav", "footer", "header", "aside"]):
                tag.decompose()
            return normalize_whitespace(soup.get_text(separator=" "))
        stripped = re.sub(
            r"<(script|style|noscript|nav|footer|header|aside)[^>]*>.*?</\1>",
            " ",
            html,
            flags=re.IGNORECASE | re.DOTALL,
        )
        stripped = re.sub(r"<[^>]+>", " ", stripped)
        return normalize_whitespace(stripped)

    def clean_text(self, text: str) -> str:
        text = re.sub(r"<[^>]+>", " ", text)
        return normalize_whitespace(text)

    def clean_document(self, document: CollectedDocument) -> CollectedDocument | None:
        cleaned = self.clean_html(document.content) if "<" in document.content else self.clean_text(document.content)
        quality = self.assess_document_quality(cleaned)
        if quality["quality_score"] < 0.02 or not has_enough_text(cleaned, min_words=25):
            return None
        document.content = cleaned
        document.content_hash = stable_hash(cleaned)
        document.content_quality = quality["quality_score"]
        document.quality_tags = quality["quality_tags"]
        document.metadata.update(quality)
        return document

    def deduplicate(self, documents: Iterable[CollectedDocument]) -> List[CollectedDocument]:
        seen = set()
        unique: List[CollectedDocument] = []
        for document in documents:
            cleaned = self.clean_document(document)
            if cleaned is None or cleaned.content_hash in seen:
                continue
            seen.add(cleaned.content_hash)
            unique.append(cleaned)
        return unique

    def assess_document_quality(self, text: str) -> dict:
        normalized = normalize_whitespace(text)
        word_count = len(normalized.split())
        token_ratio = unique_token_ratio(normalized)
        repeated_ratio = repeated_token_ratio(normalized)
        sentences = sentence_count(normalized)
        lowered = normalized.lower()
        boilerplate_hits = sum(
            1
            for term in ("cookie", "privacy policy", "subscribe", "sign up", "advertisement", "remove ads", "newsletter")
            if term in lowered
        )
        has_links = "http://" in lowered or "https://" in lowered

        word_score = min(word_count / 120.0, 1.0)
        sentence_score = min(sentences / 6.0, 1.0)
        diversity_score = min(token_ratio / 0.35, 1.0)
        repetition_penalty = min(repeated_ratio * 0.8, 1.0)
        boilerplate_penalty = min(boilerplate_hits * 0.22, 1.0)
        link_penalty = 0.12 if has_links and word_count < 80 else 0.0

        quality_score = (
            0.42 * word_score
            + 0.18 * sentence_score
            + 0.28 * diversity_score
            - 0.12 * repetition_penalty
            - boilerplate_penalty
            - link_penalty
        )
        quality_score = max(0.0, min(1.0, quality_score))

        quality_tags = []
        if word_count < 50:
            quality_tags.append("short")
        if repeated_ratio > 0.25:
            quality_tags.append("repetitive")
        if boilerplate_hits:
            quality_tags.append("boilerplate")
        if has_links:
            quality_tags.append("link_heavy")
        if token_ratio > 0.45:
            quality_tags.append("diverse")
        if sentences >= 5:
            quality_tags.append("structured")

        return {
            "quality_score": round(quality_score, 4),
            "quality_tags": quality_tags,
            "word_count": word_count,
            "sentence_count": sentences,
            "unique_token_ratio": round(token_ratio, 4),
            "repeated_token_ratio": round(repeated_ratio, 4),
            "boilerplate_hits": boilerplate_hits,
        }
