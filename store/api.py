"""ForkMart REST API (everything under ``/api``).

Conventions, which the API tests in Module 16 verify:

* Requests and responses are JSON.
* Money is a *string* with two decimals (``"14.50"``), never a float.
* Errors always have the same shape::

      {"error": {"code": "insufficient_stock", "message": "Only 3 left in stock."}}

  ``code`` is stable and meant for programs; ``message`` is meant for people.
  Validation errors may add ``"fields": {"postcode": "Enter a valid postcode..."}``.
* Status codes: 200 OK, 201 Created, 204 No Content, 400 bad query string,
  401 not signed in, 402 payment refused, 404 not found, 409 conflict with the
  current state (stock, duplicate email, illegal order transition),
  422 the data is well-formed but breaks a business rule.

The full endpoint reference is in ``docs/store-reference.md``.
"""

from __future__ import annotations

import math

from flask import Blueprint, current_app, jsonify, request, session

from . import bugs, domain
from .domain import DomainError
from .helpers import current_user, session_id, shop, simulate_latency
from .state import Order

api = Blueprint("api", __name__, url_prefix="/api")

DEFAULT_PAGE_SIZE = 6  # FR-CAT-05
MAX_PAGE_SIZE = 24

#: DomainError.code -> HTTP status. Anything not listed is a 422.
STATUS_BY_CODE: dict[str, int] = {
    "invalid_sort": 400,
    "invalid_pagination": 400,
    "auth_required": 401,
    "invalid_credentials": 401,
    "payment_required": 402,
    "card_declined": 402,
    "insufficient_funds": 402,
    "product_not_found": 404,
    "order_not_found": 404,
    "not_in_cart": 404,
    "email_taken": 409,
    "out_of_stock": 409,
    "insufficient_stock": 409,
    "invalid_transition": 409,
}


@api.errorhandler(DomainError)
def handle_domain_error(error: DomainError):
    """Translate a broken business rule into the standard error envelope."""
    body: dict[str, object] = {"code": error.code, "message": error.message}
    fields = getattr(error, "fields", None)
    if fields:
        body["fields"] = fields
    return jsonify(error=body), STATUS_BY_CODE.get(error.code, 422)


