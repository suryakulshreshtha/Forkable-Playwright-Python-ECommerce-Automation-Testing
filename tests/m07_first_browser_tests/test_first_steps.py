"""Module 07: your first browser tests.

Lesson: course/03-playwright-core/07-playwright-architecture-and-first-test.md

The ``page`` parameter is a fixture from the pytest-playwright plugin. For
every test it opens a brand-new browser context (think: a fresh private
window with no cookies) with one empty tab in it, and closes both afterwards.

Run this file and watch it happen:

    pytest tests/m07_first_browser_tests --headed --slowmo 400
"""

import re

from playwright.sync_api import BrowserContext, Page, expect


def test_the_home_page_opens(page: Page):
    # "/" is relative. The base URL comes from the `base_url` fixture in
    # conftest.py, so this test never mentions a host name or a port.
    page.goto("/")

    # expect(...) is a *web-first assertion*: it retries until the condition is
    # true or the timeout (5 seconds here) runs out. No sleeps, ever.
    expect(page).to_have_title("ForkMart | Everyday goods for curious testers")
    expect(page.get_by_role("heading", level=1)).to_have_text("Everyday goods for curious testers")


def test_following_a_link_changes_the_address(page: Page):
    page.goto("/")

    # Find the link the way a person would describe it: "the link called
    # Browse all products". click() waits until it is visible and clickable.
    page.get_by_role("link", name="Browse all products").click()

    # A regular expression: the address must END with /products.
    expect(page).to_have_url(re.compile(r"/products$"))
    expect(page.get_by_role("heading", name="All products")).to_be_visible()


def test_adding_a_product_updates_the_cart_badge(page: Page):
    page.goto("/")
    badge = page.get_by_test_id("cart-count")
    expect(badge).to_have_text("0")

    # The mug also appears in "Top rated right now", once that list has loaded, so
    # name the section too. (Module 08 explains why, Module 20 shows the flake.)
    featured = page.get_by_test_id("featured-products")
    featured.get_by_role("button", name="Add Ember Ceramic Mug to cart").click()

    # The badge changes a moment later, when the store's answer arrives.
    # expect() simply keeps looking until it does.
    expect(badge).to_have_text("1")
    expect(page.get_by_test_id("toast")).to_have_text(
        re.compile("Added Ember Ceramic Mug to your cart")
    )


def test_every_test_starts_with_a_clean_browser(page: Page):
    """The previous test put a mug in ITS cart. This test has its own context,
    with its own cookies, so its cart is empty. Tests cannot leak into each
    other through the browser, whatever order they run in."""
    page.goto("/")
    expect(page.get_by_test_id("cart-count")).to_have_text("0")


def test_browser_context_and_page_form_a_hierarchy(page: Page, context: BrowserContext):
    """
    Browser  (one Chromium / Firefox / WebKit process, shared by the session)
      └── BrowserContext  (an isolated profile: cookies, storage, permissions)
            └── Page      (one tab)
    """
    assert page.context is context
    assert context.pages == [page]

    # A second tab in the SAME context shares cookies with the first.
    page.goto("/")
    featured = page.get_by_test_id("featured-products")
    featured.get_by_role("button", name="Add Ember Ceramic Mug to cart").click()
    expect(page.get_by_test_id("cart-count")).to_have_text("1")

    second_tab = context.new_page()
    second_tab.goto("/")
    expect(second_tab.get_by_test_id("cart-count")).to_have_text("1")


def test_two_shoppers_in_one_test(new_context):
    """`new_context` (a plugin fixture) creates extra contexts on demand.

    Two contexts are two independent visitors: this is how you test anything
    that involves more than one person, in a single test, in one browser.
    """
    alice = new_context().new_page()
    bob = new_context().new_page()

    alice.goto("/")
    alice.get_by_test_id("featured-products").get_by_role(
        "button", name="Add Ember Ceramic Mug to cart"
    ).click()
    expect(alice.get_by_test_id("cart-count")).to_have_text("1")

    bob.goto("/")
    expect(bob.get_by_test_id("cart-count")).to_have_text("0")


def test_back_forward_and_reload(page: Page):
    page.goto("/")
    page.goto("/products")
    page.go_back()
    expect(page).to_have_url(re.compile(r"/$"))
    page.go_forward()
    expect(page).to_have_url(re.compile(r"/products$"))
    page.reload()
    expect(page.get_by_role("heading", name="All products")).to_be_visible()


def test_a_missing_page_answers_404(page: Page):
    # goto() returns the main document's HTTP response.
    response = page.goto("/this-page-does-not-exist")
    assert response is not None
    assert response.status == 404
    expect(page.get_by_role("heading", name="Page not found")).to_be_visible()


def test_taking_a_screenshot(page: Page, tmp_path):
    page.goto("/")
    target = tmp_path / "home.png"
    page.screenshot(path=target, full_page=True)
    assert target.stat().st_size > 10_000  # a real image, not an empty file
