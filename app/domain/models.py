from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class TopicRequest:
    topic: str
    normalized_topic: str
    keywords: List[str]
    dataset_types: List[str] = field(default_factory=list)


@dataclass
class CollectedDocument:
    title: str
    url: str
    source: str
    content: str
    topic: str
    subtopic: Optional[str] = None
    fetched_at: Optional[str] = None
    content_hash: Optional[str] = None
    source_quality: float = 0.0
    content_quality: float = 0.0
    ranking_score: float = 0.0
    quality_tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TextChunk:
    chunk_id: str
    document_url: str
    title: str
    topic: str
    subtopic: str
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SearchResult:
    chunk_id: str
    score: float
    title: str
    url: str
    snippet: str
    metadata: Dict[str, Any]


@dataclass
class Citation:
    chunk_id: str
    title: str
    url: str
    snippet: str
    score: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RagAnswer:
    question: str
    topic: str
    answer: str
    citations: List[Citation]
    confidence: float
    source_count: int


@dataclass
class ArtifactRecord:
    artifact_type: str
    path: str
    size_bytes: int
    modified_at: str
    topic: Optional[str] = None
    related_name: Optional[str] = None


@dataclass
class TopicSummary:
    topic: str
    normalized_topic: str
    root_category: str
    document_count: int
    chunk_count: int
    markdown_file_count: int
    raw_file: Optional[str]
    index_file: Optional[str]
    index_exists: bool
    index_vector_count: int
    index_dimension: Optional[int]
    sources: Dict[str, int] = field(default_factory=dict)
    artifacts: List[ArtifactRecord] = field(default_factory=list)
    artifact_groups: Dict[str, List[ArtifactRecord]] = field(default_factory=dict)
    available_dataset_types: List[str] = field(default_factory=list)


@dataclass
class CorpusStats:
    total_topics: int
    raw_document_count: int
    chunk_count: int
    markdown_file_count: int
    index_file_count: int
    total_bytes: int
    topics: List[str] = field(default_factory=list)
    recent_artifacts: List[ArtifactRecord] = field(default_factory=list)


@dataclass
class IngestionResult:
    topic: str
    collected_documents: int
    markdown_files: List[str]
    chunks: int
    index_name: str
    dataset_types: List[str] = field(default_factory=list)
    generated_artifacts: Dict[str, List[str]] = field(default_factory=dict)
