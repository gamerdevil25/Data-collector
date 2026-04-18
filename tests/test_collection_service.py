from __future__ import annotations

from app.collectors.base import BaseCollector
from app.domain.models import CollectedDocument, TopicRequest
from app.services.collection_service import CollectionService


class HighQualityCollector(BaseCollector):
    source_name = "high"

    def source_quality(self, request: TopicRequest) -> float:
        return 0.95

    def collect(self, request: TopicRequest):
        return [
            CollectedDocument(
                title="High quality python guide",
                url="https://example.com/high",
                source="high",
                content=(
                    "Python tutorials with clear explanations and concrete examples help learners understand functions, "
                    "decorators, and data structures. This guide explains practical coding patterns, testing, and "
                    "examples for beginners and intermediate developers."
                ),
                topic=request.normalized_topic,
                subtopic="guide",
            )
        ]


class LowQualityCollector(BaseCollector):
    source_name = "low"

    def source_quality(self, request: TopicRequest) -> float:
        return 0.2

    def collect(self, request: TopicRequest):
        return [
            CollectedDocument(
                title="Spam",
                url="https://example.com/low",
                source="low",
                content="cookie subscribe sign in cookie subscribe sign in cookie subscribe sign in " * 4,
                topic=request.normalized_topic,
                subtopic="spam",
            )
        ]


def test_collection_service_ranks_high_quality_sources_first():
    service = CollectionService([LowQualityCollector(), HighQualityCollector()])
    results = service.collect(TopicRequest("Python programming", "python programming", ["python programming"]))
    assert results[0].source == "high"
    assert results[0].ranking_score >= results[-1].ranking_score


def test_collection_service_filters_low_quality_documents():
    service = CollectionService([LowQualityCollector()])
    results = service.collect(TopicRequest("Python programming", "python programming", ["python programming"]))
    assert results == []
