"""Module 11: the building blocks of a test framework.

Lesson: course/04-framework-design/11-framework-architecture.md

A "framework" is nothing grander than the shared code that keeps individual
tests short: configuration, test data, a way to reach the system, and
fixtures that put the world in a known state. This file tests those pieces
and, in doing so, shows how each is meant to be used.
"""

import os
import re

import pytest
from playwright.sync_api import Page, Playwright, expect

from framework.api import ApiError, ForkMartApi
from framework.data import DATA_SEED, PRODUCTS, new_address, new_shopper
from framework.live_server import LiveServer
from framework.pages import AccountPage, LoginPage
from framework.settings import load_settings
from store.domain import is_valid_email, password_problems

# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------


def test_settings_have_safe_defaults(monkeypatch):
    for name in ("FORKMART_BASE_URL", "EXPECT_TIMEOUT_MS", "FORKMART_DEMO_EMAIL"):
        monkeypatch.delenv(name, raising=False)
    settings = load_settings()
    assert settings.base_url == ""  # empty means: start a private store
    assert settings.expect_timeout_ms == 5000
    assert settings.demo_email == "demo@forkmart.test"


# --------------------------------------------------------------------------
# Test data
# --------------------------------------------------------------------------


def test_every_generated_shopper_is_unique_and_valid():
    shoppers = [new_shopper() for _ in range(200)]
    assert len({shopper.email for shopper in shoppers}) == 200
    for shopper in shoppers:
        assert is_valid_email(shopper.email), shopper.email
        assert password_problems(shopper.password) == []
        assert shopper.email.endswith("@forkmart.test")  # can never reach a real inbox


def test_a_factory_accepts_overrides_for_the_one_thing_a_test_cares_about():
    """State what matters to THIS test; let the factory invent the rest."""
    shopper = new_shopper(password="short")
    assert shopper.password == "short"
    assert shopper.name  # still generated

    berlin = new_address("DE", city="Berlin")
    assert (berlin.country, berlin.city, berlin.postcode) == ("DE", "Berlin", "10115")


def test_the_data_seed_is_known_so_a_run_can_be_replayed():
    assert isinstance(DATA_SEED, int)
    assert DATA_SEED > 0


def test_the_seed_is_shared_with_parallel_workers_through_the_environment():
    """pytest-xdist workers are separate processes started by the controller.

    They only see the seed printed in the run header if it is in the environment
    they inherit. Without this, `-n 4` would use four different random seeds and
    "replay with TEST_DATA_SEED=..." would not replay anything.
    """
    assert os.environ["TEST_DATA_SEED"] == str(DATA_SEED)


# --------------------------------------------------------------------------
# The store: one private instance per test worker
# --------------------------------------------------------------------------


def test_two_stores_do_not_share_any_state(playwright: Playwright):
    """This is what lets tests run in parallel: each worker owns a whole shop."""
    with LiveServer(latency_ms=0) as first, LiveServer(latency_ms=0) as second:
        assert first.url != second.url
        api_one = ForkMartApi(playwright.request.new_context(base_url=first.url))
        api_two = ForkMartApi(playwright.request.new_context(base_url=second.url))
        try:
            api_one.set_stock(PRODUCTS.MUG.id, 1)
            assert api_one.product(PRODUCTS.MUG.id)["stock"] == 1
            assert api_two.product(PRODUCTS.MUG.id)["stock"] == 250
        finally:
            api_one.request.dispose()
            api_two.request.dispose()


def test_reset_returns_a_store_to_its_seed_data(playwright: Playwright):
    """Reset is tested on a PRIVATE store: resetting the shared one would sign
    out every other test's shopper in this worker."""
    with LiveServer(latency_ms=0) as server:
        api = ForkMartApi(playwright.request.new_context(base_url=server.url))
        try:
            api.register(new_shopper())
            api.set_stock(PRODUCTS.MUG.id, 0)
            api.add_to_cart(PRODUCTS.TEE.id, 2)

            api.reset()

            assert api.product(PRODUCTS.MUG.id)["stock"] == 250
            assert api.cart()["item_count"] == 0
            assert api.get("/api/auth/me").status == 401  # signed out as well
        finally:
            api.request.dispose()


def test_test_hooks_can_be_switched_off_as_they_would_be_in_production(playwright: Playwright):
    with LiveServer(latency_ms=0, test_hooks=False) as server:
        request = playwright.request.new_context(base_url=server.url)
        try:
            assert request.post("/api/test/reset").status == 404
            assert request.get("/api/health").ok
        finally:
            request.dispose()


# --------------------------------------------------------------------------
# API clients: who shares cookies with whom
# --------------------------------------------------------------------------


def test_shop_api_acts_as_the_browser(page: Page, shop_api: ForkMartApi):
    """`shop_api` is built on page.request, so it shares the page's cookies.
    One API call replaces opening a product page and clicking a button."""
    shop_api.add_to_cart(PRODUCTS.MUG.id, quantity=3)

    page.goto("/")

    expect(page.get_by_test_id("cart-count")).to_have_text("3")


def test_api_is_a_different_visitor(page: Page, api: ForkMartApi):
    """`api` has its own cookie jar: what it does is invisible to the page."""
    api.add_to_cart(PRODUCTS.MUG.id, quantity=3)

    page.goto("/")

    expect(page.get_by_test_id("cart-count")).to_have_text("0")


def test_the_api_client_fails_loudly_in_setup(api: ForkMartApi):
    """A setup step that silently fails produces a confusing failure later.
    The high-level helpers raise at once, with the URL, status and body."""
    with pytest.raises(ApiError, match=r"409.*out_of_stock"):
        api.add_to_cart(PRODUCTS.WEBCAM_SOLD_OUT.id)


# --------------------------------------------------------------------------
# Shopper fixtures
# --------------------------------------------------------------------------


def test_signed_in_page_skips_the_login_form(signed_in_page: Page, shopper):
    account = AccountPage(signed_in_page).open()
    expect(account.greeting).to_contain_text(shopper.name)
    expect(account.greeting).to_contain_text(shopper.email)


def test_registered_shopper_has_an_account_but_no_session(page: Page, registered_shopper):
    account = AccountPage(page).open()
    expect(page).to_have_url(re.compile(r"/login\?next="))  # not signed in: sent to the login page

    LoginPage(page).sign_in(registered_shopper.email, registered_shopper.password)

    expect(account.greeting).to_contain_text(registered_shopper.name)


def test_set_stock_controls_what_would_otherwise_take_a_warehouse(page: Page, set_stock):
    set_stock(PRODUCTS.PLANTER.id, 1)

    page.goto(PRODUCTS.PLANTER.url)

    expect(page.get_by_test_id("stock-label")).to_have_text("Only 1 left")
    # After the test, the fixture puts the original stock back.


# --------------------------------------------------------------------------
# Automatic layer markers
# --------------------------------------------------------------------------


def test_a_test_without_browser_or_store_is_labelled_unit(request):
    assert request.node.get_closest_marker("unit") is not None


def test_a_test_that_uses_the_api_is_labelled_api(request, api):
    assert request.node.get_closest_marker("api") is not None


def test_a_test_that_uses_a_page_is_labelled_ui(request, page):
    assert request.node.get_closest_marker("ui") is not None
