"""A product detail page."""

from __future__ import annotations

from typing import Self

from playwright.sync_api import Page, Response

from framework.data import Product

from .base_page import BasePage


class ProductPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.detail = page.get_by_test_id("product-detail")
        self.image = self.detail.get_by_role("img").first
        self.price = page.get_by_test_id("product-price")
        self.stock_label = page.get_by_test_id("stock-label")
        self.description = page.get_by_test_id("product-description")
        self.breadcrumb = page.get_by_role("navigation", name="Breadcrumb")
        self.quantity_input = page.get_by_label("Quantity")
        self.add_to_cart_button = page.get_by_role("button", name="Add to cart")
        self.out_of_stock_button = page.get_by_role("button", name="Out of stock")
        self.quantity_error = page.get_by_test_id("quantity-error")
        self.wishlist_button = page.get_by_test_id("wishlist-toggle")
        # Reviews arrive a moment after the page (they come from a slower service).
        self.reviews_section = page.get_by_test_id("reviews")
        self.reviews_loading = page.get_by_test_id("reviews-loading")
        self.reviews = page.get_by_test_id("review")
        self.reviews_summary = page.get_by_test_id("reviews-summary")
        self.reviews_empty = page.get_by_test_id("reviews-empty")
        self.reviews_error = page.get_by_test_id("reviews-error")
        self.reviews_retry_button = page.get_by_role("button", name="Try again")

    def open_product(self, product: Product) -> Self:
        self.page.goto(product.url)
        return self

    def add_to_cart(self, quantity: int = 1) -> Response:
        """Set the quantity, click "Add to cart" and wait for the store's answer.

        Returns the API response so a test can check the status if it wants to.
        Use :meth:`try_to_add` when the quantity is expected to be rejected by
        the page before any request is sent.
        """
        self.quantity_input.fill(str(quantity))
        with self.page.expect_response(
            lambda r: r.url.endswith("/api/cart/items") and r.request.method == "POST"
        ) as response_info:
            self.add_to_cart_button.click()
        return response_info.value

    def try_to_add(self, quantity: str) -> None:
        """Type any text as the quantity and submit, without waiting for a request."""
        self.quantity_input.fill(quantity)
        self.add_to_cart_button.click()
