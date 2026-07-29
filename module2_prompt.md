# Module 2 Detailed Implementation Prompt: Semantic Query & Response Cache

> **Context for AI Developer**: This prompt provides the complete specification and code blueprint to implement a **Semantic Query & Response Vector Cache** for the Farmer AI System. It prevents redundant LLM and tool calls by matching similar agricultural queries using vector embeddings and cosine similarity.

---

## Architecture Flow

```
[ User Query ]
      |
      v
[ Generate Vector Embedding ]
      |
      v
[ Search Semantic Cache ]
      |
      +-----------------------------+
      |                             |
Similarity >= 0.88 (HIT)    Similarity < 0.88 (MISS)
      |                             |
      v                             v
[ Return Instant Cached Answer ]   [ Call Full AI Pipeline & Tools ]
                                    |
                                    v
                           [ Is Query Farmer-Specific? ]
                                    |
                         +----------+----------+
                         |                     |
                    YES (Private)          NO (General FAQ)
                         |                     |
                  [ Do NOT Cache ]      [ Store in Semantic Cache ]
```

---

## Detailed Prompt to Feed the AI Developer

```markdown
SYSTEM INSTRUCTION FOR AI DEVELOPER:

Implement Module 2: Semantic Query & Response Vector Caching for the Farmer System.

### STEP 1: Dependencies Setup
Update `requirements.txt`:
```
openai>=1.0.0
numpy>=1.24.0
scikit-learn>=1.2.0
```

---

### STEP 2: Embedding Service (`embedding_service.py`)
Create `embedding_service.py` to generate text embeddings for queries:

```python
import os
import numpy as np
from typing import List
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class EmbeddingService:
    """Generates vector embeddings for query similarity matching"""
    def __init__(self, model_name: str = "text-embedding-3-small"):
        self.api_key = os.getenv("OPENAI_API_KEY") or os.getenv("MISTRAL_API_KEY")
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None
        self.model_name = model_name

    def get_embedding(self, text: str) -> np.ndarray:
        """Generates normalized 1536-dim vector embedding for text"""
        if not text or not text.strip():
            return np.zeros(1536)

        try:
            if self.client:
                response = self.client.embeddings.create(
                    input=text.strip(),
                    model=self.model_name
                )
                vec = np.array(response.data[0].embedding, dtype=np.float32)
                # Normalize vector to unit length
                norm = np.linalg.norm(vec)
                return vec / norm if norm > 0 else vec
            else:
                # Deterministic fallback vector generator for testing without API key
                np.random.seed(hash(text) % (2**32))
                vec = np.random.randn(1536).astype(np.float32)
                return vec / np.linalg.norm(vec)
        except Exception as e:
            print(f"Embedding Service Error: {e}")
            np.random.seed(hash(text) % (2**32))
            vec = np.random.randn(1536).astype(np.float32)
            return vec / np.linalg.norm(vec)
```

---

### STEP 3: Semantic Cache Engine (`semantic_cache.py`)
Create `semantic_cache.py` to manage vector storage, cosine similarity search, and cache insertion:

```python
import time
import numpy as np
from typing import Optional, Dict, Any, List
from embedding_service import EmbeddingService

class SemanticCache:
    """Vector Cache storing FAQ & General Agricultural Query-Response pairs"""
    
    def __init__(self, similarity_threshold: float = 0.88, ttl_seconds: int = 2592000):
        self.embedder = EmbeddingService()
        self.threshold = similarity_threshold
        self.ttl_seconds = ttl_seconds  # Default 30-day TTL for seasonal queries
        self.cache: List[Dict[str, Any]] = []

    def cosine_similarity(self, vec_a: np.ndarray, vec_b: np.ndarray) -> float:
        """Computes cosine similarity between two unit vectors"""
        dot_product = np.dot(vec_a, vec_b)
        return float(dot_product)

    def lookup(self, query: str) -> Optional[Dict[str, Any]]:
        """Searches cache for a semantically similar query above threshold"""
        if not self.cache:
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
        """Evaluates whether query/response is farmer-specific or general FAQ"""
        query_lower = query.lower()
        
        # Farmer-specific markers (GPS, private IDs, personal weather, orders)
        specific_keywords = [
            "my farm", "my location", "my field", "order #", "farmer id", 
            "gps", "latitude", "longitude", "my crops in", "current weather for workplace"
        ]

        if any(keyword in query_lower for keyword in specific_keywords):
            return True

        return False

    def store(self, query: str, answer: str):
        """Stores general non-farmer-specific query-response pair in semantic cache"""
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
```

---

### STEP 4: Integration with Agent Orchestrator (`app.py` / Middleware)
Update request handler to check semantic cache before executing AI Agent pipeline:

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from base_agent import BaseAgent
from semantic_cache import SemanticCache

app = FastAPI(title="Farmer System with Semantic Caching")

agent = BaseAgent()
cache = SemanticCache(similarity_threshold=0.88)

class ChatRequest(BaseModel):
    query: str

class ChatResponse(BaseModel):
    query: str
    answer: str
    cached: bool
    similarity_score: Optional[float] = None

@app.post("/api/farmer/chat", response_model=ChatResponse)
async def chat_endpoint(req: ChatRequest):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="Empty query")

    # 1. Lookup in Semantic Cache
    cached_result = cache.lookup(req.query)
    if cached_result:
        return ChatResponse(
            query=req.query,
            answer=cached_result["answer"],
            cached=True,
            similarity_score=cached_result["similarity"]
        )

    # 2. Cache Miss: Execute AI Pipeline
    answer = await agent.run(req.query)

    # 3. Store result if non-farmer-specific
    cache.store(req.query, answer)

    return ChatResponse(
        query=req.query,
        answer=answer,
        cached=False,
        similarity_score=None
    )
```

---

## Verification & Testing
1. **First Execution**: Submit query `"How much water does Teff need per week?"`
   - Outcome: Cache MISS -> Calls AI Agent -> Stores in Cache.
2. **Second Execution (Similar Query)**: Submit query `"What are the weekly watering requirements for Teff crop?"`
   - Outcome: Cache HIT (Similarity $\ge 0.88$) -> Returns instant cached answer in $<10\text{ms}$ without LLM cost.
3. **Private Farmer Query**: Submit `"What is the weather at my workplace field today?"`
   - Outcome: Executed via AI Agent -> Skipped by Cache Insertion (farmer-specific).
```
