"""Module 16: testing the REST API with Playwright.

Lesson: course/05-ecommerce-flows/16-api-testing.md
API reference: docs/store-reference.md

No browser window opens in this file. The ``api`` fixture wraps Playwright's
``APIRequestContext``: an HTTP client with a cookie jar. API tests are the
middle layer of the test pyramid: each takes a few milliseconds, and they pin
down business rules far more precisely than a UI test can.

Two styles appear below:

* ``api.get(...)`` / ``api.post(...)`` return the raw response, for tests that
  are ABOUT status codes and error bodies;
* ``api.add_to_cart(...)`` and friends insist on success, for setup.
"""

import re

import pytest
from playwright.sync_api import Page, Playwright, expect

from framework.api import ForkMartApi
from framework.data import (
    CARD_DECLINED,
    CARD_EXPIRED,
    CARD_INSUFFICIENT_FUNDS,
    CARD_INVALID_NUMBER,
    PRODUCTS,
    new_address,
    new_shopper,
)
from framework.data.products import CATALOGUE_SIZE
from framework.pages import OrderPage

MUG, TEE, PLANTER = PRODUCTS.MUG, PRODUCTS.TEE, PRODUCTS.PLANTER
MONEY = re.compile(r"^\d+\.\d{2}$")


def error_of(response) -> dict:
    """The body of the API's standard error envelope."""
    body = response.json()
    assert set(body) == {"error"}, body
    assert {"code", "message"} <= set(body["error"]), body
    return body["error"]


# --------------------------------------------------------------------------
# Health, headers and conventions
# --------------------------------------------------------------------------


@pytest.mark.smoke
def test_health(api: ForkMartApi):
    response = api.get("/api/health")
    assert response.status == 200
    assert response.json()["status"] == "ok"
    assert response.headers["content-type"] == "application/json"
    assert response.headers["cache-control"] == "no-store"


def test_unknown_endpoints_answer_404_in_json_not_html(api: ForkMartApi):
    response = api.get("/api/no-such-thing")
    assert response.status == 404
    assert error_of(response)["code"] == "not_found"


def test_a_wrong_http_method_answers_405(api: ForkMartApi):
    response = api.delete("/api/products")
    assert response.status == 405
    assert error_of(response)["code"] == "method_not_allowed"


# --------------------------------------------------------------------------
# Catalogue
# --------------------------------------------------------------------------


def test_product_list_shape(api: ForkMartApi):
    """A lightweight contract check: the fields a client relies on, and their types."""
    body = api.products()
    assert set(body) == {"items", "page", "per_page", "total", "pages"}
    assert (body["page"], body["per_page"], body["total"], body["pages"]) == (
        1,
        6,
        CATALOGUE_SIZE,
        3,
    )

    expected_types = {
        "id": int, "slug": str, "name": str, "category": str, "price": str, "rating": float,
        "review_count": int, "stock": int, "in_stock": bool, "stock_label": str,
        "description": str, "featured": bool, "url": str, "image": str,
    }  # fmt: skip
    for item in body["items"]:
        assert set(item) == set(expected_types)
        for field, expected_type in expected_types.items():
            assert isinstance(item[field], expected_type), (field, item[field])
        assert MONEY.fullmatch(item["price"]), "money is a string with two decimals"


@pytest.mark.parametrize(
    ("per_page", "page", "expected_items", "expected_pages"),
    [(6, 1, 6, 3), (6, 3, 2, 3), (6, 4, 0, 3), (24, 1, 14, 1), (1, 14, 1, 14), (5, 3, 4, 3)],
)
def test_pagination_arithmetic(api: ForkMartApi, per_page, page, expected_items, expected_pages):
    body = api.products(per_page=per_page, page=page)
    assert len(body["items"]) == expected_items
    assert body["pages"] == expected_pages
    assert body["total"] == CATALOGUE_SIZE


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page": -1},
        {"per_page": 0},
        {"per_page": 25},
        {"page": "two"},
        {"per_page": ""},
    ],
    ids=str,
)
def test_invalid_pagination_is_a_400(api: ForkMartApi, params):
    response = api.get("/api/products", **params)
    assert response.status == 400
    assert error_of(response)["code"] == "invalid_pagination"


