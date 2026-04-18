from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import List

from app.domain.models import SearchResult, TextChunk
from app.storage.faiss_store import FaissStore
from app.storage.metadata_store import MetadataStore
from app.utils.text import first_sentence


class VectorStoreService:
    def __init__(self, indices_dir: Path, metadata_store: MetadataStore, dimension: int = 384):
        self.indices_dir = indices_dir
        self.metadata_store = metadata_store
        self.dimension = dimension

    def build_index(self, topic_slug: str, chunks: List[TextChunk], vectors: list[list[float]]) -> Path:
        store = FaissStore(self.dimension)
        store.add(vectors)
        index_path = self.indices_dir / f"{topic_slug}.faiss"
        store.save(index_path)
        self.metadata_store.save_chunks(topic_slug, chunks)
        self.metadata_store.save_index_map(
            topic_slug,
            [{"row_id": idx, "chunk": asdict(chunk)} for idx, chunk in enumerate(chunks)],
        )
        return index_path

    def search(self, topic_slug: str, query_vector: list[float], top_k: int) -> List[SearchResult]:
        store = FaissStore(self.dimension)
        store.load(self.indices_dir / f"{topic_slug}.faiss")
        distances, indices = store.search(query_vector, top_k=top_k)
        index_map = self.metadata_store.load_index_map(topic_slug)
        rows = {entry["row_id"]: entry["chunk"] for entry in index_map}
        results: List[SearchResult] = []
        for distance, idx in zip(distances[0], indices[0]):
            if idx == -1 or idx not in rows:
                continue
            chunk = rows[idx]
            results.append(
                SearchResult(
                    chunk_id=chunk["chunk_id"],
                    score=float(distance),
                    title=chunk["title"],
                    url=chunk["document_url"],
                    snippet=first_sentence(chunk["text"]),
                    metadata={**chunk["metadata"], "text": chunk["text"]},
                )
            )
        return results
