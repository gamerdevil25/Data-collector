from __future__ import annotations

from typing import Any, Dict, List

from pydantic import BaseModel, Field, field_validator

from app.domain.data_types import SUPPORTED_DATA_TYPES, normalize_dataset_types


class TopicIngestRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=120, description="Topic to collect data for.", examples=["Python programming"])
    use_seed_if_empty: bool = True
    dataset_types: List[str] = Field(
        default_factory=list,
        description=(
            "One or more dataset types to collect. Supported values: " + ", ".join(SUPPORTED_DATA_TYPES)
        ),
        examples=[["markdown", "text"], ["structured_tables", "semi_structured", "image"]],
    )

    @field_validator("dataset_types")
    @classmethod
    def validate_dataset_types(cls, value: List[str]) -> List[str]:
        normalized = normalize_dataset_types(value)
        invalid = [item for item in value if item.strip().lower().replace(" ", "_") not in SUPPORTED_DATA_TYPES]
        if invalid:
            raise ValueError(f"Unsupported dataset types: {', '.join(invalid)}")
        return normalized


class SearchQueryRequest(BaseModel):
    query: str = Field(min_length=2, max_length=300)
    topic: str | None = Field(default=None, min_length=2, max_length=120)
    top_k: int = Field(default=5, ge=1, le=20)


class SearchResultSchema(BaseModel):
    chunk_id: str
    score: float
    title: str
    url: str
    snippet: str
    metadata: Dict[str, Any]


class SearchResponse(BaseModel):
    results: List[SearchResultSchema]


class RagCitationSchema(BaseModel):
    chunk_id: str
    title: str
    url: str
    snippet: str
    score: float
    metadata: Dict[str, Any]


class RagAnswerRequest(BaseModel):
    question: str = Field(min_length=2, max_length=300)
    topic: str | None = Field(default=None, min_length=2, max_length=120)
    top_k: int = Field(default=5, ge=1, le=20)


class RagAnswerResponse(BaseModel):
    question: str
    topic: str
    answer: str
    citations: List[RagCitationSchema]
    confidence: float
    source_count: int


class IngestResponse(BaseModel):
    topic: str
    collected_documents: int
    markdown_files: List[str]
    chunks: int
    index_name: str
    dataset_types: List[str]
    generated_artifacts: Dict[str, List[str]]


class ArtifactSchema(BaseModel):
    artifact_type: str
    path: str
    size_bytes: int
    modified_at: str
    topic: str | None = None
    related_name: str | None = None


class CorpusStatsResponse(BaseModel):
    total_topics: int
    raw_document_count: int
    chunk_count: int
    markdown_file_count: int
    index_file_count: int
    total_bytes: int
    topics: List[str]
    recent_artifacts: List[ArtifactSchema]


class HealthResponse(BaseModel):
    status: str
    ready: bool
    data_dir: str
    raw_dir: str
    processed_dir: str
    markdown_dir: str
    indices_dir: str
    indexed_topics: int
    index_files: int
    recent_artifacts: List[ArtifactSchema]


class ReadinessResponse(BaseModel):
    ready: bool
    pipeline_ready: bool
    storage_ready: bool
    search_ready: bool
    data_dir_exists: bool
    raw_dir_exists: bool
    processed_dir_exists: bool
    markdown_dir_exists: bool
    indices_dir_exists: bool
    topic_count: int
    index_count: int
    message: str


class TopicSummaryResponse(BaseModel):
    topic: str
    normalized_topic: str
    root_category: str
    document_count: int
    chunk_count: int
    markdown_file_count: int
    raw_file: str | None
    index_file: str | None
    index_exists: bool
    index_vector_count: int
    index_dimension: int | None
    sources: Dict[str, int]
    artifacts: List[ArtifactSchema]
    artifact_groups: Dict[str, List[ArtifactSchema]]
    available_dataset_types: List[str]


class IndexChunkSchema(BaseModel):
    chunk_id: str
    title: str
    document_url: str
    source: str | None = None
    subtopic: str | None = None
    chunk_index: int | None = None


class IndexInspectionResponse(BaseModel):
    topic: str
    normalized_topic: str
    index_file: str | None
    exists: bool
    vector_count: int
    dimension: int | None
    size_bytes: int
    modified_at: str | None
    sample_chunks: List[IndexChunkSchema]


class AdminTopicsResponse(BaseModel):
    topics: List[TopicSummaryResponse]


class SourceDefinitionSchema(BaseModel):
    key: str
    name: str
    url: str
    access: str
    data_types: List[str]
    collector: str | None
    notes: str
    priority: int
    requires_key: bool
    license_note: str
    docs_url: str | None = None
    status: str


class SourceCatalogResponse(BaseModel):
    sources: List[SourceDefinitionSchema]
    grouped_by_type: Dict[str, List[SourceDefinitionSchema]]