@pytest.mark.parametrize(
    ("sort", "field", "reverse"),
    [("price-asc", "price", False), ("price-desc", "price", True), ("rating", "rating", True)],
)
def test_sorting(api: ForkMartApi, sort, field, reverse):
    items = api.products(sort=sort, per_page=24)["items"]
    values = [float(item[field]) for item in items]
    assert values == sorted(values, reverse=reverse)
    assert len(items) == CATALOGUE_SIZE  # sorting must not lose anything


def test_sort_by_name(api: ForkMartApi):
    names = [item["name"] for item in api.products(sort="name", per_page=24)["items"]]
    assert names == sorted(names, key=str.lower)


def test_an_unknown_sort_is_a_400_not_a_silent_default(api: ForkMartApi):
    response = api.get("/api/products", sort="cheapest")
    assert response.status == 400
    assert error_of(response)["code"] == "invalid_sort"


@pytest.mark.parametrize("term", ["usb", "USB", "Usb"])
def test_search_is_case_insensitive(api: ForkMartApi, term):
    assert [item["id"] for item in api.products(q=term)["items"]] == [PRODUCTS.CHARGER.id]


def test_filters_combine(api: ForkMartApi):
    body = api.products(category="Electronics", in_stock=1, per_page=24)
    assert body["total"] == 4
    assert all(item["category"] == "Electronics" and item["in_stock"] for item in body["items"])


def test_get_one_product(api: ForkMartApi):
    product = api.product(MUG.id)
    assert (product["name"], product["price"], product["url"]) == (MUG.name, "14.50", MUG.url)


@pytest.mark.parametrize("product_id", [0, 999])
def test_an_unknown_product_is_a_404(api: ForkMartApi, product_id):
    response = api.get(f"/api/products/{product_id}")
    assert response.status == 404
    assert error_of(response) == {"code": "product_not_found", "message": "Product not found."}


def test_reviews(api: ForkMartApi):
    body = api.get(f"/api/products/{MUG.id}/reviews").json()
    assert (body["count"], body["average"]) == (3, 4.7)
    assert {review["author"] for review in body["items"]} == {"Elena", "Tom", "Aiko"}
    empty = api.get(f"/api/products/{TEE.id}/reviews").json()
    assert empty == {"items": [], "count": 0, "average": None}


# --------------------------------------------------------------------------
# Cart
# --------------------------------------------------------------------------


def test_cart_lifecycle(api: ForkMartApi):
    """Create, read, update, delete: one flow, asserting the status of each step."""
    assert api.cart()["lines"] == []

    added = api.post("/api/cart/items", {"product_id": MUG.id, "quantity": 2})
    assert added.status == 201
    body = added.json()
    assert body["item_count"] == 2
    line = body["lines"][0]
    assert isinstance(
        line.pop("stock"), int
    )  # changes as other tests buy mugs: check the type only
    assert line == {
        "product_id": MUG.id, "slug": MUG.slug, "name": MUG.name, "unit_price": "14.50",
        "quantity": 2, "line_total": "29.00", "url": MUG.url, "image": f"/img/{MUG.slug}.svg",
    }  # fmt: skip
    assert body["totals"]["subtotal"] == "29.00"

    updated = api.patch(f"/api/cart/items/{MUG.id}", {"quantity": 5})
    assert updated.status == 200
    assert updated.json()["lines"][0]["line_total"] == "72.50"

    removed = api.delete(f"/api/cart/items/{MUG.id}")
    assert removed.status == 200
    assert removed.json()["lines"] == []


def test_a_cart_belongs_to_its_session(api: ForkMartApi, playwright: Playwright, base_url):
    api.add_to_cart(MUG.id)
    stranger = playwright.request.new_context(base_url=base_url)
    try:
        assert ForkMartApi(stranger).cart()["item_count"] == 0
    finally:
        stranger.dispose()


