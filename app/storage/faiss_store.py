from __future__ import annotations

import json
import math
from pathlib import Path
from typing import List, Tuple

import numpy as np

try:
    import faiss  # type: ignore
except Exception:
    faiss = None


class FaissStore:
    def __init__(self, dimension: int):
        self.dimension = dimension
        self.index = faiss.IndexFlatL2(dimension) if faiss else None
        self._vectors: List[List[float]] = []

    def add(self, vectors: list[list[float]]) -> None:
        if not vectors:
            return
        if self.index is not None:
            self.index.add(np.asarray(vectors, dtype="float32"))
        else:
            self._vectors.extend(vectors)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        if self.index is not None and faiss is not None:
            faiss.write_index(self.index, str(path))
        else:
            path.with_suffix(".json").write_text(json.dumps(self._vectors), encoding="utf-8")

    def load(self, path: Path) -> None:
        if self.index is not None and faiss is not None and path.exists():
            self.index = faiss.read_index(str(path))
        else:
            json_path = path.with_suffix(".json")
            self._vectors = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else []

    def search(self, vector: list[float], top_k: int = 5) -> Tuple[list[list[float]], list[list[int]]]:
        if self.index is not None:
            distances, indices = self.index.search(np.asarray([vector], dtype="float32"), top_k)
            return distances.tolist(), indices.tolist()
        scored = []
        for idx, candidate in enumerate(self._vectors):
            distance = math.sqrt(sum((a - b) ** 2 for a, b in zip(candidate, vector)))
            scored.append((distance, idx))
        scored.sort(key=lambda item: item[0])
        top = scored[:top_k]
        return [[item[0] for item in top]], [[item[1] for item in top]]
