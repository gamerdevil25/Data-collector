from __future__ import annotations

from datetime import datetime, timezone
from typing import Iterable, List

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
from app.utils.robots import can_fetch

logger = get_logger(__name__)


class DocumentationScraper(BaseCollector):
    source_name = "documentation"
    DOC_HINTS = {
        "python": [
            "https://docs.python.org/3/tutorial/index.html",
            "https://docs.python.org/3/library/functions.html",
            "https://realpython.com/python-first-steps/",
        ],
        "machine learning": [
            "https://scikit-learn.org/stable/user_guide.html",
            "https://developers.google.com/machine-learning/crash-course",
            "https://pytorch.org/tutorials/",
        ],
        "spanish language": [
            "https://en.wikibooks.org/wiki/Spanish",
            "https://studyspanish.com/grammar",
            "https://espanol.lingolia.com/en/grammar",
        ],
    }

    def source_quality(self, request: TopicRequest) -> float:
        normalized = request.normalized_topic
        score = 0.88
        if any(hint in normalized for hint in self.DOC_HINTS):
            score += 0.06
        if any(term in normalized for term in {"python", "machine learning", "language", "tutorial", "documentation"}):
            score += 0.03
        return min(score, 0.97)

    def collect(self, request: TopicRequest) -> List[CollectedDocument]:
        if requests is None:
            return []
        documents: List[CollectedDocument] = []
        for url in self._candidate_urls(request):
            if not can_fetch(url, settings.user_agent, timeout=settings.request_timeout):
                continue
            try:
                response = requests.get(
                    url,
                    timeout=settings.request_timeout,
                    headers={"User-Agent": settings.user_agent},
                )
                response.raise_for_status()
                if BeautifulSoup is not None:
                    soup = BeautifulSoup(response.text, "html.parser")
                    title = soup.title.string.strip() if soup.title and soup.title.string else request.topic
                    content = self._extract_main_text(soup)
                else:
                    title = request.topic
                    content = response.text
                if len(content.split()) < 70:
                    continue
                if self._looks_like_boilerplate(content):
                    continue
                documents.append(
                    CollectedDocument(
                        title=title,
                        url=url,
                        source="documentation",
                        content=content,
                        topic=request.normalized_topic,
                        subtopic="documentation",
                        fetched_at=datetime.now(timezone.utc).isoformat(),
                        metadata={"collector": "DocumentationScraper"},
                    )
                )
            except Exception as exc:
                logger.warning("Documentation scrape failed for '%s': %s", url, exc)
        return documents

    def _candidate_urls(self, request: TopicRequest) -> Iterable[str]:
        yielded = 0
        for hint, urls in self.DOC_HINTS.items():
            if hint in request.normalized_topic:
                for url in urls[: settings.docs_per_topic]:
                    yield url
                    yielded += 1
        if yielded == 0:
            yield "https://en.wikipedia.org/wiki/" + request.normalized_topic.replace(" ", "_")

    def _extract_main_text(self, soup: BeautifulSoup) -> str:
        for selector in ("main", "article", '[role="main"]', ".content", "#content"):
            node = soup.select_one(selector)
            if node is not None:
                return node.get_text(separator=" ", strip=True)
        return soup.get_text(separator=" ", strip=True)

    def _looks_like_boilerplate(self, content: str) -> bool:
        lowered = content.lower()
        boilerplate_hits = sum(
            1
            for term in ("cookie", "privacy policy", "subscribe", "sign up", "advertisement", "remove ads")
            if term in lowered
        )
        return boilerplate_hits >= 2
