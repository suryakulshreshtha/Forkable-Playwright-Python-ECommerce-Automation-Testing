"""Module 14: the cart and promotions.

Lesson: course/05-ecommerce-flows/14-cart-and-promotions.md

Requirements covered: FR-CART-01 to FR-CART-07, FR-PROMO-01 to FR-PROMO-05,
FR-PRICE-01 to FR-PRICE-05 (docs/store-requirements.md).

A pattern to notice: every test that is not ABOUT adding to the cart fills
the cart through the API (``shop_api``). The test then starts exactly where
its subject starts, runs in a fraction of the time, and cannot be broken by a
defect on the product page.
"""

import pytest
from playwright.sync_api import Page, expect

from framework.api import ForkMartApi
from framework.data import PRODUCTS
from framework.pages import CartPage, HomePage, LoginPage, ProductPage

MUG, TEE, NOTEBOOK, SPEAKER, HEADPHONES = (
    PRODUCTS.MUG, PRODUCTS.TEE, PRODUCTS.NOTEBOOK, PRODUCTS.SPEAKER, PRODUCTS.HEADPHONES,
)  # fmt: skip


@pytest.fixture
def cart_with_two_mugs(page: Page, shop_api: ForkMartApi) -> CartPage:
    """The cart page, opened on a cart that holds 2 x Ember Ceramic Mug ($29.00)."""
    shop_api.add_to_cart(MUG.id, 2)
    return CartPage(page).open()


# --------------------------------------------------------------------------
# Adding (FR-CART-01)
# --------------------------------------------------------------------------


def test_a_new_visitor_has_an_empty_cart(page: Page):
    cart = CartPage(page).open()
    expect(cart.empty_state).to_be_visible()
    expect(cart.content).to_be_hidden()
    expect(cart.continue_shopping_link).to_have_attribute("href", "/products")


@pytest.mark.smoke
def test_adding_from_the_product_page(page: Page):
    product = ProductPage(page).open_product(MUG)
    response = product.add_to_cart(quantity=2)
    assert response.status == 201
    expect(product.toasts).to_have_text("Added 2 × Ember Ceramic Mug to your cart.×")

    cart = CartPage(page).open()
    line = cart.line(MUG.name)
    expect(cart.lines).to_have_count(1)
    expect(line.unit_price).to_have_text("$14.50")
    expect(line.quantity_input).to_have_value("2")
    expect(line.line_total).to_have_text("$29.00")


def test_adding_the_same_product_again_increases_the_line(page: Page):
    product = ProductPage(page).open_product(MUG)
    product.add_to_cart(quantity=2)
    product.add_to_cart(quantity=3)

    cart = CartPage(page).open()
    expect(cart.lines).to_have_count(1)  # one line, not two
    expect(cart.line(MUG.name).quantity_input).to_have_value("5")


def test_the_badge_counts_units_not_lines(page: Page, shop_api: ForkMartApi):
    """3 mugs and 1 notebook are 4 items in 2 lines. The badge says 4."""
    shop_api.add_to_cart(MUG.id, 3)
    shop_api.add_to_cart(NOTEBOOK.id, 1)
    home = HomePage(page).open()
    expect(home.header.cart_count).to_have_text("4")
    expect(home.header.cart_link).to_have_accessible_name("Cart, 4 items")


def test_lines_are_listed_in_the_order_they_were_added(page: Page, shop_api: ForkMartApi):
    for product in (TEE, MUG, NOTEBOOK):
        shop_api.add_to_cart(product.id)
    cart = CartPage(page).open()
    expect(cart.lines.get_by_role("rowheader")).to_have_text([TEE.name, MUG.name, NOTEBOOK.name])


# --------------------------------------------------------------------------
# Changing quantities (FR-CART-02 to FR-CART-05)
# --------------------------------------------------------------------------


def test_the_plus_and_minus_buttons_change_the_quantity(cart_with_two_mugs: CartPage):
    cart = cart_with_two_mugs
    line = cart.line(MUG.name)

    cart.increase(MUG.name)
    expect(line.quantity_input).to_have_value("3")
    expect(line.line_total).to_have_text("$43.50")
    expect(cart.summary.subtotal).to_have_text("$43.50")
    expect(cart.header.cart_count).to_have_text("3")

    cart.decrease(MUG.name)
    cart.decrease(MUG.name)
    expect(line.quantity_input).to_have_value("1")
    expect(line.decrease_button).to_be_disabled()  # cannot go below 1 with the button


