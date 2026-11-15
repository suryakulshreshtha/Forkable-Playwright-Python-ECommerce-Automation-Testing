"""Module 02, part 2: decision tables.

Lesson: course/01-testing-foundations/02-test-design-techniques.md

A decision table lists every combination of *conditions* and the *outcome*
the specification demands for each. One column of the table becomes one test.
It is the right tool when several rules interact, which is exactly what
promotions and delivery charges do.
"""

from datetime import date
from decimal import Decimal

import pytest

from store.domain import DomainError, authorise_card, find_promo, price_cart

D = Decimal

# --------------------------------------------------------------------------
# Delivery charge
# --------------------------------------------------------------------------
#
#   Conditions                      R1        R2        R3        R4        R5      R6
#   delivery method                 standard  standard  standard  express   express pickup
#   (subtotal - discount) >= $50    no        yes       no        yes       no      -
#   FREESHIP applied                no        no        yes       yes       no      -
#   ------------------------------------------------------------------------------------
#   Outcome: delivery charge        4.99      0.00      0.00      14.99     14.99   0.00
#
# R4 is the interesting column: neither the spend nor the code makes express free.

DELIVERY_RULES = [
    pytest.param("standard", "20.00", None, "4.99", id="R1-standard-small-order"),
    pytest.param("standard", "60.00", None, "0.00", id="R2-standard-over-threshold"),
    pytest.param("standard", "20.00", "FREESHIP", "0.00", id="R3-standard-freeship"),
    pytest.param("express", "60.00", "FREESHIP", "14.99", id="R4-express-is-never-free"),
    pytest.param("express", "20.00", None, "14.99", id="R5-express-small-order"),
    pytest.param("pickup", "20.00", None, "0.00", id="R6-pickup"),
]


@pytest.mark.parametrize(("method", "subtotal", "promo", "expected"), DELIVERY_RULES)
def test_delivery_charge(method, subtotal, promo, expected):
    quote = price_cart([(D(subtotal), 1)], promo_code=promo, shipping_method=method)
    assert quote.shipping == D(expected)


# --------------------------------------------------------------------------
# Promotion codes
# --------------------------------------------------------------------------
#
#   code        condition                  discount on $200.00   on $99.99
#   WELCOME10   none                       20.00                 10.00
#   SAVE20      subtotal >= $100.00        40.00                 0.00 (not applied)
#   FREESHIP    none                       0.00                  0.00
#   EXPIRED5    expired                    rejected              rejected
#   (unknown)   -                          rejected              rejected


@pytest.mark.parametrize(
    ("code", "subtotal", "expected_discount", "applied"),
    [
        pytest.param("WELCOME10", "200.00", "20.00", True, id="welcome10"),
        pytest.param("WELCOME10", "99.99", "10.00", True, id="welcome10-rounds-half-up"),
        pytest.param("SAVE20", "200.00", "40.00", True, id="save20-qualifies"),
        pytest.param("SAVE20", "100.00", "20.00", True, id="save20-exactly-at-minimum"),
        pytest.param("SAVE20", "99.99", "0.00", False, id="save20-one-cent-short"),
        pytest.param("FREESHIP", "200.00", "0.00", True, id="freeship-gives-no-discount"),
    ],
)
def test_promo_discount(code, subtotal, expected_discount, applied):
    quote = price_cart([(D(subtotal), 1)], promo_code=code)
    assert quote.discount == D(expected_discount)
    assert quote.promo_applied is applied


@pytest.mark.parametrize(
    ("typed", "expected_code"),
    [
        pytest.param("EXPIRED5", "promo_expired", id="expired"),
        pytest.param("NOSUCHCODE", "promo_unknown", id="unknown"),
        pytest.param("", "promo_missing", id="empty"),
        pytest.param("   ", "promo_missing", id="only-spaces"),
        pytest.param(None, "promo_missing", id="none"),
    ],
)
def test_codes_that_are_refused(typed, expected_code):
    with pytest.raises(DomainError) as caught:
        find_promo(typed)
    assert caught.value.code == expected_code


@pytest.mark.parametrize("typed", ["welcome10", " WELCOME10 ", "Welcome10"])
def test_codes_ignore_case_and_surrounding_spaces(typed):
    """FR-PROMO-01."""
    assert find_promo(typed).code == "WELCOME10"


def test_a_code_that_stops_qualifying_stays_attached_but_gives_nothing():
    """FR-PROMO-04: remove an item and SAVE20 switches itself off, with an explanation."""
    quote = price_cart([(D("60.00"), 1)], promo_code="SAVE20")
    assert quote.promo_code == "SAVE20"
    assert quote.promo_applied is False
    assert quote.discount == D("0.00")
    assert quote.promo_message == "SAVE20 needs a subtotal of $100.00 or more."


# --------------------------------------------------------------------------
# Card authorisation: the checks run in a fixed order and the first failure wins
# --------------------------------------------------------------------------
#
#   number passes Luhn   expiry parses   not expired   CVC ok   sandbox outcome   result
#   no                   -               -             -        -                 invalid_number
#   yes                  no              -             -        -                 invalid_expiry
#   yes                  yes             no            -        -                 expired_card
#   yes                  yes             yes           no       -                 invalid_cvc
#   yes                  yes             yes           yes      decline           card_declined
#   yes                  yes             yes           yes      no funds          insufficient_funds
#   yes                  yes             yes           yes      none              approved

# ``today`` is passed in, so these tests give the same answer in any year.
TODAY = date(2026, 11, 15)


@pytest.mark.parametrize(
    ("number", "expiry", "cvc", "expected_code"),
    [
        pytest.param("4242 4242 4242 4241", "12/30", "123", "invalid_number", id="fails-luhn"),
        pytest.param("4242 4242 4242 4242", "13/30", "123", "invalid_expiry", id="month-13"),
        pytest.param(
            "4242 4242 4242 4242", "soon", "123", "invalid_expiry", id="expiry-not-a-date"
        ),
        pytest.param(
            "4242 4242 4242 4242", "10/26", "123", "expired_card", id="expired-last-month"
        ),
        pytest.param("4242 4242 4242 4242", "12/30", "12", "invalid_cvc", id="cvc-too-short"),
        pytest.param("4000 0000 0000 0002", "12/30", "123", "card_declined", id="sandbox-decline"),
        pytest.param("4000 0000 0000 9995", "12/30", "123", "insufficient_funds", id="no-funds"),
        pytest.param("4242 4242 4242 4242", "12/30", "123", "approved", id="approved"),
    ],
)
def test_card_authorisation_decision_table(number, expiry, cvc, expected_code):
    result = authorise_card(number, expiry, cvc, today=TODAY)
    assert result.code == expected_code
    assert result.approved is (expected_code == "approved")


@pytest.mark.parametrize(
    ("expiry", "approved"),
    [
        pytest.param("10/26", False, id="month-before"),
        pytest.param("11/26", True, id="the-expiry-month-itself"),
        pytest.param("12/26", True, id="month-after"),
        pytest.param("11/2026", True, id="four-digit-year"),
    ],
)
def test_a_card_is_usable_until_the_end_of_its_expiry_month(expiry, approved):
    """A boundary in time: decision tables and boundary analysis work together."""
    assert authorise_card("4242424242424242", expiry, "123", today=TODAY).approved is approved


def test_the_first_failing_check_wins():
    """Bad number AND expired AND bad CVC: only the number is reported."""
    result = authorise_card("1234", "01/20", "x", today=TODAY)
    assert result.code == "invalid_number"
