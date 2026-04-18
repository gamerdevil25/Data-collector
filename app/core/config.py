from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    root_dir: Path
    data_dir: Path
    raw_dir: Path
    processed_dir: Path
    markdown_dir: Path
    indices_dir: Path
    embedding_model: str
    default_top_k: int
    request_timeout: int
    user_agent: str
    enable_transformers: bool
    docs_per_topic: int

    @classmethod
    def load(cls) -> "Settings":
        root_dir = Path(__file__).resolve().parents[2]
        data_dir = (root_dir / os.getenv("IDC_DATA_DIR", "data")).resolve()
        return cls(
            root_dir=root_dir,
            data_dir=data_dir,
            raw_dir=data_dir / "raw",
            processed_dir=data_dir / "processed",
            markdown_dir=data_dir / "markdown",
            indices_dir=data_dir / "indices",
            embedding_model=os.getenv(
                "IDC_EMBEDDING_MODEL",
                "sentence-transformers/all-MiniLM-L6-v2",
            ),
            default_top_k=int(os.getenv("IDC_DEFAULT_TOP_K", "5")),
            request_timeout=int(os.getenv("IDC_REQUEST_TIMEOUT", "15")),
            user_agent=os.getenv(
                "IDC_USER_AGENT",
                "IntelligentDataCollector/1.0 (+https://example.local)",
            ),
            enable_transformers=os.getenv("IDC_ENABLE_TRANSFORMERS", "0").lower() in {"1", "true", "yes"},
            docs_per_topic=int(os.getenv("IDC_DOCS_PER_TOPIC", "3")),
        )


settings = Settings.load()
