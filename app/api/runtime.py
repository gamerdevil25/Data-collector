from __future__ import annotations

from functools import lru_cache

from app.core.config import settings
from app.services.answer_service import AnswerService
from app.services.admin_service import AdminService
from app.services.embedding_service import EmbeddingService
from app.services.pipeline_service import PipelineService
from app.services.search_service import SearchService
from app.services.vector_store_service import VectorStoreService
from app.storage.metadata_store import MetadataStore


@lru_cache(maxsize=1)
def get_pipeline_service() -> PipelineService:
    return PipelineService()


@lru_cache(maxsize=1)
def get_search_service() -> SearchService:
    return SearchService(
        embedding_service=EmbeddingService(settings.embedding_model),
        vector_store_service=VectorStoreService(
            settings.indices_dir,
            MetadataStore(settings.processed_dir),
        ),
    )


@lru_cache(maxsize=1)
def get_answer_service() -> AnswerService:
    return AnswerService(get_search_service())


@lru_cache(maxsize=1)
def get_admin_service() -> AdminService:
    return AdminService()
