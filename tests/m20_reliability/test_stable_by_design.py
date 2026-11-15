"""Module 20, part 2: tests that are stable by design.

Lesson: course/06-advanced-playwright/20-flaky-tests-and-test-effectiveness.md

A *flaky* test sometimes passes and sometimes fails with no change to the
code. Flakiness is the main reason teams stop trusting, and then stop
running, their automation. It nearly always comes from one of a handful of
causes. Each test below shows the stable way to write something; its
docstring shows the flaky way it is usually written first.
"""

import re

from playwright.sync_api import Page, expect

from framework.api import ForkMartApi
from framework.data import PRODUCTS, new_address, new_shopper
from framework.pages import CartPage, CataloguePage, HomePage


def test_cause_1_sleeping_instead_of_waiting(page: Page):
    """FLAKY:
        page.get_by_label("Category").select_option("Apparel")
        time.sleep(1)                                   # hope it is enough
        assert page.get_by_test_id("product-card").count() == 3

    STABLE: wait for the page to say it has finished, however long that takes.
    """
    catalogue = CataloguePage(page).open()
    catalogue.category_select.select_option("Apparel")
    expect(catalogue.grid).to_have_attribute("aria-busy", "false")
    expect(catalogue.cards).to_have_count(3)


def test_cause_2_reading_a_value_before_it_has_settled(page: Page, shop_api: ForkMartApi):
    """FLAKY:
        cart.line("Ember Ceramic Mug").increase_button.click()
        assert cart.summary.total.inner_text() == "$48.49"   # reads the OLD total, sometimes

    STABLE: a retrying assertion on the text you expect.
    """
    shop_api.add_to_cart(PRODUCTS.MUG.id, 2)
    cart = CartPage(page).open()
    cart.line(PRODUCTS.MUG.name).increase_button.click()
    expect(cart.summary.total).to_have_text("$48.49")  # 3 x 14.50 + 4.99


def test_cause_3_navigating_away_before_a_request_has_landed(page: Page):
    """FLAKY:
        card.add_button.click()
        page.goto("/cart")            # may cancel the request that adds the item

    STABLE: wait for the response the click causes, then move on. The
    ProductCard component does exactly that inside add_to_cart().
    """
    home = HomePage(page).open()
    home.featured(PRODUCTS.MUG.name).add_to_cart()
    cart = CartPage(page).open()
    expect(cart.lines).to_have_count(1)


def test_cause_4_sharing_test_data_between_tests(api: ForkMartApi):
    """FLAKY:
        api.register(Shopper("Test User", "test@example.com"))   # second run: 409 conflict

    STABLE: every test invents its own shopper. Unique data means tests can
    run in any order, in parallel, and a hundred times in a row.
    """
    first, second = new_shopper(), new_shopper()
    assert first.email != second.email
    api.register(first)
    api.logout()
    api.register(second)


def test_cause_5_assuming_a_clean_system(api: ForkMartApi):
    """FLAKY:
        order = api.place_order(...)
        assert order["id"] == "FM-100001"        # true only if this test runs first
        assert api.product(6)["stock"] == 249    # true only if nobody else bought a mug

    STABLE: assert the SHAPE of generated values, and the CHANGE in shared
    counters, never their absolute value.
    """
    stock_before = api.product(PRODUCTS.NOTEBOOK.id)["stock"]
    api.add_to_cart(PRODUCTS.NOTEBOOK.id, 2)

    order = api.place_order(new_address(), "buyer@example.test")

    assert re.fullmatch(r"FM-\d{6}", order["id"])
    assert api.product(PRODUCTS.NOTEBOOK.id)["stock"] == stock_before - 2


def test_cause_6_depending_on_the_real_clock(page: Page):
    """FLAKY:
        assert countdown.inner_text() == "10:00"   # "09:59" on a slow machine

    STABLE: take control of time (see Module 18), or assert a pattern.
    """
    page.clock.install()
    home = HomePage(page).open()
    expect(home.flash_countdown).to_have_text("10:00")  # exact, because time is ours
    page.clock.fast_forward(1000)
    expect(home.flash_countdown).to_have_text("09:59")


def test_cause_7_an_ambiguous_locator(page: Page):
    """FLAKY:
        page.locator(".button").nth(3).click()     # whichever button is fourth TODAY

    STABLE: say which one you mean, in terms a shopper would recognise.
    """
    home = HomePage(page).open()
    home.featured(PRODUCTS.JACKET.name).add_to_cart()
    expect(home.toasts).to_contain_text("Added Trailhead Rain Jacket to your cart.")
