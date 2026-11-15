"""Sign in, register and the account page."""

from __future__ import annotations

from playwright.sync_api import Page

from framework.data import Shopper

from .base_page import BasePage


class LoginPage(BasePage):
    path = "/login"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.form = page.get_by_test_id("login-form")
        self.email_input = self.form.get_by_label("Email address")
        self.password_input = self.form.get_by_label("Password")
        self.submit_button = self.form.get_by_role("button", name="Sign in")
        self.error = page.get_by_test_id("login-error")
        self.register_link = page.get_by_role("link", name="Register here")

    def sign_in(self, email: str, password: str) -> None:
        self.email_input.fill(email)
        self.password_input.fill(password)
        self.submit_button.click()


class RegisterPage(BasePage):
    path = "/register"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.form = page.get_by_test_id("register-form")
        self.name_input = self.form.get_by_label("Full name")
        self.email_input = self.form.get_by_label("Email address")
        # "Password" is also part of the label "Confirm password". exact=True
        # asks for the whole label, so only the first field matches.
        self.password_input = self.form.get_by_label("Password", exact=True)
        self.confirm_input = self.form.get_by_label("Confirm password")
        self.submit_button = self.form.get_by_role("button", name="Create account")
        self.error = page.get_by_test_id("register-error")

    def register(self, shopper: Shopper, confirm_password: str | None = None) -> None:
        """Fill in and submit the form. ``confirm_password`` defaults to a matching one."""
        self.name_input.fill(shopper.name)
        self.email_input.fill(shopper.email)
        self.password_input.fill(shopper.password)
        self.confirm_input.fill(shopper.password if confirm_password is None else confirm_password)
        self.submit_button.click()


class AccountPage(BasePage):
    path = "/account"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.greeting = page.get_by_test_id("account-greeting")
        self.order_rows = page.get_by_test_id("order-row")
        self.no_orders = page.get_by_test_id("no-orders")
