"""Hard requirements ("Muss-Kriterien") of a cooperation offer.

Specified in the requirements document (UC 5.27 / 5.33): follower count,
engagement rate, platform, topic area, target audience. Hard filters are
evaluated *after* dense retrieval so that semantic fit stays the primary
signal and filters only remove candidates that are formally ineligible.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .profile import Profile


@dataclass(slots=True)
class Requirements:
    platforms: set[str] = field(default_factory=set)  # any-of
    min_followers: int | None = None
    max_followers: int | None = None
    min_engagement_rate: float | None = None
    topics: set[str] = field(default_factory=set)  # any-of
    languages: set[str] = field(default_factory=set)  # any-of
    countries: set[str] = field(default_factory=set)  # any-of
    excluded_ids: set[str] = field(default_factory=set)

    def check(self, p: Profile) -> tuple[bool, list[str]]:
        """Return ``(eligible, reasons)``; reasons explain every failed rule."""
        reasons: list[str] = []
        if p.id in self.excluded_ids:
            reasons.append("excluded")
        if self.platforms and not (p.platforms & {x.lower() for x in self.platforms}):
            reasons.append(f"platform not in {sorted(self.platforms)}")
        followers = p.total_followers
        if self.min_followers is not None and followers < self.min_followers:
            reasons.append(f"followers {followers} < {self.min_followers}")
        if self.max_followers is not None and followers > self.max_followers:
            reasons.append(f"followers {followers} > {self.max_followers}")
        er = p.weighted_engagement_rate
        if self.min_engagement_rate is not None and er < self.min_engagement_rate:
            reasons.append(f"engagement {er:.3f} < {self.min_engagement_rate:.3f}")
        if self.topics and not ({t.lower() for t in p.topics} & {t.lower() for t in self.topics}):
            reasons.append(f"no topic overlap with {sorted(self.topics)}")
        if self.languages and not ({x.lower() for x in p.languages} & {x.lower() for x in self.languages}):
            reasons.append(f"language not in {sorted(self.languages)}")
        if self.countries and (p.country or "").upper() not in {c.upper() for c in self.countries}:
            reasons.append(f"country not in {sorted(self.countries)}")
        return (not reasons, reasons)
