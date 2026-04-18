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


class StackExchangeApiCollector(BaseCollector):
    source_name = "stackexchange"
    SEARCH_URL = "https://api.stackexchange.com/2.3/search/advanced"

    def source_quality(self, request: TopicRequest) -> float:
        score = 0.72
        if any(keyword in request.normalized_topic for keyword in {"python", "programming", "code", "developer", "machine learning"}):
            score += 0.12
        return min(score, 0.88)

    def collect(self, request: TopicRequest) -> List[CollectedDocument]:
        if requests is None:
            return []
        params = {
            "order": "desc",
            "sort": "votes",
            "q": request.normalized_topic,
            "accepted": True,
            "site": "stackoverflow",
            "pagesize": 3,
            "filter": "withbody",
        }
        try:
            response = requests.get(
                self.SEARCH_URL,
                params=params,
                timeout=settings.request_timeout,
                headers={"User-Agent": settings.user_agent},
            )
            response.raise_for_status()
            items = response.json().get("items", [])
        except Exception as exc:
            logger.warning("StackExchange collection failed for '%s': %s", request.topic, exc)
            return []

        documents: List[CollectedDocument] = []
        for item in items:
            body = item.get("body_markdown") or item.get("body", "")
            if len(body.split()) < 35:
                continue
            if body.count("<") > 25:
                continue
            documents.append(
                CollectedDocument(
                    title=item.get("title", request.topic),
                    url=item.get("link", ""),
                    source="stackexchange",
                    content=body,
                    topic=request.normalized_topic,
                    subtopic="community_qna",
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                    metadata={"collector": "StackExchangeApiCollector"},
                )
            )
        return documents
