from __future__ import annotations

from pathlib import Path

from app.domain.enums import RootCategory
from app.utils.text import slugify


class CategorizationService:
    PROGRAMMING_TERMS = {"python", "java", "javascript", "programming", "developer", "coding", "rust", "go"}
    LANGUAGE_TERMS = {"english", "spanish", "french", "german", "spoken", "language"}

    def categorize(self, topic: str) -> tuple[str, str]:
        tokens = set(topic.lower().replace("-", " ").split())
        if tokens & self.PROGRAMMING_TERMS:
            root = RootCategory.PROGRAMMING_LANGUAGES.value
        elif tokens & self.LANGUAGE_TERMS:
            root = RootCategory.SPOKEN_LANGUAGES.value
        else:
            root = RootCategory.OTHER_TOPICS.value
        return root, slugify(topic)

    def topic_path(self, base_dir: Path, topic: str) -> Path:
        root, slug = self.categorize(topic)
        return base_dir / root / slug
