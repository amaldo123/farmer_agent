import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.embedding_service import EmbeddingService
from app.services.semantic_cache import SemanticCache

client = TestClient(app)


def test_embedding_service():
    service = EmbeddingService()
    vec = service.get_embedding("How to control Coffee Rust?")
    assert vec.shape == (1536,)
    # Verify unit vector normalization
    assert pytest.approx(float(sum(vec**2)), abs=1e-3) == 1.0


def test_semantic_cache_hit_and_miss():
    cache = SemanticCache(similarity_threshold=0.88)
    
    # Lookup on empty cache
    res1 = cache.lookup("How to treat wheat rust?")
    assert res1 is None

    # Store entry
    query = "How to treat wheat rust?"
    answer = "Apply fungicides like Tebuconazole early in spring."
    cache.store(query, answer)

    # Lookup exact query -> Cache HIT
    hit_res = cache.lookup("How to treat wheat rust?")
    assert hit_res is not None
    assert hit_res["hit"] is True
    assert hit_res["similarity"] >= 0.88
    assert hit_res["answer"] == answer


def test_farmer_specific_query_bypass():
    cache = SemanticCache(similarity_threshold=0.88)
    
    private_query = "What is the weather at my field location today?"
    answer = "Sunny 25C"

    assert cache.is_farmer_specific(private_query, answer) is True

    # Try storing private query -> Should be skipped
    cache.store(private_query, answer)
    assert len(cache.cache) == 0


def test_chat_api_semantic_cache():
    q1 = "How much water does Teff need per week?"
    
    res1 = client.post("/api/farmer/chat", json={"query": q1, "language": "en"})
    assert res1.status_code == 200
    data1 = res1.json()
    assert data1["cached"] is False

    # Second call with identical query -> Cache HIT
    res2 = client.post("/api/farmer/chat", json={"query": q1, "language": "en"})
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["cached"] is True
    assert data2["similarity_score"] is not None
    assert data2["similarity_score"] >= 0.88
