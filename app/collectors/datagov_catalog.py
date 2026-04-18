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


class DataGovCatalogCollector(BaseCollector):
    source_name = "datagov"
    supported_data_types = {"structured_tables", "semi_structured", "time_series", "graph", "text"}
    API_URL = "https://catalog.data.gov/search"

    def source_quality(self, request: TopicRequest) -> float:
        return 0.89 if any(item in request.dataset_types for item in {"structured_tables", "time_series"}) else 0.74

    def collect(self, request: TopicRequest) -> List[CollectedDocument]:
        if requests is None:
            return []
        params = {"q": request.normalized_topic, "per_page": 5}
        try:
            response = requests.get(self.API_URL, params=params, timeout=settings.request_timeout, headers={"User-Agent": settings.user_agent})
            response.raise_for_status()
            packages = response.json().get("results", [])
        except Exception as exc:
            logger.warning("Data.gov collection failed for '%s': %s", request.topic, exc)
            return []

        documents: List[CollectedDocument] = []
        for package in packages:
            title = package.get("title") or package.get("name") or request.topic
            dcat = package.get("dcat") or {}
            resources = dcat.get("distribution", []) or []
            resource_lines = [f"- {item.get('title') or item.get('format') or 'resource'}: {item.get('downloadURL') or item.get('accessURL') or item.get('url') or ''}" for item in resources[:8]]
            tags = ", ".join(package.get("keyword", [])[:8])
            content = "\n".join(
                part for part in [
                    f"Title: {title}",
                    f"Description: {package.get('description') or dcat.get('description', '')}",
                    f"Organization: {(package.get('organization') or {}).get('name') or package.get('publisher', '')}",
                    f"Tags: {tags}",
                    "Resources:\n" + "\n".join(resource_lines) if resource_lines else "",
                ] if part and not part.endswith(": ")
            )
            if len(content.split()) < 20:
                continue
            documents.append(
                CollectedDocument(
                    title=title,
                    url=package.get("landingPage") or dcat.get("landingPage") or f"https://catalog.data.gov/dataset/{package.get('slug', '')}",
                    source=self.source_name,
                    content=content,
                    topic=request.normalized_topic,
                    subtopic="dataset_catalog_record",
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                    metadata={
                        "collector": self.__class__.__name__,
                        "dataset_type": "structured_tables" if "structured_tables" in request.dataset_types else "semi_structured",
                        "package_id": package.get("identifier"),
                        "organization": (package.get("organization") or {}).get("name") or package.get("publisher"),
                        "resources": resources,
                        "license_title": dcat.get("license"),
                        "last_harvested_date": package.get("last_harvested_date"),
                    },
                )
            )
        return documents
