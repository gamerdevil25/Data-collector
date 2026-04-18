from __future__ import annotations

from functools import lru_cache

from app.core.config import settings
from app.services.admin_service import AdminService
from app.storage.metadata_store import MetadataStore


@lru_cache(maxsize=1)
def get_admin_service() -> AdminService:
    return AdminService(
        data_dir=settings.data_dir,
        raw_dir=settings.raw_dir,
        processed_dir=settings.processed_dir,
        markdown_dir=settings.markdown_dir,
        indices_dir=settings.indices_dir,
        metadata_store=MetadataStore(settings.processed_dir),
    )
