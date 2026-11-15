"""Module 18, part 1: controlling the network.

Lesson: course/06-advanced-playwright/18-network-mocking-and-emulation.md

Requirements covered: NFR-REL-01 (a failing secondary service never blocks a
purchase) and NFR-SEC-01 (text from other services is never run as HTML).

``page.route(pattern, handler)`` puts the test between the page and the
network. The handler decides what happens to each matching request:

    route.fulfill(...)    answer it yourself (a mock)
    route.abort()         make it fail
    route.continue_()     let it through, optionally changed
    route.fetch()         send it, get the real answer, then change that

Why mock at all, when the real store is right there? Because some states are
hard, slow or impossible to produce on demand: a service that is down, a
product with 4,000 reviews, a price in a currency you do not sell in yet.
"""

import json
import re

from playwright.sync_api import Page, Route, expect

from framework.data import PRODUCTS
from framework.pages import CataloguePage, HomePage, ProductPage

REVIEWS = "**/api/products/*/reviews"


def test_mock_a_response_to_create_a_state_that_does_not_exist(page: Page):
    """The tee has no reviews. This test gives it two, without touching the store."""
    fake = {
        "items": [
            {"author": "Mocked Mia", "rating": 5, "text": "Fits perfectly."},
            {"author": "Stubbed Stan", "rating": 2, "text": "Shrank in the wash."},
        ],
        "count": 2,
        "average": 3.5,
    }
    page.route(REVIEWS, lambda route: route.fulfill(json=fake))

    product = ProductPage(page).open_product(PRODUCTS.TEE)

    expect(product.reviews_summary).to_have_text("2 reviews, average 3.5 out of 5")
    expect(product.reviews.get_by_test_id("review-author")).to_have_text(
        ["Mocked Mia", "Stubbed Stan"]
    )


def test_review_text_is_shown_as_text_never_run_as_html(page: Page):
    """A security check that needs a mock: a hostile review cannot be created
    through the store, but it could arrive from a compromised reviews service."""
    hostile = '<img src=x onerror="window.hacked = true"><b>bold</b>'
    payload = {"items": [{"author": "Eve", "rating": 1, "text": hostile}], "count": 1, "average": 1}
    page.route(REVIEWS, lambda route: route.fulfill(json=payload))

    product = ProductPage(page).open_product(PRODUCTS.TEE)

    expect(product.reviews.get_by_test_id("review-text")).to_have_text(hostile)  # shown literally
    assert page.evaluate("window.hacked") is None


def test_a_failing_service_shows_an_error_and_a_way_to_retry(page: Page):
    """Simulate the reviews service being down, then coming back."""
    page.route(REVIEWS, lambda route: route.fulfill(status=503, json={"error": {}}))
    product = ProductPage(page).open_product(PRODUCTS.MUG)

    expect(product.reviews_error).to_be_visible()
    expect(product.reviews_loading).to_be_hidden()
    # The rest of the page still works: a broken widget must not break the sale.
    expect(product.add_to_cart_button).to_be_enabled()

    page.unroute(REVIEWS)  # the service recovers
    product.reviews_retry_button.click()

    expect(product.reviews).to_have_count(3)
    expect(product.reviews_error).to_be_hidden()


def test_a_dropped_connection(page: Page):
    """abort() fails the request at the network level: no response at all."""
    page.route("**/api/recommendations", lambda route: route.abort())
    home = HomePage(page).open()

    expect(home.recommendations_error).to_have_text("Recommendations are unavailable right now.")
    expect(home.featured_cards).to_have_count(4)  # server-rendered content is unaffected


def test_the_catalogue_reports_when_products_cannot_be_loaded(page: Page):
    page.route("**/api/products*", lambda route: route.fulfill(status=500, body="boom"))
    catalogue = CataloguePage(page)
    catalogue.page.goto(catalogue.path)

    expect(catalogue.error).to_contain_text("We could not load the products.")
    expect(catalogue.cards).to_have_count(0)


def test_modify_a_real_response(page: Page):
    """route.fetch() gets the real answer; the test changes one field and
    passes the rest through. Far less brittle than mocking the whole body."""

    def make_everything_scarce(route: Route) -> None:
        response = route.fetch()
        body = response.json()
        for item in body["items"]:
            item["stock"], item["stock_label"] = 1, "Only 1 left"
        route.fulfill(response=response, json=body)

    page.route("**/api/products?*", make_everything_scarce)
    catalogue = CataloguePage(page).open(category="Apparel")

    expect(catalogue.cards.get_by_test_id("stock-label")).to_have_text(["Only 1 left"] * 3)


def test_inspect_what_the_page_sends(page: Page):
    """Sometimes the request IS the thing under test: did the page send the
    right product and quantity?"""
    product = ProductPage(page).open_product(PRODUCTS.MUG)
    product.quantity_input.fill("4")

    with page.expect_request("**/api/cart/items") as request_info:
        product.add_to_cart_button.click()

    request = request_info.value
    assert request.method == "POST"
    assert request.post_data_json == {"product_id": PRODUCTS.MUG.id, "quantity": 4}
    assert request.headers["content-type"] == "application/json"


def test_the_search_box_does_not_send_a_request_per_keystroke(page: Page):
    """The page waits 300 ms after the last key (a debounce). Typing six
    letters quickly must produce ONE search request, not six."""
    catalogue = CataloguePage(page).open()
    catalogue.wait_until_loaded()
    searches: list[str] = []
    page.on(
        "request",
        lambda request: searches.append(request.url) if "/api/products?" in request.url else None,
    )

    catalogue.search_box.press_sequentially("jacket", delay=20)
    expect(catalogue.cards).to_have_count(1)

    assert len(searches) == 1, searches
    assert searches[0].endswith("?q=jacket")


def test_block_requests_you_do_not_need(page: Page):
    """Blocking images, fonts or third-party trackers makes tests faster and
    keeps them independent of other people's servers."""
    blocked: list[str] = []

    def block(route: Route) -> None:
        blocked.append(route.request.url)
        route.abort()

    page.route(re.compile(r"/img/.*\.svg$"), block)
    home = HomePage(page).open()

    expect(home.recommendation_cards).to_have_count(3)
    assert len(blocked) >= 4
    # Everything still works without the pictures.
    home.featured(PRODUCTS.MUG.name).add_to_cart()
    expect(home.header.cart_count).to_have_text("1")


def test_going_offline(page: Page):
    home = HomePage(page).open()
    expect(home.recommendation_cards).to_have_count(3)

    page.context.set_offline(True)
    home.featured(PRODUCTS.MUG.name).add_button.click()

    expect(home.toasts).to_contain_text("We could not reach ForkMart.")
    expect(home.header.cart_count).to_have_text("0")

    page.context.set_offline(False)  # back online: the same click now succeeds
    home.featured(PRODUCTS.MUG.name).add_to_cart()
    expect(home.header.cart_count).to_have_text("1")


def test_a_mocked_response_is_only_as_true_as_you_make_it(page: Page, api):
    """The danger of mocks: they keep passing after the real API has changed.

    Guard against that with a CONTRACT check: an API test (no mock) asserting
    that the real response still has the shape the mock imitates.
    """
    real = api.get(f"/api/products/{PRODUCTS.MUG.id}/reviews").json()
    assert set(real) == {"items", "count", "average"}
    assert set(real["items"][0]) == {"author", "rating", "text"}
    assert json.dumps(real)  # and it is plain JSON
