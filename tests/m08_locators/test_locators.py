"""Module 08: locators, or how to find things on a page.

Lesson: course/03-playwright-core/08-locators.md

A locator is a *description* of how to find an element. Creating one does
nothing in the browser. Every time you act on it or assert on it, Playwright
looks the element up afresh, so a locator never goes "stale".

Order of preference (most resilient first):

    1. get_by_role          what the element IS and what it is called
    2. get_by_label         form fields, by their visible label
    3. get_by_placeholder   fields with no label (itself an accessibility smell)
    4. get_by_text          non-interactive text
    5. get_by_alt_text      images
    6. get_by_title         elements with a title attribute
    7. get_by_test_id       an explicit contract with the developers
    8. CSS / XPath          last resort: tied to page structure, breaks on redesign
"""

import re

import pytest
from playwright.sync_api import Error, Page, expect

from framework.data import PRODUCTS

# --------------------------------------------------------------------------
# 1. By role: the default choice
# --------------------------------------------------------------------------


def test_get_by_role_finds_elements_the_way_assistive_technology_does(page: Page):
    page.goto("/")

    # role = what kind of thing it is; name = its accessible name (usually its text).
    expect(page.get_by_role("heading", name="Featured products")).to_be_visible()
    expect(page.get_by_role("link", name="Browse all products")).to_be_visible()
    expect(page.get_by_role("button", name="Subscribe")).to_be_enabled()

    # Landmarks have roles too. <nav aria-label="Main"> is "navigation" named "Main".
    main_nav = page.get_by_role("navigation", name="Main")
    expect(main_nav.get_by_role("link", name="Support")).to_be_visible()

    # Headings can be narrowed by level: there must be exactly one <h1>.
    expect(page.get_by_role("heading", level=1)).to_have_count(1)


def test_the_accessible_name_is_not_always_the_visible_text(page: Page):
    """Each tile's button SHOWS "Add to cart" but is NAMED by its aria-label.

    That is deliberate: a screen-reader user hearing "Add to cart" four times
    could not tell the buttons apart. It also gives the test a name that is
    unique within a list (the mug can appear in two lists, so name the list too).
    """
    page.goto("/")
    featured = page.get_by_test_id("featured-products")
    button = featured.get_by_role("button", name="Add Ember Ceramic Mug to cart")
    expect(button).to_have_text("Add to cart")  # visible text
    expect(button).to_have_accessible_name("Add Ember Ceramic Mug to cart")


def test_name_matching_substring_exact_and_regex(page: Page):
    page.goto("/")
    nav = page.get_by_role("navigation", name="Main")

    # Default: case-insensitive substring. "account" matches "Create account".
    expect(nav.get_by_role("link", name="account")).to_have_text("Create account")
    # exact=True: the whole name, case-sensitive.
    expect(nav.get_by_role("link", name="Shop", exact=True)).to_have_count(1)
    expect(nav.get_by_role("link", name="shop", exact=True)).to_have_count(0)
    # A regular expression gives full control.
    expect(
        page.get_by_role("heading", name=re.compile(r"^top rated", re.IGNORECASE))
    ).to_be_visible()


# --------------------------------------------------------------------------
# 2-7. The other built-in locators
# --------------------------------------------------------------------------


def test_get_by_label_for_form_fields(page: Page):
    page.goto("/login")
    page.get_by_label("Email address").fill("demo@forkmart.test")
    page.get_by_label("Password").fill("Demo1234!")
    expect(page.get_by_label("Email address")).to_have_value("demo@forkmart.test")


def test_get_by_label_needs_exact_when_one_label_contains_another(page: Page):
    page.goto("/register")
    # "Password" is a substring of "Confirm password": two matches.
    expect(page.get_by_label("Password")).to_have_count(2)
    expect(page.get_by_label("Password", exact=True)).to_have_count(1)


def test_get_by_placeholder(page: Page):
    page.goto("/products")
    expect(page.get_by_placeholder("Search by name or description")).to_be_editable()


def test_get_by_text_for_static_content(page: Page):
    page.goto("/")
    expect(page.get_by_text("Flash offer:")).to_be_visible()
    # A regular expression copes with text that varies.
    expect(page.get_by_text(re.compile(r"Ends in \d\d:\d\d"))).to_be_visible()


def test_get_by_alt_text_for_images(page: Page):
    page.goto(PRODUCTS.MUG.url)
    expect(page.get_by_alt_text("Ember Ceramic Mug")).to_be_visible()


def test_get_by_title(page: Page, shop_api):
    shop_api.add_to_cart(PRODUCTS.MUG.id)
    page.goto("/checkout")
    # The payment iframe is identified by its title attribute.
    expect(page.get_by_title("Secure card payment")).to_be_visible()


def test_get_by_test_id_is_a_contract_with_the_developers(page: Page):
    """A data-testid attribute exists only for tests. Nobody changes it by
    accident during a redesign, and it works when there is no good role or
    text to hold on to (a number in a badge, one row among many)."""
    page.goto("/")
    expect(page.get_by_test_id("cart-count")).to_have_text("0")


def test_css_and_xpath_work_but_couple_the_test_to_the_markup(page: Page):
    page.goto("/")
    # These pass today. Rename a CSS class or wrap the heading in a <div> and
    # they break, although nothing a shopper can see has changed.
    expect(page.locator("ul[data-testid='featured-products'] > li.card")).to_have_count(4)
    expect(page.locator("xpath=//main//h1")).to_have_text("Everyday goods for curious testers")


