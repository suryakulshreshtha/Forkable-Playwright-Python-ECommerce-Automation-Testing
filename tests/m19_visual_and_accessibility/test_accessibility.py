"""Module 19, part 2: accessibility testing.

Lesson: course/06-advanced-playwright/19-visual-and-accessibility-testing.md

Requirements covered: NFR-A11Y-01 (automated scans) and NFR-A11Y-02 (keyboard
operation, announced errors, labelled fields).

Accessibility (often written "a11y": a, eleven letters, y) means people with
disabilities can use the site: with a screen reader, with a keyboard only,
with low vision. For a shop it is also revenue, and in many countries the law.

Automated tools find the mechanical problems (a field with no label, text
with too little contrast): only a part of all possible issues. The rest needs
a person (is the alt text meaningful? does the focus order make sense?).
Automate the mechanical part so that it can never regress.
"""

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Page, expect

from framework.api import ForkMartApi
from framework.data import PRODUCTS
from framework.pages import CartPage, CheckoutPage, HomePage, LoginPage, ProductPage
from framework.utils import wait_until_settled

pytestmark = pytest.mark.a11y  # marks every test in this file


def scan(page: Page) -> list[str]:
    """Run the axe-core engine on the page; return one readable line per violation."""
    results = Axe().run(page)
    return [
        f"{violation['id']} ({violation['impact']}): {violation['help']} "
        f"-> {[node['html'][:90] for node in violation['nodes']]}"
        for violation in results.response["violations"]
    ]


# --------------------------------------------------------------------------
# Automated scans
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    ["/", "/products", PRODUCTS.MUG.url, "/cart", "/login", "/register", "/support", "/stores"],
)
def test_page_has_no_detectable_accessibility_violations(page: Page, path):
    page.goto(path)
    wait_until_settled(page)  # scan the finished page, not the loading state
    assert scan(page) == []


def test_pages_that_need_a_cart_are_scanned_in_a_realistic_state(page: Page, shop_api: ForkMartApi):
    """An empty cart and a full cart are different pages as far as markup goes.
    Scan the state customers actually use."""
    shop_api.add_to_cart(PRODUCTS.MUG.id, 2)
    shop_api.apply_promo("WELCOME10")

    cart = CartPage(page).open()
    cart.summary.wait_until_priced()
    assert scan(page) == []

    checkout = CheckoutPage(page).open()
    checkout.summary.wait_until_priced()
    expect(checkout.card_number_input).to_be_visible()  # the iframe has loaded
    assert scan(page) == []  # axe also looks inside the payment iframe


def test_error_states_are_accessible_too(page: Page):
    login = LoginPage(page).open()
    login.sign_in("nobody@forkmart.test", "wrong")
    expect(login.error).to_be_visible()
    assert scan(page) == []


@pytest.mark.browser_context_args(color_scheme="dark")
@pytest.mark.parametrize("path", ["/", "/products", "/support"])
def test_the_dark_theme_keeps_enough_contrast(page: Page, path):
    """A second theme is a second set of colour combinations to get wrong."""
    page.goto(path)
    wait_until_settled(page)
    assert scan(page) == []


def test_the_scanner_really_does_find_problems(page: Page):
    """Trust, but verify: a scan that can never fail proves nothing.

    Remove a label on purpose and check that the tool reports it.
    """
    page.goto("/login")
    page.evaluate("document.querySelector('label[for=password]').remove()")

    violations = scan(page)

    assert len(violations) == 1
    assert violations[0].startswith("label (critical)")


# --------------------------------------------------------------------------
# Names, roles and structure
# --------------------------------------------------------------------------


def test_the_login_form_exposes_the_right_roles_and_names(page: Page):
    """An ARIA snapshot is the accessibility tree written as YAML: what a
    screen reader would announce. It is a compact way to pin down structure."""
    login = LoginPage(page).open()
    expect(login.form).to_match_aria_snapshot(
        """
        - text: Email address
        - textbox "Email address"
        - text: Password
        - textbox "Password"
        - button "Sign in"
        """
    )


