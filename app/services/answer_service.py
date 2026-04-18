from __future__ import annotations

from typing import List

from app.domain.models import Citation, RagAnswer, SearchResult
from app.services.search_service import SearchService
from app.utils.text import keyword_overlap_score, normalize_whitespace, tokenize_words


class AnswerService:
    def __init__(self, search_service: SearchService):
        self.search_service = search_service

    def answer(self, question: str, topic: str | None = None, top_k: int = 5) -> RagAnswer:
        results = self._candidate_results(question, topic, top_k)
        results = self._rerank_results(question, results)
        if not results:
            return RagAnswer(
                question=question,
                topic=topic or "unknown",
                answer="I could not find enough indexed material to answer that question yet. Try ingesting the topic first.",
                citations=[],
                confidence=0.0,
                source_count=0,
            )

        citations = [self._to_citation(result) for result in results]
        answer = self._compose_answer(question, results)
        confidence = self._confidence(results)
        return RagAnswer(
            question=question,
            topic=topic or results[0].metadata.get("topic", "unknown"),
            answer=answer,
            citations=citations[:top_k],
            confidence=confidence,
            source_count=min(len(results), top_k),
        )

    def _candidate_results(self, question: str, topic: str | None, top_k: int) -> List[SearchResult]:
        if topic:
            topic_slug = self.search_service.resolve_topic_slug(topic)
            index_map = self.search_service.vector_store_service.metadata_store.load_index_map(topic_slug)
            candidates: List[SearchResult] = []
            question_terms = tokenize_words(question)
            for entry in index_map:
                chunk = entry.get("chunk", {})
                text = chunk.get("text", "")
                metadata = chunk.get("metadata", {})
                lexical = keyword_overlap_score(f"{chunk.get('title', '')} {text}", question_terms)
                source_quality = float(metadata.get("source_quality", 0.0))
                ranking = (0.7 * lexical) + (0.3 * source_quality)
                candidates.append(
                    SearchResult(
                        chunk_id=chunk.get("chunk_id", ""),
                        score=round(1.0 - min(ranking, 1.0), 6),
                        title=chunk.get("title", topic),
                        url=chunk.get("document_url", ""),
                        snippet=text[:220],
                        metadata=metadata | {"text": text},
                    )
                )
            if candidates:
                candidates.sort(key=lambda item: item.score)
                return candidates[: max(top_k * 5, 15)]
        candidate_count = max(top_k * 5, 15)
        return self.search_service.search(question, topic=topic, top_k=candidate_count)

    def _rerank_results(self, question: str, results: List[SearchResult]) -> List[SearchResult]:
        question_terms = tokenize_words(question)

        def score(result: SearchResult) -> float:
            text = f"{result.title} {result.snippet} {result.metadata.get('text', '')}"
            lexical = keyword_overlap_score(text, question_terms)
            embedding = max(0.0, 1.0 / (1.0 + result.score))
            source_bonus = float(result.metadata.get("source_quality", 0.0))
            return (0.45 * lexical) + (0.35 * embedding) + (0.20 * source_bonus)

        return sorted(results, key=score, reverse=True)

    def _to_citation(self, result: SearchResult) -> Citation:
        return Citation(
            chunk_id=result.chunk_id,
            title=result.title,
            url=result.url,
            snippet=result.snippet,
            score=result.score,
            metadata=result.metadata,
        )

    def _compose_answer(self, question: str, results: List[SearchResult]) -> str:
        question_terms = [term for term in normalize_whitespace(question).lower().split() if len(term) > 2]
        ranked_sentences: list[str] = []
        for result in results:
            text = result.metadata.get("text", result.snippet)
            ranked_sentences.extend(self._extract_relevant_sentences(text, question_terms))
        if not ranked_sentences:
            ranked_sentences = [result.snippet for result in results[:3]]

        unique_sentences = []
        seen = set()
        for sentence in ranked_sentences:
            normalized = normalize_whitespace(sentence)
            if normalized and normalized not in seen:
                seen.add(normalized)
                unique_sentences.append(normalized)

        lead = unique_sentences[0] if unique_sentences else "I found relevant context, but could not extract a concise summary."
        supporting = " ".join(unique_sentences[1:3]) if len(unique_sentences) > 1 else ""
        answer = f"{lead} {supporting}".strip()
        if not answer.endswith("."):
            answer += "."
        return answer

    def _extract_relevant_sentences(self, text: str, question_terms: list[str]) -> list[str]:
        sentences = [segment.strip() for segment in text.replace("\n", " ").split(".") if segment.strip()]
        scored = []
        for sentence in sentences:
            lowered = sentence.lower()
            overlap = sum(1 for term in question_terms if term in lowered)
            score = overlap + min(len(sentence.split()) / 40.0, 1.0)
            if score > 0:
                scored.append((score, sentence))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [sentence for _, sentence in scored[:4]]

    def _confidence(self, results: List[SearchResult]) -> float:
        if not results:
            return 0.0
        score_sum = sum(max(0.0, 1.0 / (1.0 + result.score)) for result in results[:3])
        return round(min(1.0, score_sum / 3.0), 3)