def _json() -> dict:
    """The request body as a dict (an absent or malformed body becomes ``{}``)."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _cart_payload() -> dict[str, object]:
    """The cart exactly as every cart endpoint returns it."""
    cart = shop().cart(session_id())
    method = request.args.get("shipping_method") or "standard"
    country = request.args.get("country") or None
    quote = shop().quote(cart, method, country)
    return {
        "lines": shop().cart_lines(cart),
        "item_count": cart.item_count,
        "line_count": len(cart.lines),
        "totals": quote.as_json(),
    }


def _require_user():
    user = current_user()
    if user is None:
        raise DomainError("auth_required", "Sign in to continue.")
    return user


def _owned_order(order_id: str) -> Order:
    """Return the order only if it belongs to this shopper (FR-ORDER-07).

    A stranger's order produces the same 404 as an order that does not exist,
    so order numbers cannot be probed.
    """
    order = shop().orders.get(order_id)
    user = current_user()
    owns = order is not None and (
        (user is not None and order.user_id == user.id) or order.session_id == session_id()
    )
    if not owns:
        raise DomainError("order_not_found", "Order not found.")
    return order


# --------------------------------------------------------------------------
# Health
# --------------------------------------------------------------------------


@api.get("/health")
def health():
    """Liveness probe. CI waits for this before starting the tests."""
    from . import __version__

    return jsonify(
        status="ok", app="forkmart", version=__version__, seeded_defects=sorted(bugs.active())
    )


# --------------------------------------------------------------------------
# Catalogue
# --------------------------------------------------------------------------


@api.get("/products")
def list_products():
    args = request.args
    try:
        page = int(args.get("page", 1))
        per_page = int(args.get("per_page", DEFAULT_PAGE_SIZE))
    except ValueError:
        raise DomainError(
            "invalid_pagination", "page and per_page must be whole numbers."
        ) from None
    if page < 1 or not 1 <= per_page <= MAX_PAGE_SIZE:
        raise DomainError(
            "invalid_pagination", f"page must be 1 or more and per_page 1 to {MAX_PAGE_SIZE}."
        )

    results = shop().search(
        q=args.get("q", ""),
        category=args.get("category", ""),
        sort=args.get("sort") or "featured",
        in_stock_only=args.get("in_stock") in {"1", "true", "on"},
    )
    total = len(results)
    start = (page - 1) * per_page
    return jsonify(
        items=[product.as_json() for product in results[start : start + per_page]],
        page=page,
        per_page=per_page,
        total=total,
        pages=max(1, math.ceil(total / per_page)),
    )


@api.get("/products/<int:product_id>")
def get_product(product_id: int):
    return jsonify(shop().product(product_id).as_json())


@api.get("/products/<int:product_id>/reviews")
def product_reviews(product_id: int):
    product = shop().product(product_id)
    simulate_latency()  # reviews come from a (pretend) separate, slower service
    items = shop().reviews.get(product.id, [])
    average = round(sum(int(r["rating"]) for r in items) / len(items), 1) if items else None
    return jsonify(items=items, count=len(items), average=average)


@api.get("/recommendations")
def recommendations():
    simulate_latency()
    return jsonify(items=[product.as_json() for product in shop().recommendations()])


# --------------------------------------------------------------------------
# Accounts
# --------------------------------------------------------------------------


@api.post("/auth/register")
def register():
    data = _json()
    user = shop().create_user(data.get("name"), data.get("email"), data.get("password"))
    session_id()  # make sure the cookie also carries a cart id
    session["user_id"] = user.id
    return jsonify(user=user.as_json()), 201


@api.post("/auth/login")
def login():
    data = _json()
    user = shop().authenticate(data.get("email"), data.get("password"))
    session_id()
    session["user_id"] = user.id
    return jsonify(user=user.as_json())


@api.post("/auth/logout")
def logout():
    session.pop("user_id", None)
    return "", 204


@api.get("/auth/me")
def me():
    return jsonify(user=_require_user().as_json())


# --------------------------------------------------------------------------
# Cart
# --------------------------------------------------------------------------


@api.get("/cart")
def get_cart():
    """Return the cart. ``?shipping_method=express&country=DE`` prices it for checkout."""
    return jsonify(_cart_payload())


@api.post("/cart/items")
def add_item():
    data = _json()
    shop().add_to_cart(session_id(), data.get("product_id"), data.get("quantity", 1))
    return jsonify(_cart_payload()), 201


@api.patch("/cart/items/<int:product_id>")
def update_item(product_id: int):
    """Set a line's quantity. A quantity of 0 removes the line."""
    quantity = _json().get("quantity")
    if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
        raise DomainError("invalid_quantity", "Quantity must be a whole number, 0 or more.")
    shop().set_quantity(session_id(), product_id, quantity)
    return jsonify(_cart_payload())


@api.delete("/cart/items/<int:product_id>")
def remove_item(product_id: int):
    shop().remove_from_cart(session_id(), product_id)
    return jsonify(_cart_payload())


@api.delete("/cart")
def empty_cart():
    shop().clear_cart(session_id())
    return jsonify(_cart_payload())


@api.post("/cart/promo")
def apply_promo():
    shop().apply_promo(session_id(), _json().get("code"))
    return jsonify(_cart_payload())


@api.delete("/cart/promo")
def remove_promo():
    shop().remove_promo(session_id())
    return jsonify(_cart_payload())


# --------------------------------------------------------------------------
# Payments (a pretend payment service provider)
# --------------------------------------------------------------------------


