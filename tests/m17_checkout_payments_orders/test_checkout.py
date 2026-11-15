"""Module 17: checkout, payments and orders.

Lesson: course/05-ecommerce-flows/17-checkout-payments-orders.md

Requirements covered: FR-CHK-01 to FR-CHK-06, FR-PAY-01 to FR-PAY-07,
FR-PRICE-06 to FR-PRICE-08, FR-ORDER-01 to FR-ORDER-07.

Checkout is where the money is, so it gets the deepest coverage. It is also
where three awkward browser features meet: an iframe (the card form), a
pop-up window (the wallet) and a file download (the invoice).
"""

import re

import pytest
from playwright.sync_api import Page, expect

from framework.api import ForkMartApi
from framework.data import (
    CARD_DECLINED,
    CARD_EXPIRED,
    CARD_INSUFFICIENT_FUNDS,
    CARD_INVALID_NUMBER,
    CARD_VALID,
    PRODUCTS,
    Card,
    new_address,
    new_shopper,
)
from framework.pages import AccountPage, CartPage, CheckoutPage, OrderPage

MUG, TEE, PLANTER = PRODUCTS.MUG, PRODUCTS.TEE, PRODUCTS.PLANTER


@pytest.fixture
def checkout(page: Page, shop_api: ForkMartApi) -> CheckoutPage:
    """The checkout page, opened on a cart holding 2 x Ember Ceramic Mug ($29.00)."""
    shop_api.add_to_cart(MUG.id, 2)
    return CheckoutPage(page).open()


# --------------------------------------------------------------------------
# Happy paths
# --------------------------------------------------------------------------


@pytest.mark.smoke
def test_guest_checkout_with_a_card(checkout: CheckoutPage):
    shopper, address = new_shopper(), new_address("US")

    checkout.fill_contact(shopper.email)
    checkout.fill_address(address)
    checkout.pay_by_card(CARD_VALID)
    expect(checkout.card_status).to_have_text("Card ending 4242 authorised.")  # inside the iframe
    expect(checkout.payment_status).to_have_text("Card ending 4242 authorised.")  # on the page
    order = checkout.place_order()

    expect(order.order_id).to_have_text(re.compile(r"^FM-\d{6}$"))
    expect(order.status).to_have_text("Confirmed")
    expect(order.confirmation).to_have_text(
        f"Thank you, {address.full_name}. We have sent a confirmation to {shopper.email}."
    )
    expect(order.lines).to_have_count(1)
    expect(order.lines).to_contain_text("Ember Ceramic Mug")
    expect(order.delivery_address).to_contain_text(address.address_line1)
    expect(order.delivery_address).to_contain_text("United States")
    expect(order.delivery_method).to_have_text("Standard delivery (3-5 working days)")
    expect(order.payment_method).to_have_text("Card ending 4242")
    # 29.00 + 4.99 delivery + 2.32 tax (8% of 29.00)
    expect(order.summary.total).to_have_text("$36.31")
    expect(order.header.cart_count).to_have_text("0")


def test_a_signed_in_shopper_finds_their_details_filled_in(signed_in_page: Page, shopper):
    ForkMartApi(signed_in_page.request).add_to_cart(MUG.id)
    checkout = CheckoutPage(signed_in_page).open()

    expect(checkout.email_input).to_have_value(shopper.email)
    expect(checkout.full_name_input).to_have_value(shopper.name)

    checkout.fill_address(new_address("GB", full_name=shopper.name))
    checkout.pay_by_card()
    order = checkout.place_order()
    order_id = order.order_id.inner_text()

    account = AccountPage(signed_in_page).open()
    expect(account.order_rows).to_have_count(1)
    expect(account.order_rows.get_by_role("link")).to_have_text(order_id)


def test_paying_with_the_wallet_pop_up(checkout: CheckoutPage):
    """ForkPay opens in a second window. The page object wraps the click in
    expect_popup(), approves there, and waits for the pop-up to close."""
    checkout.fill_contact("wallet@example.test")
    checkout.fill_address(new_address("DE"))

    checkout.pay_with_wallet(approve=True)

    expect(checkout.payment_status).to_have_text("ForkPay wallet authorised.")
    order = checkout.place_order()
    expect(order.payment_method).to_have_text("ForkPay wallet")


