import os
import numpy as np
from typing import List, Optional
from openai import OpenAI
from dotenv import load_dotenv
from app.config import settings

load_dotenv()


class EmbeddingService:
    """Generates vector embeddings for query similarity matching."""

    def __init__(self, model_name: str = "text-embedding-3-small"):
        self.api_key = settings.OPENAI_API_KEY or os.getenv("OPENAI_API_KEY")
        self.client = OpenAI(api_key=self.api_key.strip()) if self.api_key and self.api_key.strip() else None
        self.model_name = model_name

    def get_embedding(self, text: str) -> np.ndarray:
        """Generates normalized 1536-dim vector embedding for text."""
        if not text or not text.strip():
            return np.zeros(1536, dtype=np.float32)

        try:
            if self.client:
                response = self.client.embeddings.create(
                    input=text.strip(),
                    model=self.model_name
                )
                vec = np.array(response.data[0].embedding, dtype=np.float32)
                norm = np.linalg.norm(vec)
                return vec / norm if norm > 0 else vec
            else:
                # Deterministic fallback vector generator for testing without API key
                seed_val = abs(hash(text.strip().lower())) % (2**31 - 1)
                rng = np.random.RandomState(seed_val)
                vec = rng.randn(1536).astype(np.float32)
                norm = np.linalg.norm(vec)
                return vec / norm if norm > 0 else vec
        except Exception as e:
            print(f"Embedding Service Exception: {e}")
            seed_val = abs(hash(text.strip().lower())) % (2**31 - 1)
            rng = np.random.RandomState(seed_val)
            vec = rng.randn(1536).astype(np.float32)
            norm = np.linalg.norm(vec)
            return vec / norm if norm > 0 else vec
