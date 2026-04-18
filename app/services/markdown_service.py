from __future__ import annotations

from pathlib import Path
from typing import Iterable, List

from app.domain.models import CollectedDocument
from app.storage.file_store import FileStore
from app.utils.text import slugify


class MarkdownService:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.file_store = FileStore()

    def render_document(self, document: CollectedDocument, topic: str, subtopic: str) -> str:
        lines = [
            f"# {document.title}",
            "",
            f"- Source URL: {document.url}",
            f"- Source: {document.source}",
            f"- Topic: {topic}",
            f"- Subtopic: {subtopic}",
            f"- Fetched At: {document.fetched_at or 'unknown'}",
            "",
            "## Content",
            "",
            document.content,
            "",
        ]
        return "\n".join(lines)

    def save_documents(self, documents: Iterable[CollectedDocument], topic_dir: Path) -> List[str]:
        paths: List[str] = []
        for document in documents:
            filename = f"{slugify(document.title) or 'document'}.md"
            target = topic_dir / filename
            self.file_store.write_text(target, self.render_document(document, document.topic, document.subtopic or "general"))
            paths.append(str(target))
        return paths
