"""Stage 2 – contextual reranking.

The reranker refines the dense candidates with component-wise similarity
(values, style, community, content) and a dampened performance term. Its
weights are *contextual*: they depend on the campaign goal, which is how the
same engine can be calibrated for different domains without changing the
architecture.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import Enum

from .profile import ProfileVector
from .vectors import SignalKind, cosine


class CampaignGoal(str, Enum):
    AWARENESS = "awareness"  # reach matters a bit more
    CONVERSION = "conversion"  # engagement & content fit matter
    COMMUNITY = "community"  # audience resonance first
    BRAND_VALUES = "brand_values"  # values & style alignment first


@dataclass(frozen=True, slots=True)
class RerankWeights:
    identity: float = 0.35
    values: float = 0.20
    style: float = 0.10
    community: float = 0.10
    content: float = 0.10
    performance: float = 0.15

    def normalised(self) -> RerankWeights:
        total = sum(asdict(self).values())
        if total <= 0:
            raise ValueError("weights must sum to a positive number")
        return RerankWeights(**{k: v / total for k, v in asdict(self).items()})


GOAL_PRESETS: dict[CampaignGoal, RerankWeights] = {
    CampaignGoal.AWARENESS: RerankWeights(0.35, 0.15, 0.10, 0.10, 0.10, 0.20),
    CampaignGoal.CONVERSION: RerankWeights(0.35, 0.15, 0.10, 0.10, 0.15, 0.15),
    CampaignGoal.COMMUNITY: RerankWeights(0.30, 0.15, 0.10, 0.30, 0.05, 0.10),
    CampaignGoal.BRAND_VALUES: RerankWeights(0.30, 0.35, 0.15, 0.10, 0.05, 0.05),
}

_COMPONENTS: dict[str, SignalKind] = {
    "values": SignalKind.VALUES,
    "style": SignalKind.STYLE,
    "community": SignalKind.COMMUNITY,
    "content": SignalKind.CONTENT,
}


def _unit(sim: float) -> float:
    """Map cosine ``[-1, 1]`` to ``[0, 1]``."""
    return max(0.0, min(1.0, (sim + 1.0) / 2.0))


@dataclass(slots=True)
class ScoreBreakdown:
    identity: float
    values: float | None
    style: float | None
    community: float | None
    content: float | None
    performance: float
    total: float

    @property
    def fit_score(self) -> int:
        """Human-friendly 0–100 fit score shown in dashboards."""
        return round(100 * self.total)


class ContextualReranker:
    def __init__(self, weights: RerankWeights | None = None) -> None:
        self.weights = (weights or RerankWeights()).normalised()

    @classmethod
    def for_goal(cls, goal: CampaignGoal) -> ContextualReranker:
        return cls(GOAL_PRESETS[goal])

    def score(self, query: ProfileVector, candidate: ProfileVector) -> ScoreBreakdown:
        w = self.weights
        identity = _unit(cosine(query.identity, candidate.identity))
        comps: dict[str, float | None] = {}
        weighted = w.identity * identity
        used = w.identity
        for name, kind in _COMPONENTS.items():
            a, b = query.part(kind), candidate.part(kind)
            if a is None or b is None:
                comps[name] = None  # missing evidence: weight is redistributed
                continue
            comps[name] = _unit(cosine(a, b))
            weighted += getattr(w, name) * comps[name]
            used += getattr(w, name)
        weighted += w.performance * candidate.performance
        used += w.performance
        total = weighted / used if used > 0 else 0.0
        return ScoreBreakdown(
            identity=identity,
            values=comps["values"],
            style=comps["style"],
            community=comps["community"],
            content=comps["content"],
            performance=candidate.performance,
            total=total,
        )