def test_the_wallet_pop_up_shows_the_amount_being_approved(checkout: CheckoutPage):
    checkout.choose_country("GB")  # 29.00 + 4.99 + 5.80 tax
    with checkout.page.expect_popup() as popup_info:
        checkout.wallet_button.click()
    popup = popup_info.value

    expect(popup).to_have_title("ForkPay | Approve payment")
    expect(popup.get_by_test_id("wallet-amount")).to_have_text("$39.79")
    popup.close()


def test_cancelling_the_wallet_leaves_the_order_unpaid(checkout: CheckoutPage):
    checkout.pay_with_wallet(approve=False)
    expect(checkout.payment_status).to_have_text("No payment method authorised yet.")


# --------------------------------------------------------------------------
# The order summary reacts to the form (FR-PRICE-06, FR-PRICE-03)
# --------------------------------------------------------------------------


def test_tax_waits_for_a_country(checkout: CheckoutPage):
    checkout.summary.wait_until_priced()
    expect(checkout.summary.tax).to_have_text("Choose a country")
    expect(checkout.summary.total).to_have_text("$33.99")  # no tax in the total yet


@pytest.mark.parametrize(
    ("country", "tax", "total"),
    [
        pytest.param("US", "$2.32", "$36.31", id="US-8-percent"),
        pytest.param("GB", "$5.80", "$39.79", id="GB-20-percent"),
        pytest.param("DE", "$5.51", "$39.50", id="DE-19-percent"),
        pytest.param("IN", "$5.22", "$39.21", id="IN-18-percent"),
    ],
)
def test_tax_by_country(checkout: CheckoutPage, country, tax, total):
    checkout.choose_country(country)
    expect(checkout.summary.tax).to_have_text(tax)
    expect(checkout.summary.total).to_have_text(total)


@pytest.mark.parametrize(
    ("method", "charge", "total"),
    [
        pytest.param("Standard delivery", "$4.99", "$33.99", id="standard"),
        pytest.param("Express delivery", "$14.99", "$43.99", id="express"),
        pytest.param("Collect from store", "Free", "$29.00", id="pickup"),
    ],
)
def test_delivery_methods(checkout: CheckoutPage, method, charge, total):
    checkout.choose_delivery(method)
    expect(checkout.summary.shipping).to_have_text(charge)
    expect(checkout.summary.total).to_have_text(total)


def test_express_delivery_is_charged_even_on_a_large_order(page: Page, shop_api: ForkMartApi):
    shop_api.add_to_cart(PRODUCTS.HEADPHONES.id)  # $129.00: standard would be free
    shop_api.apply_promo("FREESHIP")
    checkout = CheckoutPage(page).open()
    checkout.summary.wait_until_priced()
    expect(checkout.summary.shipping).to_have_text("Free")

    checkout.choose_delivery("Express delivery")

    expect(checkout.summary.shipping).to_have_text("$14.99")


def test_a_promo_code_from_the_cart_carries_into_checkout(page: Page, shop_api: ForkMartApi):
    shop_api.add_to_cart(MUG.id, 2)
    shop_api.apply_promo("WELCOME10")
    checkout = CheckoutPage(page).open()
    checkout.choose_country("US")

    # 29.00 - 2.90 = 26.10; tax 8% = 2.088 -> 2.09; total 26.10 + 4.99 + 2.09
    expect(checkout.summary.discount).to_have_text("-$2.90")
    expect(checkout.summary.tax).to_have_text("$2.09")
    expect(checkout.summary.total).to_have_text("$33.18")
    expect(checkout.summary_lines).to_have_text(["2 × Ember Ceramic Mug $29.00"])


def test_the_confirmation_shows_what_the_checkout_promised(page: Page, shop_api: ForkMartApi):
    """The total a shopper agreed to must be the total they are charged."""
    shop_api.add_to_cart(TEE.id, 3)
    shop_api.add_to_cart(PRODUCTS.NOTEBOOK.id, 1)
    checkout = CheckoutPage(page).open()
    checkout.fill_contact("consistent@example.test")
    checkout.fill_address(new_address("GB"))
    checkout.choose_delivery("Collect from store")
    promised = checkout.summary.read()
    checkout.pay_by_card()

    order = checkout.place_order()

    assert order.summary.read() == promised
    expect(order.summary.total).to_have_text("$86.36")  # 71.97 + 14.39 tax, pickup free


