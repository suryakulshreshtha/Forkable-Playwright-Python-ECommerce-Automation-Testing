"""ForkMart business rules.

This module is deliberately *pure*: it imports nothing from Flask, touches no
database and reads no clock unless you pass one in. (Its only import from the
store is ``bugs``, the switchboard for the practice defects in Module 20.) Every rule the store
enforces (pricing, promotions, shipping, tax, card authorisation, validation,
order life cycle) lives here as a plain function.

Why that matters for a testing course
-------------------------------------
Pure functions are the cheapest thing in the world to test: no browser, no
server, microseconds per test. Module 02 (test design techniques) points
hundreds of parametrised test cases at this file. The browser tests in later
modules then only need to prove that the *wiring* is right, not re-prove every
rule. That split is the test pyramid in practice.

The written specification for these rules is in ``docs/store-requirements.md``.
Requirement IDs (for example ``FR-PRICE-03``) are quoted in the comments below
so that code, specification and tests can be traced to each other.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from enum import StrEnum

from . import bugs

# --------------------------------------------------------------------------
# Money
# --------------------------------------------------------------------------

CENT = Decimal("0.01")


def money(value: Decimal | int | str | float) -> Decimal:
    """Return ``value`` as a Decimal rounded half-up to whole cents.

    Money is never stored as a binary float in ForkMart, because
    ``0.1 + 0.2 != 0.3`` in floating point. Going through ``str`` first means
    that a float that sneaks in is at least converted from its printed form.
    """
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def format_money(value: Decimal) -> str:
    """Format a Decimal as the store displays it, for example ``$1,234.50``."""
    return f"${money(value):,.2f}"


# --------------------------------------------------------------------------
# Constants that the specification fixes
# --------------------------------------------------------------------------

MAX_QTY_PER_LINE = 10  # FR-CART-03
FREE_SHIPPING_THRESHOLD = Decimal("50.00")  # FR-PRICE-04

#: method code -> (label shown to shoppers, base price)
SHIPPING_METHODS: dict[str, tuple[str, Decimal]] = {
    "standard": ("Standard delivery (3-5 working days)", Decimal("4.99")),
    "express": ("Express delivery (next working day)", Decimal("14.99")),
    "pickup": ("Collect from store", Decimal("0.00")),
}

#: ISO country code -> display name
COUNTRIES: dict[str, str] = {
    "US": "United States",
    "GB": "United Kingdom",
    "DE": "Germany",
    "IN": "India",
}

#: ISO country code -> tax rate applied to goods (FR-PRICE-06)
TAX_RATES: dict[str, Decimal] = {
    "US": Decimal("0.08"),
    "GB": Decimal("0.20"),
    "DE": Decimal("0.19"),
    "IN": Decimal("0.18"),
}


class DomainError(ValueError):
    """A business rule was broken.

    ``code`` is a stable machine-readable identifier (tests assert on it);
    ``message`` is the sentence shown to the shopper (tests assert on that too,
    but separately, so a copy change breaks one test and not fifty).
    """

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


# --------------------------------------------------------------------------
# Cart quantity rules
# --------------------------------------------------------------------------


def validate_quantity(quantity: int, stock: int) -> None:
    """Raise :class:`DomainError` unless ``quantity`` may be held in a cart line.

    FR-CART-02  quantity must be a whole number of at least 1
    FR-CART-03  at most ``MAX_QTY_PER_LINE`` of one product per order
    FR-CART-04  never more than is in stock
    """
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        raise DomainError("invalid_quantity", "Quantity must be a whole number.")
    if quantity < 1:
        raise DomainError("invalid_quantity", "Quantity must be at least 1.")
    if stock <= 0:
        raise DomainError("out_of_stock", "Sorry, this item is out of stock.")
    # SEEDED DEFECT "qty-limit": the per-line limit is not enforced.
    if quantity > MAX_QTY_PER_LINE and not bugs.is_on("qty-limit"):
        raise DomainError(
            "quantity_limit",
            f"You can buy at most {MAX_QTY_PER_LINE} of this item per order.",
        )
    if quantity > stock:
        raise DomainError("insufficient_stock", f"Only {stock} left in stock.")


# --------------------------------------------------------------------------
# Promotions
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Promo:
    """One promotion code and the conditions attached to it."""

    code: str
    description: str
    percent_off: Decimal = Decimal("0")
    free_standard_shipping: bool = False
    min_subtotal: Decimal = Decimal("0.00")
    expired: bool = False


PROMOS: dict[str, Promo] = {
    "WELCOME10": Promo("WELCOME10", "10% off your order", percent_off=Decimal("10")),
    "SAVE20": Promo(
        "SAVE20",
        "20% off orders of $100.00 or more",
        percent_off=Decimal("20"),
        min_subtotal=Decimal("100.00"),
    ),
    "FREESHIP": Promo("FREESHIP", "Free standard delivery", free_standard_shipping=True),
    "EXPIRED5": Promo("EXPIRED5", "5% off (ended)", percent_off=Decimal("5"), expired=True),
}


def normalise_promo_code(raw: str | None) -> str:
    """Promo codes are case-insensitive and ignore surrounding spaces (FR-PROMO-01)."""
    return (raw or "").strip().upper()


def find_promo(raw_code: str | None) -> Promo:
    """Look a code up, or raise a :class:`DomainError` explaining why it fails.

    Eligibility that depends on the basket (the SAVE20 minimum spend) is *not*
    checked here; :func:`price_cart` re-checks it every time the basket changes.
    """
    code = normalise_promo_code(raw_code)
    if not code:
        raise DomainError("promo_missing", "Enter a promo code.")
    promo = PROMOS.get(code)
    if promo is None:
        raise DomainError("promo_unknown", "Promo code not recognised.")
    if promo.expired:
        raise DomainError("promo_expired", "This promo code has expired.")
    return promo


# --------------------------------------------------------------------------
# Pricing
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Quote:
    """Everything the order summary box shows, computed in one place."""

    subtotal: Decimal
    discount: Decimal
    shipping: Decimal
    tax: Decimal
    total: Decimal
    shipping_method: str
    country: str | None
    promo_code: str | None
    promo_applied: bool
    promo_message: str | None
    #: how much more the shopper must spend to unlock free standard delivery
    free_shipping_gap: Decimal

    def as_json(self) -> dict[str, object]:
        """Serialise for the REST API. Amounts are strings, never floats."""
        return {
            "subtotal": f"{self.subtotal:.2f}",
            "discount": f"{self.discount:.2f}",
            "shipping": f"{self.shipping:.2f}",
            "tax": f"{self.tax:.2f}",
            "total": f"{self.total:.2f}",
            "shipping_method": self.shipping_method,
            "country": self.country,
            "promo_code": self.promo_code,
            "promo_applied": self.promo_applied,
            "promo_message": self.promo_message,
            "free_shipping_gap": f"{self.free_shipping_gap:.2f}",
        }


def price_cart(
    lines: list[tuple[Decimal, int]],
    promo_code: str | None = None,
    shipping_method: str = "standard",
    country: str | None = None,
) -> Quote:
    """Price a basket.

    ``lines`` is a list of ``(unit_price, quantity)`` pairs.

    The order of operations is part of the specification, because changing it
    changes the answer:

    1. FR-PRICE-01  subtotal = sum of unit price x quantity
    2. FR-PRICE-02  discount = percentage promo applied to the subtotal
    3. FR-PRICE-03  shipping is chosen from the method's base price
    4. FR-PRICE-04  standard delivery is free when (subtotal - discount) >= 50.00
    5. FR-PRICE-05  FREESHIP makes *standard* delivery free, never express
    6. FR-PRICE-06  tax = country rate x (subtotal - discount); shipping is not taxed
    7. FR-PRICE-07  total = subtotal - discount + shipping + tax
    8. FR-PRICE-08  every amount is rounded half-up to cents as it is computed
    """
    if shipping_method not in SHIPPING_METHODS:
        raise DomainError("invalid_shipping_method", "Choose a delivery method.")
    if country is not None and country not in TAX_RATES:
        raise DomainError("invalid_country", "We do not deliver to that country yet.")

    subtotal = money(sum((price * qty for price, qty in lines), Decimal("0")))

    # --- promotion -----------------------------------------------------
    promo: Promo | None = None
    promo_applied = False
    promo_message: str | None = None
    code = normalise_promo_code(promo_code) or None
    if code:
        promo = PROMOS.get(code)
        if promo is None or promo.expired:
            # A code that is no longer valid simply stops applying.
            promo, promo_message = None, "This promo code is no longer valid."
        elif subtotal < promo.min_subtotal and not bugs.is_on("promo-min-spend"):
            # SEEDED DEFECT "promo-min-spend" skips this branch.
            # FR-PROMO-04: the code stays attached but gives nothing until the
            # basket qualifies again.
            promo_message = (
                f"{promo.code} needs a subtotal of {format_money(promo.min_subtotal)} or more."
            )
        else:
            promo_applied = True
            promo_message = f"{promo.code} applied: {promo.description}."

    discount = Decimal("0.00")
    if promo and promo_applied and promo.percent_off:
        discount = money(subtotal * promo.percent_off / Decimal("100"))
    discounted = subtotal - discount

    # --- shipping ------------------------------------------------------
    shipping = SHIPPING_METHODS[shipping_method][1]
    free_shipping_gap = Decimal("0.00")
    if subtotal == 0:
        shipping = Decimal("0.00")  # nothing to ship
    elif shipping_method == "standard":
        qualifies_by_spend = discounted >= FREE_SHIPPING_THRESHOLD
        if bugs.is_on("free-shipping-boundary"):
            # SEEDED DEFECT: the classic off-by-one, ">" where ">=" was specified.
            qualifies_by_spend = discounted > FREE_SHIPPING_THRESHOLD
        qualifies_by_promo = bool(promo and promo_applied and promo.free_standard_shipping)
        if qualifies_by_spend or qualifies_by_promo:
            shipping = Decimal("0.00")
        else:
            free_shipping_gap = money(FREE_SHIPPING_THRESHOLD - discounted)

    # --- tax and total ---------------------------------------------------
    tax = money(discounted * TAX_RATES[country]) if country else Decimal("0.00")
    if country and bugs.is_on("tax-rounding"):
        # SEEDED DEFECT: truncates instead of rounding half-up.
        tax = (discounted * TAX_RATES[country]).quantize(CENT, rounding=ROUND_DOWN)
    total = money(discounted + shipping + tax)

    return Quote(
        subtotal=subtotal,
        discount=discount,
        shipping=money(shipping),
        tax=tax,
        total=total,
        shipping_method=shipping_method,
        country=country,
        promo_code=code,
        promo_applied=promo_applied,
        promo_message=promo_message,
        free_shipping_gap=free_shipping_gap,
    )


# --------------------------------------------------------------------------
# Card payments (a simulated payment service provider)
# --------------------------------------------------------------------------

#: Card numbers with scripted outcomes, in the spirit of a PSP sandbox.
TEST_CARD_OUTCOMES: dict[str, tuple[str, str]] = {
    "4000000000000002": ("card_declined", "Your card was declined."),
    "4000000000009995": ("insufficient_funds", "Your card has insufficient funds."),
}


@dataclass(frozen=True)
class CardAuthorisation:
    approved: bool
    code: str
    message: str
    last4: str | None = None


def luhn_valid(number: str) -> bool:
    """Check a card number with the Luhn (mod 10) algorithm.

    Working from the right, every second digit is doubled; if doubling gives a
    two-digit number its digits are added (same as subtracting 9). The number
    is valid when the grand total is a multiple of 10.
    """
    digits = re.sub(r"[ -]", "", number or "")
    if not digits.isdigit() or not 13 <= len(digits) <= 19:
        return False
    total = 0
    for index, char in enumerate(reversed(digits)):
        digit = int(char)
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0


def parse_expiry(raw: str) -> tuple[int, int] | None:
    """Parse ``MM/YY`` or ``MM/YYYY`` into ``(month, four_digit_year)``."""
    match = re.fullmatch(r"\s*(\d{1,2})\s*/\s*(\d{2}|\d{4})\s*", raw or "")
    if not match:
        return None
    month, year = int(match.group(1)), int(match.group(2))
    if year < 100:
        year += 2000
    if not 1 <= month <= 12:
        return None
    return month, year


def authorise_card(
    number: str, expiry: str, cvc: str, today: date | None = None
) -> CardAuthorisation:
    """Decide whether a card payment is approved (FR-PAY-01 to FR-PAY-05).

    ``today`` is injectable so that tests never depend on the real calendar.
    Checks run in a fixed order and the first failure wins.
    """
    today = today or date.today()
    digits = re.sub(r"[ -]", "", number or "")

    if not luhn_valid(digits):
        return CardAuthorisation(False, "invalid_number", "Card number is invalid.")

    parsed = parse_expiry(expiry)
    if parsed is None:
        return CardAuthorisation(False, "invalid_expiry", "Expiry date must be MM/YY.")
    month, year = parsed
    # A card is usable until the last day of its expiry month.
    if (year, month) < (today.year, today.month):
        return CardAuthorisation(False, "expired_card", "Your card has expired.")

    if not re.fullmatch(r"\d{3,4}", (cvc or "").strip()):
        return CardAuthorisation(False, "invalid_cvc", "Security code must be 3 or 4 digits.")

    if digits in TEST_CARD_OUTCOMES:
        code, message = TEST_CARD_OUTCOMES[digits]
        return CardAuthorisation(False, code, message)

    return CardAuthorisation(True, "approved", "Card authorised.", last4=digits[-4:])


# --------------------------------------------------------------------------
# Form validation
# --------------------------------------------------------------------------

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$")
_POSTCODE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 -]{1,8}[A-Za-z0-9]$")


def is_valid_email(email: str | None) -> bool:
    """A pragmatic email check: ``local@domain.tld``, at most 254 characters."""
    email = (email or "").strip()
    return len(email) <= 254 and bool(_EMAIL_RE.fullmatch(email))


def password_problems(password: str | None) -> list[str]:
    """Return every rule the password breaks (empty list means acceptable).

    FR-AUTH-03: at least 8 characters, at least one letter, at least one digit.
    """
    password = password or ""
    problems: list[str] = []
    if len(password) < 8:
        problems.append("Password must be at least 8 characters.")
    if not re.search(r"[A-Za-z]", password):
        problems.append("Password must contain a letter.")
    if not re.search(r"\d", password):
        problems.append("Password must contain a digit.")
    return problems


def validate_checkout(form: dict[str, str]) -> dict[str, str]:
    """Validate the checkout form. Returns ``{field_name: error_message}``."""
    errors: dict[str, str] = {}
    if not is_valid_email(form.get("email")):
        errors["email"] = "Enter a valid email address."
    if len((form.get("full_name") or "").strip()) < 2:
        errors["full_name"] = "Enter your full name."
    if len((form.get("address_line1") or "").strip()) < 3:
        errors["address_line1"] = "Enter the first line of your address."
    if len((form.get("city") or "").strip()) < 2:
        errors["city"] = "Enter your town or city."
    if not _POSTCODE_RE.fullmatch((form.get("postcode") or "").strip()):
        errors["postcode"] = "Enter a valid postcode (3 to 10 letters or digits)."
    if form.get("country") not in COUNTRIES:
        errors["country"] = "Choose a country."
    if form.get("shipping_method") not in SHIPPING_METHODS:
        errors["shipping_method"] = "Choose a delivery method."
    return errors


# --------------------------------------------------------------------------
# Order life cycle (a finite state machine)
# --------------------------------------------------------------------------


class OrderStatus(StrEnum):
    CONFIRMED = "confirmed"
    PACKED = "packed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    RETURNED = "returned"


#: (current status, event) -> next status. Anything not listed is illegal.
ORDER_TRANSITIONS: dict[tuple[OrderStatus, str], OrderStatus] = {
    (OrderStatus.CONFIRMED, "pack"): OrderStatus.PACKED,
    (OrderStatus.PACKED, "ship"): OrderStatus.SHIPPED,
    (OrderStatus.SHIPPED, "deliver"): OrderStatus.DELIVERED,
    (OrderStatus.CONFIRMED, "cancel"): OrderStatus.CANCELLED,
    (OrderStatus.PACKED, "cancel"): OrderStatus.CANCELLED,
    (OrderStatus.DELIVERED, "return"): OrderStatus.RETURNED,
}

ORDER_EVENTS: tuple[str, ...] = ("pack", "ship", "deliver", "cancel", "return")


def next_order_status(current: OrderStatus, event: str) -> OrderStatus:
    """Apply ``event`` to an order in ``current`` status (FR-ORDER-04)."""
    try:
        return ORDER_TRANSITIONS[(OrderStatus(current), event)]
    except KeyError:
        raise DomainError(
            "invalid_transition",
            f"An order that is {OrderStatus(current).value} cannot be changed by '{event}'.",
        ) from None


def can_cancel(status: OrderStatus) -> bool:
    return (OrderStatus(status), "cancel") in ORDER_TRANSITIONS
