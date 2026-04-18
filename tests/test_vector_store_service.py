from app.domain.models import TextChunk
from app.services.vector_store_service import VectorStoreService
from app.storage.metadata_store import MetadataStore


def test_vector_store_round_trip(tmp_path):
    metadata_store = MetadataStore(tmp_path)
    service = VectorStoreService(tmp_path, metadata_store, dimension=4)
    chunks = [
        TextChunk("1", "u1", "First", "python", "basics", "a", {"source": "seed"}),
        TextChunk("2", "u2", "Second", "python", "advanced", "b", {"source": "seed"}),
    ]
    service.build_index("python", chunks, [[0.1, 0.2, 0.3, 0.4], [0.9, 0.1, 0.0, 0.3]])
    results = service.search("python", [0.1, 0.2, 0.3, 0.4], top_k=1)
    assert results[0].title == "First"
