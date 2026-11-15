"""Module 02, part 4: combinations, worked examples and invariants.

Lesson: course/01-testing-foundations/02-test-design-techniques.md

Pricing depends on four things at once: the basket, the promo code, the
delivery method and the country. Testing every combination of every value is
impossible, so this file shows three complementary strategies:

1. **Worked examples**: a few baskets calculated by hand, with the arithmetic
   written out in the test so a reviewer can check it.
2. **Every combination**: 4 promo states x 3 delivery methods x 4 countries
   is 48 combinations. For four different baskets that is 192 tests, which
   take a fraction of a second at this level, so we simply run them all...
3. **Invariants**: ...and for those we assert properties that must hold for
   ANY basket, instead of re-deriving the expected total with a second copy
   of the production formula. (A test that repeats the implementation proves
   only that the code equals itself. This is called the oracle problem.)
"""

import itertools
from decimal import Decimal

import pytest

from store.domain import SHIPPING_METHODS, TAX_RATES, money, price_cart

D = Decimal

# --------------------------------------------------------------------------
# 1. Worked examples
# --------------------------------------------------------------------------


def test_worked_example_mugs_to_the_us_with_welcome10():
    """
    2 x Ember Ceramic Mug @ 14.50            subtotal   29.00
    WELCOME10: 10% of 29.00                  discount    2.90
    26.10 is below 50.00, standard           delivery    4.99
    US tax 8% of 26.10 = 2.088 -> 2.09       tax         2.09
    29.00 - 2.90 + 4.99 + 2.09               total      33.18
    """
    quote = price_cart([(D("14.50"), 2)], "WELCOME10", "standard", "US")
    assert (quote.subtotal, quote.discount, quote.shipping, quote.tax, quote.total) == (
        D("29.00"), D("2.90"), D("4.99"), D("2.09"), D("33.18"),
    )  # fmt: skip


def test_worked_example_headphones_to_germany_express_with_save20():
    """
    1 x Aurora Wireless Headphones           subtotal  129.00
    SAVE20: 20% of 129.00                    discount   25.80
    express is never free                    delivery   14.99
    DE tax 19% of 103.20 = 19.608 -> 19.61   tax        19.61
    129.00 - 25.80 + 14.99 + 19.61           total     137.80
    """
    quote = price_cart([(D("129.00"), 1)], "SAVE20", "express", "DE")
    assert (quote.discount, quote.shipping, quote.tax, quote.total) == (
        D("25.80"), D("14.99"), D("19.61"), D("137.80"),
    )  # fmt: skip


def test_worked_example_mixed_basket_collected_in_the_uk():
    """
    3 x Everyday Cotton Tee @ 19.99          59.97
    1 x Waypoint Notebook   @ 12.00          12.00     subtotal 71.97
    no code                                  discount   0.00
    collect from store                       delivery   0.00
    GB tax 20% of 71.97 = 14.394 -> 14.39    tax       14.39
                                             total     86.36
    """
    quote = price_cart([(D("19.99"), 3), (D("12.00"), 1)], None, "pickup", "GB")
    assert (quote.subtotal, quote.tax, quote.total) == (D("71.97"), D("14.39"), D("86.36"))


# FR-PRICE-08: amounts are rounded HALF-UP to the cent. These are the cases
# that tell half-up apart from truncating and from banker's rounding.
@pytest.mark.parametrize(
    ("price", "country", "expected_tax"),
    [
        pytest.param("19.99", "US", "1.60", id="1.5992-rounds-up"),
        pytest.param("14.50", "US", "1.16", id="exact-no-rounding"),
        pytest.param("0.50", "IN", "0.09", id="0.09-exact"),
        pytest.param("1.25", "GB", "0.25", id="0.25-exact"),
        pytest.param("0.25", "DE", "0.05", id="0.0475-rounds-up"),
        # 0.0450 is exactly half a cent: half-up gives 0.05, banker's rounding 0.04.
        pytest.param("0.25", "IN", "0.05", id="0.045-exact-half-goes-up-not-to-even"),
    ],
)
def test_tax_is_rounded_half_up(price, country, expected_tax):
    assert price_cart([(D(price), 1)], None, "pickup", country).tax == D(expected_tax)


def test_tax_is_charged_on_the_discounted_goods_and_never_on_delivery():
    """FR-PRICE-06. Express delivery must not change the tax."""
    standard = price_cart([(D("100.00"), 1)], "WELCOME10", "pickup", "GB")
    express = price_cart([(D("100.00"), 1)], "WELCOME10", "express", "GB")
    assert standard.tax == express.tax == D("18.00")  # 20% of (100.00 - 10.00)


def test_no_country_means_no_tax_yet():
    """The cart page shows an estimate before the shopper has said where they live."""
    assert price_cart([(D("100.00"), 1)]).tax == D("0.00")


def test_an_empty_basket_costs_nothing():
    quote = price_cart([], None, "express", "US")
    assert (quote.subtotal, quote.shipping, quote.tax, quote.total) == (D("0.00"),) * 4


# --------------------------------------------------------------------------
# 2 and 3. Every combination, checked with invariants
# --------------------------------------------------------------------------

PROMOS = [None, "WELCOME10", "SAVE20", "FREESHIP"]
BASKETS = {
    "one-cheap-item": [(D("12.00"), 1)],
    "just-under-free-delivery": [(D("49.99"), 1)],
    "awkward-cents": [(D("19.99"), 3), (D("27.25"), 1)],
    "large": [(D("149.00"), 2), (D("129.00"), 1)],
}
COMBINATIONS = list(itertools.product(BASKETS, PROMOS, SHIPPING_METHODS, TAX_RATES))


@pytest.mark.parametrize(
    ("basket", "promo", "method", "country"),
    COMBINATIONS,
    ids=["-".join(str(part) for part in combo) for combo in COMBINATIONS],
)
def test_pricing_invariants_hold_for_every_combination(basket, promo, method, country):
    lines = BASKETS[basket]
    quote = price_cart(lines, promo, method, country)

    # The total is always exactly the sum of its parts.
    assert quote.total == quote.subtotal - quote.discount + quote.shipping + quote.tax
    # Nothing is ever negative, and a discount never exceeds what was bought.
    assert min(quote.subtotal, quote.discount, quote.shipping, quote.tax, quote.total) >= 0
    assert quote.discount <= quote.subtotal
    # Every amount is a whole number of cents.
    for amount in (quote.subtotal, quote.discount, quote.shipping, quote.tax, quote.total):
        assert amount == money(amount)
    # Delivery is either free or the method's list price: there is no third value.
    assert quote.shipping in (D("0.00"), SHIPPING_METHODS[method][1])
    # A promo code can only ever make an order cheaper (or leave it unchanged).
    assert quote.total <= price_cart(lines, None, method, country).total


def test_adding_an_item_never_makes_the_goods_cheaper():
    """A 'metamorphic' check: we do not know the right total, but we know how
    it must *change* when the input changes."""
    smaller = price_cart([(D("19.99"), 1)], "WELCOME10", "pickup", "US")
    larger = price_cart([(D("19.99"), 2)], "WELCOME10", "pickup", "US")
    assert larger.total > smaller.total