def test_the_main_navigation_structure(page: Page):
    home = HomePage(page).open()
    expect(home.header.nav).to_match_aria_snapshot(
        """
        - navigation "Main":
          - list:
            - listitem:
              - link "Shop"
            - listitem:
              - link "Pickup points"
            - listitem:
              - link "Support"
            - listitem:
              - link "Sign in"
            - listitem:
              - link "Create account"
            - listitem:
              - link "Cart, 0 items"
        """
    )


def test_every_page_has_exactly_one_main_heading_and_landmark(page: Page):
    for path in ("/", "/products", "/cart", "/login", "/support"):
        page.goto(path)
        expect(page.get_by_role("heading", level=1)).to_have_count(1)
        expect(page.get_by_role("main")).to_have_count(1)
        expect(page.get_by_role("navigation", name="Main")).to_have_count(1)
        assert page.locator("html").get_attribute("lang") == "en"


def test_the_cart_badge_is_announced_with_its_meaning(page: Page, shop_api: ForkMartApi):
    """A sighted shopper sees "Cart (1)". A screen-reader user must hear more
    than "link, one"."""
    home = HomePage(page).open()
    expect(home.header.cart_link).to_have_accessible_name("Cart, 0 items")
    home.featured(PRODUCTS.MUG.name).add_to_cart()
    expect(home.header.cart_link).to_have_accessible_name("Cart, 1 item")  # singular


def test_errors_are_announced_not_just_shown(page: Page):
    """role="alert" makes a screen reader read the message the moment it appears."""
    product = ProductPage(page).open_product(PRODUCTS.MUG)
    product.try_to_add("99")

    error = page.get_by_role("alert").filter(has_text="Enter a quantity")
    expect(error).to_have_text("Enter a quantity between 1 and 10.")
    # The field is flagged and tied to its message for assistive technology.
    expect(product.quantity_input).to_have_attribute("aria-invalid", "true")
    expect(product.quantity_input).to_have_accessible_description(
        "Enter a quantity between 1 and 10."
    )


def test_images_have_text_alternatives(page: Page):
    ProductPage(page).open_product(PRODUCTS.MUG)
    expect(page.get_by_role("img", name=PRODUCTS.MUG.name)).to_be_visible()
    # Star ratings are announced as words, not as a "black star" character.
    expect(page.get_by_role("img", name="Rated 4.8 out of 5")).to_be_visible()


# --------------------------------------------------------------------------
# Keyboard only
# --------------------------------------------------------------------------


def test_a_product_can_be_added_to_the_cart_without_a_mouse(page: Page):
    """Tab to the quantity field, type, press Enter. No click anywhere."""
    product = ProductPage(page).open_product(PRODUCTS.MUG)

    product.quantity_input.focus()
    page.keyboard.press("ControlOrMeta+A")
    page.keyboard.type("3")
    page.keyboard.press("Enter")

    expect(product.header.cart_count).to_have_text("3")


def test_focus_moves_in_a_sensible_order_on_the_login_form(page: Page):
    login = LoginPage(page).open()
    login.email_input.focus()
    page.keyboard.press("Tab")
    expect(login.password_input).to_be_focused()
    page.keyboard.press("Tab")
    expect(login.submit_button).to_be_focused()


def test_the_focused_element_is_visibly_outlined(page: Page):
    """Keyboard users must be able to SEE where they are."""
    page.goto("/login")
    page.keyboard.press("Tab")  # the skip link
    page.keyboard.press("Tab")
    focused = page.locator(":focus")
    expect(focused).to_have_css("outline-style", "solid")
    assert focused.evaluate("el => parseFloat(getComputedStyle(el).outlineWidth)") >= 2


def test_the_promo_dialog_can_be_closed_from_the_keyboard(page: Page):
    home = HomePage(page)
    page.goto("/?promo=1")
    expect(home.promo_modal).to_be_visible()

    # Focus was moved into the dialog when it opened, so Enter activates "No thanks".
    expect(home.promo_close_button).to_be_focused()
    page.keyboard.press("Enter")

    expect(home.promo_modal).to_be_hidden()
