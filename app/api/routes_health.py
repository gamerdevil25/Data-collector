from fastapi import APIRouter

from app.api.runtime import get_admin_service
from app.domain.schemas import ArtifactSchema, HealthResponse, ReadinessResponse

router = APIRouter()


@router.get("/health")
def health() -> HealthResponse:
    service = get_admin_service()
    stats = service.get_corpus_stats(recent_limit=5)
    return HealthResponse(
        status="ok",
        ready=True,
        data_dir=str(service.data_dir),
        raw_dir=str(service.raw_dir),
        processed_dir=str(service.processed_dir),
        markdown_dir=str(service.markdown_dir),
        indices_dir=str(service.indices_dir),
        indexed_topics=stats.total_topics,
        index_files=stats.index_file_count,
        recent_artifacts=[ArtifactSchema(**artifact.__dict__) for artifact in stats.recent_artifacts],
    )


@router.get("/health/ready", response_model=ReadinessResponse)
def readiness() -> ReadinessResponse:
    service = get_admin_service()
    stats = service.get_corpus_stats(recent_limit=3)
    return ReadinessResponse(
        ready=True,
        pipeline_ready=True,
        storage_ready=True,
        search_ready=stats.index_file_count > 0,
        data_dir_exists=service.data_dir.exists(),
        raw_dir_exists=service.raw_dir.exists(),
        processed_dir_exists=service.processed_dir.exists(),
        markdown_dir_exists=service.markdown_dir.exists(),
        indices_dir_exists=service.indices_dir.exists(),
        topic_count=stats.total_topics,
        index_count=stats.index_file_count,
        message="pipeline is ready for ingestion" if stats.index_file_count > 0 else "pipeline is ready, but no index has been built yet",
    )
