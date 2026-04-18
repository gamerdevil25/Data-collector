from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List

from app.domain.models import TextChunk
from app.storage.file_store import FileStore


class MetadataStore:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.file_store = FileStore()

    def save_chunks(self, topic_slug: str, chunks: List[TextChunk]) -> Path:
        return self.file_store.write_json(self.base_dir / f"{topic_slug}_chunks.json", [asdict(chunk) for chunk in chunks])

    def load_chunks(self, topic_slug: str) -> List[Dict[str, Any]]:
        return self.file_store.read_json(self.base_dir / f"{topic_slug}_chunks.json", default=[])

    def save_index_map(self, topic_slug: str, index_map: List[Dict[str, Any]]) -> Path:
        return self.file_store.write_json(self.base_dir / f"{topic_slug}_index_map.json", index_map)

    def load_index_map(self, topic_slug: str) -> List[Dict[str, Any]]:
        return self.file_store.read_json(self.base_dir / f"{topic_slug}_index_map.json", default=[])
