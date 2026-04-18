from __future__ import annotations

import re

from app.domain.data_types import normalize_dataset_types
from app.domain.models import TopicRequest


class TopicService:
    def normalize(self, topic: str) -> str:
        topic = topic.strip().lower()
        topic = re.sub(r"[^a-z0-9\s_-]", "", topic)
        return re.sub(r"\s+", " ", topic)

    def generate_keywords(self, topic: str) -> list[str]:
        base = self.normalize(topic)
        return [base, f"{base} tutorial", f"{base} documentation", f"learn {base}"]

    def build_request(self, topic: str, dataset_types: list[str] | None = None) -> TopicRequest:
        normalized = self.normalize(topic)
        return TopicRequest(
            topic=topic,
            normalized_topic=normalized,
            keywords=self.generate_keywords(normalized),
            dataset_types=normalize_dataset_types(dataset_types),
        )
