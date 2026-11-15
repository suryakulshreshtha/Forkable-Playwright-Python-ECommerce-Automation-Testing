"""Fixtures for Module 06 only.

A ``conftest.py`` applies to its own folder and everything below it. The
fixtures here are invisible to the other modules, while the fixtures in the
repository's root ``conftest.py`` are visible everywhere. Keep a fixture as
close as possible to the tests that use it.
"""

from decimal import Decimal

import pytest

from store.state import Shop

#: A log the lifecycle tests read, to prove when setup and teardown ran.
EVENTS: list[str] = []


@pytest.fixture
def events() -> list[str]:
    """The log itself, so tests can inspect it."""
    return EVENTS


@pytest.fixture
def shop() -> Shop:
    """A brand-new in-memory store for one test (function scope is the default)."""
    return Shop()


@pytest.fixture
def cart_with_two_mugs(shop: Shop) -> str:
    """Fixtures can use other fixtures. Returns the session id that owns the cart."""
    session_id = "session-under-test"
    shop.add_to_cart(session_id, product_id=6, quantity=2)
    return session_id


@pytest.fixture
def make_basket(shop: Shop):
    """A *factory* fixture: it returns a function, so one test can build several baskets."""
    counter = 0

    def _make(**quantities_by_product_id: int) -> str:
        nonlocal counter
        counter += 1
        session_id = f"basket-{counter}"
        for key, quantity in quantities_by_product_id.items():
            shop.add_to_cart(session_id, int(key.removeprefix("p")), quantity)
        return session_id

    return _make


@pytest.fixture
def tracked_resource():
    """Everything before ``yield`` is setup; everything after it is teardown.

    Teardown runs even when the test fails, which is the whole point.
    """
    EVENTS.append("setup")
    yield "the resource"
    EVENTS.append("teardown")


@pytest.fixture(scope="module")
def expensive_catalogue() -> dict[int, Decimal]:
    """scope="module": built once and shared by every test in a file.

    Use a wider scope only for things that are expensive to create AND that
    tests do not modify. Shared, mutable state is how tests come to depend on
    each other.
    """
    EVENTS.append("catalogue built")
    return {product.id: product.price for product in Shop().products.values()}


@pytest.fixture(params=["US", "GB", "DE", "IN"])
def country(request: pytest.FixtureRequest) -> str:
    """A parametrised fixture: every test that uses it runs once per country."""
    return request.param
