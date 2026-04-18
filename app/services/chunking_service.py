from __future__ import annotations

from typing import List

from app.domain.models import CollectedDocument, TextChunk
from app.utils.hashing import stable_hash
from app.utils.text import normalize_whitespace


class ChunkingService:
    def split_text(self, text: str, min_words: int = 200, max_words: int = 500) -> list[str]:
        paragraphs = [normalize_whitespace(part) for part in text.splitlines() if part.strip()]
        if not paragraphs:
            paragraphs = [normalize_whitespace(text)]

        expanded_paragraphs: List[str] = []
        for paragraph in paragraphs:
            words = paragraph.split()
            if len(words) <= max_words:
                expanded_paragraphs.append(paragraph)
                continue
            for start in range(0, len(words), max_words):
                expanded_paragraphs.append(" ".join(words[start : start + max_words]))

        chunks: List[str] = []
        current: List[str] = []
        current_words = 0
        for paragraph in expanded_paragraphs:
            paragraph_words = len(paragraph.split())
            if current and current_words + paragraph_words > max_words:
                chunks.append(" ".join(current))
                current = []
                current_words = 0
            current.append(paragraph)
            current_words += paragraph_words
            if current_words >= min_words:
                chunks.append(" ".join(current))
                current = []
                current_words = 0
        if current:
            remainder = " ".join(current)
            if chunks and len(remainder.split()) < min_words:
                chunks[-1] = f"{chunks[-1]} {remainder}".strip()
            else:
                chunks.append(remainder)
        return [normalize_whitespace(chunk) for chunk in chunks if chunk.strip()]

    def chunk_document(self, document: CollectedDocument, subtopic: str) -> List[TextChunk]:
        chunks = []
        for index, text in enumerate(self.split_text(document.content), start=1):
            chunks.append(
                TextChunk(
                    chunk_id=stable_hash(f"{document.url}:{index}:{text[:80]}"),
                    document_url=document.url,
                    title=document.title,
                    topic=document.topic,
                    subtopic=subtopic,
                    text=text,
                    metadata={
                        "source": document.source,
                        "topic": document.topic,
                        "subtopic": subtopic,
                        "timestamp": document.fetched_at or "",
                        "chunk_index": index,
                    },
                )
            )
        return chunks
