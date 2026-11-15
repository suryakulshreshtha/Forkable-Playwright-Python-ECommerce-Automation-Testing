"""Module 06: fixtures, scopes, parametrisation and markers.

Lesson: course/02-python-and-pytest/06-fixtures-parametrize-markers.md

A fixture is a named piece of setup (and teardown) that a test receives
simply by listing the fixture's name as a parameter. pytest works out the
order, builds each fixture once per scope, and tears them down in reverse.

See which fixtures a test can use:   pytest --fixtures tests/m06_fixtures_and_parametrize
Watch setup and teardown happen:     pytest tests/m06_fixtures_and_parametrize --setup-show
"""

from decimal import Decimal

import pytest

from store.domain import TAX_RATES, DomainError
from store.state import Shop

# --------------------------------------------------------------------------
# Requesting fixtures
# --------------------------------------------------------------------------


def test_a_test_asks_for_a_fixture_by_naming_it(shop):
    assert len(shop.products) == 14


def test_every_test_gets_its_own_fresh_instance(shop):
    """Whatever the previous test did to *its* shop cannot be seen here."""
    assert shop.orders == {}
    assert shop.cart("anyone").lines == {}


def test_fixtures_build_on_other_fixtures(shop, cart_with_two_mugs):
    # `cart_with_two_mugs` used the very same `shop` object this test received.
    cart = shop.cart(cart_with_two_mugs)
    assert cart.lines == {6: 2}
    assert shop.quote(cart).subtotal == Decimal("29.00")


def test_a_factory_fixture_builds_as_many_as_the_test_needs(shop, make_basket):
    small = make_basket(p13=1)  # one notebook
    large = make_basket(p1=1, p10=1)  # headphones and a jacket
    assert shop.quote(shop.cart(small)).subtotal == Decimal("12.00")
    assert shop.quote(shop.cart(large)).subtotal == Decimal("278.00")
    assert small != large


# --------------------------------------------------------------------------
# Setup and teardown with yield
# --------------------------------------------------------------------------


def test_setup_has_run_by_the_time_the_test_starts(tracked_resource, events):
    assert tracked_resource == "the resource"
    assert events[-1] == "setup"


def test_every_earlier_use_has_already_been_torn_down(tracked_resource, events):
    """However many tests used the fixture before this one, each was cleaned up.

    Exactly one setup is still "open": ours. Note that this check does not care
    which tests ran earlier, or in what order. A test whose result depends on
    the order of other tests breaks the day the suite runs in parallel.
    """
    assert events.count("setup") - events.count("teardown") == 1


# --------------------------------------------------------------------------
# Scope
# --------------------------------------------------------------------------


def test_a_module_scoped_fixture_is_built_once(expensive_catalogue, events):
    assert expensive_catalogue[6] == Decimal("14.50")
    assert events.count("catalogue built") == 1


def test_and_is_reused_by_later_tests_in_the_same_file(expensive_catalogue, events):
    assert len(expensive_catalogue) == 14
    assert events.count("catalogue built") == 1  # still one: it was not rebuilt


# --------------------------------------------------------------------------
# Parametrisation
# --------------------------------------------------------------------------


def test_a_parametrised_fixture_multiplies_the_test(shop, cart_with_two_mugs, country):
    """Runs four times, once per country, without a parametrize marker here."""
    quote = shop.quote(shop.cart(cart_with_two_mugs), "pickup", country)
    assert quote.tax == (Decimal("29.00") * TAX_RATES[country]).quantize(Decimal("0.01"))


@pytest.mark.parametrize("quantity", [1, 5, 10])
@pytest.mark.parametrize("product_id", [6, 11, 13])
def test_stacked_parametrize_runs_every_combination(shop, product_id, quantity):
    """Two markers: 3 x 3 = 9 tests."""
    cart = shop.add_to_cart("s", product_id, quantity)
    assert cart.item_count == quantity


@pytest.mark.parametrize(
    ("product_id", "quantity", "expected_code"),
    [
        pytest.param(5, 1, "out_of_stock", id="sold-out-webcam"),
        pytest.param(8, 4, "insufficient_stock", id="only-3-blankets-left"),
        pytest.param(6, 11, "quantity_limit", id="more-than-10"),
        pytest.param(999, 1, "product_not_found", id="no-such-product"),
        pytest.param(
            6, 0, "invalid_quantity", id="zero",
            marks=pytest.mark.smoke,  # a marker on a single case
        ),
    ],
)  # fmt: skip
def test_adding_to_cart_can_be_refused(shop, product_id, quantity, expected_code):
    with pytest.raises(DomainError) as caught:
        shop.add_to_cart("s", product_id, quantity)
    assert caught.value.code == expected_code
    assert shop.cart("s").lines == {}  # and the cart is left untouched


def test_the_limit_applies_to_the_line_not_to_each_click(shop):
    """6 + 5 is 11: the second add must be refused even though 5 alone is fine."""
    shop.add_to_cart("s", 6, 6)
    with pytest.raises(DomainError, match="at most 10"):
        shop.add_to_cart("s", 6, 5)
    assert shop.cart("s").lines == {6: 6}


# --------------------------------------------------------------------------
# Markers
# --------------------------------------------------------------------------


@pytest.mark.smoke
def test_a_marker_labels_a_test_so_it_can_be_selected():
    """Run only smoke tests with:  pytest -m smoke

    Combine markers with and / or / not:  pytest -m "smoke and not slow"
    Markers must be registered in pyproject.toml, because this project runs
    pytest with --strict-markers (a typo would otherwise select nothing, silently).
    """
    assert Shop().product(1).name == "Aurora Wireless Headphones"


class TestOrderLifecycle:
    """Fixtures defined inside a class are available to that class only."""

    FORM = {
        "email": "ada@example.com",
        "full_name": "Ada Lovelace",
        "address_line1": "12 Analytical Row",
        "city": "London",
        "postcode": "SW1A 1AA",
        "country": "GB",
        "shipping_method": "standard",
    }

    @pytest.fixture
    def token(self, shop: Shop) -> str:
        return shop.issue_payment_token("buyer", "card", "Card ending 4242")

    @pytest.fixture
    def order(self, shop: Shop, token: str):
        shop.add_to_cart("buyer", 6, 2)
        return shop.place_order("buyer", None, self.FORM, token)

    def test_placing_an_order_takes_stock_and_empties_the_cart(self, shop, order):
        assert order.id == "FM-100001"
        assert order.quote.total == Decimal("39.79")  # 29.00 + 4.99 delivery + 5.80 tax
        assert shop.product(6).stock == 248
        assert shop.cart("buyer").lines == {}

    def test_cancelling_puts_the_stock_back(self, shop, order):
        shop.transition_order(order.id, "cancel")
        assert shop.product(6).stock == 250

    def test_a_payment_token_cannot_be_used_twice(self, shop, order, token):
        """The `order` fixture already spent the token; a second order must fail."""
        shop.add_to_cart("buyer", 6, 1)
        with pytest.raises(DomainError) as caught:
            shop.place_order("buyer", None, self.FORM, token)
        assert caught.value.code == "payment_required"

    def test_a_token_belongs_to_the_session_that_authorised_it(self, shop, token):
        shop.add_to_cart("somebody-else", 6, 1)
        with pytest.raises(DomainError) as caught:
            shop.place_order("somebody-else", None, self.FORM, token)
        assert caught.value.code == "payment_required"
