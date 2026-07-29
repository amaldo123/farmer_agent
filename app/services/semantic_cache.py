import time
import numpy as np
from typing import Optional, Dict, Any, List
from app.services.embedding_service import EmbeddingService


class SemanticCache:
    """Vector Cache storing FAQ & General Agricultural Query-Response pairs."""

    def __init__(self, similarity_threshold: float = 0.88, ttl_seconds: int = 2592000):
        self.embedder = EmbeddingService()
        self.threshold = similarity_threshold
        self.ttl_seconds = ttl_seconds  # Default 30-day TTL for seasonal queries
        self.cache: List[Dict[str, Any]] = []

    def cosine_similarity(self, vec_a: np.ndarray, vec_b: np.ndarray) -> float:
        """Computes cosine similarity between two unit vectors."""
        dot_product = np.dot(vec_a, vec_b)
        return float(dot_product)

    def lookup(self, query: str) -> Optional[Dict[str, Any]]:
        """Searches cache for a semantically similar query above threshold."""
        if not self.cache or not query or not query.strip():
            return None

        query_vec = self.embedder.get_embedding(query)
        now = time.time()

        best_match = None
        highest_score = -1.0

        # Purge expired entries while searching
        active_entries = []
        for entry in self.cache:
            if now - entry["timestamp"] > self.ttl_seconds:
                continue
            active_entries.append(entry)

            score = self.cosine_similarity(query_vec, entry["vector"])
            if score > highest_score:
                highest_score = score
                best_match = entry

        self.cache = active_entries

        if highest_score >= self.threshold and best_match:
            print(f"DEBUG: Semantic Cache HIT (Score: {highest_score:.4f})")
            return {
                "hit": True,
                "similarity": highest_score,
                "matched_query": best_match["query"],
                "answer": best_match["answer"],
                "cached_at": best_match["timestamp"]
            }

        print(f"DEBUG: Semantic Cache MISS (Best Score: {highest_score:.4f})")
        return None

    def is_farmer_specific(self, query: str, answer: str) -> bool:
        """Evaluates whether query/response is farmer-specific or general FAQ."""
        query_lower = query.lower()

        specific_keywords = [
            "my farm", "my location", "my field", "order #", "farmer id",
            "gps", "latitude", "longitude", "my crops in", "current weather for"
        ]

        if any(keyword in query_lower for keyword in specific_keywords):
            return True

        return False

    def store(self, query: str, answer: str):
        """Stores general non-farmer-specific query-response pair in semantic cache."""
        if not query or not query.strip() or not answer or not answer.strip():
            return

        if self.is_farmer_specific(query, answer):
            print("DEBUG: Skipping cache store - Query is farmer-specific/private.")
            return

        query_vec = self.embedder.get_embedding(query)
        entry = {
            "query": query.strip(),
            "vector": query_vec,
            "answer": answer.strip(),
            "timestamp": time.time()
        }
        self.cache.append(entry)
        print(f"DEBUG: Successfully stored general agricultural query in Semantic Cache. (Total cached: {len(self.cache)})")
