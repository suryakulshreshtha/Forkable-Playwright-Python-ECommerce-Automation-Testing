"""Solutions to exercises/broken/test_fix_me.py, with the diagnosis for each.

Try the exercises before you read this file.
Run:  pytest exercises/solutions
"""

from decimal import Decimal

from playwright.sync_api import Page, expect

from framework.api import ForkMartApi
from framework.data import PRODUCTS
from framework.utils.money import parse_money


def test_exercise_1_add_the_mug_from_the_home_page(page: Page):
    """DIAGNOSIS: "strict mode violation ... resolved to N elements".

    name="to cart" is a substring of every tile's button name, so the locator
    was ambiguous and Playwright refused to guess. (N is 4 when the page has
    only its featured tiles, and 7 once the "Top rated" list has loaded too.)
    Name the product you mean, AND the section: the mug can sit in both lists,
    so even its full name would be ambiguous on a slow run.
    """
    page.goto("/")
    featured = page.get_by_test_id("featured-products")
    featured.get_by_role("button", name="Add Ember Ceramic Mug to cart").click()
    expect(page.get_by_test_id("cart-count")).to_have_text("1")


def test_exercise_2_the_mug_has_three_reviews(page: Page):
    """DIAGNOSIS: "assert 0 == 3".

    count() answers about this instant, and the reviews arrive a quarter of a
    second after the page. A web-first assertion retries until they are there.
    """
    page.goto(PRODUCTS.MUG.url)
    expect(page.get_by_test_id("review")).to_have_count(3)


def test_exercise_3_emptying_the_cart(page: Page, shop_api: ForkMartApi):
    """DIAGNOSIS: the empty-cart message never appears; the trace shows a
    "confirm" dialog that was dismissed.

    Playwright answers "Cancel" to dialogs unless a handler says otherwise,
    and the handler must be registered before the click that opens the dialog.
    """
    shop_api.add_to_cart(PRODUCTS.MUG.id, 2)
    page.goto("/cart")
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Empty cart").click()
    expect(page.get_by_test_id("cart-empty")).to_be_visible()


def test_exercise_4_typing_a_card_number(page: Page, shop_api: ForkMartApi):
    """DIAGNOSIS: "Timeout ... waiting for get_by_label("Card number")".

    The field is visible on screen, yet the page cannot find it, because it
    lives in another document inside an <iframe>. Step into the frame first.
    """
    shop_api.add_to_cart(PRODUCTS.MUG.id)
    page.goto("/checkout")
    card_frame = page.frame_locator("iframe[title='Secure card payment']")
    card_frame.get_by_label("Card number").fill("4242 4242 4242 4242")
    expect(card_frame.get_by_label("Card number")).to_have_value("4242 4242 4242 4242")


def test_exercise_5_seven_tees_cost_139_93(page: Page, shop_api: ForkMartApi):
    """DIAGNOSIS: "assert 139.92999999999998 == 139.93".

    The page is right; the test's arithmetic is wrong. 19.99 has no exact
    binary representation, so float multiplication drifts. Money is Decimal.
    """
    shop_api.add_to_cart(PRODUCTS.TEE.id, 7)
    page.goto("/cart")
    expect(page.get_by_test_id("cart-line")).to_have_count(1)
    unit_price = parse_money(page.get_by_test_id("unit-price").inner_text())
    subtotal = parse_money(page.get_by_test_id("subtotal").inner_text())
    assert unit_price * 7 == subtotal == Decimal("139.93")


def test_exercise_6_paying_with_forkpay(page: Page, shop_api: ForkMartApi):
    """DIAGNOSIS: "Timeout ... waiting for get_by_role("button", name="Approve payment")".

    ForkPay opens in a NEW window. `page` still refers to the checkout tab,
    where no such button exists. Catch the new page with expect_popup().
    """
    shop_api.add_to_cart(PRODUCTS.MUG.id)
    page.goto("/checkout")
    with page.expect_popup() as popup_info:
        page.get_by_role("button", name="Pay with ForkPay").click()
    popup = popup_info.value
    popup.get_by_role("button", name="Approve payment").click()
    expect(page.get_by_test_id("payment-status")).to_have_text("ForkPay wallet authorised.")
