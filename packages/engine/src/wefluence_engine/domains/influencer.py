"""Influencer-marketing domain adapter (first use case of the engine)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from ..profile import ChannelStats, Profile
from ..vectors import SignalKind

CREATOR = "creator"
CAMPAIGN = "campaign"
BRAND = "brand"

# The product promise: "über 40 Themenbereiche". This is the seed taxonomy –
# it is configuration, not code, and can be extended freely.
TOPIC_TAXONOMY: tuple[str, ...] = (
    "beauty",
    "skincare",
    "fashion",
    "streetwear",
    "luxury",
    "fitness",
    "yoga",
    "running",
    "nutrition",
    "vegan",
    "food",
    "cooking",
    "baking",
    "coffee",
    "travel",
    "outdoor",
    "sustainability",
    "zero-waste",
    "parenting",
    "family",
    "pets",
    "home",
    "interior",
    "diy",
    "gardening",
    "tech",
    "gaming",
    "esports",
    "software",
    "ai",
    "finance",
    "investing",
    "entrepreneurship",
    "career",
    "education",
    "science",
    "books",
    "music",
    "art",
    "photography",
    "film",
    "comedy",
    "mental-health",
    "wellness",
    "automotive",
    "mobility",
    "sports",
    "football",
    "real-estate",
    "architecture",
)


def creator_profile(
    id: str,
    name: str,
    *,
    bio: str = "",
    content_samples: Iterable[str] = (),
    community_samples: Iterable[str] = (),
    values: Iterable[str] = (),
    style: Iterable[str] = (),
    topics: Iterable[str] = (),
    languages: Iterable[str] = ("de",),
    country: str | None = "DE",
    channels: Iterable[Mapping[str, object] | ChannelStats] = (),
) -> Profile:
    chans = [
        c if isinstance(c, ChannelStats) else ChannelStats(**c)  # type: ignore[arg-type]
        for c in channels
    ]
    return Profile(
        id=id,
        kind=CREATOR,
        name=name,
        signals={
            SignalKind.CONTENT: [bio, *content_samples],
            SignalKind.COMMUNITY: list(community_samples),
            SignalKind.VALUES: list(values),
            SignalKind.STYLE: list(style),
        },
        topics=list(topics),
        languages=list(languages),
        country=country,
        channels=chans,
    )


def campaign_profile(
    id: str,
    title: str,
    *,
    brand_mission: str = "",
    entity_description: str = "",
    briefing: str = "",
    target_audience: Iterable[str] = (),
    values: Iterable[str] = (),
    tone_of_voice: Iterable[str] = (),
    topics: Iterable[str] = (),
    languages: Iterable[str] = ("de",),
    country: str | None = "DE",
) -> Profile:
    """A cooperation offer = brand identity + entity (product/service) + briefing."""
    return Profile(
        id=id,
        kind=CAMPAIGN,
        name=title,
        signals={
            SignalKind.CONTENT: [title, entity_description, briefing],
            SignalKind.COMMUNITY: list(target_audience),
            SignalKind.VALUES: [brand_mission, *values],
            SignalKind.STYLE: list(tone_of_voice),
        },
        topics=list(topics),
        languages=list(languages),
        country=country,
    )
