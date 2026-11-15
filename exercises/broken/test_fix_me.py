"""Six broken tests. Each fails for a different, common reason. Fix the TESTS.

Instructions: exercises/README.md
Run:          pytest exercises/broken
"""

from playwright.sync_api import Page, expect

from framework.api import ForkMartApi
from framework.data import PRODUCTS


def test_exercise_1_add_the_mug_from_the_home_page(page: Page):
    """Expected: the mug is added and the badge shows 1."""
    page.goto("/")
    page.get_by_role("button", name="to cart").click()
    expect(page.get_by_test_id("cart-count")).to_have_text("1")


def test_exercise_2_the_mug_has_three_reviews(page: Page):
    """Expected: three reviews are shown on the mug's page."""
    page.goto(PRODUCTS.MUG.url)
    assert page.get_by_test_id("review").count() == 3


def test_exercise_3_emptying_the_cart(page: Page, shop_api: ForkMartApi):
    """Expected: after "Empty cart" the empty-cart message is shown."""
    shop_api.add_to_cart(PRODUCTS.MUG.id, 2)
    page.goto("/cart")
    page.get_by_role("button", name="Empty cart").click()
    expect(page.get_by_test_id("cart-empty")).to_be_visible()


def test_exercise_4_typing_a_card_number(page: Page, shop_api: ForkMartApi):
    """Expected: the card number field holds what was typed."""
    shop_api.add_to_cart(PRODUCTS.MUG.id)
    page.goto("/checkout")
    page.get_by_label("Card number").fill("4242 4242 4242 4242")
    expect(page.get_by_label("Card number")).to_have_value("4242 4242 4242 4242")


def test_exercise_5_seven_tees_cost_139_93(page: Page, shop_api: ForkMartApi):
    """Expected: the subtotal on the cart page equals 7 x the unit price."""
    shop_api.add_to_cart(PRODUCTS.TEE.id, 7)
    page.goto("/cart")
    expect(page.get_by_test_id("cart-line")).to_have_count(1)
    unit_price = float(page.get_by_test_id("unit-price").inner_text().lstrip("$"))
    subtotal = float(page.get_by_test_id("subtotal").inner_text().lstrip("$"))
    assert unit_price * 7 == subtotal


def test_exercise_6_paying_with_forkpay(page: Page, shop_api: ForkMartApi):
    """Expected: after approving in ForkPay, the checkout shows the wallet as authorised."""
    shop_api.add_to_cart(PRODUCTS.MUG.id)
    page.goto("/checkout")
    page.get_by_role("button", name="Pay with ForkPay").click()
    page.get_by_role("button", name="Approve payment").click()
    expect(page.get_by_test_id("payment-status")).to_have_text("ForkPay wallet authorised.")