@pytest.mark.parametrize(
    ("quantity", "status", "code"),
    [
        pytest.param(1, 201, None, id="1-lowest-valid"),
        pytest.param(10, 201, None, id="10-highest-valid"),
        pytest.param(11, 422, "quantity_limit", id="11-over-the-limit"),
        pytest.param(0, 422, "invalid_quantity", id="zero"),
        pytest.param(-1, 422, "invalid_quantity", id="negative"),
        pytest.param(1.5, 422, "invalid_quantity", id="fraction"),
        pytest.param("2", 422, "invalid_quantity", id="string"),
        pytest.param(None, 422, "invalid_quantity", id="null"),
        pytest.param(True, 422, "invalid_quantity", id="boolean"),
    ],
)
def test_quantity_rules_are_enforced_by_the_server(api: ForkMartApi, quantity, status, code):
    """The page also checks quantities, but anybody can call the API directly.
    Client-side validation is a courtesy; server-side validation is the rule."""
    response = api.post("/api/cart/items", {"product_id": MUG.id, "quantity": quantity})
    assert response.status == status
    if code:
        assert error_of(response)["code"] == code
        assert api.cart()["lines"] == []  # a refused request changes nothing


def test_adding_twice_cannot_sneak_past_the_limit(api: ForkMartApi):
    api.add_to_cart(MUG.id, 6)
    response = api.post("/api/cart/items", {"product_id": MUG.id, "quantity": 5})
    assert response.status == 422
    assert api.cart()["item_count"] == 6


def test_stock_conflicts_are_409(api: ForkMartApi, set_stock):
    sold_out = api.post("/api/cart/items", {"product_id": PRODUCTS.WEBCAM_SOLD_OUT.id})
    assert sold_out.status == 409
    assert error_of(sold_out)["code"] == "out_of_stock"

    set_stock(PLANTER.id, 2)
    too_many = api.post("/api/cart/items", {"product_id": PLANTER.id, "quantity": 3})
    assert too_many.status == 409
    assert error_of(too_many) == {"code": "insufficient_stock", "message": "Only 2 left in stock."}


def test_cart_errors_for_things_that_are_not_there(api: ForkMartApi):
    assert api.post("/api/cart/items", {"product_id": 999}).status == 404
    assert api.post("/api/cart/items", {}).status == 404  # no product_id at all
    not_in_cart = api.patch(f"/api/cart/items/{MUG.id}", {"quantity": 2})
    assert not_in_cart.status == 404
    assert error_of(not_in_cart)["code"] == "not_in_cart"
    # Deleting something that is already gone succeeds: DELETE is idempotent.
    assert api.delete(f"/api/cart/items/{MUG.id}").status == 200


def test_patching_quantity_zero_removes_the_line(api: ForkMartApi):
    api.add_to_cart(MUG.id, 2)
    assert api.set_quantity(MUG.id, 0)["lines"] == []


def test_a_malformed_body_is_handled_not_a_500(api: ForkMartApi):
    response = api.request.post(
        "/api/cart/items", data="{not json", headers={"Content-Type": "application/json"}
    )
    assert response.status == 404  # treated as an empty body: no product_id
    assert error_of(response)["code"] == "product_not_found"


@pytest.mark.parametrize(
    ("code", "status", "error_code"),
    [
        ("welcome10", 200, None),
        ("NOPE", 422, "promo_unknown"),
        ("EXPIRED5", 422, "promo_expired"),
        ("", 422, "promo_missing"),
        ("SAVE20", 422, "promo_min_subtotal"),
    ],
)
def test_promo_codes(api: ForkMartApi, code, status, error_code):
    api.add_to_cart(MUG.id, 2)
    response = api.post("/api/cart/promo", {"code": code})
    assert response.status == status
    if error_code:
        assert error_of(response)["code"] == error_code
    else:
        totals = response.json()["totals"]
        assert (totals["promo_code"], totals["discount"], totals["total"]) == (
            "WELCOME10", "2.90", "31.09",
        )  # fmt: skip


@pytest.mark.parametrize(
    ("country", "method", "tax", "shipping", "total"),
    [
        ("US", "standard", "2.32", "4.99", "36.31"),
        ("GB", "standard", "5.80", "4.99", "39.79"),
        ("DE", "express", "5.51", "14.99", "49.50"),
        ("IN", "pickup", "5.22", "0.00", "34.22"),
    ],
)
def test_the_cart_can_be_priced_for_a_destination(api, country, method, tax, shipping, total):
    api.add_to_cart(MUG.id, 2)  # 29.00
    totals = api.cart(country=country, shipping_method=method)["totals"]
    assert (totals["tax"], totals["shipping"], totals["total"]) == (tax, shipping, total)


