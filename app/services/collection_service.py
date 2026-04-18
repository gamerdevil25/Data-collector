from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable, List

from app.collectors.base import BaseCollector
from app.collectors.crossref_api import CrossrefCollector
from app.collectors.datagov_catalog import DataGovCatalogCollector
from app.collectors.docs_scraper import DocumentationScraper
from app.collectors.openalex_api import OpenAlexCollector
from app.collectors.openverse_media import OpenverseMediaCollector
from app.collectors.playwright_scraper import PlaywrightScraper
from app.collectors.stackexchange_api import StackExchangeApiCollector
from app.collectors.wikidata_graph import WikidataGraphCollector
from app.collectors.wikimedia_media import WikimediaMediaCollector
from app.collectors.wikipedia_api import WikipediaApiCollector
from app.core.config import settings
from app.core.progress import ProgressReporter
from app.domain.models import CollectedDocument, TopicRequest
from app.services.source_quality_service import SourceQualityService
from app.storage.file_store import FileStore


class CollectionService:
    def __init__(self, collectors: Iterable[BaseCollector] | None = None):
        self.collectors = list(collectors or self._default_collectors())
        self.file_store = FileStore()
        self.quality_service = SourceQualityService()

    def _default_collectors(self) -> list[BaseCollector]:
        return [
            DocumentationScraper(),
            OpenAlexCollector(),
            CrossrefCollector(),
            DataGovCatalogCollector(),
            WikidataGraphCollector(),
            OpenverseMediaCollector(),
            WikipediaApiCollector(),
            StackExchangeApiCollector(),
            WikimediaMediaCollector(),
            PlaywrightScraper(),
        ]

    def collect(self, request: TopicRequest, progress: ProgressReporter | None = None) -> List[CollectedDocument]:
        documents: List[CollectedDocument] = []
        eligible_collectors = [collector for collector in self.collectors if collector.can_collect(request)]
        ordered_collectors = sorted(eligible_collectors, key=lambda collector: collector.source_quality(request), reverse=True)
        if progress is not None:
            progress.emit("collect", f"running {len(ordered_collectors)} collectors for '{request.normalized_topic}' with dataset types {', '.join(request.dataset_types)}")
        for collector in ordered_collectors:
            if progress is not None:
                progress.emit("collect", f"collector {collector.__class__.__name__} starting")
            collected = collector.collect(request)
            for document in collected:
                document.source = getattr(collector, "source_name", document.source)
                document.source_quality = round(float(collector.source_quality(request)), 4)
                document.metadata.setdefault("collector", collector.__class__.__name__)
                document.metadata["source_quality"] = document.source_quality
                document.metadata.setdefault("dataset_type", "text")
            documents.extend(collected)
            if progress is not None:
                progress.emit("collect", f"collector {collector.__class__.__name__} returned {len(collected)} records")
        ranked = self.quality_service.rank_documents(documents, keywords=request.keywords)
        if progress is not None:
            progress.emit("collect", f"quality filter kept {len(ranked)} of {len(documents)} records")
        return ranked

    def save_raw_documents(self, topic_slug: str, documents: List[CollectedDocument]) -> Path:
        path = settings.raw_dir / f"{topic_slug}.json"
        self.file_store.write_text(path, json.dumps([document.__dict__ for document in documents], indent=2))
        return path

    def load_documents(self, path: Path) -> List[CollectedDocument]:
        if not path.exists():
            return []
        payload = json.loads(path.read_text(encoding="utf-8"))
        return [CollectedDocument(**item) for item in payload]