def test_typing_a_quantity(cart_with_two_mugs: CartPage):
    cart = cart_with_two_mugs
    cart.set_quantity(MUG.name, 7)
    expect(cart.line(MUG.name).line_total).to_have_text("$101.50")
    expect(cart.summary.subtotal).to_have_text("$101.50")


@pytest.mark.parametrize(
    ("typed", "message"),
    [
        pytest.param("10", "", id="10-is-the-largest-allowed"),
        pytest.param("11", "You can buy at most 10 of this item per order.", id="11-is-refused"),
        pytest.param("0", "Quantity must be a whole number of at least 1.", id="zero"),
        pytest.param("-1", "Quantity must be a whole number of at least 1.", id="negative"),
        pytest.param("1.5", "Quantity must be a whole number of at least 1.", id="fraction"),
    ],
)
def test_quantity_limits_in_the_cart(cart_with_two_mugs: CartPage, typed, message):
    """Boundary values 0 | 1 and 10 | 11, driven through the UI."""
    cart = cart_with_two_mugs
    cart.set_quantity(MUG.name, typed)

    if message:
        expect(cart.error).to_have_text(message)
        # The cart shows the last VALID quantity again, not the rejected one.
        expect(cart.line(MUG.name).quantity_input).to_have_value("2")
        expect(cart.summary.subtotal).to_have_text("$29.00")
    else:
        expect(cart.error).to_be_hidden()
        expect(cart.line(MUG.name).quantity_input).to_have_value(typed)


def test_quantity_cannot_exceed_the_stock(page: Page, shop_api: ForkMartApi, set_stock):
    set_stock(PRODUCTS.PLANTER.id, 3)
    shop_api.add_to_cart(PRODUCTS.PLANTER.id, 3)
    cart = CartPage(page).open()

    cart.increase(PRODUCTS.PLANTER.name)

    expect(cart.error).to_have_text("Only 3 left in stock.")
    expect(cart.line(PRODUCTS.PLANTER.name).quantity_input).to_have_value("3")


def test_removing_a_line(page: Page, shop_api: ForkMartApi):
    shop_api.add_to_cart(MUG.id, 2)
    shop_api.add_to_cart(NOTEBOOK.id, 1)
    cart = CartPage(page).open()

    cart.remove(MUG.name)

    expect(cart.lines).to_have_count(1)
    expect(cart.line(NOTEBOOK.name).root).to_be_visible()
    expect(cart.summary.subtotal).to_have_text("$12.00")
    expect(cart.header.cart_count).to_have_text("1")


def test_removing_the_last_line_shows_the_empty_state(cart_with_two_mugs: CartPage):
    cart_with_two_mugs.remove(MUG.name)
    expect(cart_with_two_mugs.empty_state).to_be_visible()
    expect(cart_with_two_mugs.header.cart_count).to_have_text("0")


def test_emptying_the_cart_asks_for_confirmation(cart_with_two_mugs: CartPage):
    cart = cart_with_two_mugs

    cart.empty_cart(confirm=False)  # "Cancel" in the dialog
    expect(cart.lines).to_have_count(1)

    cart.empty_cart(confirm=True)  # "OK"
    expect(cart.empty_state).to_be_visible()


# --------------------------------------------------------------------------
# Totals and delivery (FR-PRICE-01, FR-PRICE-03, FR-PRICE-04)
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("basket", "subtotal", "delivery", "total", "note"),
    [
        pytest.param(
            [(NOTEBOOK, 1)], "$12.00", "$4.99", "$16.99",
            "Spend $38.00 more for free standard delivery.", id="small-basket",
        ),
        pytest.param(
            [(SPEAKER, 1)], "$49.99", "$4.99", "$54.98",
            "Spend $0.01 more for free standard delivery.", id="one-cent-short-of-free-delivery",
        ),
        pytest.param(
            [(SPEAKER, 1), (NOTEBOOK, 1)], "$61.99", "Free", "$61.99", "", id="over-the-threshold",
        ),
        pytest.param(
            [(HEADPHONES, 10)], "$1,290.00", "Free", "$1,290.00", "", id="thousands-separator",
        ),
    ],
)  # fmt: skip
def test_cart_totals(page: Page, shop_api: ForkMartApi, basket, subtotal, delivery, total, note):
    for product, quantity in basket:
        shop_api.add_to_cart(product.id, quantity)
    cart = CartPage(page).open()

    expect(cart.summary.subtotal).to_have_text(subtotal)
    expect(cart.summary.shipping).to_have_text(delivery)
    expect(cart.summary.total).to_have_text(total)
    expect(cart.free_shipping_note).to_have_text(note)
    expect(cart.summary.discount).to_be_hidden()  # no promo, so no discount row


