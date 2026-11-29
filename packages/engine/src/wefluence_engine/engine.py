"""The two-stage matching engine facade.

    query profile ──► Stage 1: dense retrieval (cosine, top-N)
                     ──► hard requirements (eligibility)
                     ──► Stage 2: contextual reranking (goal-aware)
                     ──► explained, ranked matches

The engine is symmetric: it ranks creators for a campaign (company view) and
campaigns for a creator (creator view, UC 5.34) with the same machinery.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .embeddings import Embedder, HashingEmbedder
from .filters import Requirements
from .profile import Profile, ProfileBuilder, ProfileVector
from .rerank import CampaignGoal, ContextualReranker, RerankWeights, ScoreBreakdown
from .retrieval import InMemoryVectorIndex, VectorIndex


@dataclass(slots=True)
class Match:
    id: str
    name: str
    score: ScoreBreakdown
    retrieval_similarity: float
    shared_topics: list[str] = field(default_factory=list)

    @property
    def fit_score(self) -> int:
        return self.score.fit_score

    def explain(self) -> str:
        s = self.score
        parts = [f"fit {s.fit_score}/100", f"identity {s.identity:.2f}"]
        for label in ("values", "style", "community", "content"):
            val = getattr(s, label)
            if val is not None:
                parts.append(f"{label} {val:.2f}")
        parts.append(f"performance {s.performance:.2f}")
        if self.shared_topics:
            parts.append("topics: " + ", ".join(self.shared_topics))
        return " · ".join(parts)


@dataclass(slots=True)
class Pool:
    """A searchable population of one actor kind (e.g. all creators)."""

    index: VectorIndex
    vectors: dict[str, ProfileVector] = field(default_factory=dict)


class MatchingEngine:
    def __init__(
        self,
        embedder: Embedder | None = None,
        builder: ProfileBuilder | None = None,
        retrieve_k: int = 200,
    ) -> None:
        self.embedder = embedder or HashingEmbedder()
        self.builder = builder or ProfileBuilder(self.embedder)
        self.retrieve_k = retrieve_k
        self._pools: dict[str, Pool] = {}

    # --- population management ------------------------------------------
    def _pool(self, kind: str) -> Pool:
        if kind not in self._pools:
            self._pools[kind] = Pool(index=InMemoryVectorIndex(self.embedder.dim))
        return self._pools[kind]

    def upsert(self, profile: Profile) -> ProfileVector:
        pv = self.builder.build(profile)
        pool = self._pool(profile.kind)
        pool.vectors[profile.id] = pv
        pool.index.upsert(profile.id, pv.identity)
        return pv

    def remove(self, kind: str, profile_id: str) -> None:
        pool = self._pool(kind)
        pool.vectors.pop(profile_id, None)
        pool.index.remove(profile_id)

    def get(self, kind: str, profile_id: str) -> ProfileVector | None:
        return self._pool(kind).vectors.get(profile_id)

    def size(self, kind: str) -> int:
        return len(self._pool(kind).index)

    # --- matching -------------------------------------------------------
    def match(
        self,
        query: Profile | ProfileVector,
        target_kind: str,
        requirements: Requirements | None = None,
        goal: CampaignGoal | None = None,
        k: int = 20,
        min_fit: float = 0.0,
        weights: RerankWeights | None = None,
    ) -> list[Match]:
        """Rank actors of ``target_kind`` for ``query``.

        ``min_fit`` (0–1) drops candidates whose reranked total is below the
        threshold – the "only show offers to suitable creators" rule.
        ``weights`` overrides ``goal`` for domain-specific calibration.
        """
        qv = query if isinstance(query, ProfileVector) else self.builder.build(query)
        pool = self._pool(target_kind)
        if weights is not None:
            reranker = ContextualReranker(weights)
        elif goal is not None:
            reranker = ContextualReranker.for_goal(goal)
        else:
            reranker = ContextualReranker()

        candidates = pool.index.search(qv.identity, max(k, self.retrieve_k))
        results: list[Match] = []
        query_topics = {t.lower() for t in qv.profile.topics}
        for cand_id, sim in candidates:
            if cand_id == qv.id:
                continue
            cv = pool.vectors[cand_id]
            if requirements is not None:
                ok, _ = requirements.check(cv.profile)
                if not ok:
                    continue
            breakdown = reranker.score(qv, cv)
            if breakdown.total < min_fit:
                continue
            shared = sorted(query_topics & {t.lower() for t in cv.profile.topics})
            results.append(Match(cand_id, cv.profile.name, breakdown, sim, shared_topics=shared))
        results.sort(key=lambda m: (-m.score.total, m.id))
        return results[:k]

    def explain_rejection(self, candidate: Profile, requirements: Requirements) -> list[str]:
        """Why is a candidate not eligible? (transparency principle)"""
        return requirements.check(candidate)[1]
