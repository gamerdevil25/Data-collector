from __future__ import annotations

from datetime import datetime, timezone
from typing import List

try:
    import requests
except Exception:
    requests = None

from app.collectors.base import BaseCollector
from app.core.config import settings
from app.core.logging import get_logger
from app.domain.models import CollectedDocument, TopicRequest

logger = get_logger(__name__)


class WikipediaApiCollector(BaseCollector):
    source_name = "wikipedia"
    SEARCH_URL = "https://en.wikipedia.org/w/api.php"

    def source_quality(self, request: TopicRequest) -> float:
        score = 0.68
        if "history" in request.normalized_topic or "overview" in request.normalized_topic:
            score += 0.06
        if any(keyword in request.normalized_topic for keyword in {"python", "programming", "machine learning", "language"}):
            score += 0.04
        return min(score, 0.82)

    def collect(self, request: TopicRequest) -> List[CollectedDocument]:
        if requests is None:
            return []
        params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrsearch": request.normalized_topic,
            "gsrlimit": 3,
            "prop": "extracts|info",
            "inprop": "url",
            "explaintext": 1,
            "exintro": 0,
        }
        try:
            response = requests.get(
                self.SEARCH_URL,
                params=params,
                timeout=settings.request_timeout,
                headers={"User-Agent": settings.user_agent},
            )
            response.raise_for_status()
            pages = response.json().get("query", {}).get("pages", {})
        except Exception as exc:
            logger.warning("Wikipedia collection failed for '%s': %s", request.topic, exc)
            return []

        documents: List[CollectedDocument] = []
        for page in pages.values():
            extract = page.get("extract", "").strip()
            if len(extract.split()) < 50:
                continue
            if extract.lower().count("refer to") > 1:
                continue
            documents.append(
                CollectedDocument(
                    title=page.get("title", request.topic),
                    url=page.get("fullurl", ""),
                    source="wikipedia",
                    content=extract,
                    topic=request.normalized_topic,
                    subtopic=page.get("title", request.topic),
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                    metadata={"collector": "WikipediaApiCollector"},
                )
            )
        return documents
