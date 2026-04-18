from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Sequence

from app.core.config import settings
from app.core.logging import get_logger
from app.domain.models import ArtifactRecord, CorpusStats, TopicSummary
from app.services.categorization_service import CategorizationService
from app.services.topic_service import TopicService
from app.storage.faiss_store import FaissStore
from app.storage.file_store import FileStore
from app.storage.metadata_store import MetadataStore
from app.utils.text import slugify

logger = get_logger(__name__)


class AdminService:
    def __init__(
        self,
        data_dir: Path | None = None,
        raw_dir: Path | None = None,
        processed_dir: Path | None = None,
        markdown_dir: Path | None = None,
        indices_dir: Path | None = None,
        metadata_store: MetadataStore | None = None,
    ) -> None:
        self.data_dir = data_dir or settings.data_dir
        self.raw_dir = raw_dir or settings.raw_dir
        self.processed_dir = processed_dir or settings.processed_dir
        self.markdown_dir = markdown_dir or settings.markdown_dir
        self.indices_dir = indices_dir or settings.indices_dir
        self.dataset_types_dir = self.processed_dir / "dataset_types"
        self.metadata_store = metadata_store or MetadataStore(self.processed_dir)
        self.topic_service = TopicService()
        self.categorization_service = CategorizationService()
        self.file_store = FileStore()

    def get_corpus_stats(self, recent_limit: int = 25) -> CorpusStats:
        topic_slugs = self._known_topic_slugs()
        return CorpusStats(
            total_topics=len(topic_slugs),
            raw_document_count=self._count_raw_documents(topic_slugs),
            chunk_count=self._count_chunks(topic_slugs),
            markdown_file_count=len(self._iter_files(self.markdown_dir, {".md"})),
            index_file_count=len(self._iter_index_files()),
            total_bytes=self._total_bytes(),
            topics=sorted(topic_slugs),
            recent_artifacts=self.list_recent_artifacts(limit=recent_limit),
        )

    def list_topics(self) -> List[TopicSummary]:
        summaries = [self.get_topic_summary(topic_slug) for topic_slug in self._known_topic_slugs()]
        summaries.sort(key=lambda item: item.topic)
        return summaries

    def get_topic_summary(self, topic: str) -> TopicSummary:
        normalized_topic = self.topic_service.normalize(topic)
        topic_slug = slugify(normalized_topic)
        root_category, slug = self.categorization_service.categorize(normalized_topic)
        raw_documents = self._load_raw_documents(topic_slug)
        chunks = self._load_chunks(topic_slug)
        index_info = self.inspect_index(topic_slug)
        markdown_files = self._markdown_files_for_topic(root_category, slug)
        artifacts = self._artifacts_for_topic(topic_slug, root_category, slug)
        artifact_groups = self._group_artifacts_for_topic(artifacts, topic_slug)
        return TopicSummary(
            topic=topic_slug,
            normalized_topic=normalized_topic,
            root_category=root_category,
            document_count=len(raw_documents),
            chunk_count=len(chunks),
            markdown_file_count=len(markdown_files),
            raw_file=str(self.raw_dir / f"{topic_slug}.json") if (self.raw_dir / f"{topic_slug}.json").exists() else None,
            index_file=index_info["index_file"],
            index_exists=index_info["exists"],
            index_vector_count=index_info["vector_count"],
            index_dimension=index_info["dimension"],
            sources=self._summarize_sources(raw_documents),
            artifacts=artifacts,
            artifact_groups=artifact_groups,
            available_dataset_types=sorted(artifact_groups.keys()),
        )

    def inspect_index(self, topic: str) -> Dict[str, Any]:
        normalized_topic = self.topic_service.normalize(topic)
        topic_slug = slugify(normalized_topic)
        index_path = self._resolve_index_path(topic_slug)
        chunks = self._load_chunks(topic_slug)
        vector_count = len(chunks)
        dimension: int | None = None
        exists = False
        modified_at: str | None = None
        size_bytes = 0

        if index_path is not None and index_path.exists():
            exists = True
            stat = index_path.stat()
            modified_at = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat()
            size_bytes = stat.st_size
            dimension, vector_count = self._read_index_metadata(index_path, fallback_count=vector_count)

        sample_chunks = [
            {
                "chunk_id": chunk["chunk_id"],
                "title": chunk["title"],
                "document_url": chunk["document_url"],
                "source": chunk.get("metadata", {}).get("source"),
                "subtopic": chunk.get("subtopic"),
                "chunk_index": chunk.get("metadata", {}).get("chunk_index"),
            }
            for chunk in chunks[:5]
        ]

        return {
            "topic": topic_slug,
            "normalized_topic": normalized_topic,
            "index_file": str(index_path) if index_path is not None and index_path.exists() else None,
            "exists": exists,
            "vector_count": vector_count,
            "dimension": dimension,
            "size_bytes": size_bytes,
            "modified_at": modified_at,
            "sample_chunks": sample_chunks,
        }

    def list_recent_artifacts(self, limit: int = 25) -> List[ArtifactRecord]:
        artifacts: List[ArtifactRecord] = []
        for path in self._iter_files(self.data_dir, {".json", ".md", ".faiss", ".npy", ".csv", ".txt"}):
            try:
                stat = path.stat()
            except OSError:
                continue
            artifacts.append(
                ArtifactRecord(
                    artifact_type=self._artifact_type(path),
                    path=str(path),
                    size_bytes=stat.st_size,
                    modified_at=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                    topic=self._topic_from_path(path),
                    related_name=path.stem,
                )
            )
        artifacts.sort(key=lambda item: item.modified_at, reverse=True)
        return artifacts[:limit]

    def _known_topic_slugs(self) -> List[str]:
        slugs = set()
        for raw_file in self._iter_files(self.raw_dir, {".json"}):
            slugs.add(raw_file.stem)
        for processed_file in self._iter_files(self.processed_dir, {".json"}):
            if processed_file.name.endswith("_chunks.json"):
                slugs.add(processed_file.name.removesuffix("_chunks.json"))
            if processed_file.name.endswith("_index_map.json"):
                slugs.add(processed_file.name.removesuffix("_index_map.json"))
        if self.dataset_types_dir.exists():
            for dataset_dir in self.dataset_types_dir.iterdir():
                if not dataset_dir.is_dir():
                    continue
                for topic_dir in dataset_dir.iterdir():
                    if topic_dir.is_dir():
                        slugs.add(topic_dir.name)
        for index_file in self._iter_index_files():
            slugs.add(index_file.stem)
        return sorted(slugs)

    def _count_raw_documents(self, topic_slugs: Sequence[str]) -> int:
        return sum(len(self._load_raw_documents(topic_slug)) for topic_slug in topic_slugs)

    def _count_chunks(self, topic_slugs: Sequence[str]) -> int:
        return sum(len(self._load_chunks(topic_slug)) for topic_slug in topic_slugs)

    def _load_raw_documents(self, topic_slug: str) -> List[Dict[str, Any]]:
        path = self.raw_dir / f"{topic_slug}.json"
        payload = self.file_store.read_json(path, default=[])
        return payload if isinstance(payload, list) else []

    def _load_chunks(self, topic_slug: str) -> List[Dict[str, Any]]:
        payload = self.metadata_store.load_chunks(topic_slug)
        return payload if isinstance(payload, list) else []

    def _markdown_files_for_topic(self, root_category: str, slug: str) -> List[Path]:
        topic_dir = self.markdown_dir / root_category / slug
        if not topic_dir.exists():
            return []
        return [path for path in topic_dir.rglob("*.md") if path.is_file()]

    def _dataset_type_files_for_topic(self, topic_slug: str) -> List[Path]:
        if not self.dataset_types_dir.exists():
            return []
        files: List[Path] = []
        for dataset_dir in self.dataset_types_dir.iterdir():
            if not dataset_dir.is_dir():
                continue
            topic_dir = dataset_dir / topic_slug
            if topic_dir.exists():
                files.extend(path for path in topic_dir.rglob("*") if path.is_file())
        return files

    def _artifacts_for_topic(self, topic_slug: str, root_category: str, slug: str) -> List[ArtifactRecord]:
        topic_paths = [
            self.raw_dir / f"{topic_slug}.json",
            self.processed_dir / f"{topic_slug}_chunks.json",
            self.processed_dir / f"{topic_slug}_index_map.json",
            self.indices_dir / f"{topic_slug}.faiss",
            self.indices_dir / f"{topic_slug}.json",
            self.indices_dir / f"{topic_slug}.npy",
        ]
        topic_paths.extend(self._dataset_type_files_for_topic(topic_slug))
        topic_dir = self.markdown_dir / root_category / slug
        if topic_dir.exists():
            topic_paths.extend(path for path in topic_dir.rglob("*.md"))
        artifacts: List[ArtifactRecord] = []
        for path in topic_paths:
            if not path.exists():
                continue
            stat = path.stat()
            artifacts.append(
                ArtifactRecord(
                    artifact_type=self._artifact_type(path),
                    path=str(path),
                    size_bytes=stat.st_size,
                    modified_at=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                    topic=topic_slug,
                    related_name=path.stem,
                )
            )
        artifacts.sort(key=lambda item: item.modified_at, reverse=True)
        return artifacts

    def _group_artifacts_for_topic(self, artifacts: List[ArtifactRecord], topic_slug: str) -> Dict[str, List[ArtifactRecord]]:
        grouped: Dict[str, List[ArtifactRecord]] = {}
        for artifact in artifacts:
            dataset_type = self._dataset_type_for_artifact(Path(artifact.path), topic_slug)
            grouped.setdefault(dataset_type, []).append(artifact)
        for items in grouped.values():
            items.sort(key=lambda item: item.modified_at, reverse=True)
        return dict(sorted(grouped.items(), key=lambda item: item[0]))

    def _dataset_type_for_artifact(self, path: Path, topic_slug: str) -> str:
        try:
            if path.is_relative_to(self.markdown_dir):
                return "markdown"
            if path.is_relative_to(self.dataset_types_dir):
                return path.relative_to(self.dataset_types_dir).parts[0]
            if path.is_relative_to(self.raw_dir):
                return "raw"
            if path.is_relative_to(self.indices_dir):
                return "index"
            if path.name == f"{topic_slug}_chunks.json":
                return "chunks"
            if path.name == f"{topic_slug}_index_map.json":
                return "index_map"
        except Exception:
            return "other"
        return "other"

    def _resolve_index_path(self, topic_slug: str) -> Path | None:
        for suffix in (".faiss", ".json", ".npy"):
            path = self.indices_dir / f"{topic_slug}{suffix}"
            if path.exists():
                return path
        return None

    def _read_index_metadata(self, index_path: Path, fallback_count: int) -> tuple[int | None, int]:
        if index_path.suffix == ".faiss":
            try:
                store = FaissStore(1)
                store.load(index_path)
                if store.index is not None:
                    return getattr(store.index, "d", None), getattr(store.index, "ntotal", fallback_count)
            except Exception as exc:
                logger.warning("Failed to inspect FAISS index %s: %s", index_path, exc)
        return None, fallback_count

    def _iter_files(self, root: Path, suffixes: set[str]) -> List[Path]:
        if not root.exists():
            return []
        return [path for path in root.rglob("*") if path.is_file() and path.suffix.lower() in suffixes]

    def _iter_index_files(self) -> List[Path]:
        return self._iter_files(self.indices_dir, {".faiss", ".json", ".npy"})

    def _total_bytes(self) -> int:
        return sum(
            path.stat().st_size
            for path in self._iter_files(self.data_dir, {".json", ".md", ".faiss", ".npy", ".csv", ".txt"})
            if path.exists()
        )

    def _artifact_type(self, path: Path) -> str:
        if path.suffix == ".md":
            return "markdown"
        if path.suffix == ".faiss":
            return "index"
        if path.suffix == ".csv":
            return "table"
        if path.suffix == ".txt":
            return "text"
        if path.name.endswith("_chunks.json"):
            return "chunks"
        if path.name.endswith("_index_map.json"):
            return "index_map"
        if path.parent == self.raw_dir:
            return "raw"
        if path.parent == self.indices_dir:
            return "index"
        return "processed"

    def _topic_from_path(self, path: Path) -> str | None:
        try:
            if path.is_relative_to(self.markdown_dir):
                parts = path.relative_to(self.markdown_dir).parts
                if len(parts) >= 2:
                    return parts[1]
            if path.is_relative_to(self.dataset_types_dir):
                parts = path.relative_to(self.dataset_types_dir).parts
                if len(parts) >= 2:
                    return parts[1]
            if path.is_relative_to(self.raw_dir):
                return path.stem
            if path.is_relative_to(self.processed_dir):
                stem = path.stem
                if stem.endswith("_chunks"):
                    return stem.removesuffix("_chunks")
                if stem.endswith("_index_map"):
                    return stem.removesuffix("_index_map")
                return stem
            if path.is_relative_to(self.indices_dir):
                return path.stem
        except Exception:
            return None
        return None

    def _summarize_sources(self, raw_documents: List[Dict[str, Any]]) -> Dict[str, int]:
        summary: Dict[str, int] = {}
        for document in raw_documents:
            source = str(document.get("source", "unknown"))
            summary[source] = summary.get(source, 0) + 1
        return summary
