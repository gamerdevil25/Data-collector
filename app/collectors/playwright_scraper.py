from __future__ import annotations

from typing import List

from app.collectors.base import BaseCollector
from app.core.logging import get_logger
from app.domain.models import CollectedDocument, TopicRequest

logger = get_logger(__name__)


class PlaywrightScraper(BaseCollector):
    def collect(self, request: TopicRequest) -> List[CollectedDocument]:
        logger.info("Playwright scraper is reserved for dynamic pages for '%s'", request.topic)
        return []
