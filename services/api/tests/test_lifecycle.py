import pytest

from wefluence_api.domain.collaboration import (
    Collaboration,
    CollabStatus,
    FeePolicy,
    Role,
    TransitionError,
)


def make(fee: int = 100_00) -> Collaboration:
    c = Collaboration("cb", "of", "cr", "co", fee)
    c.escrow_cents = fee
    return c


def test_fee_split_sums_to_fee():
    policy = FeePolicy(commission_bps=1000)
    assert policy.split(100_00) == (90_00, 10_00)
    for fee in (1, 99, 12_345):
        assert sum(policy.split(fee)) == fee


def test_happy_path_with_change_request():
    c = make()
    c.submit_content("https://example.org/v1")
    c.review(approve=False, feedback="Bitte Hashtag #ad ergänzen")
    assert c.status == CollabStatus.CHANGES_REQUESTED
    c.submit_content("https://example.org/v2")
    c.review(approve=True)
    c.confirm_fulfilment()
    creator, platform = c.payout(FeePolicy())
    assert (creator, platform) == (90_00, 10_00)
    assert c.status == CollabStatus.PAID_OUT and c.escrow_cents == 0
    assert [e.action for e in c.history] == [
        "submit_content",
        "request_changes",
        "submit_content",
        "approve_content",
        "confirm_fulfilment",
        "payout",
    ]


def test_cannot_skip_review():
    c = make()
    with pytest.raises(TransitionError):
        c.confirm_fulfilment()


def test_role_enforced():
    c = make()
    with pytest.raises(TransitionError):
        c.apply("submit_content", Role.COMPANY)


def test_change_request_requires_feedback():
    c = make()
    c.submit_content("https://example.org/v1")
    with pytest.raises(TransitionError):
        c.review(approve=False, feedback="  ")


def test_cancel_before_work_refunds_all():
    c = make()
    assert c.cancel(Role.COMPANY, FeePolicy()) == 100_00
    assert c.status == CollabStatus.CANCELLED


def test_company_cancel_after_work_pays_kill_fee():
    c = make()
    c.submit_content("https://example.org/v1")
    refund = c.cancel(Role.COMPANY, FeePolicy(creator_kill_fee_bps=2500))
    assert refund == 75_00 and c.creator_paid_cents == 25_00


def test_cannot_cancel_after_fulfilment():
    c = make()
    c.submit_content("https://example.org/v1")
    c.review(True)
    c.confirm_fulfilment()
    with pytest.raises(TransitionError):
        c.cancel(Role.COMPANY, FeePolicy())