# --------------------------------------------------------------------------
# Narrowing down: chaining, filtering, picking
# --------------------------------------------------------------------------


def test_chaining_searches_inside_another_locator(page: Page):
    page.goto("/")
    featured = page.get_by_test_id("featured-products")
    # Only the tiles inside the "featured" list, not the recommendations below it.
    expect(featured.get_by_test_id("product-card")).to_have_count(4)


def test_filter_by_text_picks_one_item_out_of_a_list(page: Page):
    page.goto("/")
    cards = page.get_by_test_id("featured-products").get_by_test_id("product-card")

    mug_card = cards.filter(has_text="Ember Ceramic Mug")

    expect(mug_card).to_have_count(1)
    expect(mug_card.get_by_test_id("product-price")).to_have_text("$14.50")
    # The button is found INSIDE the mug's tile, so it must be the mug's button.
    mug_card.get_by_role("button").click()
    expect(page.get_by_test_id("cart-count")).to_have_text("1")


def test_filter_by_a_descendant_and_by_its_absence(page: Page):
    page.goto("/products?category=Electronics")
    cards = page.get_by_test_id("product-card")
    expect(cards).to_have_count(5)

    sold_out_label = page.get_by_text("Out of stock", exact=True)
    expect(cards.filter(has=sold_out_label)).to_have_count(1)
    expect(cards.filter(has=sold_out_label).get_by_test_id("product-name")).to_have_text(
        PRODUCTS.WEBCAM_SOLD_OUT.name
    )
    expect(cards.filter(has_not=sold_out_label)).to_have_count(4)
    expect(cards.filter(has_not_text="Out of stock")).to_have_count(4)


def test_first_last_and_nth_pick_by_position(page: Page):
    """Positions are fragile (they change when the list is reordered), so use
    them only when the ORDER is what you are testing."""
    page.goto("/products?sort=price-asc")
    names = page.get_by_test_id("product-grid").get_by_test_id("product-name")
    expect(names.first).to_have_text(PRODUCTS.NOTEBOOK.name)  # cheapest
    expect(names.nth(1)).to_have_text(PRODUCTS.MUG.name)  # nth() counts from 0
    expect(names.last).to_have_text(PRODUCTS.BOOK.name)  # the 6th cheapest ends page 1


def test_asserting_on_a_whole_list_at_once(page: Page):
    page.goto("/")
    names = page.get_by_test_id("featured-products").get_by_test_id("product-name")
    # A list of expected texts checks the count AND the order in one assertion.
    expect(names).to_have_text(
        [
            "Aurora Wireless Headphones",
            "Nimbus Bluetooth Speaker",
            "Ember Ceramic Mug",
            "Trailhead Rain Jacket",
        ]
    )


def test_and_or_combine_locators(page: Page):
    page.goto("/")
    # and_: must match BOTH descriptions.
    subscribe = page.get_by_role("button").and_(page.get_by_text("Subscribe"))
    expect(subscribe).to_have_count(1)

    # or_: matches EITHER. Useful when a page can legitimately be in two states.
    signed_in_or_out = page.get_by_role("link", name="Sign in").or_(
        page.get_by_role("button", name="Sign out")
    )
    expect(signed_in_or_out).to_be_visible()


# --------------------------------------------------------------------------
# Strictness
# --------------------------------------------------------------------------


def test_strict_mode_refuses_to_guess(page: Page):
    """An action on a locator that matches several elements is an ERROR.

    Selenium would quietly click the first match. Playwright stops and tells
    you the locator is ambiguous, which is nearly always a bug in the test.
    """
    page.goto("/")
    ambiguous = page.get_by_role("button", name="to cart")  # matches every tile's button

    with pytest.raises(Error, match="strict mode violation"):
        ambiguous.click()

    # Assertions about the whole set are fine, and so is choosing one on purpose.
    expect(ambiguous).to_have_count(7)  # 4 featured + 3 recommended
    expect(ambiguous.first).to_be_enabled()


def test_a_locator_is_lazy_and_never_stale(page: Page):
    """The locator is created BEFORE the page is even opened. It is resolved
    each time it is used, so it keeps working after the page redraws itself."""
    count = page.get_by_test_id("result-count")

    page.goto("/products")
    expect(count).to_have_text("14 products")

    page.get_by_label("Category").select_option("Apparel")  # the grid is rebuilt
    expect(count).to_have_text("3 products")  # same locator object, new content


# --------------------------------------------------------------------------
# Frames
# --------------------------------------------------------------------------


def test_elements_inside_an_iframe_need_a_frame_locator(page: Page, shop_api):
    shop_api.add_to_cart(PRODUCTS.MUG.id)
    page.goto("/checkout")

    # The card form is a separate document. The page itself cannot see into it:
    expect(page.get_by_label("Card number")).to_have_count(0)

    # frame_locator() steps inside; from there everything works as usual.
    card_frame = page.frame_locator("iframe[title='Secure card payment']")
    card_frame.get_by_label("Card number").fill("4242 4242 4242 4242")
    expect(card_frame.get_by_label("Card number")).to_have_value("4242 4242 4242 4242")
