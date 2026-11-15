"""Module 09, part 2: waiting and assertions.

Lesson: course/03-playwright-core/09-actions-auto-waiting-assertions.md

The single most important habit in browser automation:

    WAIT FOR A CONDITION, NEVER FOR AN AMOUNT OF TIME.

`time.sleep(2)` is wrong twice over. On a slow day two seconds is not enough
and the test fails for no reason; on every other day it wastes two seconds.
"""

import re

import pytest
from playwright.sync_api import Page, Route, expect

from framework.data import PRODUCTS


def test_expect_retries_until_the_page_catches_up(page: Page):
    """Reviews arrive from a slower service after the page has loaded."""
    page.goto(PRODUCTS.MUG.url)

    # No sleep, no explicit wait. Each expect() polls until it is true.
    expect(page.get_by_test_id("review")).to_have_count(3)
    expect(page.get_by_test_id("reviews-loading")).to_be_hidden()
    expect(page.get_by_test_id("reviews-summary")).to_have_text("3 reviews, average 4.7 out of 5")


def test_reading_a_value_immediately_is_a_race(page: Page):
    """Why `assert locator.count() == 3` is a trap.

    count(), is_visible(), inner_text() and friends answer about THIS instant.
    To show that deterministically, the test holds the reviews request back.
    """
    held: list[Route] = []
    page.route("**/api/products/*/reviews", lambda route: held.append(route))

    page.goto(PRODUCTS.MUG.url)
    expect(page.get_by_test_id("reviews-loading")).to_be_visible()

    # The request is still in flight, so an immediate read sees nothing...
    assert page.get_by_test_id("review").count() == 0
    assert page.get_by_test_id("reviews-summary").is_visible() is False

    held[0].continue_()  # ...let the request through...

    # ...and the retrying assertion sees the reviews as soon as they exist.
    expect(page.get_by_test_id("review")).to_have_count(3)


def test_wait_for_a_meaningful_state_not_for_the_network(page: Page):
    """The grid announces that it is busy with aria-busy. That attribute is
    part of the page's accessibility contract, so it is a stable thing to wait on."""
    page.goto("/products")
    grid = page.get_by_test_id("product-grid")

    page.get_by_label("Category").select_option("Books & Stationery")

    expect(grid).to_have_attribute("aria-busy", "false")
    # Only now is it safe to read values without a retrying assertion.
    assert page.get_by_test_id("product-name").all_inner_texts() == [
        PRODUCTS.NOTEBOOK.name,
        PRODUCTS.BOOK.name,
    ]


def test_waiting_for_a_response_you_are_about_to_cause(page: Page):
    """expect_response() starts listening BEFORE the click, so the response
    cannot slip past between the click and the wait."""
    page.goto(PRODUCTS.MUG.url)

    with page.expect_response("**/api/cart/items") as response_info:
        page.get_by_role("button", name="Add to cart").click()

    response = response_info.value
    assert response.status == 201
    assert response.json()["item_count"] == 1


def test_waiting_for_navigation_to_a_url(page: Page):
    page.goto("/login")
    page.get_by_label("Email address").fill("demo@forkmart.test")
    page.get_by_label("Password").fill("Demo1234!")
    page.get_by_role("button", name="Sign in").click()

    page.wait_for_url("**/account")  # glob pattern; also accepts a regex or a function
    expect(page.get_by_test_id("account-greeting")).to_contain_text("Demo Shopper")


def test_a_tour_of_the_assertions_you_will_use_most(page: Page):
    page.goto(PRODUCTS.BLANKET_LOW_STOCK.url)

    # About the page
    expect(page).to_have_title(re.compile(r"^Haven Linen Throw Blanket"))
    expect(page).to_have_url(re.compile(r"/products/haven-linen-throw-blanket$"))

    # About text
    stock = page.get_by_test_id("stock-label")
    expect(stock).to_have_text("Only 3 left")  # the whole text
    expect(stock).to_contain_text("3 left")  # part of it
    expect(stock).not_to_have_text("In stock")  # every assertion has a not_ twin

    # About state
    expect(page.get_by_role("button", name="Add to cart")).to_be_enabled()
    expect(page.get_by_label("Quantity")).to_be_editable()
    expect(page.get_by_test_id("quantity-error")).to_be_hidden()

    # About attributes, values, classes and styles
    quantity = page.get_by_label("Quantity")
    expect(quantity).to_have_value("1")
    expect(quantity).to_have_attribute("max", "10")
    expect(stock).to_have_class(re.compile(r"\bstock-low\b"))
    expect(page.get_by_test_id("wishlist-toggle")).to_have_attribute("aria-pressed", "false")

    # About how many
    expect(page.get_by_role("navigation", name="Breadcrumb").get_by_role("listitem")).to_have_count(
        3
    )


def test_a_custom_message_makes_a_failure_self_explanatory(page: Page):
    page.goto(PRODUCTS.WEBCAM_SOLD_OUT.url)
    expect(
        page.get_by_role("button", name="Out of stock"),
        "a sold-out product must not be purchasable (FR-CAT-06)",
    ).to_be_disabled()


def test_a_longer_timeout_for_one_slow_thing(page: Page):
    """Raise the timeout for the ONE assertion that needs it, with a reason.
    Raising the global timeout instead only makes every real failure slower."""
    page.goto("/")
    # Recommendations come from a slow service; allow them 10 seconds.
    expect(
        page.get_by_test_id("recommendations-list").get_by_test_id("product-card")
    ).to_have_count(3, timeout=10_000)


def test_an_assertion_that_cannot_become_true_fails_after_the_timeout(page: Page):
    page.goto("/")
    with pytest.raises(AssertionError, match="Locator expected to have text"):
        expect(page.get_by_test_id("cart-count")).to_have_text("99", timeout=300)


def test_client_side_validation_appears_without_a_request(page: Page):
    """The page rejects 11 by itself. Nothing is sent, so there is no response
    to wait for: assert on what the shopper sees."""
    page.goto(PRODUCTS.MUG.url)
    requests = []
    page.on("request", lambda request: requests.append(request.url))

    page.get_by_label("Quantity").fill("11")
    page.get_by_role("button", name="Add to cart").click()

    expect(page.get_by_test_id("quantity-error")).to_have_text("Enter a quantity between 1 and 10.")
    expect(page.get_by_label("Quantity")).to_have_attribute("aria-invalid", "true")
    assert not any("/api/cart/items" in url for url in requests)