@api.post("/payments/card")
def authorise_card():
    """Authorise a card and return a single-use payment token (FR-PAY-01 to 05).

    The card form lives in an iframe, as it does on real shops: the shop's own
    pages never see the card number, only the token.
    """
    data = _json()
    simulate_latency()
    if len((data.get("name") or "").strip()) < 2:
        raise DomainError("invalid_name", "Enter the name on the card.")
    result = domain.authorise_card(
        str(data.get("number") or ""), str(data.get("expiry") or ""), str(data.get("cvc") or "")
    )
    if not result.approved:
        raise DomainError(result.code, result.message)
    label = f"Card ending {result.last4}"
    token = shop().issue_payment_token(session_id(), "card", label)
    return jsonify(token=token, label=label), 201


@api.post("/payments/wallet")
def authorise_wallet():
    """Approve a ForkPay wallet payment (FR-PAY-06). Called from the pop-up window."""
    simulate_latency()
    label = "ForkPay wallet"
    token = shop().issue_payment_token(session_id(), "wallet", label)
    return jsonify(token=token, label=label), 201


# --------------------------------------------------------------------------
# Orders
# --------------------------------------------------------------------------


@api.post("/orders")
def place_order():
    data = _json()
    user = current_user()
    form = {
        key: str(data.get(key) or "")
        for key in (
            "email",
            "full_name",
            "address_line1",
            "city",
            "postcode",
            "country",
            "shipping_method",
        )
    }
    order = shop().place_order(
        session_id(), user.id if user else None, form, str(data.get("payment_token") or "")
    )
    return jsonify(order=order.as_json()), 201


@api.get("/orders")
def list_orders():
    user = _require_user()
    return jsonify(items=[order.as_json() for order in shop().orders_for_user(user.id)])


@api.get("/orders/<order_id>")
def get_order(order_id: str):
    return jsonify(order=_owned_order(order_id).as_json())


@api.post("/orders/<order_id>/cancel")
def cancel_order(order_id: str):
    order = _owned_order(order_id)
    return jsonify(order=shop().transition_order(order.id, "cancel").as_json())


# --------------------------------------------------------------------------
# Newsletter
# --------------------------------------------------------------------------


@api.post("/newsletter")
def newsletter():
    email = str(_json().get("email") or "").strip().lower()
    if not domain.is_valid_email(email):
        raise DomainError("invalid_email", "Enter a valid email address.")
    already = email in shop().newsletter
    shop().newsletter.add(email)
    message = "You are already subscribed." if already else "Thanks for subscribing!"
    return jsonify(message=message, subscribed=True), 200 if already else 201


# --------------------------------------------------------------------------
# Test hooks: endpoints that exist only to make testing practical
# --------------------------------------------------------------------------
#
# Real teams build these into their *test environments*: a way to put the
# system in a known state without clicking through the UI or waiting for a
# warehouse to ship a parcel. They must never be reachable in production.


@api.before_request
def guard_test_hooks():
    if request.path.startswith("/api/test/") and not current_app.config["TEST_HOOKS"]:
        return jsonify(error={"code": "not_found", "message": "Resource not found."}), 404
    return None


@api.post("/test/reset")
def test_reset():
    """Return the whole shop to its freshly opened state."""
    shop().reset()
    return "", 204


@api.put("/test/products/<int:product_id>/stock")
def test_set_stock(product_id: int):
    stock = _json().get("stock")
    if isinstance(stock, bool) or not isinstance(stock, int) or stock < 0:
        raise DomainError("invalid_stock", "stock must be a whole number, 0 or more.")
    return jsonify(shop().set_stock(product_id, stock).as_json())


@api.post("/test/orders/<order_id>/events")
def test_order_event(order_id: str):
    """Play the warehouse: send ``pack``, ``ship``, ``deliver`` or ``return``."""
    event = str(_json().get("event") or "")
    if event not in domain.ORDER_EVENTS:
        raise DomainError("invalid_event", f"event must be one of {list(domain.ORDER_EVENTS)}.")
    return jsonify(order=shop().transition_order(order_id, event).as_json())
