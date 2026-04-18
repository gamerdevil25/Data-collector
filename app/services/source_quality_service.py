from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlparse

from app.domain.models import CollectedDocument
from app.utils.text import (
    has_enough_text,
    keyword_overlap_score,
    normalize_whitespace,
    repeated_token_ratio,
    unique_token_ratio,
)


@dataclass(frozen=True)
class SourceQualityScore:
    score: float
    keep: bool
    reason: str


class SourceQualityService:
    SOURCE_WEIGHTS = {
        "wikipedia": 0.82,
        "documentation": 0.95,
        "stackexchange": 0.86,
        "seed": 0.9,
        "playwright": 0.65,
        "openalex": 0.92,
        "crossref": 0.86,
        "datagov": 0.88,
        "wikidata": 0.86,
        "openverse": 0.82,
        "wikimedia_media": 0.82,
    }

    TRUSTED_DOMAINS = {
        "docs.python.org": 0.98,
        "scikit-learn.org": 0.96,
        "pytorch.org": 0.96,
        "realpython.com": 0.92,
        "wikipedia.org": 0.84,
        "stackoverflow.com": 0.89,
        "wikibooks.org": 0.83,
        "studyspanish.com": 0.88,
        "lingolia.com": 0.87,
        "developers.google.com": 0.94,
        "openalex.org": 0.92,
        "crossref.org": 0.88,
        "api.crossref.org": 0.88,
        "catalog.data.gov": 0.9,
        "wikidata.org": 0.88,
        "openverse.engineering": 0.84,
        "commons.wikimedia.org": 0.86,
    }

    NOISE_PATTERNS = (
        r"cookie",
        r"subscribe",
        r"sign in",
        r"advertis",
        r"privacy policy",
        r"accept all",
        r"newsletter",
        r"remove ads",
        r"terms of service",
        r"all rights reserved",
    )

    def source_quality(self, document: CollectedDocument) -> float:
        return self.score_document(document).score

    def score_document(self, document: CollectedDocument, keywords: list[str] | None = None) -> SourceQualityScore:
        text = normalize_whitespace(document.content)
        if not text:
            return SourceQualityScore(0.0, False, "empty content")
        minimum_words = 8 if document.metadata.get("dataset_type") in {"image", "audio", "video", "graph"} else 20
        if not has_enough_text(text, min_words=minimum_words):
            return SourceQualityScore(0.1, False, "too little text")

        base = self.SOURCE_WEIGHTS.get(document.source, 0.6)
        domain = urlparse(document.url).netloc.lower()
        domain_bonus = max(
            (weight for trusted_domain, weight in self.TRUSTED_DOMAINS.items() if trusted_domain in domain),
            default=0.0,
        )
        word_count = len(text.split())
        unique_ratio = unique_token_ratio(text)
        punctuation_ratio = sum(1 for char in text if char in "!?$%^*") / max(len(text), 1)
        repetition_ratio = repeated_token_ratio(text)
        relevance_bonus = keyword_overlap_score(f"{document.title} {document.content}", keywords or []) if keywords else 0.0
        noise_penalty = 0.0
        lowered = text.lower()
        for pattern in self.NOISE_PATTERNS:
            if re.search(pattern, lowered):
                noise_penalty += 0.08
        if word_count < 40:
            noise_penalty += 0.12
        if repetition_ratio > 0.25:
            noise_penalty += 0.12

        score = min(1.0, base * 0.45 + domain_bonus * 0.25 + min(unique_ratio, 1.0) * 0.15 + min(relevance_bonus, 1.0) * 0.15)
        score -= min(punctuation_ratio, 0.2)
        score -= noise_penalty
        score = max(0.0, min(1.0, score))
        keep = score >= 0.22
        reason = "accepted" if keep else "below quality threshold"
        return SourceQualityScore(score, keep, reason)

    def rank_documents(self, documents: list[CollectedDocument], keywords: list[str] | None = None) -> list[CollectedDocument]:
        scored = [(self.score_document(document, keywords=keywords), document) for document in documents]
        scored = [item for item in scored if item[0].keep]
        scored.sort(key=lambda item: item[0].score, reverse=True)
        for quality, document in scored:
            document.source_quality = quality.score if not document.source_quality else document.source_quality
            document.content_quality = max(document.content_quality, quality.score)
            document.ranking_score = quality.score
            tags = set(document.quality_tags)
            tags.add(quality.reason)
            document.quality_tags = sorted(tags)
            document.metadata["quality_score"] = quality.score
            document.metadata["quality_reason"] = quality.reason
        return [document for _, document in scored]
