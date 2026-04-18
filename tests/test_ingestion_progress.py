from __future__ import annotations

from pathlib import Path

from app.core.progress import ConsoleProgressReporter
from app.domain.models import CollectedDocument, TextChunk
from app.services.pipeline_service import PipelineService


def test_ingestion_emits_progress_steps(tmp_path, monkeypatch, capsys):
    pipeline = PipelineService()

    document = CollectedDocument(
        title="Python Decorators",
        url="https://example.com/decorators",
        source="seed",
        content="Decorators wrap functions and add behavior. " * 20,
        topic="python programming",
        subtopic="intermediate",
        fetched_at="2026-04-03T00:00:00+00:00",
    )

    def collect(request, progress=None):
        if progress is not None:
            progress.emit("collect", "running 1 collectors for 'python programming'")
            progress.emit("collect", "collector FakeCollector returned 1 documents")
        return [document]

    monkeypatch.setattr(pipeline.collection_service, "collect", collect)
    monkeypatch.setattr(pipeline, "_load_seed_documents", lambda topic_slug: [])
    monkeypatch.setattr(pipeline.cleaning_service, "deduplicate", lambda docs: docs)
    monkeypatch.setattr(
        pipeline.collection_service.quality_service,
        "rank_documents",
        lambda docs, keywords=None: docs,
    )
    monkeypatch.setattr(pipeline.collection_service, "save_raw_documents", lambda *args, **kwargs: Path(tmp_path / "raw.json"))
    monkeypatch.setattr(pipeline.markdown_service, "save_documents", lambda docs, topic_dir: [str(tmp_path / "decorators.md")])
    monkeypatch.setattr(
        pipeline,
        "_chunk_documents",
        lambda docs: [
            TextChunk(
                chunk_id="chunk-1",
                document_url=document.url,
                title=document.title,
                topic=document.topic,
                subtopic=document.subtopic or "general",
                text=document.content,
                metadata={"source": document.source, "topic": document.topic},
            )
        ],
    )
    monkeypatch.setattr(pipeline.embedding_service, "embed_texts", lambda texts: [[0.1] * 384 for _ in texts])
    monkeypatch.setattr(pipeline.vector_store_service, "build_index", lambda topic_slug, chunks, vectors: Path(tmp_path / "python-programming.faiss"))

    result = pipeline.ingest_topic("Python programming", progress=ConsoleProgressReporter(prefix="test"))
    output = capsys.readouterr().out

    assert result.chunks == 1
    assert "[test:start]" in output
    assert "[test:normalize]" in output
    assert "[test:collect]" in output
    assert "[test:clean]" in output
    assert "[test:markdown]" in output
    assert "[test:chunk]" in output
    assert "[test:embed]" in output
    assert "[test:index]" in output
    assert "[test:done]" in output