def test_pricing_for_an_unknown_destination_is_refused(api: ForkMartApi):
    api.add_to_cart(MUG.id)
    assert error_of(api.get("/api/cart", country="FR"))["code"] == "invalid_country"
    assert error_of(api.get("/api/cart", shipping_method="drone"))["code"] == (
        "invalid_shipping_method"
    )


# --------------------------------------------------------------------------
# Accounts
# --------------------------------------------------------------------------


def test_register_login_me_logout(api: ForkMartApi):
    shopper = new_shopper()

    registered = api.post(
        "/api/auth/register",
        {"name": shopper.name, "email": shopper.email, "password": shopper.password},
    )
    assert registered.status == 201
    user = registered.json()["user"]
    assert set(user) == {"id", "name", "email"}, "the password hash must never leave the server"
    assert api.me() == user  # registering also signs you in

    assert api.post("/api/auth/logout").status == 204
    assert api.get("/api/auth/me").status == 401

    assert api.login(shopper.email, shopper.password) == user


def test_me_requires_a_session(api: ForkMartApi):
    response = api.get("/api/auth/me")
    assert response.status == 401
    assert error_of(response) == {"code": "auth_required", "message": "Sign in to continue."}


@pytest.mark.parametrize(
    ("overrides", "status", "code"),
    [
        ({"email": "nope"}, 422, "invalid_email"),
        ({"name": ""}, 422, "invalid_name"),
        ({"password": "short1"}, 422, "weak_password"),
        ({"password": None}, 422, "weak_password"),
    ],
    ids=["bad-email", "no-name", "weak-password", "null-password"],
)
def test_registration_is_validated(api: ForkMartApi, overrides, status, code):
    shopper = new_shopper()
    body = {"name": shopper.name, "email": shopper.email, "password": shopper.password} | overrides
    response = api.post("/api/auth/register", body)
    assert response.status == status
    assert error_of(response)["code"] == code


def test_a_duplicate_email_is_a_conflict(api: ForkMartApi, registered_shopper):
    response = api.post(
        "/api/auth/register",
        {"name": "Somebody Else", "email": registered_shopper.email, "password": "An0ther-pass"},
    )
    assert response.status == 409
    assert error_of(response)["code"] == "email_taken"


def test_wrong_credentials_are_401_with_one_message(api: ForkMartApi, registered_shopper):
    wrong_password = api.post(
        "/api/auth/login", {"email": registered_shopper.email, "password": "Wr0ng-password"}
    )
    unknown_email = api.post(
        "/api/auth/login", {"email": "ghost@forkmart.test", "password": "Wr0ng-password"}
    )
    assert wrong_password.status == unknown_email.status == 401
    assert error_of(wrong_password) == error_of(unknown_email)  # indistinguishable


# --------------------------------------------------------------------------
# Payments
# --------------------------------------------------------------------------


def test_a_card_authorisation_returns_a_token_not_the_card(api: ForkMartApi):
    response = api.post(
        "/api/payments/card",
        {"number": "4242 4242 4242 4242", "expiry": "12/39", "cvc": "123", "name": "Ada Lovelace"},
    )
    assert response.status == 201
    body = response.json()
    assert set(body) == {"token", "label"}
    assert re.fullmatch(r"tok_[0-9a-f]{24}", body["token"])
    assert body["label"] == "Card ending 4242"
    assert "4242 4242" not in response.text()  # the full number is never echoed


@pytest.mark.parametrize(
    ("card", "status", "code"),
    [
        (CARD_DECLINED, 402, "card_declined"),
        (CARD_INSUFFICIENT_FUNDS, 402, "insufficient_funds"),
        (CARD_EXPIRED, 422, "expired_card"),
        (CARD_INVALID_NUMBER, 422, "invalid_number"),
    ],
    ids=["declined", "insufficient-funds", "expired", "invalid-number"],
)
def test_refused_cards(api: ForkMartApi, card, status, code):
    response = api.post(
        "/api/payments/card",
        {"number": card.number, "expiry": card.expiry, "cvc": card.cvc, "name": card.name},
    )
    assert response.status == status
    assert error_of(response)["code"] == code


# --------------------------------------------------------------------------
# Orders
# --------------------------------------------------------------------------


