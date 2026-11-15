"""Module 18, part 2: emulating devices, places, times and preferences.

Lesson: course/06-advanced-playwright/18-network-mocking-and-emulation.md

Requirements covered: NFR-RESP-01 (narrow screens), NFR-I18N-01 (locale and
time zone), NFR-UX-01 (dark theme), FR-STORE-01 (nearest pickup point),
FR-SUP-01 and FR-SUP-02 (support form and attachments).

A browser context can pretend to be a phone, to be in Berlin, to prefer dark
mode, or to be living next Tuesday. Options are set when the context is
created; this project passes them with a marker:

    @pytest.mark.browser_context_args(locale="de-DE", timezone_id="Europe/Berlin")
"""

import re
from datetime import datetime, timedelta, timezone

import pytest
from playwright.sync_api import Page, Playwright, expect

from framework.api import ForkMartApi
from framework.data import PRODUCTS, new_address
from framework.pages import HomePage, OrderPage, ProductPage, StoresPage, SupportPage

# --------------------------------------------------------------------------
# Screen size and devices
# --------------------------------------------------------------------------


def test_on_a_desktop_the_navigation_is_always_visible(page: Page):
    home = HomePage(page).open()
    expect(home.header.menu_button).to_be_hidden()
    expect(home.header.sign_in_link).to_be_visible()


@pytest.mark.browser_context_args(viewport={"width": 390, "height": 844})
def test_on_a_narrow_screen_the_navigation_collapses_behind_a_menu_button(page: Page):
    home = HomePage(page).open()
    expect(home.header.menu_button).to_be_visible()
    expect(home.header.menu_button).to_have_attribute("aria-expanded", "false")
    expect(home.header.sign_in_link).to_be_hidden()

    home.header.menu_button.click()

    expect(home.header.menu_button).to_have_attribute("aria-expanded", "true")
    expect(home.header.sign_in_link).to_be_visible()


@pytest.mark.browser_context_args(viewport={"width": 390, "height": 844})
def test_a_purchase_can_be_started_on_a_narrow_screen(page: Page):
    product = ProductPage(page).open_product(PRODUCTS.MUG)
    product.add_to_cart(quantity=1)
    expect(product.header.cart_count).to_have_text("1")
    # Nothing may stick out sideways: horizontal scrolling on a phone is a defect.
    overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
    assert overflow <= 0, f"the page is {overflow}px wider than the screen"


@pytest.mark.skip_browser("firefox")  # Firefox does not support the isMobile option
def test_a_full_device_profile(new_context, playwright: Playwright):
    """playwright.devices holds ready-made profiles: viewport, pixel density,
    touch support and user agent of real phones and tablets."""
    pixel = playwright.devices["Pixel 7"]
    page = new_context(**pixel).new_page()

    home = HomePage(page).open()

    assert page.viewport_size == pixel["viewport"]
    assert page.evaluate("navigator.maxTouchPoints") > 0  # it has a touch screen
    assert "Android" in page.evaluate("navigator.userAgent")
    expect(home.header.menu_button).to_be_visible()
    home.header.menu_button.tap()  # tap(), not click(): a finger, not a mouse
    expect(home.header.sign_in_link).to_be_visible()


# --------------------------------------------------------------------------
# Locale and time zone
# --------------------------------------------------------------------------


@pytest.fixture
def order_id(shop_api: ForkMartApi) -> str:
    shop_api.add_to_cart(PRODUCTS.NOTEBOOK.id)
    return shop_api.place_order(new_address("IN"), "tz@example.test")["id"]


def test_dates_follow_the_default_locale_of_the_suite(page: Page, order_id):
    """conftest.py pins every context to en-US and UTC, so this is the same on
    a laptop in Mumbai and a CI server in Virginia."""
    order = OrderPage(page).open_order(order_id)
    # e.g. "November 15, 2026 at 5:03 PM"
    expect(order.placed_on).to_have_text(
        re.compile(r"^[A-Z][a-z]+ \d{1,2}, \d{4}.*\d{1,2}:\d{2}\s?[AP]M$")
    )


@pytest.mark.browser_context_args(locale="de-DE", timezone_id="Europe/Berlin")
def test_a_german_visitor_sees_a_german_date(page: Page, order_id):
    order = OrderPage(page).open_order(order_id)
    # e.g. "15. November 2026 um 18:03": day first, a full stop, 24-hour clock
    expect(order.placed_on).to_have_text(re.compile(r"^\d{1,2}\. \S+ \d{4}.*\b\d{2}:\d{2}$"))