# --------------------------------------------------------------------------
# Payment failures (FR-PAY-02 to FR-PAY-05)
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("card", "message"),
    [
        pytest.param(CARD_DECLINED, "Your card was declined.", id="declined"),
        pytest.param(CARD_INSUFFICIENT_FUNDS, "Your card has insufficient funds.", id="no-funds"),
        pytest.param(CARD_EXPIRED, "Your card has expired.", id="expired"),
        pytest.param(CARD_INVALID_NUMBER, "Card number is invalid.", id="fails-luhn"),
        pytest.param(Card("4242 4242 4242 4242", "12/39", "12"),
                     "Security code must be 3 or 4 digits.", id="short-cvc"),
        pytest.param(Card("4242 4242 4242 4242", "1239", "123"),
                     "Expiry date must be MM/YY.", id="expiry-format"),
        pytest.param(Card("4242 4242 4242 4242", "12/39", "123", name=""),
                     "Enter the name on the card.", id="no-name"),
    ],
)  # fmt: skip
def test_a_refused_card_explains_why(checkout: CheckoutPage, card, message):
    checkout.pay_by_card(card)

    expect(checkout.card_error).to_have_text(message)
    expect(checkout.card_status).to_be_hidden()
    expect(checkout.payment_status).to_have_text("No payment method authorised yet.")


def test_after_a_decline_the_shopper_can_pay_with_another_card(checkout: CheckoutPage):
    checkout.fill_contact("second-try@example.test")
    checkout.fill_address(new_address("US"))

    checkout.pay_by_card(CARD_DECLINED)
    expect(checkout.card_error).to_be_visible()

    checkout.pay_by_card(CARD_VALID)
    expect(checkout.card_error).to_be_hidden()
    order = checkout.place_order()
    expect(order.status).to_have_text("Confirmed")


def test_an_order_cannot_be_placed_without_payment(checkout: CheckoutPage):
    checkout.fill_contact("unpaid@example.test")
    checkout.fill_address(new_address("US"))

    checkout.place_order_button.click()

    expect(checkout.error).to_have_text("Authorise a payment method to continue.")
    expect(checkout.page).to_have_url(re.compile(r"/checkout$"))
    expect(checkout.place_order_button).to_be_enabled()  # ready for another attempt


# --------------------------------------------------------------------------
# Form validation (FR-CHK-02, FR-CHK-03)
# --------------------------------------------------------------------------


def test_an_empty_form_marks_every_required_field(checkout: CheckoutPage):
    checkout.pay_by_card()
    checkout.place_order_button.click()

    expect(checkout.error).to_have_text("Please correct the highlighted fields.")
    expected = {
        "email": "Enter a valid email address.",
        "full_name": "Enter your full name.",
        "address_line1": "Enter the first line of your address.",
        "city": "Enter your town or city.",
        "postcode": "Enter a valid postcode (3 to 10 letters or digits).",
        "country": "Choose a country.",
    }
    for field, message in expected.items():
        expect(checkout.field_error(field)).to_have_text(message)
    # Invalid fields are marked for assistive technology, not only in red.
    expect(checkout.email_input).to_have_attribute("aria-invalid", "true")
    expect(checkout.country_select).to_have_attribute("aria-invalid", "true")


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("email", "ada@", "Enter a valid email address."),
        ("postcode", "!!", "Enter a valid postcode (3 to 10 letters or digits)."),
        ("postcode", "AB", "Enter a valid postcode (3 to 10 letters or digits)."),
        ("postcode", "12345678901", "Enter a valid postcode (3 to 10 letters or digits)."),
        ("city", "X", "Enter your town or city."),
        ("full_name", " ", "Enter your full name."),
    ],
    ids=["email", "postcode-symbols", "postcode-2-chars", "postcode-11-chars", "city", "name"],
)
def test_one_invalid_field_is_reported_on_its_own(checkout: CheckoutPage, field, value, message):
    """Start from a valid form and break exactly one field."""
    checkout.fill_contact("valid@example.test")
    checkout.fill_address(new_address("US"))
    checkout.pay_by_card()
    checkout.form.locator(f"[name='{field}']").fill(value)

    checkout.place_order_button.click()

    expect(checkout.field_error(field)).to_have_text(message)
    untouched = {"email", "full_name", "address_line1", "city", "postcode", "country"} - {field}
    for other in untouched:
        expect(checkout.field_error(other)).to_be_empty()


@pytest.mark.parametrize("postcode", ["123", "SW1A 1AA", "560001", "1234567890"])
def test_valid_postcode_formats_are_accepted(checkout: CheckoutPage, postcode):
    checkout.fill_contact("valid@example.test")
    checkout.fill_address(new_address("US", postcode=postcode))
    checkout.pay_by_card()
    order = checkout.place_order()
    expect(order.delivery_address).to_contain_text(postcode.upper())


