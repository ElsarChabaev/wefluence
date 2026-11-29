"""wefluence-engine – a universal, domain-agnostic semantic matching engine.

Identity is modelled geometrically, fit is semantic proximity in a shared
space, profiles are multimodal, identity and performance are kept apart, and
matching runs in two stages (dense retrieval → contextual reranking).
"""

from .embeddings import Embedder, HashingEmbedder
from .engine import Match, MatchingEngine
from .filters import Requirements
from .profile import ChannelStats, Profile, ProfileBuilder, ProfileVector, performance_score
from .rerank import CampaignGoal, ContextualReranker, RerankWeights, ScoreBreakdown
from .retrieval import InMemoryVectorIndex, VectorIndex
from .vectors import SignalKind, cosine, fuse, l2_normalize

__all__ = [
    "CampaignGoal",
    "ChannelStats",
    "ContextualReranker",
    "Embedder",
    "HashingEmbedder",
    "InMemoryVectorIndex",
    "Match",
    "MatchingEngine",
    "Profile",
    "ProfileBuilder",
    "ProfileVector",
    "Requirements",
    "RerankWeights",
    "ScoreBreakdown",
    "SignalKind",
    "VectorIndex",
    "cosine",
    "fuse",
    "l2_normalize",
    "performance_score",
]

__version__ = "0.1.0"
