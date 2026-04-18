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


class WikidataGraphCollector(BaseCollector):
    source_name = "wikidata"
    supported_data_types = {"graph", "semi_structured", "structured_tables", "text"}
    API_URL = "https://www.wikidata.org/w/api.php"

    def source_quality(self, request: TopicRequest) -> float:
        return 0.9 if "graph" in request.dataset_types else 0.72

    def collect(self, request: TopicRequest) -> List[CollectedDocument]:
        if requests is None:
            return []
        params = {
            "action": "wbsearchentities",
            "search": request.normalized_topic,
            "language": "en",
            "format": "json",
            "limit": 8,
            "type": "item",
        }
        try:
            response = requests.get(self.API_URL, params=params, timeout=settings.request_timeout, headers={"User-Agent": settings.user_agent})
            response.raise_for_status()
            entities = response.json().get("search", [])
        except Exception as exc:
            logger.warning("Wikidata collection failed for '%s': %s", request.topic, exc)
            return []

        documents: List[CollectedDocument] = []
        for entity in entities:
            label = entity.get("label") or request.topic
            description = entity.get("description", "")
            aliases = ", ".join(entity.get("aliases", [])[:10])
            content = "\n".join(part for part in [f"Entity: {label}", f"Description: {description}", f"Aliases: {aliases}", f"Wikidata ID: {entity.get('id')}"] if part and not part.endswith(": "))
            if len(content.split()) < 10:
                continue
            documents.append(
                CollectedDocument(
                    title=label,
                    url=entity.get("concepturi", ""),
                    source=self.source_name,
                    content=content,
                    topic=request.normalized_topic,
                    subtopic="knowledge_graph_entity",
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                    metadata={
                        "collector": self.__class__.__name__,
                        "dataset_type": "graph",
                        "entity_id": entity.get("id"),
                        "concepturi": entity.get("concepturi"),
                        "repository": entity.get("repository"),
                    },
                )
            )
        return documents