def test_fixing_the_form_after_an_error_does_not_need_a_second_payment(checkout: CheckoutPage):
    """A validation error must not burn the payment authorisation."""
    checkout.fill_contact("not-an-email")
    checkout.fill_address(new_address("US"))
    checkout.pay_by_card()
    checkout.place_order_button.click()
    expect(checkout.field_error("email")).to_be_visible()

    checkout.fill_contact("fixed@example.test")
    order = checkout.place_order()

    expect(order.confirmation).to_contain_text("fixed@example.test")


# --------------------------------------------------------------------------
# Edge cases around the cart and stock (FR-CHK-01, FR-ORDER-03)
# --------------------------------------------------------------------------


def test_checkout_with_an_empty_cart_goes_back_to_the_cart(page: Page):
    page.goto("/checkout")
    cart = CartPage(page)
    expect(page).to_have_url(re.compile(r"/cart$"))
    expect(cart.flash_message).to_have_text(
        "Your cart is empty. Add something before checking out."
    )


def test_an_item_that_sells_out_during_checkout(page: Page, shop_api: ForkMartApi, set_stock):
    """Somebody else buys the last one while this shopper is typing an address."""
    set_stock(PLANTER.id, 1)
    shop_api.add_to_cart(PLANTER.id, 1)
    checkout = CheckoutPage(page).open()
    checkout.fill_contact("too-late@example.test")
    checkout.fill_address(new_address("US"))
    checkout.pay_by_card()

    set_stock(PLANTER.id, 0)  # the "other shopper"
    checkout.place_order_button.click()

    expect(checkout.error).to_have_text("Sorry, this item is out of stock.")
    expect(checkout.page).to_have_url(re.compile(r"/checkout$"))


# --------------------------------------------------------------------------
# After the order (FR-ORDER-04 to FR-ORDER-07)
# --------------------------------------------------------------------------


@pytest.fixture
def placed_order(page: Page, shop_api: ForkMartApi) -> dict:
    """An order for 2 mugs to the UK, placed through the API by this browser's session."""
    shop_api.add_to_cart(MUG.id, 2)
    return shop_api.place_order(
        new_address("GB", full_name="Ada Lovelace"), "ada@example.test", "standard"
    )


def test_downloading_the_invoice(page: Page, placed_order, tmp_path):
    order = OrderPage(page).open_order(placed_order["id"])

    download = order.download_invoice()

    assert download.suggested_filename == f"invoice-{placed_order['id']}.txt"
    saved = tmp_path / download.suggested_filename
    download.save_as(saved)
    invoice = saved.read_text(encoding="utf-8")
    assert f"Order: {placed_order['id']}" in invoice
    assert "2 x Ember Ceramic Mug @ $14.50 = $29.00" in invoice
    assert "Billed to: Ada Lovelace <ada@example.test>" in invoice
    assert "Total: $39.79" in invoice  # 29.00 + 4.99 + 5.80


def test_cancelling_an_order(page: Page, placed_order):
    order = OrderPage(page).open_order(placed_order["id"])

    order.cancel(confirm=False)  # change of mind at the dialog
    expect(order.status).to_have_text("Confirmed")

    order.cancel(confirm=True)
    expect(order.status).to_have_text("Cancelled")
    expect(order.cancel_button).to_be_hidden()


@pytest.mark.parametrize(
    ("events", "status", "cancellable"),
    [
        (["pack"], "Packed", True),
        (["pack", "ship"], "Shipped", False),
        (["pack", "ship", "deliver"], "Delivered", False),
        (["pack", "ship", "deliver", "return"], "Returned", False),
    ],
    ids=["packed", "shipped", "delivered", "returned"],
)
def test_the_order_page_follows_the_order_life_cycle(
    page: Page, api: ForkMartApi, placed_order, events, status, cancellable
):
    for event in events:
        api.order_event(placed_order["id"], event)  # the warehouse, via the test hook

    order = OrderPage(page).open_order(placed_order["id"])

    expect(order.status).to_have_text(status)
    expect(order.cancel_button).to_be_visible(visible=cancellable)


def test_an_order_page_is_private_to_its_owner(page: Page, placed_order, new_context):
    stranger = new_context().new_page()
    response = stranger.goto(f"/orders/{placed_order['id']}")
    assert response is not None
    assert response.status == 404
    expect(stranger.get_by_role("heading", name="Page not found")).to_be_visible()

    invoice = stranger.request.get(f"/orders/{placed_order['id']}/invoice")
    assert invoice.status == 404
