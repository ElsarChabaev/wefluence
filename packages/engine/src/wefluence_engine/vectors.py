"""Vector primitives for the shared semantic identity space.

Every actor (creator, brand, campaign, product, ...) is represented by a set of
*partial* vectors – one per signal family – that are fused into a single,
L2-normalised identity vector. Similarity between actors is a geometric
relation in that space (cosine similarity), not an overlap of keyword lists.
"""

from __future__ import annotations

from collections.abc import Mapping
from enum import Enum

import numpy as np

EPS = 1e-12


class SignalKind(str, Enum):
    """Families of signals that make up an actor's identity.

    ``KPI`` is deliberately *performative*: it describes reach and engagement,
    not who an actor is. It is kept out of the identity vector and only enters
    the ranking in the (dampened) performance term of the reranker. This is the
    engine's main lever against popularity bias.
    """

    CONTENT = "content"  # topics, narratives, captions, transcripts, visuals
    COMMUNITY = "community"  # comments, sentiment, audience themes
    VALUES = "values"  # stated values, questionnaire answers, ethics
    STYLE = "style"  # tonality, aesthetics, communication style
    KPI = "kpi"  # reach, engagement – performative, not identity


IDENTITY_SIGNALS: tuple[SignalKind, ...] = (
    SignalKind.CONTENT,
    SignalKind.COMMUNITY,
    SignalKind.VALUES,
    SignalKind.STYLE,
)

DEFAULT_FUSION_WEIGHTS: Mapping[SignalKind, float] = {
    SignalKind.CONTENT: 0.35,
    SignalKind.VALUES: 0.30,
    SignalKind.STYLE: 0.20,
    SignalKind.COMMUNITY: 0.15,
}


def l2_normalize(v: np.ndarray) -> np.ndarray:
    """Return ``v`` scaled to unit length (zero vectors stay zero)."""
    v = np.asarray(v, dtype=np.float32)
    norm = float(np.linalg.norm(v))
    if norm < EPS:
        return np.zeros_like(v)
    return v / norm


def l2_normalize_rows(m: np.ndarray) -> np.ndarray:
    m = np.asarray(m, dtype=np.float32)
    norms = np.linalg.norm(m, axis=1, keepdims=True)
    norms[norms < EPS] = 1.0
    return m / norms


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity in ``[-1, 1]``; 0.0 if either vector is empty."""
    na, nb = float(np.linalg.norm(a)), float(np.linalg.norm(b))
    if na < EPS or nb < EPS:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def fuse(
    parts: Mapping[SignalKind, np.ndarray],
    weights: Mapping[SignalKind, float] | None = None,
) -> np.ndarray:
    """Fuse partial identity vectors into one normalised profile vector.

    Each part is normalised first so that a family with many signals cannot
    dominate purely by magnitude. Missing families are skipped and the
    remaining weights are implicitly re-balanced by the final normalisation.
    ``KPI`` parts are ignored on purpose (see :class:`SignalKind`).
    """
    weights = weights or DEFAULT_FUSION_WEIGHTS
    acc: np.ndarray | None = None
    for kind, vec in parts.items():
        if kind == SignalKind.KPI:
            continue
        w = float(weights.get(kind, 0.0))
        if w <= 0.0:
            continue
        contrib = w * l2_normalize(vec)
        acc = contrib if acc is None else acc + contrib
    if acc is None:
        raise ValueError("cannot fuse an empty set of identity signals")
    return l2_normalize(acc)
