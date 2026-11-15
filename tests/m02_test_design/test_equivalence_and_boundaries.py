"""Module 02, part 1: equivalence partitioning and boundary value analysis.

Lesson: course/01-testing-foundations/02-test-design-techniques.md

These tests call ForkMart's business rules directly (``store.domain``). There
is no browser and no server, so the whole file runs in a few milliseconds.

Run just this file:
    pytest tests/m02_test_design/test_equivalence_and_boundaries.py -v
"""

from decimal import Decimal

import pytest

from store.domain import (
    FREE_SHIPPING_THRESHOLD,
    MAX_QTY_PER_LINE,
    DomainError,
    password_problems,
    price_cart,
    validate_quantity,
)

# --------------------------------------------------------------------------
# Equivalence partitioning
# --------------------------------------------------------------------------
# Requirement FR-CART-02..04 splits every possible quantity into classes that
# the system treats alike. One representative per class is enough: if 5 works,
# there is no reason to believe 6 would not.
#
#   class                      representative   expected
#   -------------------------  ---------------  ---------------------------
#   below the valid range      -3               rejected: invalid_quantity
#   valid                      5                accepted
#   above the per-order limit  25               rejected: quantity_limit
#   above the stock            5 (stock is 3)   rejected: insufficient_stock
#   not a whole number         2.5, "2"         rejected: invalid_quantity


def test_a_typical_valid_quantity_is_accepted():
    validate_quantity(5, stock=100)  # no exception means "accepted"


@pytest.mark.parametrize(
    ("quantity", "stock", "expected_code"),
    [
        pytest.param(-3, 100, "invalid_quantity", id="negative"),
        pytest.param(25, 100, "quantity_limit", id="above-per-order-limit"),
        pytest.param(5, 3, "insufficient_stock", id="more-than-in-stock"),
        pytest.param(1, 0, "out_of_stock", id="nothing-in-stock"),
        pytest.param(2.5, 100, "invalid_quantity", id="fraction"),
        pytest.param("2", 100, "invalid_quantity", id="text"),
        pytest.param(True, 100, "invalid_quantity", id="boolean"),
    ],
)
def test_one_representative_of_each_invalid_class_is_rejected(quantity, stock, expected_code):
    with pytest.raises(DomainError) as caught:
        validate_quantity(quantity, stock)
    assert caught.value.code == expected_code


# --------------------------------------------------------------------------
# Boundary value analysis
# --------------------------------------------------------------------------
# Defects cluster at the edges of each class, because that is where a
# programmer writes "<" when the specification said "<=". So for every boundary
# test the value on it and the values immediately either side.
#
#   invalid | valid ............ valid | invalid
#       0   |   1    2  ...  9    10   |   11


@pytest.mark.parametrize("quantity", [1, 2, MAX_QTY_PER_LINE - 1, MAX_QTY_PER_LINE])
def test_quantities_on_and_just_inside_the_boundaries_are_accepted(quantity):
    validate_quantity(quantity, stock=100)


@pytest.mark.parametrize(
    ("quantity", "expected_code"),
    [(0, "invalid_quantity"), (MAX_QTY_PER_LINE + 1, "quantity_limit")],
)
def test_quantities_just_outside_the_boundaries_are_rejected(quantity, expected_code):
    with pytest.raises(DomainError) as caught:
        validate_quantity(quantity, stock=100)
    assert caught.value.code == expected_code


@pytest.mark.parametrize(
    ("quantity", "accepted"), [(2, True), (3, True), (4, False)], ids=["below", "at", "above"]
)
def test_the_stock_level_is_a_boundary_too(quantity, accepted):
    """With 3 in stock, 3 is the last quantity that may be bought."""
    if accepted:
        validate_quantity(quantity, stock=3)
    else:
        with pytest.raises(DomainError, match="Only 3 left in stock"):
            validate_quantity(quantity, stock=3)


# FR-PRICE-04: standard delivery is free when (subtotal - discount) >= $50.00.
@pytest.mark.parametrize(
    ("subtotal", "expected_shipping"),
    [
        pytest.param("49.99", "4.99", id="one-cent-below"),
        pytest.param("50.00", "0.00", id="exactly-on-the-threshold"),
        pytest.param("50.01", "0.00", id="one-cent-above"),
    ],
)
def test_free_delivery_threshold(subtotal, expected_shipping):
    quote = price_cart([(Decimal(subtotal), 1)])
    assert quote.shipping == Decimal(expected_shipping)


def test_the_gap_to_free_delivery_is_reported_to_the_cent():
    quote = price_cart([(Decimal("49.99"), 1)])
    assert quote.free_shipping_gap == Decimal("0.01")
    assert price_cart([(FREE_SHIPPING_THRESHOLD, 1)]).free_shipping_gap == Decimal("0.00")


def test_a_discount_can_push_an_order_back_below_the_threshold():
    """The threshold applies AFTER the discount: $52.00 less 10% is $46.80."""
    without_promo = price_cart([(Decimal("52.00"), 1)])
    with_promo = price_cart([(Decimal("52.00"), 1)], promo_code="WELCOME10")
    assert without_promo.shipping == Decimal("0.00")
    assert with_promo.shipping == Decimal("4.99")


# FR-AUTH-03: at least 8 characters, a letter and a digit. Length has a boundary at 8.
@pytest.mark.parametrize(
    ("password", "is_acceptable"),
    [
        pytest.param("abcde12", False, id="7-characters"),
        pytest.param("abcdef12", True, id="8-characters"),
        pytest.param("abcdefg12", True, id="9-characters"),
        pytest.param("abcdefgh", False, id="no-digit"),
        pytest.param("12345678", False, id="no-letter"),
        pytest.param("", False, id="empty"),
    ],
)
def test_password_rules(password, is_acceptable):
    assert (password_problems(password) == []) is is_acceptable


def test_every_broken_password_rule_is_reported_at_once():
    """Telling a shopper about one problem at a time is a usability defect."""
    assert password_problems("") == [
        "Password must be at least 8 characters.",
        "Password must contain a letter.",
        "Password must contain a digit.",
    ]
