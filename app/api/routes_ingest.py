from fastapi import APIRouter

from app.api.runtime import get_pipeline_service
from app.core.progress import ConsoleProgressReporter
from app.domain.schemas import IngestResponse, TopicIngestRequest

router = APIRouter()


@router.post(
    "/topic",
    response_model=IngestResponse,
    summary="Collect topic data into one or more dataset types",
    description="Run ingestion for a topic and optionally choose multiple dataset types such as markdown, tables, JSON, media manifests, graph, or time-series outputs.",
)
def ingest_topic(payload: TopicIngestRequest) -> IngestResponse:
    pipeline = get_pipeline_service()
    result = pipeline.ingest_topic(
        payload.topic,
        use_seed_if_empty=payload.use_seed_if_empty,
        progress=ConsoleProgressReporter(prefix="api"),
        dataset_types=payload.dataset_types,
    )
    return IngestResponse(**result.__dict__)
