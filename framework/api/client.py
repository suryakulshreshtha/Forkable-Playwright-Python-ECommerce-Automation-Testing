"""ForkMartApi: the store's REST API as plain Python methods.

Playwright can send HTTP requests without opening a page, through an
``APIRequestContext``. There are two ways to get one, and the difference
matters:

``playwright.request.new_context(base_url=...)``
    A stand-alone HTTP client with its *own* cookie jar. Use it for pure API
    tests. (The ``api`` fixture in ``conftest.py``.)

``page.request`` / ``context.request``
    Shares cookies with that browser context. Sign in through it and the
    *browser* is signed in; add to the cart through it and the page shows the
    item. This is how UI tests set up their starting state in milliseconds
    instead of clicking through five pages. (The ``shop_api`` fixture.)

This class works with either. It has two layers:

* low-level ``get`` / ``post`` / ... return the raw ``APIResponse`` so a test
  can assert on status codes and error bodies;
* high-level helpers (``add_to_cart``, ``place_order`` ...) insist on success
  and return the parsed JSON, for use in test *setup*.
"""

from __future__ import annotations

from typing import Any

from playwright.sync_api import APIRequestContext, APIResponse

from framework.data import CARD_VALID, Address, Card, Shopper


class ApiError(AssertionError):
    """A setup call to the API did not succeed.

    Subclassing AssertionError makes pytest report it as a test failure with
    the message below, instead of an obscure crash somewhere later.
    """


class ForkMartApi:
    def __init__(self, request: APIRequestContext) -> None:
        self.request = request

    # ---- low level: return the response, judge nothing ---------------------

    def get(self, path: str, **params: Any) -> APIResponse:
        return self.request.get(path, params=params or None)

    def post(self, path: str, data: dict[str, Any] | None = None) -> APIResponse:
        return self.request.post(path, data=data if data is not None else {})

    def patch(self, path: str, data: dict[str, Any]) -> APIResponse:
        return self.request.patch(path, data=data)

    def put(self, path: str, data: dict[str, Any]) -> APIResponse:
        return self.request.put(path, data=data)

    def delete(self, path: str) -> APIResponse:
        return self.request.delete(path)

    @staticmethod
    def _ok(response: APIResponse) -> Any:
        """Return the JSON body, or fail loudly with everything needed to debug."""
        if not response.ok:
            raise ApiError(
                f"{response.url} answered {response.status} {response.status_text}: "
                f"{response.text()[:500]}"
            )
        return response.json() if response.status != 204 else None

    # ---- accounts -------------------------------------------------------------

    def register(self, shopper: Shopper) -> dict[str, Any]:
        """Create an account. The session this client holds is signed in afterwards."""
        body = {"name": shopper.name, "email": shopper.email, "password": shopper.password}
        return self._ok(self.post("/api/auth/register", body))["user"]

    def login(self, email: str, password: str) -> dict[str, Any]:
        return self._ok(self.post("/api/auth/login", {"email": email, "password": password}))[
            "user"
        ]

    def logout(self) -> None:
        self._ok(self.post("/api/auth/logout"))

    def me(self) -> dict[str, Any]:
        return self._ok(self.get("/api/auth/me"))["user"]

    # ---- catalogue ------------------------------------------------------------

    def products(self, **params: Any) -> dict[str, Any]:
        """List products. Keyword arguments become the query string (q, sort, page ...)."""
        return self._ok(self.get("/api/products", **params))

    def product(self, product_id: int) -> dict[str, Any]:
        return self._ok(self.get(f"/api/products/{product_id}"))

    # ---- cart -----------------------------------------------------------------

    def cart(self, **params: Any) -> dict[str, Any]:
        """Return the cart. Pass shipping_method= and country= to price it for checkout."""
        return self._ok(self.get("/api/cart", **params))

    def add_to_cart(self, product_id: int, quantity: int = 1) -> dict[str, Any]:
        body = {"product_id": product_id, "quantity": quantity}
        return self._ok(self.post("/api/cart/items", body))

    def set_quantity(self, product_id: int, quantity: int) -> dict[str, Any]:
        return self._ok(self.patch(f"/api/cart/items/{product_id}", {"quantity": quantity}))

    def remove_from_cart(self, product_id: int) -> dict[str, Any]:
        return self._ok(self.delete(f"/api/cart/items/{product_id}"))

    def empty_cart(self) -> dict[str, Any]:
        return self._ok(self.delete("/api/cart"))

    def apply_promo(self, code: str) -> dict[str, Any]:
        return self._ok(self.post("/api/cart/promo", {"code": code}))

    def remove_promo(self) -> dict[str, Any]:
        return self._ok(self.delete("/api/cart/promo"))

    # ---- payments and orders --------------------------------------------------

    def authorise_card(self, card: Card = CARD_VALID) -> str:
        """Authorise a card and return the single-use payment token."""
        body = {"number": card.number, "expiry": card.expiry, "cvc": card.cvc, "name": card.name}
        return self._ok(self.post("/api/payments/card", body))["token"]

    def authorise_wallet(self) -> str:
        return self._ok(self.post("/api/payments/wallet"))["token"]

    @staticmethod
    def order_body(
        address: Address, email: str, shipping_method: str, payment_token: str
    ) -> dict[str, str]:
        """The JSON body POST /api/orders expects."""
        return {
            "email": email,
            **address.as_form(),
            "shipping_method": shipping_method,
            "payment_token": payment_token,
        }

    def place_order(
        self,
        address: Address,
        email: str,
        shipping_method: str = "standard",
        card: Card = CARD_VALID,
    ) -> dict[str, Any]:
        """Pay by card and turn the current cart into an order. Returns the order."""
        body = self.order_body(address, email, shipping_method, self.authorise_card(card))
        return self._ok(self.post("/api/orders", body))["order"]

    def orders(self) -> list[dict[str, Any]]:
        return self._ok(self.get("/api/orders"))["items"]

    def order(self, order_id: str) -> dict[str, Any]:
        return self._ok(self.get(f"/api/orders/{order_id}"))["order"]

    def cancel_order(self, order_id: str) -> dict[str, Any]:
        return self._ok(self.post(f"/api/orders/{order_id}/cancel"))["order"]

    # ---- test hooks: only exist in test environments --------------------------

    def reset(self) -> None:
        """Return the whole store to its seed data. Signs everybody out."""
        self._ok(self.post("/api/test/reset"))

    def set_stock(self, product_id: int, stock: int) -> dict[str, Any]:
        return self._ok(self.put(f"/api/test/products/{product_id}/stock", {"stock": stock}))

    def order_event(self, order_id: str, event: str) -> dict[str, Any]:
        """Play the warehouse: ``pack``, ``ship``, ``deliver``, ``cancel`` or ``return``."""
        return self._ok(self.post(f"/api/test/orders/{order_id}/events", {"event": event}))["order"]
