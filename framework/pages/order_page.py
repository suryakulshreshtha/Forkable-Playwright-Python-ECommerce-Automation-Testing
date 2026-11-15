"""The order confirmation / order detail page."""

from __future__ import annotations

from playwright.sync_api import Download, Page

from framework.components import OrderSummary

from .base_page import BasePage


class OrderPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.order_id = page.get_by_test_id("order-id")
        self.status = page.get_by_test_id("order-status")
        self.confirmation = page.get_by_test_id("order-confirmation")
        self.placed_on = page.get_by_test_id("order-date")
        self.lines = page.get_by_test_id("order-line")
        self.summary = OrderSummary(page.get_by_test_id("order-summary"))
        self.delivery_address = page.get_by_test_id("delivery-address")
        self.delivery_method = page.get_by_test_id("delivery-method")
        self.payment_method = page.get_by_test_id("payment-method")
        self.invoice_link = page.get_by_role("link", name="Download invoice")
        self.cancel_button = page.get_by_role("button", name="Cancel order")
        self.error = page.get_by_test_id("order-error")

    def open_order(self, order_id: str) -> OrderPage:
        self.page.goto(f"/orders/{order_id}")
        return self

    def download_invoice(self) -> Download:
        """Click "Download invoice" and return Playwright's Download object."""
        with self.page.expect_download() as download_info:
            self.invoice_link.click()
        return download_info.value

    def cancel(self, confirm: bool = True) -> None:
        """Click "Cancel order" and answer the confirmation dialog."""
        self.page.once("dialog", lambda dialog: dialog.accept() if confirm else dialog.dismiss())
        self.cancel_button.click()
