"""The cart page."""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect

from framework.components import OrderSummary

from .base_page import BasePage


class CartLine:
    """One row of the cart table: a component rooted at its ``<tr>``."""

    def __init__(self, root: Locator) -> None:
        self.root = root
        self.name = root.get_by_role("rowheader")
        self.unit_price = root.get_by_test_id("unit-price")
        self.quantity_input = root.get_by_test_id("line-quantity")
        self.increase_button = root.get_by_role("button", name="Increase quantity")
        self.decrease_button = root.get_by_role("button", name="Decrease quantity")
        self.remove_button = root.get_by_role("button", name="Remove")
        self.line_total = root.get_by_test_id("line-total")


class CartPage(BasePage):
    path = "/cart"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.root = page.get_by_test_id("cart")
        self.loading = page.get_by_test_id("cart-loading")
        self.empty_state = page.get_by_test_id("cart-empty")
        self.content = page.get_by_test_id("cart-content")
        self.lines = page.get_by_test_id("cart-line")
        self.error = page.get_by_test_id("cart-error")
        self.empty_cart_button = page.get_by_role("button", name="Empty cart")
        self.promo_input = page.get_by_label("Promo code")
        self.apply_promo_button = page.get_by_role("button", name="Apply")
        self.promo_message = page.get_by_test_id("promo-message")
        self.remove_promo_button = page.get_by_role("button", name="Remove promo code")
        self.summary = OrderSummary(page.get_by_test_id("order-summary"), self.root)
        self.free_shipping_note = page.get_by_test_id("free-shipping-note")
        self.checkout_link = page.get_by_role("link", name="Proceed to checkout")
        self.continue_shopping_link = page.get_by_role("link", name="Continue shopping")

    def wait_until_loaded(self) -> None:
        """Wait until the cart has been fetched (or changed) and redrawn.

        The page keeps ``aria-busy="true"`` on the cart from the instant a
        change starts until the new totals are on screen. Because the page
        sets it synchronously inside its click/change handlers, it is already
        "true" by the time Playwright's ``click()`` returns, so waiting for
        "false" can never catch the *previous* state by mistake.
        """
        expect(self.root).to_have_attribute("aria-busy", "false")

    def line(self, product_name: str) -> CartLine:
        """The row for the product with this name."""
        return CartLine(self.lines.filter(has=self.page.get_by_role("link", name=product_name)))

    def set_quantity(self, product_name: str, quantity: int | str) -> None:
        """Type a new quantity. The page saves it when the field loses focus."""
        field = self.line(product_name).quantity_input
        field.fill(str(quantity))
        field.press("Tab")
        self.wait_until_loaded()

    def increase(self, product_name: str) -> None:
        self.line(product_name).increase_button.click()
        self.wait_until_loaded()

    def decrease(self, product_name: str) -> None:
        self.line(product_name).decrease_button.click()
        self.wait_until_loaded()

    def remove(self, product_name: str) -> None:
        self.line(product_name).remove_button.click()
        self.wait_until_loaded()

    def apply_promo(self, code: str) -> None:
        self.promo_input.fill(code)
        self.apply_promo_button.click()
        self.wait_until_loaded()

    def remove_promo(self) -> None:
        self.remove_promo_button.click()
        self.wait_until_loaded()

    def empty_cart(self, confirm: bool = True) -> None:
        """Click "Empty cart" and answer the browser's confirmation dialog.

        Playwright dismisses dialogs automatically unless a handler is
        registered *before* the click that opens them.
        """
        self.page.once("dialog", lambda dialog: dialog.accept() if confirm else dialog.dismiss())
        self.empty_cart_button.click()
        self.wait_until_loaded()

    def proceed_to_checkout(self) -> None:
        self.checkout_link.click()
