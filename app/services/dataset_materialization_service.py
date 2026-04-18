from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List

from app.domain.models import CollectedDocument, TextChunk
from app.storage.file_store import FileStore
from app.utils.text import slugify


class DatasetMaterializationService:
    def __init__(self, processed_dir: Path):
        self.processed_dir = processed_dir
        self.file_store = FileStore()

    def materialize(
        self,
        topic_slug: str,
        topic_name: str,
        documents: List[CollectedDocument],
        chunks: List[TextChunk],
        dataset_types: List[str],
        markdown_files: List[str],
    ) -> Dict[str, List[str]]:
        artifacts: Dict[str, List[str]] = {"markdown": markdown_files[:] if "markdown" in dataset_types else []}
        for dataset_type in dataset_types:
            if dataset_type == "markdown":
                continue
            writer = getattr(self, f"_write_{dataset_type}", None)
            if writer is None:
                continue
            artifacts[dataset_type] = writer(topic_slug, topic_name, documents, chunks)
        return artifacts

    def _target_dir(self, dataset_type: str, topic_slug: str) -> Path:
        path = self.processed_dir / "dataset_types" / dataset_type / topic_slug
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _write_structured_tables(self, topic_slug: str, topic_name: str, documents: List[CollectedDocument], chunks: List[TextChunk]) -> List[str]:
        target_dir = self._target_dir("structured_tables", topic_slug)
        docs_csv = target_dir / "documents.csv"
        chunks_csv = target_dir / "chunks.csv"
        with docs_csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["title", "url", "source", "topic", "subtopic", "source_quality", "content_quality", "dataset_type"])
            writer.writeheader()
            for document in documents:
                writer.writerow({
                    "title": document.title,
                    "url": document.url,
                    "source": document.source,
                    "topic": document.topic,
                    "subtopic": document.subtopic or "general",
                    "source_quality": document.source_quality,
                    "content_quality": document.content_quality,
                    "dataset_type": document.metadata.get("dataset_type", "text"),
                })
        with chunks_csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["chunk_id", "title", "topic", "subtopic", "source", "chunk_index"])
            writer.writeheader()
            for chunk in chunks:
                writer.writerow({
                    "chunk_id": chunk.chunk_id,
                    "title": chunk.title,
                    "topic": chunk.topic,
                    "subtopic": chunk.subtopic,
                    "source": chunk.metadata.get("source", "unknown"),
                    "chunk_index": chunk.metadata.get("chunk_index", 0),
                })
        return [str(docs_csv), str(chunks_csv)]

    def _write_semi_structured(self, topic_slug: str, topic_name: str, documents: List[CollectedDocument], chunks: List[TextChunk]) -> List[str]:
        target_dir = self._target_dir("semi_structured", topic_slug)
        documents_path = target_dir / "documents.json"
        chunks_path = target_dir / "chunks.json"
        self.file_store.write_json(documents_path, [document.__dict__ for document in documents])
        self.file_store.write_json(chunks_path, [chunk.__dict__ for chunk in chunks])
        return [str(documents_path), str(chunks_path)]

    def _write_unstructured(self, topic_slug: str, topic_name: str, documents: List[CollectedDocument], chunks: List[TextChunk]) -> List[str]:
        target_dir = self._target_dir("unstructured", topic_slug)
        path = target_dir / "corpus.txt"
        content = "\n\n".join(f"{document.title}\n{document.content}" for document in documents)
        self.file_store.write_text(path, content)
        return [str(path)]

    def _write_text(self, topic_slug: str, topic_name: str, documents: List[CollectedDocument], chunks: List[TextChunk]) -> List[str]:
        target_dir = self._target_dir("text", topic_slug)
        paths: List[str] = []
        for document in documents:
            filename = f"{slugify(document.title) or 'document'}.txt"
            target = target_dir / filename
            self.file_store.write_text(target, document.content)
            paths.append(str(target))
        return paths

    def _write_image(self, topic_slug: str, topic_name: str, documents: List[CollectedDocument], chunks: List[TextChunk]) -> List[str]:
        return self._write_media_manifest("image", topic_slug, documents)

    def _write_audio(self, topic_slug: str, topic_name: str, documents: List[CollectedDocument], chunks: List[TextChunk]) -> List[str]:
        return self._write_media_manifest("audio", topic_slug, documents)

    def _write_video(self, topic_slug: str, topic_name: str, documents: List[CollectedDocument], chunks: List[TextChunk]) -> List[str]:
        return self._write_media_manifest("video", topic_slug, documents)

    def _write_time_series(self, topic_slug: str, topic_name: str, documents: List[CollectedDocument], chunks: List[TextChunk]) -> List[str]:
        target_dir = self._target_dir("time_series", topic_slug)
        path = target_dir / "timeline.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["fetched_at", "title", "source", "content_quality", "source_quality"])
            writer.writeheader()
            for document in documents:
                writer.writerow({
                    "fetched_at": document.fetched_at or "",
                    "title": document.title,
                    "source": document.source,
                    "content_quality": document.content_quality,
                    "source_quality": document.source_quality,
                })
        return [str(path)]

    def _write_graph(self, topic_slug: str, topic_name: str, documents: List[CollectedDocument], chunks: List[TextChunk]) -> List[str]:
        target_dir = self._target_dir("graph", topic_slug)
        nodes_path = target_dir / "nodes.json"
        edges_path = target_dir / "edges.json"
        nodes = [{"id": topic_slug, "label": topic_name, "type": "topic"}]
        edges = []
        seen_sources = set()
        for document in documents:
            source_id = f"source:{document.source}"
            if source_id not in seen_sources:
                seen_sources.add(source_id)
                nodes.append({"id": source_id, "label": document.source, "type": "source"})
                edges.append({"source": topic_slug, "target": source_id, "type": "has_source"})
            doc_id = f"doc:{slugify(document.title)}"
            nodes.append({"id": doc_id, "label": document.title, "type": document.metadata.get("dataset_type", "document")})
            edges.append({"source": source_id, "target": doc_id, "type": "contains"})
        self.file_store.write_json(nodes_path, nodes)
        self.file_store.write_json(edges_path, edges)
        return [str(nodes_path), str(edges_path)]

    def _write_media_manifest(self, dataset_type: str, topic_slug: str, documents: List[CollectedDocument]) -> List[str]:
        target_dir = self._target_dir(dataset_type, topic_slug)
        path = target_dir / f"{dataset_type}_manifest.json"
        payload = [
            {
                "title": document.title,
                "url": document.url,
                "topic": document.topic,
                "source": document.source,
                "media_url": document.metadata.get("media_url"),
                "mime": document.metadata.get("mime"),
                "size": document.metadata.get("size"),
            }
            for document in documents
            if document.metadata.get("dataset_type") == dataset_type
        ]
        self.file_store.write_json(path, payload)
        return [str(path)]
