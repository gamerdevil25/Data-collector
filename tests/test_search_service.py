from app.domain.models import TextChunk
from app.services.embedding_service import EmbeddingService
from app.services.search_service import SearchService
from app.services.vector_store_service import VectorStoreService
from app.storage.metadata_store import MetadataStore


def test_search_service_returns_seeded_match(tmp_path):
    metadata_store = MetadataStore(tmp_path)
    vector_store = VectorStoreService(tmp_path, metadata_store, dimension=384)
    embedding = EmbeddingService(dimension=384)
    chunks = [
        TextChunk(
            chunk_id="decorators",
            document_url="https://example.com/decorators",
            title="Decorators",
            topic="python programming",
            subtopic="intermediate",
            text="Python decorators wrap functions with extra behavior and often use closures.",
            metadata={"source": "seed"},
        )
    ]
    vector_store.build_index("python-programming", chunks, embedding.embed_texts([chunks[0].text]))
    service = SearchService(embedding, vector_store)
    results = service.search("What are Python decorators?")
    assert results
    assert results[0].title == "Decorators"