def test_the_displayed_total_is_the_sum_of_the_displayed_parts(page: Page, shop_api: ForkMartApi):
    """An invariant, read back from the screen and recalculated by the test."""
    shop_api.add_to_cart(TEE.id, 3)
    shop_api.add_to_cart(PRODUCTS.PLANTER.id, 1)
    shop_api.apply_promo("WELCOME10")
    cart = CartPage(page).open()

    totals = cart.summary.read()

    assert totals.subtotal == 3 * TEE.price + PRODUCTS.PLANTER.price
    assert totals.total == totals.subtotal - totals.discount + totals.shipping


# --------------------------------------------------------------------------
# Promotion codes (FR-PROMO-01 to FR-PROMO-05)
# --------------------------------------------------------------------------


def test_a_percentage_code_adds_a_discount_row(cart_with_two_mugs: CartPage):
    cart = cart_with_two_mugs
    cart.apply_promo("WELCOME10")

    expect(cart.promo_message).to_have_text("WELCOME10 applied: 10% off your order.")
    expect(cart.summary.discount).to_have_text("-$2.90")
    expect(cart.summary.total).to_have_text("$31.09")  # 29.00 - 2.90 + 4.99
    expect(cart.promo_input).to_be_empty()
    expect(cart.remove_promo_button).to_be_visible()


@pytest.mark.parametrize("typed", ["welcome10", "  WELCOME10  ", "WeLcOmE10"])
def test_codes_ignore_case_and_spaces(cart_with_two_mugs: CartPage, typed):
    cart_with_two_mugs.apply_promo(typed)
    expect(cart_with_two_mugs.summary.discount).to_have_text("-$2.90")


@pytest.mark.parametrize(
    ("code", "message"),
    [
        pytest.param("NOSUCHCODE", "Promo code not recognised.", id="unknown"),
        pytest.param("EXPIRED5", "This promo code has expired.", id="expired"),
        pytest.param("", "Enter a promo code.", id="empty"),
        pytest.param(
            "SAVE20", "SAVE20 needs a subtotal of $100.00 or more.", id="below-minimum-spend"
        ),
    ],
)
def test_codes_that_are_refused_explain_why(cart_with_two_mugs: CartPage, code, message):
    cart = cart_with_two_mugs
    cart.apply_promo(code)

    expect(cart.promo_message).to_have_text(message)
    expect(cart.summary.discount).to_be_hidden()
    expect(cart.summary.total).to_have_text("$33.99")  # unchanged: 29.00 + 4.99
    expect(cart.remove_promo_button).to_be_hidden()


def test_freeship_makes_standard_delivery_free(cart_with_two_mugs: CartPage):
    cart = cart_with_two_mugs
    expect(cart.summary.shipping).to_have_text("$4.99")

    cart.apply_promo("FREESHIP")

    expect(cart.summary.shipping).to_have_text("Free")
    expect(cart.summary.total).to_have_text("$29.00")
    expect(cart.free_shipping_note).to_be_empty()


def test_save20_at_exactly_the_minimum_spend(page: Page, shop_api: ForkMartApi):
    """FR-PROMO-03 is inclusive: a subtotal of exactly $100.00 qualifies.

    Blanket $68.00 + Book $32.00 = $100.00 to the cent. (The one-cent-short
    case, $99.99, is a unit test in Module 02: building that basket through
    the UI would need a product that does not exist.)
    """
    shop_api.add_to_cart(PRODUCTS.BLANKET_LOW_STOCK.id, 1)
    shop_api.add_to_cart(PRODUCTS.BOOK.id, 1)
    cart = CartPage(page).open()
    expect(cart.summary.subtotal).to_have_text("$100.00")

    cart.apply_promo("SAVE20")

    expect(cart.summary.discount).to_have_text("-$20.00")
    expect(cart.summary.total).to_have_text("$80.00")  # 100.00 - 20.00, delivery free


def test_a_code_stops_applying_when_the_basket_no_longer_qualifies(
    page: Page, shop_api: ForkMartApi
):
    """FR-PROMO-04. The code stays attached and says why it gives nothing."""
    shop_api.add_to_cart(MUG.id, 7)  # $101.50
    cart = CartPage(page).open()
    cart.apply_promo("SAVE20")
    expect(cart.summary.discount).to_have_text("-$20.30")

    cart.decrease(MUG.name)  # $87.00: below the $100.00 minimum

    expect(cart.summary.discount).to_be_hidden()
    expect(cart.promo_message).to_have_text("SAVE20 needs a subtotal of $100.00 or more.")
    expect(cart.summary.total).to_have_text("$87.00")

    cart.increase(MUG.name)  # back to $101.50: the code applies again by itself
    expect(cart.summary.discount).to_have_text("-$20.30")


