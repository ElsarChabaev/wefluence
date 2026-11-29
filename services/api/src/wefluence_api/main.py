"""HTTP API for the wefluence prototype.

Authentication is out of scope for the prototype: the calling actor is
identified by the ``X-Actor-Id`` header. Production uses OIDC/JWT with the
same authorisation checks (see ``docs/architecture.md``).

Run locally:  ``uvicorn wefluence_api.main:app --reload``
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from . import __version__, schemas
from .domain.collaboration import Collaboration, TransitionError
from .service import Forbidden, NotFound, Offer, Platform

app = FastAPI(
    title="wefluence API",
    version=__version__,
    description="Value-based matching infrastructure for creators and brands.",
)
app.state.platform = Platform()


def platform(request: Request) -> Platform:
    return request.app.state.platform


Actor = Annotated[str, Header(alias="X-Actor-Id", min_length=1)]
P = Annotated[Platform, Depends(platform)]


@app.exception_handler(NotFound)
async def _not_found(_: Request, exc: NotFound) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(Forbidden)
async def _forbidden(_: Request, exc: Forbidden) -> JSONResponse:
    return JSONResponse(status_code=403, content={"detail": str(exc)})


@app.exception_handler(TransitionError)
async def _conflict(_: Request, exc: TransitionError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})


def _offer_out(o: Offer) -> schemas.OfferOut:
    return schemas.OfferOut(
        id=o.id,
        company_id=o.company_id,
        title=o.data.title,
        status=o.status,
        fee_cents=o.data.fee_cents,
        matched_creator_ids=list(o.matches),
    )


def _collab_out(c: Collaboration) -> schemas.CollaborationOut:
    return schemas.CollaborationOut(
        id=c.id,
        offer_id=c.offer_id,
        creator_id=c.creator_id,
        company_id=c.company_id,
        status=c.status,
        fee_cents=c.fee_cents,
        escrow_cents=c.escrow_cents,
        creator_paid_cents=c.creator_paid_cents,
        platform_paid_cents=c.platform_paid_cents,
        refunded_cents=c.refunded_cents,
    )


@app.get("/health", tags=["system"])
def health(p: P) -> dict[str, object]:
    return {"status": "ok", "version": __version__, "creators": len(p.creators)}


# --- registration ---------------------------------------------------------
@app.post("/creators", response_model=schemas.IdOut, status_code=201, tags=["registration"])
def register_creator(body: schemas.CreatorIn, p: P) -> schemas.IdOut:
    return schemas.IdOut(id=p.register_creator(body))


@app.post("/companies", response_model=schemas.IdOut, status_code=201, tags=["registration"])
def register_company(body: schemas.CompanyIn, p: P) -> schemas.IdOut:
    return schemas.IdOut(id=p.register_company(body))


@app.post("/entities", response_model=schemas.IdOut, status_code=201, tags=["campaigns"])
def add_entity(body: schemas.EntityIn, p: P, actor: Actor) -> schemas.IdOut:
    return schemas.IdOut(id=p.add_entity(actor, body))


# --- offers & matching ----------------------------------------------------
@app.post("/offers", response_model=schemas.IdOut, status_code=201, tags=["campaigns"])
def create_offer(body: schemas.OfferIn, p: P, actor: Actor) -> schemas.IdOut:
    return schemas.IdOut(id=p.create_offer(actor, body))


@app.get("/offers/{offer_id}/preview", response_model=list[schemas.MatchOut], tags=["matching"])
def preview(offer_id: str, p: P, actor: Actor, k: int = 10) -> list[schemas.MatchOut]:
    return [
        schemas.MatchOut(
            id=m.id,
            name=m.name,
            fit_score=m.fit_score,
            explanation=m.explain(),
            shared_topics=m.shared_topics,
        )
        for m in p.preview_matches(actor, offer_id, k)
    ]


@app.post("/offers/{offer_id}/publish", response_model=schemas.OfferOut, tags=["campaigns"])
def publish(offer_id: str, p: P, actor: Actor) -> schemas.OfferOut:
    return _offer_out(p.publish_offer(actor, offer_id))


@app.get("/me/offers", response_model=list[schemas.OfferOut], tags=["creator"])
def my_offers(p: P, actor: Actor) -> list[schemas.OfferOut]:
    return [_offer_out(o) for o in p.offers_for_creator(actor)]


@app.post(
    "/offers/{offer_id}/apply", response_model=schemas.ApplicationOut, status_code=201, tags=["creator"]
)
def apply(offer_id: str, body: schemas.ApplicationIn, p: P, actor: Actor) -> schemas.ApplicationOut:
    a = p.apply(actor, offer_id, body.message)
    return schemas.ApplicationOut(
        id=a.id,
        offer_id=a.offer_id,
        creator_id=a.creator_id,
        status=a.status,
        fit_score=p.offers[offer_id].matches.get(actor),
    )


@app.post("/offers/{offer_id}/decline", status_code=204, tags=["creator"])
def decline(offer_id: str, body: schemas.DeclineIn, p: P, actor: Actor) -> None:
    p.decline(actor, offer_id, body.reason)


@app.get("/offers/{offer_id}/applications", response_model=list[schemas.ApplicationOut], tags=["campaigns"])
def list_applications(offer_id: str, p: P, actor: Actor) -> list[schemas.ApplicationOut]:
    offer = p.offers.get(offer_id)
    if offer is None:
        raise HTTPException(404, "offer not found")
    if offer.company_id != actor:
        raise HTTPException(403, "offer belongs to another company")
    return [
        schemas.ApplicationOut(
            id=a.id,
            offer_id=a.offer_id,
            creator_id=a.creator_id,
            status=a.status,
            fit_score=offer.matches.get(a.creator_id),
        )
        for a in p.applications.values()
        if a.offer_id == offer_id
    ]


@app.post("/applications/{app_id}/accept", response_model=schemas.CollaborationOut, tags=["campaigns"])
def accept(app_id: str, p: P, actor: Actor) -> schemas.CollaborationOut:
    collab = p.decide(actor, app_id, accept=True)
    assert collab is not None
    return _collab_out(collab)


@app.post("/applications/{app_id}/reject", status_code=204, tags=["campaigns"])
def reject(app_id: str, p: P, actor: Actor) -> None:
    p.decide(actor, app_id, accept=False)


# --- collaboration lifecycle ---------------------------------------------
@app.get("/collaborations/{cid}", response_model=schemas.CollaborationOut, tags=["collaboration"])
def get_collab(cid: str, p: P, actor: Actor) -> schemas.CollaborationOut:
    return _collab_out(p.collaboration(actor, cid))


@app.post("/collaborations/{cid}/content", response_model=schemas.CollaborationOut, tags=["collaboration"])
def upload(cid: str, body: schemas.ContentIn, p: P, actor: Actor) -> schemas.CollaborationOut:
    return _collab_out(p.submit_content(actor, cid, str(body.url), body.description))


@app.post("/collaborations/{cid}/review", response_model=schemas.CollaborationOut, tags=["collaboration"])
def review(cid: str, body: schemas.ReviewIn, p: P, actor: Actor) -> schemas.CollaborationOut:
    return _collab_out(p.review(actor, cid, body.approve, body.feedback))


@app.post("/collaborations/{cid}/fulfil", response_model=schemas.CollaborationOut, tags=["collaboration"])
def fulfil(cid: str, p: P, actor: Actor) -> schemas.CollaborationOut:
    return _collab_out(p.confirm_fulfilment(actor, cid))


@app.post("/collaborations/{cid}/cancel", response_model=schemas.CollaborationOut, tags=["collaboration"])
def cancel(cid: str, body: schemas.CancelIn, p: P, actor: Actor) -> schemas.CollaborationOut:
    return _collab_out(p.cancel(actor, cid, body.reason))


# --- notifications --------------------------------------------------------
@app.get("/me/notifications", response_model=list[schemas.NotificationOut], tags=["messaging"])
def notifications(p: P, actor: Actor) -> list[schemas.NotificationOut]:
    return [
        schemas.NotificationOut(recipient_id=n.recipient_id, kind=n.kind, text=n.text)
        for n in p.notifications
        if n.recipient_id == actor
    ]
