from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import List

try:
    import requests
except Exception:
    requests = None

try:
    from bs4 import BeautifulSoup
except Exception:
    BeautifulSoup = None

from app.collectors.base import BaseCollector
from app.core.config import settings
from app.core.logging import get_logger
from app.domain.models import CollectedDocument, TopicRequest

logger = get_logger(__name__)


class CrossrefCollector(BaseCollector):
    source_name = "crossref"
    supported_data_types = {"markdown", "text", "semi_structured", "structured_tables"}
    API_URL = "https://api.crossref.org/works"

    def source_quality(self, request: TopicRequest) -> float:
        return 0.86

    def collect(self, request: TopicRequest) -> List[CollectedDocument]:
        if requests is None:
            return []
        params = {"query": request.normalized_topic, "rows": 5, "sort": "score", "order": "desc"}
        try:
            response = requests.get(self.API_URL, params=params, timeout=settings.request_timeout, headers={"User-Agent": settings.user_agent})
            response.raise_for_status()
            items = response.json().get("message", {}).get("items", [])
        except Exception as exc:
            logger.warning("Crossref collection failed for '%s': %s", request.topic, exc)
            return []

        documents: List[CollectedDocument] = []
        for item in items:
            title = self._first(item.get("title")) or request.topic
            abstract = self._clean_abstract(item.get("abstract", ""))
            subjects = ", ".join(item.get("subject", [])[:8])
            publisher = item.get("publisher", "")
            content = "\n".join(part for part in [f"Title: {title}", f"Abstract: {abstract}", f"Publisher: {publisher}", f"Subjects: {subjects}"] if part and not part.endswith(": "))
            if len(content.split()) < 20:
                continue
            documents.append(
                CollectedDocument(
                    title=title,
                    url=item.get("URL", ""),
                    source=self.source_name,
                    content=content,
                    topic=request.normalized_topic,
                    subtopic=item.get("type", "crossref_work"),
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                    metadata={
                        "collector": self.__class__.__name__,
                        "dataset_type": "text",
                        "doi": item.get("DOI"),
                        "type": item.get("type"),
                        "publisher": publisher,
                        "license": item.get("license", []),
                        "score": item.get("score"),
                    },
                )
            )
        return documents

    def _first(self, value):
        return value[0] if isinstance(value, list) and value else value

    def _clean_abstract(self, abstract: str) -> str:
        if not abstract:
            return ""
        if BeautifulSoup is not None:
            return BeautifulSoup(abstract, "html.parser").get_text(" ", strip=True)
        return re.sub(r"<[^>]+>", " ", abstract).strip()
