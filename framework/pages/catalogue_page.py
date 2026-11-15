"""The catalogue: search, filter, sort and page through all products."""

from __future__ import annotations

from decimal import Decimal

from playwright.sync_api import Page, expect

from framework.components import ProductCard
from framework.utils.money import parse_money

from .base_page import BasePage


class CataloguePage(BasePage):
    path = "/products"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.filters = page.get_by_role("search", name="Product filters")
        self.search_box = page.get_by_label("Search products")
        self.category_select = page.get_by_label("Category")
        self.sort_select = page.get_by_label("Sort by")
        self.in_stock_checkbox = page.get_by_label("In stock only")
        self.clear_button = page.get_by_role("button", name="Clear filters")
        self.grid = page.get_by_test_id("product-grid")
        self.cards = self.grid.get_by_test_id("product-card")
        self.result_count = page.get_by_test_id("result-count")
        self.no_results = page.get_by_test_id("no-results")
        self.error = page.get_by_test_id("catalogue-error")
        self.pagination = page.get_by_role("navigation", name="Pagination")
        self.previous_button = self.pagination.get_by_role("button", name="Previous")
        self.next_button = self.pagination.get_by_role("button", name="Next")
        self.page_status = page.get_by_test_id("page-status")

    # ---- waiting ---------------------------------------------------------------

    def wait_until_loaded(self) -> None:
        """Wait until the grid has finished (re)drawing.

        The page sets ``aria-busy="true"`` on the grid while it fetches and
        ``"false"`` when the new tiles are in place. Waiting on that state is
        both reliable and meaningful, unlike sleeping for "long enough".
        """
        expect(self.grid).to_have_attribute("aria-busy", "false")

    # ---- actions ---------------------------------------------------------------

    def search(self, text: str) -> None:
        """Type a search term and press Enter.

        Typing alone would also search, but only after a 300 ms pause (the
        page "debounces" keystrokes). Enter searches immediately, so the
        busy flag is already set by the time ``press`` returns.
        """
        self.search_box.fill(text)
        self.search_box.press("Enter")
        self.wait_until_loaded()

    def filter_by_category(self, category: str) -> None:
        self.category_select.select_option(label=category)
        self.wait_until_loaded()

    def sort_by(self, label: str) -> None:
        """Choose a sort order by its visible label, e.g. "Price: low to high"."""
        self.sort_select.select_option(label=label)
        self.wait_until_loaded()

    def show_in_stock_only(self, enabled: bool = True) -> None:
        self.in_stock_checkbox.set_checked(enabled)
        self.wait_until_loaded()

    def clear_filters(self) -> None:
        self.clear_button.click()
        self.wait_until_loaded()

    def go_to_next_page(self) -> None:
        self.next_button.click()
        self.wait_until_loaded()

    def go_to_previous_page(self) -> None:
        self.previous_button.click()
        self.wait_until_loaded()

    # ---- reading ---------------------------------------------------------------

    def card(self, name: str) -> ProductCard:
        """The tile of the product with this name."""
        return ProductCard(self.cards.filter(has_text=name))

    def product_names(self) -> list[str]:
        """Names of the products currently shown, in display order."""
        self.wait_until_loaded()
        return self.cards.get_by_test_id("product-name").all_inner_texts()

    def prices(self) -> list[Decimal]:
        """Prices of the products currently shown, in display order."""
        self.wait_until_loaded()
        return [
            parse_money(text)
            for text in self.cards.get_by_test_id("product-price").all_inner_texts()
        ]
