"""Recruiting domain adapter – proof that the engine is domain-agnostic.

Candidates and roles are just two more actor kinds. Culture fit becomes
VALUES/STYLE proximity, skills become CONTENT, team feedback becomes
COMMUNITY. No line of the core engine changes.
"""

from __future__ import annotations

from collections.abc import Iterable

from ..profile import Profile
from ..rerank import RerankWeights
from ..vectors import SignalKind

CANDIDATE = "candidate"
ROLE = "role"

# Culture-heavy weighting; there is no "performance" in the influencer sense.
RECRUITING_WEIGHTS = RerankWeights(
    identity=0.30, values=0.25, style=0.15, community=0.10, content=0.20, performance=0.0
)


def candidate_profile(
    id: str,
    name: str,
    *,
    experience: Iterable[str] = (),
    motivation: Iterable[str] = (),
    working_style: Iterable[str] = (),
    references: Iterable[str] = (),
    skills: Iterable[str] = (),
    languages: Iterable[str] = ("de",),
) -> Profile:
    return Profile(
        id=id,
        kind=CANDIDATE,
        name=name,
        signals={
            SignalKind.CONTENT: list(experience),
            SignalKind.VALUES: list(motivation),
            SignalKind.STYLE: list(working_style),
            SignalKind.COMMUNITY: list(references),
        },
        topics=list(skills),
        languages=list(languages),
    )


def role_profile(
    id: str,
    title: str,
    *,
    responsibilities: Iterable[str] = (),
    culture: Iterable[str] = (),
    team_style: Iterable[str] = (),
    team_voice: Iterable[str] = (),
    skills: Iterable[str] = (),
    languages: Iterable[str] = ("de",),
) -> Profile:
    return Profile(
        id=id,
        kind=ROLE,
        name=title,
        signals={
            SignalKind.CONTENT: [title, *responsibilities],
            SignalKind.VALUES: list(culture),
            SignalKind.STYLE: list(team_style),
            SignalKind.COMMUNITY: list(team_voice),
        },
        topics=list(skills),
        languages=list(languages),
    )
