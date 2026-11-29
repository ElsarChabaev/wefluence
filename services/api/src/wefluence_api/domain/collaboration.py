"""Cooperation lifecycle (requirements UC 5.23 – 5.37).

    Offer:        DRAFT ──publish──► PUBLISHED ──close──► CLOSED
    Application:  NEW ──► ACCEPTED | REJECTED | WITHDRAWN
    Collaboration (created when a company accepts an application; the agreed
    fee is captured and frozen in escrow – assumption A-3):

        CONFIRMED ──upload──► CONTENT_SUBMITTED ──approve──► CONTENT_APPROVED
             ▲                     │  request_changes                │ fulfil
             └──── CHANGES_REQUESTED ◄┘                              ▼
                                                                FULFILLED ──payout──► PAID_OUT
        any non-terminal state ──cancel──► CANCELLED (refund / penalty policy)

All transitions are explicit and role-checked; anything else raises
:class:`TransitionError`. Money is handled as integer cents only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum


class Role(str, Enum):
    CREATOR = "creator"
    COMPANY = "company"
    ADMIN = "admin"
    SYSTEM = "system"


class OfferStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CLOSED = "closed"


class ApplicationStatus(str, Enum):
    NEW = "new"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class CollabStatus(str, Enum):
    CONFIRMED = "confirmed"
    CONTENT_SUBMITTED = "content_submitted"
    CHANGES_REQUESTED = "changes_requested"
    CONTENT_APPROVED = "content_approved"
    FULFILLED = "fulfilled"
    PAID_OUT = "paid_out"
    CANCELLED = "cancelled"


TERMINAL = {CollabStatus.PAID_OUT, CollabStatus.CANCELLED}

# (from_state, action) -> (to_state, roles allowed)
TRANSITIONS: dict[tuple[CollabStatus, str], tuple[CollabStatus, frozenset[Role]]] = {
    (CollabStatus.CONFIRMED, "submit_content"): (CollabStatus.CONTENT_SUBMITTED, frozenset({Role.CREATOR})),
    (CollabStatus.CHANGES_REQUESTED, "submit_content"): (
        CollabStatus.CONTENT_SUBMITTED,
        frozenset({Role.CREATOR}),
    ),
    (CollabStatus.CONTENT_SUBMITTED, "approve_content"): (
        CollabStatus.CONTENT_APPROVED,
        frozenset({Role.COMPANY}),
    ),
    (CollabStatus.CONTENT_SUBMITTED, "request_changes"): (
        CollabStatus.CHANGES_REQUESTED,
        frozenset({Role.COMPANY}),
    ),
    (CollabStatus.CONTENT_APPROVED, "confirm_fulfilment"): (
        CollabStatus.FULFILLED,
        frozenset({Role.COMPANY}),
    ),
    (CollabStatus.FULFILLED, "payout"): (CollabStatus.PAID_OUT, frozenset({Role.SYSTEM})),
}


class TransitionError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class FeePolicy:
    """Success-fee model: free until a cooperation is realised.

    ``commission_bps`` is in basis points (1000 = 10 %). The concrete rate is a
    business decision and intentionally configurable.
    """

    commission_bps: int = 1000
    # Share of the fee the creator keeps if the *company* cancels after content
    # was already submitted (protects creator work). 0 – 10000 bps.
    creator_kill_fee_bps: int = 2500

    def split(self, fee_cents: int) -> tuple[int, int]:
        """Return ``(creator_payout, platform_commission)`` – sums to ``fee_cents``."""
        if fee_cents < 0:
            raise ValueError("fee must be non-negative")
        commission = fee_cents * self.commission_bps // 10_000
        return fee_cents - commission, commission


@dataclass(slots=True)
class Event:
    at: datetime
    actor_role: Role
    action: str
    from_status: CollabStatus | None
    to_status: CollabStatus
    note: str = ""


@dataclass(slots=True)
class Collaboration:
    id: str
    offer_id: str
    creator_id: str
    company_id: str
    fee_cents: int
    status: CollabStatus = CollabStatus.CONFIRMED
    escrow_cents: int = 0
    creator_paid_cents: int = 0
    platform_paid_cents: int = 0
    refunded_cents: int = 0
    content: list[dict[str, str]] = field(default_factory=list)
    feedback: list[str] = field(default_factory=list)
    history: list[Event] = field(default_factory=list)

    # ------------------------------------------------------------------
    def _log(self, role: Role, action: str, prev: CollabStatus | None, note: str = "") -> None:
        self.history.append(Event(datetime.now(UTC), role, action, prev, self.status, note))

    def apply(self, action: str, role: Role, note: str = "") -> CollabStatus:
        key = (self.status, action)
        if key not in TRANSITIONS:
            raise TransitionError(f"action {action!r} not allowed in state {self.status.value}")
        target, roles = TRANSITIONS[key]
        if role not in roles and role != Role.ADMIN:
            raise TransitionError(f"role {role.value} may not {action}")
        prev, self.status = self.status, target
        self._log(role, action, prev, note)
        return self.status

    def submit_content(self, url: str, description: str = "") -> None:
        self.apply("submit_content", Role.CREATOR)
        self.content.append({"url": url, "description": description})

    def review(self, approve: bool, feedback: str = "") -> None:
        if approve:
            self.apply("approve_content", Role.COMPANY, feedback)
        else:
            if not feedback.strip():
                raise TransitionError("change requests need concrete feedback")
            self.apply("request_changes", Role.COMPANY, feedback)
            self.feedback.append(feedback)

    def confirm_fulfilment(self) -> None:
        self.apply("confirm_fulfilment", Role.COMPANY)

    def payout(self, policy: FeePolicy) -> tuple[int, int]:
        creator, platform = policy.split(self.escrow_cents)
        self.apply("payout", Role.SYSTEM)
        self.creator_paid_cents, self.platform_paid_cents = creator, platform
        self.escrow_cents = 0
        return creator, platform

    def cancel(self, role: Role, policy: FeePolicy, reason: str = "") -> int:
        """Cancel early (UC 5.25). Returns the amount refunded to the company."""
        if self.status in TERMINAL or self.status == CollabStatus.FULFILLED:
            raise TransitionError(f"cannot cancel in state {self.status.value}")
        work_done = self.status in {
            CollabStatus.CONTENT_SUBMITTED,
            CollabStatus.CHANGES_REQUESTED,
            CollabStatus.CONTENT_APPROVED,
        }
        kill_fee = 0
        if role == Role.COMPANY and work_done:
            kill_fee = self.escrow_cents * policy.creator_kill_fee_bps // 10_000
        refund = self.escrow_cents - kill_fee
        self.creator_paid_cents += kill_fee
        self.refunded_cents += refund
        self.escrow_cents = 0
        prev, self.status = self.status, CollabStatus.CANCELLED
        self._log(role, "cancel", prev, reason)
        return refund
