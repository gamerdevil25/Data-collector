from __future__ import annotations

from typing import List

from app.domain.models import SearchResult
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService
from app.utils.text import keyword_overlap_score, slugify, tokenize_words


class SearchService:
    def __init__(self, embedding_service: EmbeddingService, vector_store_service: VectorStoreService):
        self.embedding_service = embedding_service
        self.vector_store_service = vector_store_service

    def search(self, query: str, topic: str | None = None, top_k: int = 5) -> List[SearchResult]:
        topic_slug = slugify(topic) if topic else "python-programming"
        query_vector = self.embedding_service.embed_query(query)
        candidate_count = max(top_k * 10, 50)
        candidates = self.vector_store_service.search(topic_slug, query_vector, top_k=candidate_count)
        return self._rerank(query, candidates)[:top_k]

    def resolve_topic_slug(self, topic: str | None) -> str:
        return slugify(topic) if topic else "python-programming"

    def _rerank(self, query: str, results: List[SearchResult]) -> List[SearchResult]:
        question_terms = tokenize_words(query)
        joined_query = " ".join(question_terms)

        def score(result: SearchResult) -> float:
            title_text = result.title.lower()
            body_text = f"{result.snippet} {result.metadata.get('text', '')}".lower()
            lexical = keyword_overlap_score(f"{title_text} {body_text}", question_terms)
            title_overlap = keyword_overlap_score(title_text, question_terms)
            phrase_bonus = 0.0
            if joined_query and joined_query in body_text:
                phrase_bonus += 0.15
            if any(term in title_text for term in question_terms if len(term) > 3):
                phrase_bonus += 0.2
            embedding = max(0.0, 1.0 / (1.0 + result.score))
            source_bonus = float(result.metadata.get("source_quality", 0.0))
            return (0.4 * lexical) + (0.25 * title_overlap) + (0.2 * embedding) + (0.15 * source_bonus) + phrase_bonus

        return sorted(results, key=score, reverse=True)
