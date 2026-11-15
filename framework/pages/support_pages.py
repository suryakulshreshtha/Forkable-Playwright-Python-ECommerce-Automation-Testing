"""The support form and the pickup-points page."""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import FilePayload, Locator, Page

from .base_page import BasePage


class SupportPage(BasePage):
    path = "/support"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.form = page.get_by_test_id("support-form")
        self.name_input = self.form.get_by_label("Your name")
        self.email_input = self.form.get_by_label("Email address")
        self.topic_select = self.form.get_by_label("Topic")
        self.order_number_input = self.form.get_by_label("Order number (optional)")
        self.message_input = self.form.get_by_label("How can we help?")
        self.attachment_input = self.form.get_by_label("Attachment (optional)")
        self.submit_button = self.form.get_by_role("button", name="Send message")
        self.error = page.get_by_test_id("support-error")
        self.confirmation = page.get_by_test_id("ticket-confirmation")
        self.ticket_id = page.get_by_test_id("ticket-id")
        self.ticket_attachment = page.get_by_test_id("ticket-attachment")

    def field_error(self, field_name: str) -> Locator:
        return self.page.get_by_test_id(f"{field_name}-error")

    def send(
        self,
        name: str,
        email: str,
        topic: str,
        message: str,
        attachment: str | Path | FilePayload | None = None,
    ) -> None:
        """Fill in and submit the form.

        ``attachment`` may be a path to a file on disk, or an in-memory file:
        ``{"name": "note.pdf", "mimeType": "application/pdf", "buffer": b"..."}``.
        """
        self.name_input.fill(name)
        self.email_input.fill(email)
        if topic:
            self.topic_select.select_option(label=topic)
        self.message_input.fill(message)
        if attachment is not None:
            self.attachment_input.set_input_files(attachment)
        self.submit_button.click()


class StoresPage(BasePage):
    path = "/stores"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.find_nearest_button = page.get_by_role("button", name="Find my nearest pickup point")
        self.nearest = page.get_by_test_id("nearest-store")
        self.stores = page.get_by_test_id("store")
