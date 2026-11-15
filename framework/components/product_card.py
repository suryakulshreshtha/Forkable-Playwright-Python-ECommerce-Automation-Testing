"""One product tile, as shown on the home page and in the catalogue grid."""

from __future__ import annotations

from playwright.sync_api import Locator


class ProductCard:
    """Wraps the ``<li data-testid="product-card">`` of a single product.

    Every locator below is *relative to that one tile*. That is the whole
    trick: ``card.add_button`` cannot accidentally click the button of the
    neighbouring product, however many tiles are on the page.
    """

    def __init__(self, root: Locator) -> None:
        self.root = root
        self.name = root.get_by_test_id("product-name")
        self.price = root.get_by_test_id("product-price")
        self.category = root.get_by_test_id("product-category")
        self.stock_label = root.get_by_test_id("stock-label")
        self.link = root.get_by_role("link")
        self.add_button = root.get_by_role("button", name="Add")

    def add_to_cart(self) -> None:
        """Click "Add to cart" and wait until the store has confirmed it.

        Waiting for the response matters. Without it, a test that clicks and
        immediately navigates away can cancel the request in flight, and the
        item silently never reaches the cart.
        """
        page = self.root.page
        with page.expect_response(
            lambda r: r.url.endswith("/api/cart/items") and r.request.method == "POST"
        ):
            self.add_button.click()

    def open(self) -> None:
        self.link.click()
