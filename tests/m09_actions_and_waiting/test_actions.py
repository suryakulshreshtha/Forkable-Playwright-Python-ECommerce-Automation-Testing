"""Module 09, part 1: actions. Doing what a shopper does.

Lesson: course/03-playwright-core/09-actions-auto-waiting-assertions.md

Before every action Playwright runs *actionability checks*: the element must
be attached, visible, stable (not moving), able to receive the click (nothing
on top of it) and enabled. It retries those checks until they pass or the
timeout expires. That is why none of these tests contains a sleep.
"""

import re

import pytest
from playwright.sync_api import Page, expect
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from framework.data import PRODUCTS


def test_fill_replaces_the_whole_value(page: Page):
    page.goto("/login")
    email = page.get_by_label("Email address")
    email.fill("first@example.com")
    email.fill("second@example.com")  # no need to clear first
    expect(email).to_have_value("second@example.com")
    email.clear()
    expect(email).to_be_empty()


def test_press_sequentially_types_one_key_at_a_time(page: Page):
    """fill() sets the value in one go. A few widgets only react to real
    keystrokes; the catalogue's search-as-you-type box is one of them, and it
    waits 300 ms after the last key before searching (a "debounce")."""
    page.goto("/products")
    cards = page.get_by_test_id("product-card")
    expect(cards).to_have_count(6)

    page.get_by_label("Search products").press_sequentially("mug", delay=50)

    # No Enter was pressed. The page searches by itself; expect() waits for it.
    expect(cards).to_have_count(1)
    expect(cards.get_by_test_id("product-name")).to_have_text(PRODUCTS.MUG.name)


def test_press_sends_a_single_key(page: Page):
    page.goto("/products")
    search = page.get_by_label("Search products")
    search.fill("jacket")
    search.press("Enter")
    expect(page.get_by_test_id("result-count")).to_have_text("1 product")
    expect(page).to_have_url(re.compile(r"\?q=jacket$"))


def test_select_option_by_value_and_by_label(page: Page):
    page.goto("/products")
    sort = page.get_by_label("Sort by")

    sort.select_option("price-asc")  # by the option's value attribute
    expect(sort).to_have_value("price-asc")

    sort.select_option(label="Top rated")  # by the text the shopper sees
    expect(sort).to_have_value("rating")
    expect(page.get_by_test_id("product-name").first).to_have_text(PRODUCTS.BOOK.name)


def test_check_uncheck_and_set_checked(page: Page):
    page.goto("/products")
    in_stock = page.get_by_label("In stock only")
    count = page.get_by_test_id("result-count")

    in_stock.check()  # does nothing if it is already checked
    expect(in_stock).to_be_checked()
    expect(count).to_have_text("13 products")  # the sold-out webcam is gone

    in_stock.uncheck()
    expect(in_stock).not_to_be_checked()
    expect(count).to_have_text("14 products")

    in_stock.set_checked(True)  # handy when the wanted state is in a variable
    expect(in_stock).to_be_checked()


def test_radio_buttons(page: Page, shop_api):
    shop_api.add_to_cart(PRODUCTS.MUG.id)
    page.goto("/checkout")
    methods = page.get_by_role("group", name="Delivery method")

    expect(methods.get_by_role("radio", name="Standard delivery")).to_be_checked()
    methods.get_by_role("radio", name="Express delivery").check()

    expect(methods.get_by_role("radio", name="Standard delivery")).not_to_be_checked()
    expect(page.get_by_test_id("order-summary").get_by_test_id("shipping")).to_have_text("$14.99")


def test_hover_reveals_a_menu(page: Page):
    page.goto("/")
    nav = page.get_by_role("navigation", name="Main")
    apparel = nav.get_by_role("link", name="Apparel")
    expect(apparel).to_be_hidden()  # the category menu is closed

    nav.get_by_role("link", name="Shop", exact=True).hover()
    apparel.click()  # click() waits for the menu item to become visible

    expect(page).to_have_url(re.compile(r"category=Apparel"))
    expect(page.get_by_label("Category")).to_have_value("Apparel")
    expect(page.get_by_test_id("result-count")).to_have_text("3 products")


