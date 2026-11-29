"""Payment provider boundary (requirements AB-4).

Wefluence never holds customer funds itself; it orchestrates an external
provider (Stripe Connect, PayPal, SEPA). ``FakeEscrowProvider`` records the
calls in memory so the whole lifecycle is testable without a provider.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


class PaymentProvider(Protocol):
    def hold(self, reference: str, payer_id: str, amount_cents: int) -> str: ...
    def release(self, reference: str, payee_id: str, amount_cents: int) -> str: ...
    def refund(self, reference: str, payer_id: str, amount_cents: int) -> str: ...


@dataclass
class FakeEscrowProvider:
    ledger: list[tuple[str, str, str, int]] = field(default_factory=list)

    def _record(self, op: str, ref: str, party: str, amount: int) -> str:
        if amount < 0:
            raise ValueError("amount must be non-negative")
        self.ledger.append((op, ref, party, amount))
        return f"{op}_{len(self.ledger)}"

    def hold(self, reference: str, payer_id: str, amount_cents: int) -> str:
        return self._record("hold", reference, payer_id, amount_cents)

    def release(self, reference: str, payee_id: str, amount_cents: int) -> str:
        return self._record("release", reference, payee_id, amount_cents)

    def refund(self, reference: str, payer_id: str, amount_cents: int) -> str:
        return self._record("refund", reference, payer_id, amount_cents)
