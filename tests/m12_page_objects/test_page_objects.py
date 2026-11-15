"""Module 12: the Page Object Model and components.

Lesson: course/04-framework-design/12-page-object-model.md

Compare the test below with the ones in Modules 07 to 09. There is not a
single locator in it. It reads as a description of what a shopper does, and
when the checkout page is redesigned only ``framework/pages/checkout_page.py``
has to change, not every test that buys something.
"""

import re
from decimal import Decimal

import pytest
from playwright.sync_api import Page, expect

from framework.components import ProductCard
from framework.data import CARD_VALID, PRODUCTS, new_address, new_shopper
from framework.pages import (
    CartPage,
    CataloguePage,
    CheckoutPage,
    HomePage,
    OrderPage,
    ProductPage,
)


@pytest.mark.smoke
def test_a_guest_finds_a_product_and_buys_it(page: Page):
    """The single most valuable test in the suite: can a visitor give us money?"""
    shopper, address = new_shopper(), new_address("US")

    # Find the product.
    home = HomePage(page).open()
    home.browse_all_link.click()
    catalogue = CataloguePage(page)
    catalogue.search("mug")
    catalogue.card(PRODUCTS.MUG.name).open()

    # Put two in the cart.
    product = ProductPage(page)
    expect(product.heading).to_have_text(PRODUCTS.MUG.name)
    product.add_to_cart(quantity=2)
    expect(product.header.cart_count).to_have_text("2")

    # Review the cart.
    product.header.open_cart()
    cart = CartPage(page)
    expect(cart.line(PRODUCTS.MUG.name).line_total).to_have_text("$29.00")
    cart.proceed_to_checkout()

    # Pay and place the order.
    checkout = CheckoutPage(page)
    checkout.fill_contact(shopper.email)
    checkout.fill_address(address)
    checkout.pay_by_card(CARD_VALID)
    expect(checkout.payment_status).to_have_text("Card ending 4242 authorised.")
    order = checkout.place_order()

    # 2 x 14.50 = 29.00; delivery 4.99; US tax 8% of 29.00 = 2.32; total 36.31
    expect(order.order_id).to_have_text(re.compile(r"^FM-\d{6}$"))
    expect(order.status).to_have_text("Confirmed")
    expect(order.confirmation).to_contain_text(shopper.email)
    expect(order.summary.total).to_have_text("$36.31")
    expect(order.header.cart_count).to_have_text("0")


def test_methods_speak_the_language_of_the_shopper(page: Page):
    """A page object's methods are things a person does ("search", "sort by"),
    not things a browser does ("click", "fill")."""
    catalogue = CataloguePage(page).open()

    catalogue.filter_by_category("Apparel")
    catalogue.sort_by("Price: low to high")

    assert catalogue.product_names() == [
        PRODUCTS.TEE.name,
        PRODUCTS.BEANIE.name,
        PRODUCTS.JACKET.name,
    ]
    assert catalogue.prices() == [Decimal("19.99"), Decimal("24.00"), Decimal("149.00")]


def test_open_accepts_a_query_string(page: Page):
    """Deep-link straight to the state under test instead of clicking to it."""
    catalogue = CataloguePage(page).open(category="Electronics", sort="price-desc")
    expect(catalogue.category_select).to_have_value("Electronics")
    assert catalogue.product_names()[0] == PRODUCTS.HEADPHONES.name


def test_a_component_models_one_part_of_a_page(page: Page):
    """ProductCard wraps ONE tile. Its locators are relative to that tile, so
    the same class describes all four featured products."""
    home = HomePage(page).open()

    mug = home.featured(PRODUCTS.MUG.name)
    jacket = home.featured(PRODUCTS.JACKET.name)

    expect(mug.price).to_have_text("$14.50")
    expect(mug.category).to_have_text("Home & Kitchen")
    expect(jacket.price).to_have_text("$149.00")

    mug.add_to_cart()
    jacket.add_to_cart()
    expect(home.header.cart_count).to_have_text("2")


def test_a_component_can_be_built_from_any_locator(page: Page):
    home = HomePage(page).open()
    first_recommendation = ProductCard(home.recommendation_cards.first)
    # The highest-rated product that can be bought.
    expect(first_recommendation.name).to_have_text(PRODUCTS.BOOK.name)


def test_the_header_component_is_shared_by_every_page_object(page: Page, shop_api):
    shop_api.add_to_cart(PRODUCTS.NOTEBOOK.id)
    for page_object in (HomePage(page), CataloguePage(page), CartPage(page)):
        page_object.open()
        expect(page_object.header.cart_count).to_have_text("1")


def test_assertions_stay_in_the_test_not_in_the_page_object(page: Page, shop_api):
    """The same page object serves the happy path and the error path, because
    it exposes locators and leaves the judging to the test."""
    shop_api.add_to_cart(PRODUCTS.MUG.id)
    cart = CartPage(page).open()

    cart.apply_promo("WELCOME10")
    expect(cart.promo_message).to_have_text("WELCOME10 applied: 10% off your order.")

    cart.apply_promo("NOSUCHCODE")
    expect(cart.promo_message).to_have_text("Promo code not recognised.")


def test_reading_values_to_calculate_with(page: Page, shop_api):
    """Use expect() when you know the exact text; use read() when the test
    must do arithmetic with what the page shows."""
    shop_api.add_to_cart(PRODUCTS.TEE.id, 2)
    shop_api.add_to_cart(PRODUCTS.NOTEBOOK.id, 1)
    cart = CartPage(page).open()

    totals = cart.summary.read()

    assert totals.subtotal == 2 * PRODUCTS.TEE.price + PRODUCTS.NOTEBOOK.price
    assert totals.total == totals.subtotal - totals.discount + totals.shipping


def test_a_page_object_method_returns_the_next_page(page: Page, shop_api):
    """place_order() returns an OrderPage: the test follows the shopper."""
    shop_api.add_to_cart(PRODUCTS.NOTEBOOK.id)
    checkout = CheckoutPage(page).open()

    order = checkout.checkout_as("guest@example.test", new_address("GB"))

    assert isinstance(order, OrderPage)
    expect(order.delivery_address).to_contain_text("United Kingdom")
