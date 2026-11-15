"""The site header: navigation links and the cart badge."""

from __future__ import annotations

from playwright.sync_api import Locator, Page


class Header:
    def __init__(self, page: Page) -> None:
        self.page = page
        # Scoping every locator to the <nav aria-label="Main"> landmark means a
        # link with the same text elsewhere on the page can never be picked up.
        self.nav: Locator = page.get_by_role("navigation", name="Main")
        self.shop_link = self.nav.get_by_role("link", name="Shop", exact=True)
        self.sign_in_link = self.nav.get_by_role("link", name="Sign in")
        self.register_link = self.nav.get_by_role("link", name="Create account")
        self.account_link = self.nav.get_by_role("link", name="Account", exact=True)
        self.sign_out_button = self.nav.get_by_role("button", name="Sign out")
        self.cart_link = page.get_by_test_id("cart-link")
        self.cart_count = page.get_by_test_id("cart-count")
        #: Only visible on narrow screens, where it reveals the navigation.
        self.menu_button = page.get_by_role("button", name="Menu")

    def open_cart(self) -> None:
        self.cart_link.click()

    def open_category(self, category: str) -> None:
        """Hover over "Shop" to reveal the category menu, then pick a category."""
        self.shop_link.hover()
        self.nav.get_by_role("link", name=category, exact=True).click()

    def sign_out(self) -> None:
        self.sign_out_button.click()