def test_keyboard_navigation(page: Page):
    """Everything must be reachable without a mouse. Tab moves the focus."""
    page.goto("/")
    page.keyboard.press("Tab")
    expect(page.get_by_role("link", name="Skip to main content")).to_be_focused()

    page.keyboard.press("Enter")  # follow the skip link
    expect(page).to_have_url(re.compile(r"#main$"))


def test_a_number_field_can_be_stepped_with_the_arrow_keys(page: Page):
    page.goto(PRODUCTS.MUG.url)
    quantity = page.get_by_label("Quantity")
    quantity.focus()
    quantity.press("ArrowUp")
    quantity.press("ArrowUp")
    expect(quantity).to_have_value("3")


def test_a_disabled_button_cannot_be_clicked(page: Page):
    page.goto(PRODUCTS.WEBCAM_SOLD_OUT.url)
    button = page.get_by_role("button", name="Out of stock")
    expect(button).to_be_disabled()

    # click() waits for the button to become enabled. It never does, so the
    # click times out instead of "succeeding" on something a shopper cannot use.
    with pytest.raises(PlaywrightTimeoutError):
        button.click(timeout=500)


def test_a_form_that_answers_without_reloading_the_page(page: Page):
    """The newsletter form (FR-NEWS-01) submits in the background and writes
    its answer into the page. Nothing navigates, so there is no page load to
    wait for: assert on the message, and expect() waits for it to appear."""
    page.goto("/")
    email = page.get_by_label("Newsletter email")
    message = page.get_by_test_id("newsletter-message")

    email.fill("not-an-email")
    page.get_by_role("button", name="Subscribe").click()
    expect(message).to_have_text("Enter a valid email address.")
    expect(email).to_have_attribute("aria-invalid", "true")

    email.fill(f"reader-{page.evaluate('crypto.randomUUID()')}@forkmart.test")
    page.get_by_role("button", name="Subscribe").click()
    expect(message).to_have_text("Thanks for subscribing!")
    expect(email).to_be_empty()  # the form resets after success


def test_native_dialogs_are_dismissed_unless_you_say_otherwise(page: Page, shop_api):
    """window.confirm() opens a dialog that lives outside the page.

    Playwright's default is to dismiss dialogs (answer "Cancel"). To accept
    one, register a handler BEFORE the click that opens it.
    """
    shop_api.add_to_cart(PRODUCTS.MUG.id)
    page.goto("/cart")
    lines = page.get_by_test_id("cart-line")
    expect(lines).to_have_count(1)

    page.get_by_role("button", name="Empty cart").click()  # dismissed: nothing happens
    expect(lines).to_have_count(1)

    seen = []

    def accept(dialog):
        seen.append((dialog.type, dialog.message))
        dialog.accept()

    page.once("dialog", accept)  # once = for the next dialog only
    page.get_by_role("button", name="Empty cart").click()

    expect(page.get_by_test_id("cart-empty")).to_be_visible()
    assert seen == [("confirm", "Remove every item from your cart?")]


def test_an_overlay_that_may_appear_at_any_moment(page: Page):
    """Pop-ups ("10% off!", cookie walls, surveys) cover the page at times the
    test cannot predict. add_locator_handler() registers a clean-up routine
    that Playwright runs whenever the overlay is in the way of an action."""
    page.goto("/?promo=1")
    modal = page.get_by_role("dialog", name="10% off your first order")
    expect(modal).to_be_visible()  # it pops up 0.6 s after the page loads

    closed = []

    def close_modal():
        modal.get_by_role("button", name="No thanks").click()
        closed.append(True)

    page.add_locator_handler(modal, close_modal)

    # The modal covers this link. Playwright notices, runs the handler, then clicks.
    page.get_by_role("link", name="Browse all products").click()

    expect(page).to_have_url(re.compile(r"/products$"))
    assert closed == [True]
