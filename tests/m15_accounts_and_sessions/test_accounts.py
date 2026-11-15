"""Module 15: registration, signing in, sessions.

Lesson: course/05-ecommerce-flows/15-authentication-and-sessions.md

Requirements covered: FR-AUTH-01 to FR-AUTH-08 (docs/store-requirements.md).

Authentication is tested thoroughly ONCE, here, through the real forms.
Every other test in the suite that needs a signed-in shopper gets one through
the API (the ``signed_in_page`` fixture) and never touches the login page.
"""

import json
import re

import pytest
from playwright.sync_api import Page, expect

from framework.api import ForkMartApi
from framework.data import PRODUCTS, new_address, new_shopper
from framework.pages import AccountPage, HomePage, LoginPage, RegisterPage
from framework.settings import settings

# --------------------------------------------------------------------------
# Signing in (FR-AUTH-04, FR-AUTH-05)
# --------------------------------------------------------------------------


@pytest.mark.smoke
def test_sign_in_with_valid_credentials(page: Page):
    login = LoginPage(page).open()
    login.sign_in(settings.demo_email, settings.demo_password)

    account = AccountPage(page)
    expect(page).to_have_url(re.compile(r"/account$"))
    expect(account.greeting).to_have_text("Signed in as Demo Shopper (demo@forkmart.test)")
    # The header changes to offer what a signed-in shopper needs.
    expect(account.header.account_link).to_be_visible()
    expect(account.header.sign_out_button).to_be_visible()
    expect(account.header.sign_in_link).to_be_hidden()


@pytest.mark.parametrize(
    ("email", "password"),
    [
        pytest.param("demo@forkmart.test", "WrongPassword1", id="wrong-password"),
        pytest.param("nobody@forkmart.test", "Demo1234!", id="unknown-email"),
        pytest.param("demo@forkmart.test", "", id="empty-password"),
        pytest.param("", "Demo1234!", id="empty-email"),
        pytest.param("demo@forkmart.test", "demo1234!", id="password-wrong-case"),
        pytest.param("demo@forkmart.test", " Demo1234!", id="password-with-leading-space"),
    ],
)
def test_sign_in_is_refused_with_one_deliberately_vague_message(page: Page, email, password):
    """The message never reveals WHICH part was wrong.

    "No account with that email" would let anybody discover who shops here
    (an attack called user enumeration), so every failure reads the same.
    """
    login = LoginPage(page).open()
    login.sign_in(email, password)

    expect(login.error).to_have_text("Invalid email or password.")
    expect(page).to_have_url(re.compile(r"/login$"))
    expect(login.email_input).to_have_value(email)  # kept, to save retyping
    expect(login.password_input).to_be_empty()  # never echoed back
    expect(login.header.sign_in_link).to_be_visible()  # still a guest


@pytest.mark.parametrize(
    "typed", ["DEMO@FORKMART.TEST", "  demo@forkmart.test  ", "Demo@ForkMart.Test"]
)
def test_the_email_is_not_case_sensitive(page: Page, typed):
    LoginPage(page).open().sign_in(typed, settings.demo_password)
    expect(AccountPage(page).greeting).to_contain_text("Demo Shopper")


def test_the_password_field_hides_what_is_typed(page: Page):
    login = LoginPage(page).open()
    expect(login.password_input).to_have_attribute("type", "password")
    expect(login.password_input).to_have_attribute("autocomplete", "current-password")


# --------------------------------------------------------------------------
# Signing out and protected pages (FR-AUTH-06, FR-AUTH-07)
# --------------------------------------------------------------------------


def test_sign_out(signed_in_page: Page):
    home = HomePage(signed_in_page).open()
    home.header.sign_out()

    expect(home.flash_message).to_have_text("You have been signed out.")
    expect(home.header.sign_in_link).to_be_visible()
    # And the session really is gone: the account page is closed again.
    signed_in_page.goto("/account")
    expect(signed_in_page).to_have_url(re.compile(r"/login\?next="))


def test_a_guest_is_sent_to_sign_in_and_then_back_to_where_they_were_going(
    page: Page, registered_shopper
):
    page.goto("/account")
    expect(page).to_have_url(re.compile(r"/login\?next=(/|%2F)account$"))

    LoginPage(page).sign_in(registered_shopper.email, registered_shopper.password)

    expect(page).to_have_url(re.compile(r"/account$"))


@pytest.mark.parametrize(
    "malicious_target",
    ["https://evil.example/steal", "//evil.example/steal", "javascript:alert(1)"],
)
def test_the_next_parameter_cannot_send_shoppers_to_another_site(
    page: Page, registered_shopper, malicious_target
):
    """An "open redirect" lets an attacker craft a link to OUR login page that
    lands the victim on THEIR site afterwards. Only local paths are followed."""
    page.goto(f"/login?next={malicious_target}")
    LoginPage(page).sign_in(registered_shopper.email, registered_shopper.password)
    expect(page).to_have_url(re.compile(r"^http://[^/]+/account$"))