@pytest.mark.browser_context_args(locale="en-GB", timezone_id="Asia/Kolkata")
def test_the_order_time_is_shown_in_the_visitors_time_zone(page: Page, order_id):
    order = OrderPage(page).open_order(order_id)

    # The page carries the exact UTC instant in a machine-readable attribute...
    placed_utc = datetime.fromisoformat(order.placed_on.get_attribute("datetime"))
    assert placed_utc.utcoffset() == timedelta(0)
    # ...and India is UTC+05:30 all year round (no daylight saving time).
    india = placed_utc.astimezone(timezone(timedelta(hours=5, minutes=30)))

    expect(order.placed_on).to_contain_text(india.strftime("%H:%M"))
    expect(order.placed_on).to_contain_text(str(india.year))


# --------------------------------------------------------------------------
# Geolocation and permissions
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("latitude", "longitude", "nearest"),
    [
        pytest.param(48.8566, 2.3522, "ForkMart London", id="paris"),
        pytest.param(50.0755, 14.4378, "ForkMart Berlin", id="prague"),
        pytest.param(42.3601, -71.0589, "ForkMart New York", id="boston"),
        pytest.param(13.0827, 80.2707, "ForkMart Bengaluru", id="chennai"),
    ],
)
def test_nearest_pickup_point(new_context, latitude, longitude, nearest):
    """Be anywhere on Earth: grant the permission and set the coordinates."""
    context = new_context(
        geolocation={"latitude": latitude, "longitude": longitude}, permissions=["geolocation"]
    )
    stores = StoresPage(context.new_page()).open()

    stores.find_nearest_button.click()

    expect(stores.nearest).to_have_text(
        re.compile(rf"^Your nearest pickup point is {nearest} \(\d+ km away\)\.$")
    )


def test_location_can_change_during_a_test(new_context):
    context = new_context(
        geolocation={"latitude": 51.5, "longitude": -0.12}, permissions=["geolocation"]
    )
    stores = StoresPage(context.new_page()).open()
    stores.find_nearest_button.click()
    expect(stores.nearest).to_contain_text("ForkMart London (")

    context.set_geolocation({"latitude": 40.7, "longitude": -74.0})  # fly to New York
    stores.find_nearest_button.click()

    expect(stores.nearest).to_contain_text("ForkMart New York (")


def test_a_visitor_who_refuses_to_share_their_location(page: Page):
    """No permission was granted, so the browser refuses. The page must cope."""
    stores = StoresPage(page).open()
    stores.find_nearest_button.click()
    expect(stores.nearest).to_have_text(
        "We could not get your location. Choose a pickup point from the list.", timeout=10_000
    )
    expect(stores.stores).to_have_count(4)  # the manual alternative is there


# --------------------------------------------------------------------------
# Time
# --------------------------------------------------------------------------


def test_fast_forward_a_ten_minute_countdown(page: Page):
    """Nobody wants a test that takes ten minutes. page.clock replaces the
    browser's clock and timers, so the test can skip ahead instantly."""
    page.clock.install()  # must be called before the page starts its timers
    home = HomePage(page).open()
    expect(home.flash_countdown).to_have_text("10:00")

    page.clock.fast_forward("09:30")  # nine and a half minutes pass
    expect(home.flash_countdown).to_have_text("00:30")

    page.clock.fast_forward(30_000)  # milliseconds work too
    expect(home.flash_status).to_have_text("This offer has ended.")


# --------------------------------------------------------------------------
# Colour scheme
# --------------------------------------------------------------------------


def test_dark_mode_follows_the_system_preference(page: Page):
    home = HomePage(page).open()
    body = page.locator("body")
    expect(body).to_have_css("background-color", "rgb(255, 255, 255)")

    page.emulate_media(color_scheme="dark")  # can be switched while the page is open

    expect(body).to_have_css("background-color", "rgb(15, 23, 42)")
    expect(body).to_have_css("color", "rgb(241, 245, 249)")
    expect(home.heading).to_be_visible()


# --------------------------------------------------------------------------
# Browser storage
# --------------------------------------------------------------------------


