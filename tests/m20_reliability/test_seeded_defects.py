"""Module 20, part 1: does the test suite have teeth?

Lesson: course/06-advanced-playwright/20-flaky-tests-and-test-effectiveness.md

A green test run tells you something only if the same tests would go RED
when the product is broken. The way to find out is to break the product on
purpose and watch. ForkMart ships with eight switchable defects for exactly
that (``store/bugs.py``); the technique is a hand-made form of *mutation
testing*.

For every defect this file holds one small "detector" check. The tests then
prove three things:

1. with no defect active, every detector passes (no false alarms);
2. with a defect active, ITS detector fails (the defect is caught);
3. ...and every OTHER detector still passes (the check is specific, so a red
   test points at the real cause instead of at everything at once).

To try the same idea on the whole suite, run:  python scripts/defect_matrix.py
"""

from collections.abc import Callable, Iterator
from decimal import Decimal

import pytest

from store import bugs, create_app
from store.domain import DomainError, price_cart, validate_quantity
from store.state import Shop

D = Decimal


# --------------------------------------------------------------------------
# One detector per seeded defect
# --------------------------------------------------------------------------


def check_free_delivery_starts_at_exactly_fifty():
    assert price_cart([(D("50.00"), 1)]).shipping == D("0.00")


def check_tax_is_rounded_half_up():
    # 8% of 19.99 is 1.5992: half-up gives 1.60, truncating gives 1.59.
    assert price_cart([(D("19.99"), 1)], None, "pickup", "US").tax == D("1.60")


def check_save20_needs_a_hundred_dollars():
    assert price_cart([(D("60.00"), 1)], "SAVE20").discount == D("0.00")


def check_eleven_of_one_item_is_refused():
    try:
        validate_quantity(11, stock=100)
    except DomainError:
        return
    raise AssertionError("11 of one item was accepted")


def check_price_high_to_low_is_descending():
    prices = [product.price for product in Shop().search(sort="price-desc")]
    assert prices == sorted(prices, reverse=True)


def check_search_ignores_case():
    assert [product.slug for product in Shop().search("MUG")] == ["ember-ceramic-mug"]


def check_the_badge_counts_units():
    client = create_app(latency_ms=0).test_client()
    client.post("/api/cart/items", json={"product_id": 6, "quantity": 3})
    html = client.get("/").get_data(as_text=True)
    assert 'data-testid="cart-count">3</span>' in html


def check_the_newsletter_field_has_a_label():
    html = create_app(latency_ms=0).test_client().get("/").get_data(as_text=True)
    assert '<label for="newsletter-email">Newsletter email</label>' in html


DETECTORS: dict[str, Callable[[], None]] = {
    "free-shipping-boundary": check_free_delivery_starts_at_exactly_fifty,
    "tax-rounding": check_tax_is_rounded_half_up,
    "promo-min-spend": check_save20_needs_a_hundred_dollars,
    "qty-limit": check_eleven_of_one_item_is_refused,
    "sort-price-desc": check_price_high_to_low_is_descending,
    "search-case": check_search_ignores_case,
    "cart-badge": check_the_badge_counts_units,
    "a11y-label": check_the_newsletter_field_has_a_label,
}


@pytest.fixture
def seed_defect() -> Iterator[Callable[[str], None]]:
    """Switch a defect on for one test, then restore whatever was active before."""
    before = bugs.active()
    yield lambda name: bugs.activate({name})
    bugs.activate(before)


# --------------------------------------------------------------------------
# The three proofs
# --------------------------------------------------------------------------


def test_every_seeded_defect_has_a_detector():
    assert set(DETECTORS) == set(bugs.SEEDED_DEFECTS)


@pytest.mark.parametrize("name", sorted(DETECTORS))
def test_detector_passes_on_a_healthy_store(name, seed_defect):
    """If you started pytest with FORKMART_BUGS set, this is one of the tests
    that goes red, which is the suite doing its job."""
    DETECTORS[name]()


@pytest.mark.parametrize("name", sorted(DETECTORS))
def test_detector_catches_its_defect(name, seed_defect):
    seed_defect(name)
    with pytest.raises(AssertionError):
        DETECTORS[name]()


@pytest.mark.parametrize("name", sorted(DETECTORS))
def test_a_defect_trips_only_its_own_detector(name, seed_defect):
    seed_defect(name)
    for other, detector in DETECTORS.items():
        if other != name:
            detector()


# --------------------------------------------------------------------------
# The switchboard itself
# --------------------------------------------------------------------------


def test_defects_are_off_unless_asked_for():
    assert bugs.parse(None) == frozenset()
    assert bugs.parse("") == frozenset()


def test_parsing_the_environment_variable():
    assert bugs.parse("tax-rounding") == {"tax-rounding"}
    assert bugs.parse(" Tax-Rounding , qty-limit ") == {"tax-rounding", "qty-limit"}
    assert bugs.parse("all") == set(bugs.SEEDED_DEFECTS)


def test_a_misspelt_defect_name_is_an_error_not_a_silent_no_op():
    with pytest.raises(ValueError, match="Unknown seeded defect"):
        bugs.parse("tax-roundng")