@pytest.mark.smoke
def test_place_an_order(api: ForkMartApi):
    address = new_address("GB")
    api.add_to_cart(MUG.id, 2)

    response = api.post(
        "/api/orders",
        api.order_body(address, "Buyer@Example.Test", "standard", api.authorise_card()),
    )

    assert response.status == 201
    order = response.json()["order"]
    assert re.fullmatch(r"FM-\d{6}", order["id"])
    assert order["status"] == "confirmed"
    assert order["can_cancel"] is True
    assert order["email"] == "buyer@example.test"  # normalised to lower case
    assert order["address"]["country_name"] == "United Kingdom"
    assert order["payment"] == {"method": "card", "label": "Card ending 4242"}
    # 2 x 14.50 = 29.00; standard delivery 4.99; GB tax 20% of 29.00 = 5.80
    assert order["totals"] == {
        "subtotal": "29.00", "discount": "0.00", "shipping": "4.99", "tax": "5.80",
        "total": "39.79", "shipping_method": "standard", "country": "GB", "promo_code": None,
        "promo_applied": False, "promo_message": None, "free_shipping_gap": "21.00",
    }  # fmt: skip
    assert api.cart()["lines"] == [], "placing an order empties the cart"


def test_ordering_takes_stock_and_cancelling_returns_it(api: ForkMartApi, set_stock):
    set_stock(PLANTER.id, 8)
    api.add_to_cart(PLANTER.id, 3)
    order = api.place_order(new_address(), "buyer@example.test")
    assert api.product(PLANTER.id)["stock"] == 5

    cancelled = api.cancel_order(order["id"])

    assert cancelled["status"] == "cancelled"
    assert cancelled["can_cancel"] is False
    assert api.product(PLANTER.id)["stock"] == 8


def test_an_order_needs_a_payment(api: ForkMartApi):
    api.add_to_cart(MUG.id)
    response = api.post(
        "/api/orders", api.order_body(new_address(), "b@example.test", "standard", "")
    )
    assert response.status == 402
    assert error_of(response)["code"] == "payment_required"


def test_a_payment_token_works_exactly_once(api: ForkMartApi):
    token = api.authorise_card()
    body = api.order_body(new_address(), "b@example.test", "standard", token)
    api.add_to_cart(MUG.id)
    assert api.post("/api/orders", body).status == 201

    api.add_to_cart(MUG.id)
    assert api.post("/api/orders", body).status == 402  # same token again


def test_a_token_cannot_be_used_from_another_session(api, playwright: Playwright, base_url):
    token = api.authorise_card()
    thief_context = playwright.request.new_context(base_url=base_url)
    try:
        thief = ForkMartApi(thief_context)
        thief.add_to_cart(MUG.id)
        response = thief.post(
            "/api/orders", thief.order_body(new_address(), "t@example.test", "standard", token)
        )
        assert response.status == 402
    finally:
        thief_context.dispose()


def test_an_empty_cart_cannot_be_ordered(api: ForkMartApi):
    response = api.post(
        "/api/orders",
        api.order_body(new_address(), "b@example.test", "standard", api.authorise_card()),
    )
    assert response.status == 422
    assert error_of(response)["code"] == "empty_cart"


def test_validation_errors_name_every_bad_field(api: ForkMartApi):
    api.add_to_cart(MUG.id)
    response = api.post("/api/orders", {"payment_token": api.authorise_card()})
    assert response.status == 422
    error = error_of(response)
    assert error["code"] == "invalid_checkout"
    assert set(error["fields"]) == {
        "email", "full_name", "address_line1", "city", "postcode", "country", "shipping_method",
    }  # fmt: skip


def test_stock_is_checked_again_when_the_order_is_placed(api: ForkMartApi, set_stock):
    """The item was in stock when it went into the cart, and sold out since."""
    set_stock(PLANTER.id, 5)
    api.add_to_cart(PLANTER.id, 2)
    set_stock(PLANTER.id, 1)

    response = api.post(
        "/api/orders",
        api.order_body(new_address(), "b@example.test", "standard", api.authorise_card()),
    )

    assert response.status == 409
    assert error_of(response)["code"] == "insufficient_stock"
    assert api.cart()["item_count"] == 2, "a failed order must leave the cart intact"


def test_order_history_requires_signing_in(api: ForkMartApi):
    assert api.get("/api/orders").status == 401


