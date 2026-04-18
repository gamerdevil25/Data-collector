from __future__ import annotations

from typing import List

from app.core.config import settings
from app.core.progress import NullProgressReporter, ProgressReporter
from app.domain.data_types import TEXTUAL_DATA_TYPES, normalize_dataset_types
from app.domain.models import IngestionResult, TextChunk
from app.services.categorization_service import CategorizationService
from app.services.chunking_service import ChunkingService
from app.services.cleaning_service import CleaningService
from app.services.collection_service import CollectionService
from app.services.dataset_materialization_service import DatasetMaterializationService
from app.services.embedding_service import EmbeddingService
from app.services.markdown_service import MarkdownService
from app.services.topic_service import TopicService
from app.services.vector_store_service import VectorStoreService
from app.storage.file_store import FileStore
from app.storage.metadata_store import MetadataStore
from app.utils.text import slugify


class PipelineService:
    def __init__(self) -> None:
        self.topic_service = TopicService()
        self.collection_service = CollectionService()
        self.cleaning_service = CleaningService()
        self.chunking_service = ChunkingService()
        self.categorization_service = CategorizationService()
        self.markdown_service = MarkdownService(settings.markdown_dir)
        self.embedding_service = EmbeddingService(settings.embedding_model)
        self.metadata_store = MetadataStore(settings.processed_dir)
        self.vector_store_service = VectorStoreService(settings.indices_dir, self.metadata_store)
        self.materialization_service = DatasetMaterializationService(settings.processed_dir)
        self.file_store = FileStore()
        for path in [settings.data_dir, settings.raw_dir, settings.processed_dir, settings.markdown_dir, settings.indices_dir]:
            self.file_store.ensure_dir(path)

    def ingest_topic(self, topic: str, use_seed_if_empty: bool = True, progress: ProgressReporter | None = None, dataset_types: list[str] | None = None) -> IngestionResult:
        progress = progress or NullProgressReporter()
        normalized_types = normalize_dataset_types(dataset_types)
        progress.emit("start", f"starting ingestion for '{topic}'")
        topic_request = self.topic_service.build_request(topic, dataset_types=normalized_types)
        topic_slug = slugify(topic_request.normalized_topic)
        progress.emit("normalize", f"normalized topic -> '{topic_request.normalized_topic}'")
        progress.emit("normalize", f"dataset types -> {', '.join(topic_request.dataset_types)}")
        documents = self.collection_service.collect(topic_request, progress=progress)
        if use_seed_if_empty:
            seed_documents = self._load_seed_documents(topic_slug)
            progress.emit("seed", f"loaded {len(seed_documents)} seed documents")
            if documents:
                documents.extend(seed_documents)
            else:
                documents = seed_documents
        progress.emit("clean", f"deduplicating and cleaning {len(documents)} documents")
        cleaned = self.cleaning_service.deduplicate(documents)
        cleaned = self.collection_service.quality_service.rank_documents(cleaned, keywords=topic_request.keywords)
        progress.emit("clean", f"{len(cleaned)} documents survived cleaning and ranking")
        self.collection_service.save_raw_documents(topic_slug, cleaned)

        markdown_files: list[str] = []
        if "markdown" in topic_request.dataset_types:
            progress.emit("markdown", "writing markdown documents")
            topic_dir = self.categorization_service.topic_path(settings.markdown_dir, topic_request.normalized_topic)
            markdown_files = self.markdown_service.save_documents(cleaned, topic_dir)

        textual_docs = [document for document in cleaned if document.metadata.get("dataset_type", "text") in TEXTUAL_DATA_TYPES or document.metadata.get("dataset_type") is None]
        progress.emit("chunk", f"splitting {len(textual_docs)} textual documents into chunks")
        chunks = self._chunk_documents(textual_docs)
        if any(dataset_type in topic_request.dataset_types for dataset_type in TEXTUAL_DATA_TYPES):
            progress.emit("embed", f"embedding {len(chunks)} chunks")
            vectors = self.embedding_service.embed_texts([chunk.text for chunk in chunks]) if chunks else []
            progress.emit("index", f"building vector index with {len(vectors)} vectors")
            index_path = self.vector_store_service.build_index(topic_slug, chunks, vectors)
            index_name = index_path.name
        else:
            vectors = []
            index_name = "not_requested"
            progress.emit("index", "skipping vector index because no textual dataset type was selected")

        generated_artifacts = self.materialization_service.materialize(topic_slug, topic_request.normalized_topic, cleaned, chunks, topic_request.dataset_types, markdown_files)
        progress.emit("done", f"finished ingestion for '{topic_request.normalized_topic}'")
        return IngestionResult(
            topic=topic_request.normalized_topic,
            collected_documents=len(cleaned),
            markdown_files=markdown_files,
            chunks=len(chunks),
            index_name=index_name,
            dataset_types=topic_request.dataset_types,
            generated_artifacts=generated_artifacts,
        )

    def index_existing_topic(self, topic: str, progress: ProgressReporter | None = None) -> IngestionResult:
        progress = progress or NullProgressReporter()
        topic_request = self.topic_service.build_request(topic)
        topic_slug = slugify(topic_request.normalized_topic)
        progress.emit("start", f"rebuilding index for '{topic_request.normalized_topic}'")
        documents = self.collection_service.load_documents(settings.raw_dir / f"{topic_slug}.json")
        progress.emit("load", f"loaded {len(documents)} documents from raw storage")
        cleaned = self.cleaning_service.deduplicate(documents)
        cleaned = self.collection_service.quality_service.rank_documents(cleaned, keywords=topic_request.keywords)
        progress.emit("clean", f"{len(cleaned)} cleaned documents ready for indexing")
        textual_docs = [document for document in cleaned if document.metadata.get("dataset_type", "text") in TEXTUAL_DATA_TYPES or document.metadata.get("dataset_type") is None]
        chunks = self._chunk_documents(textual_docs)
        progress.emit("embed", f"embedding {len(chunks)} chunks")
        vectors = self.embedding_service.embed_texts([chunk.text for chunk in chunks]) if chunks else []
        progress.emit("index", f"building vector index with {len(vectors)} vectors")
        index_path = self.vector_store_service.build_index(topic_slug, chunks, vectors)
        progress.emit("done", f"finished rebuilding index for '{topic_request.normalized_topic}'")
        return IngestionResult(topic=topic_slug, collected_documents=len(cleaned), markdown_files=[], chunks=len(chunks), index_name=index_path.name, dataset_types=topic_request.dataset_types, generated_artifacts={})

    def _chunk_documents(self, documents) -> List[TextChunk]:
        chunks: List[TextChunk] = []
        for document in documents:
            _, subtopic_slug = self.categorization_service.categorize(document.subtopic or document.topic)
            chunks.extend(self.chunking_service.chunk_document(document, subtopic_slug))
        return chunks

    def _load_seed_documents(self, topic_slug: str):
        seed_name = f"seed_{topic_slug.replace('-', '_')}.json"
        return self.collection_service.load_documents(settings.raw_dir / seed_name)
