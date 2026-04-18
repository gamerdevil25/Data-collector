from __future__ import annotations

from fastapi import APIRouter, Query

from app.domain.schemas import SourceCatalogResponse, SourceDefinitionSchema
from app.services.source_registry_service import SourceRegistryService

router = APIRouter()


@router.get("/catalog", response_model=SourceCatalogResponse)
def source_catalog(
    dataset_type: str | None = Query(default=None),
    active_only: bool = Query(default=False),
) -> SourceCatalogResponse:
    service = SourceRegistryService()
    sources = service.list_sources(dataset_type=dataset_type, active_only=active_only)
    grouped = service.grouped_by_type()
    if dataset_type:
        grouped = {dataset_type: grouped.get(dataset_type, [])}
    if active_only:
        grouped = {key: [source for source in value if source.collector] for key, value in grouped.items()}
    return SourceCatalogResponse(
        sources=[SourceDefinitionSchema(**source.__dict__) for source in sources],
        grouped_by_type={
            key: [SourceDefinitionSchema(**source.__dict__) for source in value]
            for key, value in grouped.items()
        },
    )
