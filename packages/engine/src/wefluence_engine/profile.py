"""Actor profiles and their vectorisation.

The registration flow (see ``docs/matching-engine.md``) collects four layers
of evidence for every actor:

1. formal identity (base data, topics, goals)
2. linked external sources (social channels, website, shop, press)
3. a multiple-choice questionnaire (values, style, priorities)
4. open questions answered in writing or by voice

plus a passive analysis of linked content and community. All of it ends up as
text evidence grouped by :class:`~wefluence_engine.vectors.SignalKind` and as
structured attributes used by hard filters and the performance term.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np

from .embeddings import Embedder
from .vectors import DEFAULT_FUSION_WEIGHTS, IDENTITY_SIGNALS, SignalKind, fuse, l2_normalize


@dataclass(slots=True)
class ChannelStats:
    """Performative metrics for one channel. Never part of identity."""

    platform: str
    followers: int = 0
    engagement_rate: float = 0.0  # interactions / reach, 0.0 – 1.0


@dataclass(slots=True)
class Profile:
    """Domain-agnostic actor description.

    ``kind`` is free text on purpose (``creator``, ``brand``, ``campaign``,
    ``product``, ``candidate``, ``role`` …) – the engine never branches on it.
    """

    id: str
    kind: str
    name: str = ""
    signals: dict[SignalKind, list[str]] = field(default_factory=dict)
    topics: list[str] = field(default_factory=list)
    languages: list[str] = field(default_factory=list)
    country: str | None = None
    channels: list[ChannelStats] = field(default_factory=list)
    metadata: dict[str, object] = field(default_factory=dict)

    # --- convenience -----------------------------------------------------
    @property
    def platforms(self) -> set[str]:
        return {c.platform.lower() for c in self.channels}

    @property
    def total_followers(self) -> int:
        return sum(c.followers for c in self.channels)

    @property
    def weighted_engagement_rate(self) -> float:
        total = self.total_followers
        if total <= 0:
            return max((c.engagement_rate for c in self.channels), default=0.0)
        return sum(c.followers * c.engagement_rate for c in self.channels) / total

    def evidence(self, kind: SignalKind) -> list[str]:
        items = list(self.signals.get(kind, []))
        if kind == SignalKind.CONTENT and self.topics:
            # Declared topics are strong content evidence.
            items.append(" ".join(self.topics))
        return [t for t in items if t and t.strip()]


@dataclass(slots=True)
class ProfileVector:
    """The vectorised form of a :class:`Profile`."""

    id: str
    kind: str
    identity: np.ndarray
    parts: dict[SignalKind, np.ndarray]
    performance: float  # 0.0 – 1.0, popularity-dampened (see below)
    profile: Profile

    def part(self, kind: SignalKind) -> np.ndarray | None:
        return self.parts.get(kind)


def performance_score(profile: Profile, reach_saturation: int = 100_000) -> float:
    """Popularity-dampened performance in ``[0, 1]``.

    * Engagement quality dominates (70 %).
    * Reach enters only logarithmically and saturates at ``reach_saturation``
      followers, so a mega-account cannot buy its way to the top of a ranking
      on reach alone.
    """
    er = min(max(profile.weighted_engagement_rate, 0.0), 0.15) / 0.15
    followers = max(profile.total_followers, 0)
    reach = min(math.log10(1 + followers) / math.log10(1 + reach_saturation), 1.0)
    return 0.7 * er + 0.3 * reach


class ProfileBuilder:
    """Turns :class:`Profile` evidence into a :class:`ProfileVector`."""

    def __init__(
        self,
        embedder: Embedder,
        fusion_weights: Mapping[SignalKind, float] | None = None,
        reach_saturation: int = 100_000,
    ) -> None:
        self.embedder = embedder
        self.fusion_weights = dict(fusion_weights or DEFAULT_FUSION_WEIGHTS)
        self.reach_saturation = reach_saturation

    def _embed_evidence(self, texts: Sequence[str]) -> np.ndarray:
        # Mean of normalised evidence vectors: every piece of evidence counts once.
        mat = self.embedder.embed(list(texts))
        return l2_normalize(mat.mean(axis=0))

    def build(self, profile: Profile) -> ProfileVector:
        parts: dict[SignalKind, np.ndarray] = {}
        for kind in IDENTITY_SIGNALS:
            evidence = profile.evidence(kind)
            if evidence:
                parts[kind] = self._embed_evidence(evidence)
        if not parts:
            raise ValueError(f"profile {profile.id!r} has no identity evidence")
        identity = fuse(parts, self.fusion_weights)
        return ProfileVector(
            id=profile.id,
            kind=profile.kind,
            identity=identity,
            parts=parts,
            performance=performance_score(profile, self.reach_saturation),
            profile=profile,
        )
