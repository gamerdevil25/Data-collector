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


class WikimediaMediaCollector(BaseCollector):
    source_name = "wikimedia_media"
    supported_data_types = {"image", "audio", "video"}
    SEARCH_URL = "https://commons.wikimedia.org/w/api.php"

    def source_quality(self, request: TopicRequest) -> float:
        return 0.83

    def collect(self, request: TopicRequest) -> List[CollectedDocument]:
        if requests is None or not self.can_collect(request):
            return []
        params = {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrsearch": request.normalized_topic,
            "gsrnamespace": 6,
            "gsrlimit": 12,
            "prop": "imageinfo|info",
            "iiprop": "url|mime|size|extmetadata",
            "inprop": "url",
        }
        try:
            response = requests.get(self.SEARCH_URL, params=params, timeout=settings.request_timeout, headers={"User-Agent": settings.user_agent})
            response.raise_for_status()
            pages = response.json().get("query", {}).get("pages", {})
        except Exception as exc:
            logger.warning("Wikimedia media collection failed for '%s': %s", request.topic, exc)
            return []

        documents: List[CollectedDocument] = []
        for page in pages.values():
            imageinfo = (page.get("imageinfo") or [{}])[0]
            mime = str(imageinfo.get("mime", "")).lower()
            dataset_type = self._dataset_type_for_mime(mime)
            if dataset_type is None or dataset_type not in request.dataset_types:
                continue
            description = imageinfo.get("extmetadata", {}).get("ImageDescription", {}).get("value", "")
            artist = imageinfo.get("extmetadata", {}).get("Artist", {}).get("value", "")
            license_short = imageinfo.get("extmetadata", {}).get("LicenseShortName", {}).get("value", "")
            content = " ".join(part for part in [page.get("title", ""), description, artist, license_short] if part).strip() or page.get("title", request.topic)
            documents.append(
                CollectedDocument(
                    title=page.get("title", request.topic),
                    url=imageinfo.get("descriptionurl") or page.get("fullurl", ""),
                    source=self.source_name,
                    content=content,
                    topic=request.normalized_topic,
                    subtopic=dataset_type,
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                    metadata={
                        "dataset_type": dataset_type,
                        "media_url": imageinfo.get("url"),
                        "mime": mime,
                        "size": imageinfo.get("size"),
                        "collector": "WikimediaMediaCollector",
                    },
                )
            )
        return documents

    def _dataset_type_for_mime(self, mime: str) -> str | None:
        if mime.startswith("image/"):
            return "image"
        if mime.startswith("audio/"):
            return "audio"
        if mime.startswith("video/"):
            return "video"
        return None
