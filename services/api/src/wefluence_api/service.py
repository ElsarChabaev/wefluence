"""Application service: orchestrates engine, lifecycle, payments, notifications.

Storage is in-memory for the prototype; the repository boundary is kept
narrow so it can be replaced with PostgreSQL + pgvector (``infra/db``).
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field

from wefluence_engine import CampaignGoal, MatchingEngine, Requirements
from wefluence_engine.domains.influencer import CREATOR, campaign_profile, creator_profile

from . import schemas
from .domain.collaboration import (
    ApplicationStatus,
    Collaboration,
    FeePolicy,
    OfferStatus,
    Role,
    TransitionError,
)
from .domain.payments import FakeEscrowProvider, PaymentProvider


class NotFound(LookupError):
    pass


class Forbidden(PermissionError):
    pass


@dataclass
class Company:
    id: str
    data: schemas.CompanyIn
    entities: dict[str, schemas.EntityIn] = field(default_factory=dict)


@dataclass
class Offer:
    id: str
    company_id: str
    data: schemas.OfferIn
    status: OfferStatus = OfferStatus.DRAFT
    matches: dict[str, int] = field(default_factory=dict)  # creator_id -> fit
    declined_by: set[str] = field(default_factory=set)


@dataclass
class Application:
    id: str
    offer_id: str
    creator_id: str
    message: str
    status: ApplicationStatus = ApplicationStatus.NEW


@dataclass
class Notification:
    recipient_id: str
    kind: str
    text: str


class Platform:
    def __init__(
        self,
        engine: MatchingEngine | None = None,
        payments: PaymentProvider | None = None,
        fee_policy: FeePolicy | None = None,
    ) -> None:
        self.engine = engine or MatchingEngine()
        self.payments = payments or FakeEscrowProvider()
        self.fees = fee_policy or FeePolicy()
        self.creators: dict[str, schemas.CreatorIn] = {}
        self.companies: dict[str, Company] = {}
        self.offers: dict[str, Offer] = {}
        self.applications: dict[str, Application] = {}
        self.collaborations: dict[str, Collaboration] = {}
        self.notifications: list[Notification] = []
        self._seq = itertools.count(1)

    # --- helpers --------------------------------------------------------
    def _id(self, prefix: str) -> str:
        return f"{prefix}_{next(self._seq):05d}"

    def notify(self, recipient: str, kind: str, text: str) -> None:
        self.notifications.append(Notification(recipient, kind, text))

    def _get(self, table: dict, key: str, what: str):
        try:
            return table[key]
        except KeyError as exc:
            raise NotFound(f"{what} {key!r} not found") from exc

    # --- registration ---------------------------------------------------
    def register_creator(self, data: schemas.CreatorIn) -> str:
        cid = self._id("cr")
        self.creators[cid] = data
        self.engine.upsert(
            creator_profile(
                cid,
                data.name,
                bio=data.bio,
                content_samples=data.content_samples,
                community_samples=data.community_samples,
                values=data.values,
                style=data.style,
                topics=data.topics,
                languages=data.languages,
                country=data.country,
                channels=[c.model_dump() for c in data.channels],
            )
        )
        return cid

    def register_company(self, data: schemas.CompanyIn) -> str:
        cid = self._id("co")
        self.companies[cid] = Company(cid, data)
        return cid

    def add_entity(self, company_id: str, data: schemas.EntityIn) -> str:
        company = self._get(self.companies, company_id, "company")
        eid = self._id("en")
        company.entities[eid] = data
        return eid

    # --- offers ---------------------------------------------------------
    def create_offer(self, company_id: str, data: schemas.OfferIn) -> str:
        company = self._get(self.companies, company_id, "company")
        if data.entity_id not in company.entities:
            raise NotFound(f"entity {data.entity_id!r} not found for company")
        oid = self._id("of")
        self.offers[oid] = Offer(oid, company_id, data)
        return oid

    def _offer_profile(self, offer: Offer):
        company = self.companies[offer.company_id]
        entity = company.entities[offer.data.entity_id]
        return campaign_profile(
            offer.id,
            offer.data.title,
            brand_mission=company.data.mission,
            entity_description=f"{entity.name}. {entity.description}",
            briefing=offer.data.briefing,
            target_audience=offer.data.target_audience,
            values=company.data.values,
            tone_of_voice=company.data.tone_of_voice,
            topics=offer.data.topics,
        )

    def publish_offer(self, company_id: str, offer_id: str) -> Offer:
        """UC 5.28 + 5.33: publish, run matching, notify matched creators."""
        offer = self._get(self.offers, offer_id, "offer")
        if offer.company_id != company_id:
            raise Forbidden("offer belongs to another company")
        if offer.status != OfferStatus.DRAFT:
            raise TransitionError(f"offer is {offer.status.value}")
        r = offer.data.requirements
        req = Requirements(
            platforms=set(r.platforms),
            min_followers=r.min_followers,
            max_followers=r.max_followers,
            min_engagement_rate=r.min_engagement_rate,
            topics=set(r.topics),
            languages=set(r.languages),
            countries=set(r.countries),
        )
        pv = self.engine.upsert(self._offer_profile(offer))
        matches = self.engine.match(
            pv,
            CREATOR,
            requirements=req,
            goal=CampaignGoal(offer.data.goal),
            k=500,
            min_fit=offer.data.min_fit,
        )
        offer.matches = {m.id: m.fit_score for m in matches}
        offer.status = OfferStatus.PUBLISHED
        for m in matches:
            self.notify(m.id, "new_offer", f"Neues passendes Angebot: {offer.data.title} (Fit {m.fit_score})")
        self.notify(company_id, "offer_published", f"{len(matches)} passende Creator gefunden")
        return offer

    def preview_matches(self, company_id: str, offer_id: str, k: int = 10):
        offer = self._get(self.offers, offer_id, "offer")
        if offer.company_id != company_id:
            raise Forbidden("offer belongs to another company")
        return self.engine.match(self._offer_profile(offer), CREATOR, k=k, goal=CampaignGoal(offer.data.goal))

    def offers_for_creator(self, creator_id: str) -> list[Offer]:
        """UC 5.34: only matched, published, not-declined offers – best fit first."""
        self._get(self.creators, creator_id, "creator")
        visible = [
            o
            for o in self.offers.values()
            if o.status == OfferStatus.PUBLISHED
            and creator_id in o.matches
            and creator_id not in o.declined_by
        ]
        return sorted(visible, key=lambda o: -o.matches[creator_id])

    # --- applications ---------------------------------------------------
    def apply(self, creator_id: str, offer_id: str, message: str = "") -> Application:
        offer = self._get(self.offers, offer_id, "offer")
        if offer not in self.offers_for_creator(creator_id):
            raise Forbidden("creator is not matched to this offer")
        if any(a.offer_id == offer_id and a.creator_id == creator_id for a in self.applications.values()):
            raise TransitionError("already applied")
        app = Application(self._id("ap"), offer_id, creator_id, message)
        self.applications[app.id] = app
        self.notify(offer.company_id, "new_application", f"Neue Bewerbung auf {offer.data.title}")
        return app

    def decline(self, creator_id: str, offer_id: str, reason: str = "") -> None:
        offer = self._get(self.offers, offer_id, "offer")
        if creator_id not in offer.matches:
            raise Forbidden("creator is not matched to this offer")
        offer.declined_by.add(creator_id)

    def decide(self, company_id: str, application_id: str, accept: bool) -> Collaboration | None:
        """UC 5.29: accept → collaboration + escrow hold; reject → notify."""
        app = self._get(self.applications, application_id, "application")
        offer = self.offers[app.offer_id]
        if offer.company_id != company_id:
            raise Forbidden("application belongs to another company")
        if app.status != ApplicationStatus.NEW:
            raise TransitionError(f"application is {app.status.value}")
        if not accept:
            app.status = ApplicationStatus.REJECTED
            self.notify(app.creator_id, "application_rejected", offer.data.title)
            return None
        app.status = ApplicationStatus.ACCEPTED
        collab = Collaboration(self._id("cb"), offer.id, app.creator_id, company_id, offer.data.fee_cents)
        self.payments.hold(collab.id, company_id, offer.data.fee_cents)
        collab.escrow_cents = offer.data.fee_cents
        self.collaborations[collab.id] = collab
        self.notify(app.creator_id, "application_accepted", f"Kooperation bestätigt: {offer.data.title}")
        return collab

    # --- collaboration lifecycle ---------------------------------------
    def collaboration(self, actor_id: str, collab_id: str) -> Collaboration:
        c = self._get(self.collaborations, collab_id, "collaboration")
        if actor_id not in (c.creator_id, c.company_id):
            raise Forbidden("not a party of this collaboration")  # assumption A-7
        return c

    def submit_content(self, creator_id: str, collab_id: str, url: str, desc: str) -> Collaboration:
        c = self.collaboration(creator_id, collab_id)
        if creator_id != c.creator_id:
            raise Forbidden("only the creator uploads content")
        c.submit_content(url, desc)
        self.notify(c.company_id, "content_submitted", collab_id)
        return c

    def review(self, company_id: str, collab_id: str, approve: bool, feedback: str) -> Collaboration:
        c = self.collaboration(company_id, collab_id)
        if company_id != c.company_id:
            raise Forbidden("only the company reviews content")
        c.review(approve, feedback)
        self.notify(c.creator_id, "content_approved" if approve else "changes_requested", feedback)
        return c

    def confirm_fulfilment(self, company_id: str, collab_id: str) -> Collaboration:
        """UC 5.31 + 5.32: confirm, then automatically pay out."""
        c = self.collaboration(company_id, collab_id)
        if company_id != c.company_id:
            raise Forbidden("only the company confirms fulfilment")
        c.confirm_fulfilment()
        creator_cents, platform_cents = c.payout(self.fees)
        self.payments.release(c.id, c.creator_id, creator_cents)
        self.payments.release(c.id, "wefluence", platform_cents)
        self.notify(c.creator_id, "paid_out", f"{creator_cents} ct ausgezahlt")
        self.notify(c.company_id, "paid_out", collab_id)
        return c

    def cancel(self, actor_id: str, collab_id: str, reason: str) -> Collaboration:
        c = self.collaboration(actor_id, collab_id)
        role = Role.CREATOR if actor_id == c.creator_id else Role.COMPANY
        kill_fee_before = c.creator_paid_cents
        refund = c.cancel(role, self.fees, reason)
        if refund:
            self.payments.refund(c.id, c.company_id, refund)
        if c.creator_paid_cents > kill_fee_before:
            self.payments.release(c.id, c.creator_id, c.creator_paid_cents - kill_fee_before)
        for party in (c.creator_id, c.company_id):
            self.notify(party, "cancelled", reason or collab_id)
        return c
