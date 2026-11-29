"""Stage 1 – dense retrieval over identity vectors.

``InMemoryVectorIndex`` performs exact cosine search with NumPy and is the
reference implementation. Larger deployments implement the same
:class:`VectorIndex` protocol on top of pgvector (HNSW), FAISS or Qdrant.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Protocol

import numpy as np

from .vectors import l2_normalize


class VectorIndex(Protocol):
    def upsert(self, key: str, vector: np.ndarray) -> None: ...
    def remove(self, key: str) -> None: ...
    def search(
        self, query: np.ndarray, k: int, allowed: Iterable[str] | None = None
    ) -> list[tuple[str, float]]: ...
    def __len__(self) -> int: ...


class InMemoryVectorIndex:
    def __init__(self, dim: int) -> None:
        self.dim = dim
        self._keys: list[str] = []
        self._pos: dict[str, int] = {}
        self._mat = np.zeros((0, dim), dtype=np.float32)

    def __len__(self) -> int:
        return len(self._keys)

    def __contains__(self, key: str) -> bool:
        return key in self._pos

    def upsert(self, key: str, vector: np.ndarray) -> None:
        v = l2_normalize(np.asarray(vector, dtype=np.float32).reshape(-1))
        if v.shape[0] != self.dim:
            raise ValueError(f"expected dim {self.dim}, got {v.shape[0]}")
        if key in self._pos:
            self._mat[self._pos[key]] = v
            return
        self._pos[key] = len(self._keys)
        self._keys.append(key)
        self._mat = np.vstack([self._mat, v[None, :]])

    def remove(self, key: str) -> None:
        idx = self._pos.pop(key, None)
        if idx is None:
            return
        self._mat = np.delete(self._mat, idx, axis=0)
        self._keys.pop(idx)
        self._pos = {k: i for i, k in enumerate(self._keys)}

    def search(
        self, query: np.ndarray, k: int, allowed: Iterable[str] | None = None
    ) -> list[tuple[str, float]]:
        if not self._keys or k <= 0:
            return []
        q = l2_normalize(np.asarray(query, dtype=np.float32).reshape(-1))
        scores = self._mat @ q
        if allowed is not None:
            allowed_set = set(allowed)
            mask = np.array([key in allowed_set for key in self._keys])
            scores = np.where(mask, scores, -np.inf)
        k = min(k, len(self._keys))
        top = np.argpartition(-scores, k - 1)[:k]
        top = top[np.argsort(-scores[top], kind="stable")]
        return [(self._keys[i], float(scores[i])) for i in top if np.isfinite(scores[i])]
