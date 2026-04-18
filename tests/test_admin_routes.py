from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

import app.api.routes_admin as routes_admin
from app.api.server import app
from app.domain.models import CollectedDocument, TextChunk
from app.services.admin_service import AdminService
from app.services.vector_store_service import VectorStoreService
from app.storage.metadata_store import MetadataStore


def _write_raw(path: Path, documents: list[CollectedDocument]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps([doc.__dict__ for doc in documents], indent=2), encoding="utf-8")


def _seed_topic(tmp_path: Path) -> AdminService:
    data_dir = tmp_path / "data"
    raw_dir = data_dir / "raw"
    processed_dir = data_dir / "processed"
    markdown_dir = data_dir / "markdown"
    indices_dir = data_dir / "indices"
    for directory in (raw_dir, processed_dir, markdown_dir, indices_dir):
        directory.mkdir(parents=True, exist_ok=True)

    documents = [
        CollectedDocument(
            title="Python Decorators",
            url="https://example.com/decorators",
            source="wikipedia",
            content="Decorators wrap functions with extra behavior. " * 20,
            topic="python programming",
            subtopic="intermediate",
            fetched_at="2026-04-03T00:00:00+00:00",
        ),
        CollectedDocument(
            title="Python Lists",
            url="https://example.com/lists",
            source="documentation",
            content="Lists are mutable sequences. " * 20,
            topic="python programming",
            subtopic="basics",
            fetched_at="2026-04-03T00:00:00+00:00",
        ),
    ]
    _write_raw(raw_dir / "python-programming.json", documents)
    (markdown_dir / "programming_languages" / "python-programming").mkdir(parents=True, exist_ok=True)
    (markdown_dir / "programming_languages" / "python-programming" / "decorators.md").write_text("# Decorators", encoding="utf-8")
    (markdown_dir / "programming_languages" / "python-programming" / "lists.md").write_text("# Lists", encoding="utf-8")

    chunks = [
        TextChunk(
            chunk_id="c1",
            document_url="https://example.com/decorators",
            title="Python Decorators",
            topic="python programming",
            subtopic="intermediate",
            text="Decorators wrap functions with extra behavior. " * 5,
            metadata={"source": "wikipedia", "chunk_index": 1},
        ),
        TextChunk(
            chunk_id="c2",
            document_url="https://example.com/lists",
            title="Python Lists",
            topic="python programming",
            subtopic="basics",
            text="Lists are mutable sequences. " * 5,
            metadata={"source": "documentation", "chunk_index": 1},
        ),
    ]
    metadata_store = MetadataStore(processed_dir)
    VectorStoreService(indices_dir, metadata_store, dimension=4).build_index(
        "python-programming",
        chunks,
        [[0.1, 0.2, 0.3, 0.4], [0.4, 0.3, 0.2, 0.1]],
    )

    return AdminService(
        data_dir=data_dir,
        raw_dir=raw_dir,
        processed_dir=processed_dir,
        markdown_dir=markdown_dir,
        indices_dir=indices_dir,
        metadata_store=metadata_store,
    )


def test_admin_routes_expose_stats_and_topics(tmp_path, monkeypatch):
    service = _seed_topic(tmp_path)
    monkeypatch.setattr(routes_admin, "get_admin_service", lambda: service)
    client = TestClient(app)

    stats_response = client.get("/admin/stats")
    topics_response = client.get("/admin/topics")
    index_response = client.get("/admin/indices/python-programming")
    artifacts_response = client.get("/admin/artifacts/recent")

    assert stats_response.status_code == 200
    assert stats_response.json()["total_topics"] == 1
    assert topics_response.status_code == 200
    assert topics_response.json()["topics"][0]["topic"] == "python-programming"
    assert index_response.status_code == 200
    assert index_response.json()["exists"] is True
    assert artifacts_response.status_code == 200
    assert artifacts_response.json()
