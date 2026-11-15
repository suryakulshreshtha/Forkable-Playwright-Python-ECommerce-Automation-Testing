"""Test cards for ForkMart's pretend payment provider.

Real payment providers publish "sandbox" card numbers with scripted outcomes
so that a decline can be tested on demand. ForkMart does the same (see
``TEST_CARD_OUTCOMES`` in ``store/domain.py``). None of these is a real card.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Card:
    number: str
    expiry: str  # MM/YY
    cvc: str
    name: str = "Test Shopper"

    @property
    def last4(self) -> str:
        return self.number.replace(" ", "")[-4:]


# 12/39 keeps these tests green until December 2039.
CARD_VALID = Card("4242 4242 4242 4242", "12/39", "123")
CARD_DECLINED = Card("4000 0000 0000 0002", "12/39", "123")
CARD_INSUFFICIENT_FUNDS = Card("4000 0000 0000 9995", "12/39", "123")
CARD_EXPIRED = Card("4242 4242 4242 4242", "01/20", "123")
#: Last digit changed, so the Luhn check fails.
CARD_INVALID_NUMBER = Card("4242 4242 4242 4241", "12/39", "123")
