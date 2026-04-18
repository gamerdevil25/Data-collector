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


class OpenverseMediaCollector(BaseCollector):
    source_name = "openverse"
    supported_data_types = {"image", "audio", "semi_structured"}
    BASE_URL = "https://api.openverse.engineering/v1"

    def source_quality(self, request: TopicRequest) -> float:
        return 0.84 if any(item in request.dataset_types for item in {"image", "audio"}) else 0.66

    def collect(self, request: TopicRequest) -> List[CollectedDocument]:
        if requests is None:
            return []
        documents: List[CollectedDocument] = []
        if "image" in request.dataset_types:
            documents.extend(self._search_media("images", request))
        if "audio" in request.dataset_types:
            documents.extend(self._search_media("audio", request))
        return documents

    def _search_media(self, media_type: str, request: TopicRequest) -> List[CollectedDocument]:
        try:
            response = requests.get(
                f"{self.BASE_URL}/{media_type}/",
                params={"q": request.normalized_topic, "page_size": 5},
                timeout=settings.request_timeout,
                headers={"User-Agent": settings.user_agent},
            )
            response.raise_for_status()
            results = response.json().get("results", [])
        except Exception as exc:
            logger.warning("Openverse %s collection failed for '%s': %s", media_type, request.topic, exc)
            return []

        docs: List[CollectedDocument] = []
        dataset_type = "image" if media_type == "images" else "audio"
        for item in results:
            title = item.get("title") or request.topic
            creator = item.get("creator") or "unknown"
            license_name = item.get("license") or "unknown"
            content = f"Title: {title}\nCreator: {creator}\nLicense: {license_name}\nSource: {item.get('foreign_landing_url') or item.get('url') or ''}\nMedia type: {dataset_type}"
            docs.append(
                CollectedDocument(
                    title=title,
                    url=item.get("foreign_landing_url") or item.get("url") or "",
                    source=self.source_name,
                    content=content,
                    topic=request.normalized_topic,
                    subtopic=f"{dataset_type}_media",
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                    metadata={
                        "collector": self.__class__.__name__,
                        "dataset_type": dataset_type,
                        "media_url": item.get("url"),
                        "thumbnail": item.get("thumbnail"),
                        "creator": creator,
                        "license": license_name,
                        "license_url": item.get("license_url"),
                        "provider": item.get("provider"),
                    },
                )
            )
        return docs
