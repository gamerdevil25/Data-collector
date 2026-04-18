from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Set

from app.domain.models import CollectedDocument, TopicRequest


class BaseCollector(ABC):
    source_name: str = "generic"
    supported_data_types: Set[str] = {"markdown", "text", "unstructured", "semi_structured", "structured_tables", "time_series", "graph"}

    @abstractmethod
    def collect(self, request: TopicRequest) -> List[CollectedDocument]:
        raise NotImplementedError

    def source_quality(self, request: TopicRequest) -> float:
        return 0.5

    def can_collect(self, request: TopicRequest) -> bool:
        if not request.dataset_types:
            return True
        return bool(set(request.dataset_types) & self.supported_data_types)
