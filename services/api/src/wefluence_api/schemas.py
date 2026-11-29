"""Public API contracts (Pydantic v2)."""

from __future__ import annotations

from pydantic import BaseModel, Field, HttpUrl

from wefluence_engine import CampaignGoal

from .domain.collaboration import ApplicationStatus, CollabStatus, OfferStatus


class ChannelIn(BaseModel):
    platform: str = Field(examples=["instagram"])
    followers: int = Field(ge=0)
    engagement_rate: float = Field(ge=0, le=1)


class CreatorIn(BaseModel):
    """Registration layers 1–4 condensed (base data, links, questionnaire, open answers)."""

    name: str = Field(min_length=1, max_length=120)
    bio: str = ""
    content_samples: list[str] = []
    community_samples: list[str] = []
    values: list[str] = []
    style: list[str] = []
    topics: list[str] = []
    languages: list[str] = ["de"]
    country: str | None = "DE"
    channels: list[ChannelIn] = []


class CompanyIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    mission: str = ""
    values: list[str] = []
    tone_of_voice: list[str] = []


class EntityIn(BaseModel):
    """A product, service or pure brand campaign subject (UC 5.26)."""

    name: str = Field(min_length=1)
    description: str = ""
    category: str = Field(default="product", pattern="^(product|service|brand)$")


class RequirementsIn(BaseModel):
    platforms: list[str] = []
    min_followers: int | None = Field(default=None, ge=0)
    max_followers: int | None = Field(default=None, ge=0)
    min_engagement_rate: float | None = Field(default=None, ge=0, le=1)
    topics: list[str] = []
    languages: list[str] = []
    countries: list[str] = []


class OfferIn(BaseModel):
    """Cooperation offer (UC 5.27)."""

    title: str = Field(min_length=3)
    entity_id: str
    briefing: str = ""
    target_audience: list[str] = []
    topics: list[str] = []
    fee_cents: int = Field(gt=0)
    goal: CampaignGoal = CampaignGoal.BRAND_VALUES
    requirements: RequirementsIn = RequirementsIn()
    min_fit: float = Field(default=0.55, ge=0, le=1)


class IdOut(BaseModel):
    id: str


class MatchOut(BaseModel):
    id: str
    name: str
    fit_score: int
    explanation: str
    shared_topics: list[str]


class OfferOut(BaseModel):
    id: str
    company_id: str
    title: str
    status: OfferStatus
    fee_cents: int
    matched_creator_ids: list[str]


class ApplicationIn(BaseModel):
    message: str = ""


class ApplicationOut(BaseModel):
    id: str
    offer_id: str
    creator_id: str
    status: ApplicationStatus
    fit_score: int | None


class DeclineIn(BaseModel):
    reason: str = ""


class ContentIn(BaseModel):
    url: HttpUrl
    description: str = ""


class ReviewIn(BaseModel):
    approve: bool
    feedback: str = ""


class CancelIn(BaseModel):
    reason: str = ""


class CollaborationOut(BaseModel):
    id: str
    offer_id: str
    creator_id: str
    company_id: str
    status: CollabStatus
    fee_cents: int
    escrow_cents: int
    creator_paid_cents: int
    platform_paid_cents: int
    refunded_cents: int


class NotificationOut(BaseModel):
    recipient_id: str
    kind: str
    text: str
