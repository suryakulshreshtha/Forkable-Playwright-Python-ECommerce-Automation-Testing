"""Turning the prices a shopper *sees* into numbers a test can calculate with.

Always use ``Decimal`` for money. Binary floating point cannot represent most
decimal fractions exactly::

    >>> 0.1 + 0.2
    0.30000000000000004
    >>> from decimal import Decimal
    >>> Decimal("0.1") + Decimal("0.2")
    Decimal('0.3')

A test that adds prices as floats will, sooner or later, fail on a correct
total or pass on a wrong one.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal

_CENT = Decimal("0.01")
_AMOUNT = re.compile(r"-?\$?\s*-?\d[\d,]*(?:\.\d+)?")


def parse_money(text: str) -> Decimal:
    """Read an amount from text shown on a page.

    >>> parse_money("$1,234.50")
    Decimal('1234.50')
    >>> parse_money("-$2.90")
    Decimal('-2.90')
    >>> parse_money("Free")
    Decimal('0.00')
    >>> parse_money("Total: $33.18")
    Decimal('33.18')
    """
    cleaned = text.strip()
    if cleaned.lower() == "free":
        return Decimal("0.00")
    match = _AMOUNT.search(cleaned)
    if not match:
        raise ValueError(f"No amount of money found in {text!r}")
    raw = match.group(0)
    negative = "-" in raw
    number = Decimal(re.sub(r"[^\d.]", "", raw)).quantize(_CENT)
    return -number if negative else number


def format_money(amount: Decimal | int | str) -> str:
    """Write an amount the way ForkMart displays it.

    >>> format_money("1234.5")
    '$1,234.50'
    """
    value = Decimal(str(amount)).quantize(_CENT, rounding=ROUND_HALF_UP)
    return f"${value:,.2f}"
