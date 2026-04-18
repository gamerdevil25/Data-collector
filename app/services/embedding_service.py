from __future__ import annotations

import math
import re
from typing import List

from app.core.config import settings
from app.core.logging import get_logger
from app.utils.hashing import stable_hash

logger = get_logger(__name__)

try:
    from sentence_transformers import SentenceTransformer
except Exception:
    SentenceTransformer = None


class EmbeddingService:
    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        dimension: int = 384,
        enable_transformers: bool | None = None,
    ):
        self.dimension = dimension
        self.model_name = model_name
        self.enable_transformers = settings.enable_transformers if enable_transformers is None else enable_transformers
        self.model = None

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        self._ensure_model()
        if self.model is not None:
            return self.model.encode(texts, convert_to_numpy=True).tolist()
        return [self._fallback_embedding(text) for text in texts]

    def embed_query(self, query: str) -> list[float]:
        return self.embed_texts([query])[0]

    def _fallback_embedding(self, text: str) -> List[float]:
        vector = [0.0] * self.dimension
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        if not tokens:
            tokens = [stable_hash(text)]
        for token in tokens:
            digest = stable_hash(token)
            bucket = int(digest[:8], 16) % self.dimension
            sign = -1.0 if int(digest[8:10], 16) % 2 else 1.0
            weight = 1.0 + (len(token) / 10.0)
            vector[bucket] += sign * weight
        norm = math.sqrt(sum(value * value for value in vector))
        if norm > 0:
            vector = [value / norm for value in vector]
        return vector

    def _ensure_model(self) -> None:
        if self.model is not None or not self.enable_transformers or SentenceTransformer is None:
            return
        try:
            self.model = SentenceTransformer(self.model_name)
        except Exception as exc:
            logger.warning("Falling back to hash embeddings because model init failed: %s", exc)
