"""Embedding backends.

The engine is model-agnostic: anything that turns text (and later images,
audio, video transcripts) into fixed-size vectors can be plugged in via the
:class:`Embedder` protocol.

``HashingEmbedder`` is a dependency-free, deterministic baseline used for
tests, demos and offline development. Production deployments swap in a
multimodal model (e.g. a sentence-transformer or CLIP-style encoder) behind the
same interface – see ``docs/matching-engine.md``.
"""

from __future__ import annotations

import hashlib
import itertools
import re
import unicodedata
from collections.abc import Sequence
from typing import Protocol, runtime_checkable

import numpy as np

from .vectors import l2_normalize

_TOKEN_RE = re.compile(r"[a-z0-9äöüß]+")

# Small bilingual (DE/EN) stop-word list – enough to keep the baseline honest.
_STOPWORDS = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "has",
        "have",
        "i",
        "in",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "our",
        "that",
        "the",
        "their",
        "this",
        "to",
        "was",
        "we",
        "with",
        "you",
        "your",
        "aber",
        "als",
        "am",
        "an",
        "auch",
        "auf",
        "aus",
        "bei",
        "bin",
        "bis",
        "da",
        "das",
        "dass",
        "dem",
        "den",
        "der",
        "des",
        "die",
        "dies",
        "ein",
        "eine",
        "einem",
        "einen",
        "einer",
        "es",
        "für",
        "hat",
        "ich",
        "ihr",
        "im",
        "in",
        "ist",
        "mit",
        "nach",
        "nicht",
        "noch",
        "nur",
        "oder",
        "sich",
        "sie",
        "sind",
        "so",
        "um",
        "und",
        "uns",
        "unser",
        "von",
        "vor",
        "was",
        "wie",
        "wir",
        "zu",
        "zum",
        "zur",
        "über",
    ]
)


@runtime_checkable
class Embedder(Protocol):
    """Turns a batch of texts into an ``(n, dim)`` float32 matrix."""

    dim: int

    def embed(self, texts: Sequence[str]) -> np.ndarray: ...


def tokenize(text: str) -> list[str]:
    text = unicodedata.normalize("NFC", text.lower())
    return [t for t in _TOKEN_RE.findall(text) if t not in _STOPWORDS and len(t) > 1]


def _stem(token: str) -> str:
    """Very light suffix stripping so 'vegan'/'vegane'/'veganer' collide."""
    for suffix in ("ungen", "ung", "ern", "en", "er", "es", "e", "s", "n"):
        if len(token) > len(suffix) + 3 and token.endswith(suffix):
            return token[: -len(suffix)]
    return token


class HashingEmbedder:
    """Deterministic signed feature-hashing embedder (unigrams + bigrams).

    Not semantic in the deep sense – synonyms do not collide – but stable,
    fast and good enough to exercise the full pipeline end to end.
    """

    def __init__(self, dim: int = 512, bigram_weight: float = 0.5) -> None:
        if dim < 8:
            raise ValueError("dim must be >= 8")
        self.dim = dim
        self.bigram_weight = bigram_weight

    def _bucket(self, feature: str) -> tuple[int, float]:
        h = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(h[:4], "little") % self.dim
        sign = 1.0 if h[4] & 1 else -1.0
        return idx, sign

    def embed_one(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dim, dtype=np.float32)
        tokens = [_stem(t) for t in tokenize(text)]
        for tok in tokens:
            i, s = self._bucket("u:" + tok)
            vec[i] += s
        for a, b in itertools.pairwise(tokens):
            i, s = self._bucket(f"b:{a}_{b}")
            vec[i] += s * self.bigram_weight
        return l2_normalize(vec)

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dim), dtype=np.float32)
        return np.vstack([self.embed_one(t) for t in texts])


class SentenceTransformerEmbedder:  # pragma: no cover - optional heavy dependency
    """Adapter for ``sentence-transformers`` models (install extra ``[ml]``).

    Recommended multilingual default:
    ``sentence-transformers/paraphrase-multilingual-mpnet-base-v2``.
    """

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)
        self.dim = int(self._model.get_sentence_embedding_dimension())

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        out = self._model.encode(list(texts), normalize_embeddings=True)
        return np.asarray(out, dtype=np.float32)
