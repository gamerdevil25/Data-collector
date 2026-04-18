from app.domain.models import CollectedDocument
from app.services.chunking_service import ChunkingService


def test_chunking_creates_chunks():
    service = ChunkingService()
    text = " ".join(["python"] * 420)
    chunks = service.split_text(text, min_words=100, max_words=200)
    assert len(chunks) >= 2


def test_chunk_document_metadata():
    service = ChunkingService()
    document = CollectedDocument("Title", "https://example.com", "seed", " ".join(["python"] * 220), "python")
    chunks = service.chunk_document(document, "basics")
    assert chunks[0].metadata["subtopic"] == "basics"