def test_a_new_code_replaces_the_old_one(cart_with_two_mugs: CartPage):
    """FR-PROMO-05: codes do not stack."""
    cart = cart_with_two_mugs
    cart.apply_promo("WELCOME10")
    cart.apply_promo("FREESHIP")
    expect(cart.summary.discount).to_be_hidden()
    expect(cart.summary.shipping).to_have_text("Free")
    expect(cart.summary.total).to_have_text("$29.00")


def test_removing_a_code(cart_with_two_mugs: CartPage):
    cart = cart_with_two_mugs
    cart.apply_promo("WELCOME10")
    cart.remove_promo()
    expect(cart.summary.discount).to_be_hidden()
    expect(cart.promo_message).to_be_empty()
    expect(cart.summary.total).to_have_text("$33.99")


def test_a_discount_can_take_free_delivery_away_again(page: Page, shop_api: ForkMartApi):
    """Free delivery is judged on the amount AFTER the discount (FR-PRICE-04).

    This interaction between two rules is exactly the kind of case a decision
    table (Module 02) finds and casual clicking never does.
    """
    shop_api.add_to_cart(PRODUCTS.CHARGER.id, 1)  # 34.00
    shop_api.add_to_cart(NOTEBOOK.id, 2)  # 24.00
    cart = CartPage(page).open()
    expect(cart.summary.subtotal).to_have_text("$58.00")
    expect(cart.summary.shipping).to_have_text("Free")

    cart.apply_promo("WELCOME10")  # 58.00 - 5.80 = 52.20: still at least 50.00
    expect(cart.summary.shipping).to_have_text("Free")

    cart.decrease(NOTEBOOK.name)  # 46.00 - 4.60 = 41.40: delivery is charged again
    expect(cart.summary.shipping).to_have_text("$4.99")
    expect(cart.free_shipping_note).to_have_text("Spend $8.60 more for free standard delivery.")
    expect(cart.summary.total).to_have_text("$46.39")  # 46.00 - 4.60 + 4.99


def test_a_discount_can_push_the_basket_just_under_the_free_delivery_line(
    page: Page, shop_api: ForkMartApi
):
    """$54.50 of goods ships free; with 10% off it is $49.05, which does not."""
    shop_api.add_to_cart(PRODUCTS.PLANTER.id, 2)  # 2 x 27.25 = 54.50
    cart = CartPage(page).open()
    expect(cart.summary.shipping).to_have_text("Free")

    cart.apply_promo("WELCOME10")  # 54.50 - 5.45 = 49.05

    expect(cart.summary.discount).to_have_text("-$5.45")
    expect(cart.summary.shipping).to_have_text("$4.99")
    expect(cart.free_shipping_note).to_have_text("Spend $0.95 more for free standard delivery.")


# --------------------------------------------------------------------------
# Persistence and isolation (FR-CART-06, FR-CART-07)
# --------------------------------------------------------------------------


def test_the_cart_survives_a_reload_and_other_pages(cart_with_two_mugs: CartPage):
    page = cart_with_two_mugs.page
    page.reload()
    expect(cart_with_two_mugs.lines).to_have_count(1)
    page.goto("/products")
    expect(cart_with_two_mugs.header.cart_count).to_have_text("2")


def test_the_cart_survives_signing_in(page: Page, shop_api: ForkMartApi, registered_shopper):
    """FR-CART-06: a guest fills a cart, then signs in. Nothing is lost."""
    shop_api.add_to_cart(MUG.id, 2)

    login = LoginPage(page).open()
    login.sign_in(registered_shopper.email, registered_shopper.password)
    page.wait_for_url("**/account")

    cart = CartPage(page).open()
    expect(cart.line(MUG.name).quantity_input).to_have_value("2")


def test_two_shoppers_never_see_each_others_carts(new_context):
    """FR-CART-07. Two browser contexts are two separate visitors."""
    alice, bob = new_context().new_page(), new_context().new_page()

    ProductPage(alice).open_product(MUG).add_to_cart(quantity=4)

    expect(CartPage(alice).open().lines).to_have_count(1)
    expect(CartPage(bob).open().empty_state).to_be_visible()
