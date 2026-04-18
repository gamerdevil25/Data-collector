from __future__ import annotations

from fastapi import APIRouter, Query

from app.api.admin_runtime import get_admin_service
from app.domain.schemas import (
    AdminTopicsResponse,
    ArtifactSchema,
    CorpusStatsResponse,
    IndexChunkSchema,
    IndexInspectionResponse,
    TopicSummaryResponse,
)

router = APIRouter()


def _artifact_groups_payload(groups):
    return {
        name: [ArtifactSchema(**artifact.__dict__) for artifact in artifacts]
        for name, artifacts in groups.items()
    }


@router.get("/stats", response_model=CorpusStatsResponse)
def corpus_stats(limit: int = Query(default=25, ge=1, le=100)) -> CorpusStatsResponse:
    service = get_admin_service()
    stats = service.get_corpus_stats(recent_limit=limit)
    return CorpusStatsResponse(
        total_topics=stats.total_topics,
        raw_document_count=stats.raw_document_count,
        chunk_count=stats.chunk_count,
        markdown_file_count=stats.markdown_file_count,
        index_file_count=stats.index_file_count,
        total_bytes=stats.total_bytes,
        topics=stats.topics,
        recent_artifacts=[ArtifactSchema(**artifact.__dict__) for artifact in stats.recent_artifacts],
    )


@router.get("/topics", response_model=AdminTopicsResponse)
def list_topics() -> AdminTopicsResponse:
    service = get_admin_service()
    summaries = service.list_topics()
    return AdminTopicsResponse(
        topics=[
            TopicSummaryResponse(
                topic=summary.topic,
                normalized_topic=summary.normalized_topic,
                root_category=summary.root_category,
                document_count=summary.document_count,
                chunk_count=summary.chunk_count,
                markdown_file_count=summary.markdown_file_count,
                raw_file=summary.raw_file,
                index_file=summary.index_file,
                index_exists=summary.index_exists,
                index_vector_count=summary.index_vector_count,
                index_dimension=summary.index_dimension,
                sources=summary.sources,
                artifacts=[ArtifactSchema(**artifact.__dict__) for artifact in summary.artifacts],
                artifact_groups=_artifact_groups_payload(summary.artifact_groups),
                available_dataset_types=summary.available_dataset_types,
            )
            for summary in summaries
        ]
    )


@router.get("/topics/{topic}", response_model=TopicSummaryResponse)
def topic_summary(topic: str) -> TopicSummaryResponse:
    service = get_admin_service()
    summary = service.get_topic_summary(topic)
    return TopicSummaryResponse(
        topic=summary.topic,
        normalized_topic=summary.normalized_topic,
        root_category=summary.root_category,
        document_count=summary.document_count,
        chunk_count=summary.chunk_count,
        markdown_file_count=summary.markdown_file_count,
        raw_file=summary.raw_file,
        index_file=summary.index_file,
        index_exists=summary.index_exists,
        index_vector_count=summary.index_vector_count,
        index_dimension=summary.index_dimension,
        sources=summary.sources,
        artifacts=[ArtifactSchema(**artifact.__dict__) for artifact in summary.artifacts],
        artifact_groups=_artifact_groups_payload(summary.artifact_groups),
        available_dataset_types=summary.available_dataset_types,
    )


@router.get("/indices/{topic}", response_model=IndexInspectionResponse)
def inspect_index(topic: str) -> IndexInspectionResponse:
    service = get_admin_service()
    index_info = service.inspect_index(topic)
    return IndexInspectionResponse(
        topic=index_info["topic"],
        normalized_topic=index_info["normalized_topic"],
        index_file=index_info["index_file"],
        exists=index_info["exists"],
        vector_count=index_info["vector_count"],
        dimension=index_info["dimension"],
        size_bytes=index_info["size_bytes"],
        modified_at=index_info["modified_at"],
        sample_chunks=[IndexChunkSchema(**chunk) for chunk in index_info["sample_chunks"]],
    )


@router.get("/artifacts/recent", response_model=list[ArtifactSchema])
def recent_artifacts(limit: int = Query(default=25, ge=1, le=100)) -> list[ArtifactSchema]:
    service = get_admin_service()
    return [ArtifactSchema(**artifact.__dict__) for artifact in service.list_recent_artifacts(limit=limit)]
