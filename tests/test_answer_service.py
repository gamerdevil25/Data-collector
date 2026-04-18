from app.domain.models import TextChunk
from app.services.answer_service import AnswerService
from app.services.embedding_service import EmbeddingService
from app.services.search_service import SearchService
from app.services.vector_store_service import VectorStoreService
from app.storage.metadata_store import MetadataStore


def test_answer_service_returns_citations(tmp_path):
    metadata_store = MetadataStore(tmp_path)
    vector_store = VectorStoreService(tmp_path, metadata_store, dimension=384)
    embedding = EmbeddingService(dimension=384, enable_transformers=False)
    chunks = [
        TextChunk(
            chunk_id="decorators",
            document_url="https://example.com/decorators",
            title="Decorators",
            topic="python programming",
            subtopic="intermediate",
            text="Python decorators wrap functions and add behavior such as logging or caching.",
            metadata={"source": "seed", "topic": "python programming"},
        )
    ]
    vectors = embedding.embed_texts([chunks[0].text])
    vector_store.build_index("python-programming", chunks, vectors)

    service = AnswerService(SearchService(embedding, vector_store))
    rag = service.answer("How do Python decorators work?", topic="Python programming", top_k=3)

    assert rag.answer
    assert rag.citations
    assert rag.citations[0].title == "Decorators"
    assert rag.source_count == 1
