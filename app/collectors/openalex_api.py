from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

try:
    import requests
except Exception:
    requests = None

from app.collectors.base import BaseCollector
from app.core.config import settings
from app.core.logging import get_logger
from app.domain.models import CollectedDocument, TopicRequest

logger = get_logger(__name__)


class OpenAlexCollector(BaseCollector):
    source_name = "openalex"
    supported_data_types = {"markdown", "text", "semi_structured", "structured_tables", "graph"}
    API_URL = "https://api.openalex.org/works"

    def source_quality(self, request: TopicRequest) -> float:
        return 0.93 if any(item in request.dataset_types for item in {"graph", "structured_tables", "semi_structured"}) else 0.88

    def collect(self, request: TopicRequest) -> List[CollectedDocument]:
        if requests is None:
            return []
        params = {
            "search": request.normalized_topic,
            "per-page": 5,
            "sort": "relevance_score:desc",
            "select": "id,doi,display_name,publication_year,abstract_inverted_index,authorships,primary_location,topics,concepts,referenced_works,cited_by_count,open_access",
        }
        try:
            response = requests.get(self.API_URL, params=params, timeout=settings.request_timeout, headers={"User-Agent": settings.user_agent})
            response.raise_for_status()
            results = response.json().get("results", [])
        except Exception as exc:
            logger.warning("OpenAlex collection failed for '%s': %s", request.topic, exc)
            return []

        documents: List[CollectedDocument] = []
        for item in results:
            title = item.get("display_name") or request.topic
            abstract = self._restore_abstract(item.get("abstract_inverted_index") or {})
            authors = ", ".join(
                author.get("author", {}).get("display_name", "")
                for author in item.get("authorships", [])[:8]
                if author.get("author", {}).get("display_name")
            )
            topics = ", ".join(topic.get("display_name", "") for topic in item.get("topics", [])[:5] if topic.get("display_name"))
            content = "\n".join(part for part in [f"Title: {title}", f"Abstract: {abstract}", f"Authors: {authors}", f"Topics: {topics}", f"Cited by: {item.get('cited_by_count', 0)}"] if part and not part.endswith(": "))
            if len(content.split()) < 25:
                continue
            url = item.get("doi") or item.get("id") or ""
            documents.append(
                CollectedDocument(
                    title=title,
                    url=url,
                    source=self.source_name,
                    content=content,
                    topic=request.normalized_topic,
                    subtopic="scholarly_work",
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                    metadata={
                        "collector": self.__class__.__name__,
                        "dataset_type": "graph" if "graph" in request.dataset_types else "text",
                        "openalex_id": item.get("id"),
                        "doi": item.get("doi"),
                        "publication_year": item.get("publication_year"),
                        "cited_by_count": item.get("cited_by_count", 0),
                        "referenced_works": item.get("referenced_works", [])[:25],
                        "open_access": item.get("open_access", {}),
                    },
                )
            )
        return documents

    def _restore_abstract(self, inverted: Dict[str, List[int]]) -> str:
        if not inverted:
            return ""
        positions: Dict[int, str] = {}
        for word, indexes in inverted.items():
            for index in indexes:
                positions[index] = word
        return " ".join(positions[index] for index in sorted(positions))