def test_the_wishlist_is_remembered_in_local_storage(page: Page):
    product = ProductPage(page).open_product(PRODUCTS.MUG)
    expect(product.wishlist_button).to_have_text("Save to wishlist")

    product.wishlist_button.click()
    expect(product.wishlist_button).to_have_text("Saved to wishlist")
    expect(product.wishlist_button).to_have_attribute("aria-pressed", "true")
    assert page.evaluate("localStorage.getItem('forkmart.wishlist')") == f"[{PRODUCTS.MUG.id}]"

    page.reload()
    expect(product.wishlist_button).to_have_text("Saved to wishlist")  # it survived


def test_the_cookie_notice_stays_dismissed(page: Page):
    home = HomePage(page).open()
    expect(home.cookie_notice).to_be_visible()

    home.cookie_dismiss_button.click()
    expect(home.cookie_notice).to_be_hidden()

    page.goto("/products")
    expect(home.cookie_notice).to_be_hidden()


def test_seed_local_storage_before_the_page_loads(page: Page):
    """add_init_script() runs before any of the page's own scripts, on every
    navigation. Here it pre-dismisses the cookie notice, a common trick for
    getting a banner out of the way of every test."""
    page.add_init_script("localStorage.setItem('forkmart.cookie-notice', 'dismissed')")
    home = HomePage(page).open()
    expect(home.heading).to_be_visible()
    expect(home.cookie_notice).to_be_hidden()


# --------------------------------------------------------------------------
# File uploads
# --------------------------------------------------------------------------


def test_upload_a_file_from_disk(page: Page, tmp_path):
    receipt = tmp_path / "receipt.pdf"
    receipt.write_bytes(b"%PDF-1.4 a pretend receipt")
    support = SupportPage(page).open()

    support.send("Ada Lovelace", "ada@example.test", "Returns", "The mug arrived chipped.", receipt)

    expect(support.confirmation).to_be_visible()
    expect(support.ticket_id).to_have_text(re.compile(r"^SUP-\d{4}$"))
    expect(support.ticket_attachment).to_have_text("Attachment: receipt.pdf (26 bytes)")


def test_upload_a_file_that_exists_only_in_memory(page: Page):
    """No file on disk needed: give Playwright a name, a type and the bytes."""
    support = SupportPage(page).open()
    photo = {"name": "damage.png", "mimeType": "image/png", "buffer": b"\x89PNG" + b"\x00" * 2044}

    support.send("Ada Lovelace", "ada@example.test", "Order problem", "See the photo.", photo)

    expect(support.ticket_attachment).to_have_text("Attachment: damage.png (2,048 bytes)")


@pytest.mark.parametrize(
    ("name", "size", "message"),
    [
        pytest.param("exactly-1mb.pdf", 1024 * 1024, "", id="1MB-is-accepted"),
        pytest.param("too-big.pdf", 1024 * 1024 + 1, "The attachment must be 1 MB or smaller.",
                     id="1MB-plus-one-byte-is-refused"),
        pytest.param("script.exe", 10, "Attach a PNG, JPG or PDF file.", id="wrong-type"),
    ],
)  # fmt: skip
def test_attachment_rules(page: Page, name, size, message):
    """A boundary on file size: 1,048,576 bytes passes, 1,048,577 does not."""
    support = SupportPage(page).open()
    attachment = {"name": name, "mimeType": "application/octet-stream", "buffer": b"x" * size}

    support.send("Ada Lovelace", "ada@example.test", "Other", "Please see attached.", attachment)

    if message:
        expect(support.field_error("attachment")).to_have_text(message)
        expect(support.confirmation).to_be_hidden()
        # What the shopper typed is still there.
        expect(support.message_input).to_have_value("Please see attached.")
    else:
        expect(support.ticket_attachment).to_contain_text("1,048,576 bytes")


def test_the_support_form_validates_its_fields(page: Page):
    support = SupportPage(page).open()
    support.send(name="", email="nope", topic="", message="short")

    expect(support.error).to_have_text("Please correct the highlighted fields.")
    expect(support.field_error("name")).to_have_text("Enter your name.")
    expect(support.field_error("email")).to_have_text("Enter a valid email address.")
    expect(support.field_error("topic")).to_have_text("Choose a topic.")
    expect(support.field_error("message")).to_have_text(
        "Tell us a little more (at least 10 characters)."
    )
