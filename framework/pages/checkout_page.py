"""The checkout page: contact, address, delivery, payment, place order."""

from __future__ import annotations

from playwright.sync_api import Locator, Page

from framework.components import OrderSummary
from framework.data import CARD_VALID, Address, Card

from .base_page import BasePage
from .order_page import OrderPage


class CheckoutPage(BasePage):
    path = "/checkout"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.form = page.get_by_test_id("checkout-form")
        # The footer also has an email field ("Newsletter email"), so every
        # field here is located *inside the checkout form*.
        self.email_input = self.form.get_by_label("Email address")
        self.full_name_input = self.form.get_by_label("Full name")
        self.address_input = self.form.get_by_label("Street address")
        self.city_input = self.form.get_by_label("Town or city")
        self.postcode_input = self.form.get_by_label("Postcode")
        self.country_select = self.form.get_by_label("Country")
        self.delivery_methods = page.get_by_role("group", name="Delivery method")
        self.payment_status = page.get_by_test_id("payment-status")
        self.wallet_button = page.get_by_role("button", name="Pay with ForkPay")
        self.place_order_button = page.get_by_role("button", name="Place order")
        self.error = page.get_by_test_id("checkout-error")
        self.summary = OrderSummary(page.get_by_test_id("order-summary"))
        self.summary_lines = page.get_by_test_id("summary-line")

        # The card fields live in another document, embedded with <iframe>.
        # A FrameLocator is the doorway into it; locators created from it
        # search inside the frame and wait for the frame to load.
        self.card_frame = page.frame_locator("iframe[title='Secure card payment']")
        self.card_number_input = self.card_frame.get_by_label("Card number")
        self.card_expiry_input = self.card_frame.get_by_label("Expiry date")
        self.card_cvc_input = self.card_frame.get_by_label("Security code")
        self.card_name_input = self.card_frame.get_by_label("Name on card")
        self.authorise_card_button = self.card_frame.get_by_role("button", name="Authorise card")
        self.card_error = self.card_frame.get_by_test_id("card-error")
        self.card_status = self.card_frame.get_by_test_id("card-status")

    def field_error(self, field_name: str) -> Locator:
        """The validation message under a field, e.g. ``field_error("postcode")``."""
        return self.page.get_by_test_id(f"{field_name}-error")

    # ---- filling the form -------------------------------------------------------

    def fill_contact(self, email: str) -> None:
        self.email_input.fill(email)

    def fill_address(self, address: Address) -> None:
        self.full_name_input.fill(address.full_name)
        self.address_input.fill(address.address_line1)
        self.city_input.fill(address.city)
        self.postcode_input.fill(address.postcode)
        self.choose_country(address.country)

    def choose_country(self, country_code: str) -> None:
        """Select a country by its ISO code and wait for tax to be recalculated."""
        self.country_select.select_option(country_code)
        self.summary.wait_until_priced()

    def choose_delivery(self, label: str) -> None:
        """Pick a delivery method by (part of) its label: "Standard", "Express", "Collect"."""
        self.delivery_methods.get_by_role("radio", name=label).check()
        self.summary.wait_until_priced()

    # ---- paying -----------------------------------------------------------------

    def fill_card(self, card: Card = CARD_VALID) -> None:
        self.card_number_input.fill(card.number)
        self.card_expiry_input.fill(card.expiry)
        self.card_cvc_input.fill(card.cvc)
        self.card_name_input.fill(card.name)

    def submit_card(self) -> None:
        """Click "Authorise card" and wait for the payment provider's answer."""
        with self.page.expect_response("**/api/payments/card"):
            self.authorise_card_button.click()

    def pay_by_card(self, card: Card = CARD_VALID) -> None:
        self.fill_card(card)
        self.submit_card()

    def pay_with_wallet(self, approve: bool = True) -> None:
        """Pay with ForkPay, which opens in a pop-up window.

        ``expect_popup`` must wrap the click that opens the window: it starts
        listening first, so the new page cannot be missed.
        """
        with self.page.expect_popup() as popup_info:
            self.wallet_button.click()
        popup = popup_info.value
        button = "Approve payment" if approve else "Cancel"
        # The pop-up closes itself; wait for that so the token has been handed over.
        with popup.expect_event("close"):
            popup.get_by_role("button", name=button).click()

    # ---- finishing ----------------------------------------------------------------

    def place_order(self) -> OrderPage:
        """Click "Place order" and wait to land on the confirmation page."""
        self.place_order_button.click()
        self.page.wait_for_url("**/orders/FM-*")
        return OrderPage(self.page)

    def checkout_as(self, email: str, address: Address, card: Card = CARD_VALID) -> OrderPage:
        """The whole happy path in one call, for tests that are about something else."""
        self.fill_contact(email)
        self.fill_address(address)
        self.pay_by_card(card)
        return self.place_order()