def test_the_session_cookie_is_protected(signed_in_page: Page):
    """Security attributes are part of the requirements (FR-AUTH-08)."""
    cookies = {cookie["name"]: cookie for cookie in signed_in_page.context.cookies()}
    session = cookies["forkmart_session"]
    assert session["httpOnly"] is True  # page scripts cannot read it
    assert session["sameSite"] == "Lax"  # not sent on cross-site POSTs
    assert "Demo1234" not in json.dumps(cookies)  # no credentials in any cookie


# --------------------------------------------------------------------------
# Registration (FR-AUTH-01 to FR-AUTH-03)
# --------------------------------------------------------------------------


def test_register_a_new_account(page: Page, shopper):
    register = RegisterPage(page).open()
    register.register(shopper)

    account = AccountPage(page)
    expect(page).to_have_url(re.compile(r"/account$"))
    expect(account.flash_message).to_have_text(f"Welcome to ForkMart, {shopper.name}!")
    expect(account.greeting).to_contain_text(shopper.email)
    expect(account.no_orders).to_be_visible()


def test_a_new_account_can_sign_in_again_later(page: Page, shopper):
    RegisterPage(page).open().register(shopper)
    HomePage(page).header.sign_out()

    LoginPage(page).open().sign_in(shopper.email, shopper.password)

    expect(AccountPage(page).greeting).to_contain_text(shopper.name)


@pytest.mark.parametrize(
    ("password", "message"),
    [
        pytest.param("abc12", "Password must be at least 8 characters.", id="too-short"),
        pytest.param("abcdefgh", "Password must contain a digit.", id="no-digit"),
        pytest.param("12345678", "Password must contain a letter.", id="no-letter"),
        pytest.param(
            "",
            "Password must be at least 8 characters. Password must contain a letter. "
            "Password must contain a digit.",
            id="empty-reports-every-rule",
        ),
    ],
)
def test_weak_passwords_are_refused(page: Page, password, message):
    register = RegisterPage(page).open()
    register.register(new_shopper(password=password))
    expect(register.error).to_have_text(message)
    expect(page).to_have_url(re.compile(r"/register$"))


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        pytest.param({"email": "not-an-email"}, "Enter a valid email address.", id="bad-email"),
        pytest.param({"email": ""}, "Enter a valid email address.", id="no-email"),
        pytest.param({"name": "A"}, "Enter your name.", id="name-too-short"),
    ],
)
def test_registration_validation(page: Page, overrides, message):
    register = RegisterPage(page).open()
    register.register(new_shopper(**overrides))
    expect(register.error).to_have_text(message)


def test_the_two_passwords_must_match(page: Page, shopper):
    register = RegisterPage(page).open()
    register.register(shopper, confirm_password=shopper.password + "x")
    expect(register.error).to_have_text("Passwords do not match.")


def test_an_email_can_only_be_registered_once(page: Page, registered_shopper):
    register = RegisterPage(page).open()
    register.register(new_shopper(email=registered_shopper.email.upper()))
    expect(register.error).to_have_text("An account with this email already exists.")


def test_after_an_error_the_form_keeps_what_was_typed_except_passwords(page: Page):
    shopper = new_shopper(password="weak")
    register = RegisterPage(page).open()
    register.register(shopper)

    expect(register.name_input).to_have_value(shopper.name)
    expect(register.email_input).to_have_value(shopper.email)
    expect(register.password_input).to_be_empty()
    expect(register.confirm_input).to_be_empty()


# --------------------------------------------------------------------------
# Reusing a signed-in session with storage_state
# --------------------------------------------------------------------------


def test_storage_state_starts_a_context_already_signed_in(new_context, demo_storage_state):
    """No login form, no API call: the context is created with saved cookies."""
    page = new_context(storage_state=demo_storage_state).new_page()

    account = AccountPage(page).open()

    expect(account.greeting).to_contain_text("Demo Shopper")


def test_the_saved_state_is_a_plain_json_file(demo_storage_state):
    state = json.loads(demo_storage_state.read_text(encoding="utf-8"))
    assert set(state) >= {"cookies", "origins"}
    assert [cookie["name"] for cookie in state["cookies"]] == ["forkmart_session"]
    # It is as good as a password: this is why playwright/.auth/ is in .gitignore.


def test_a_fresh_context_without_the_state_is_a_guest(page: Page, demo_storage_state):
    page.goto("/account")
    expect(page).to_have_url(re.compile(r"/login\?next="))


# --------------------------------------------------------------------------
# Order history belongs to its owner
# --------------------------------------------------------------------------


def test_order_history_lists_only_my_orders(signed_in_page: Page, shopper, new_context):
    ForkMartApi(signed_in_page.request).add_to_cart(PRODUCTS.NOTEBOOK.id)
    mine = ForkMartApi(signed_in_page.request).place_order(new_address("US"), shopper.email)

    # Somebody else signs up and orders too.
    other = new_context().new_page()
    other_api = ForkMartApi(other.request)
    other_shopper = new_shopper()
    other_api.register(other_shopper)
    other_api.add_to_cart(PRODUCTS.MUG.id)
    theirs = other_api.place_order(new_address("GB"), other_shopper.email)

    account = AccountPage(signed_in_page).open()
    expect(account.order_rows).to_have_count(1)
    expect(account.order_rows).to_contain_text(mine["id"])
    expect(account.order_rows).not_to_contain_text(theirs["id"])