def test_order_history_is_newest_first(api: ForkMartApi):
    shopper = new_shopper()
    api.register(shopper)
    ids = []
    for _ in range(2):
        api.add_to_cart(MUG.id)
        ids.append(api.place_order(new_address(), shopper.email)["id"])
    assert [order["id"] for order in api.orders()] == ids[::-1]


def test_somebody_elses_order_looks_exactly_like_no_order(api, playwright: Playwright, base_url):
    """404, not 403: a 403 would confirm that the order number exists."""
    api.add_to_cart(MUG.id)
    order = api.place_order(new_address(), "owner@example.test")

    stranger = playwright.request.new_context(base_url=base_url)
    try:
        for response in (
            stranger.get(f"/api/orders/{order['id']}"),
            stranger.post(f"/api/orders/{order['id']}/cancel"),
            stranger.get("/api/orders/FM-000000"),
        ):
            assert response.status == 404
            assert error_of(response)["code"] == "order_not_found"
    finally:
        stranger.dispose()
    assert api.order(order["id"])["status"] == "confirmed"  # untouched


@pytest.mark.parametrize(
    ("events", "can_cancel"),
    [([], True), (["pack"], True), (["pack", "ship"], False), (["pack", "ship", "deliver"], False)],
    ids=["confirmed", "packed", "shipped", "delivered"],
)
def test_an_order_can_be_cancelled_only_before_it_ships(api: ForkMartApi, events, can_cancel):
    """State-transition testing (Module 02) through the API. The test hooks
    play the warehouse, so no real parcel has to move."""
    api.add_to_cart(MUG.id)
    order = api.place_order(new_address(), "b@example.test")
    for event in events:
        order = api.order_event(order["id"], event)
    assert order["can_cancel"] is can_cancel

    response = api.post(f"/api/orders/{order['id']}/cancel")

    assert response.status == (200 if can_cancel else 409)
    if not can_cancel:
        assert error_of(response)["code"] == "invalid_transition"


def test_cancelling_twice_is_a_conflict(api: ForkMartApi):
    api.add_to_cart(MUG.id)
    order = api.place_order(new_address(), "b@example.test")
    assert api.post(f"/api/orders/{order['id']}/cancel").status == 200
    assert api.post(f"/api/orders/{order['id']}/cancel").status == 409


# --------------------------------------------------------------------------
# Newsletter (FR-NEWS-01)
# --------------------------------------------------------------------------


def test_newsletter_subscription_is_idempotent(api: ForkMartApi):
    email = new_shopper().email
    first = api.post("/api/newsletter", {"email": email})
    again = api.post("/api/newsletter", {"email": email.upper()})
    assert (first.status, first.json()["message"]) == (201, "Thanks for subscribing!")
    assert (again.status, again.json()["message"]) == (200, "You are already subscribed.")


@pytest.mark.parametrize("email", ["", "nope", "a@b", None])
def test_newsletter_rejects_bad_emails(api: ForkMartApi, email):
    response = api.post("/api/newsletter", {"email": email})
    assert response.status == 422
    assert error_of(response)["code"] == "invalid_email"


# --------------------------------------------------------------------------
# Hybrid: set up through the API, verify in the browser
# --------------------------------------------------------------------------


def test_api_setup_then_ui_verification(page: Page, shop_api: ForkMartApi):
    """The most useful pattern in the course. Three API calls build a state
    that would take a dozen clicks; the browser is used only for the part
    that is actually about the browser."""
    shop_api.add_to_cart(TEE.id, 3)
    shop_api.apply_promo("WELCOME10")
    order = shop_api.place_order(new_address("DE"), "hybrid@example.test", "express")

    order_page = OrderPage(page).open_order(order["id"])

    # 3 x 19.99 = 59.97; -10% = 6.00 (5.997 rounds up); express 14.99;
    # DE tax 19% of 53.97 = 10.2543 -> 10.25; total 59.97 - 6.00 + 14.99 + 10.25 = 79.21
    expect(order_page.summary.subtotal).to_have_text("$59.97")
    expect(order_page.summary.discount).to_have_text("-$6.00")
    expect(order_page.summary.shipping).to_have_text("$14.99")
    expect(order_page.summary.tax).to_have_text("$10.25")
    expect(order_page.summary.total).to_have_text("$79.21")
    assert order["totals"]["total"] == "79.21"  # and the API agrees with the page
