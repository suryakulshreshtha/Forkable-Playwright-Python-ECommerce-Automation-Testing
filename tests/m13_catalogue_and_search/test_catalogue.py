"""Module 13: testing the catalogue. Search, filter, sort and pagination.

Lesson: course/05-ecommerce-flows/13-catalogue-search-filter-sort.md

Requirements covered: FR-CAT-01 to FR-CAT-07, and NFR-SEC-01 for hostile
search terms (docs/store-requirements.md).

The catalogue is where most shopping journeys start, and where "the page
looks right" hides the most defects: a sort that is nearly right, a filter
that forgets itself on page 2, a search that is case-sensitive.
"""

import re
from decimal import Decimal

import pytest
from playwright.sync_api import Page, expect

from framework.data import PRODUCTS
from framework.data.products import CATALOGUE_SIZE, PAGE_SIZE
from framework.pages import CataloguePage, ProductPage


@pytest.fixture
def catalogue(page: Page) -> CataloguePage:
    """An opened catalogue page: shared setup for most tests in this file."""
    return CataloguePage(page).open()


# --------------------------------------------------------------------------
# Listing and pagination (FR-CAT-01, FR-CAT-05)
# --------------------------------------------------------------------------


@pytest.mark.smoke
def test_the_catalogue_lists_the_first_page_of_products(catalogue: CataloguePage):
    expect(catalogue.cards).to_have_count(PAGE_SIZE)
    expect(catalogue.result_count).to_have_text(f"{CATALOGUE_SIZE} products")
    expect(catalogue.page_status).to_have_text("Page 1 of 3")
    expect(catalogue.previous_button).to_be_disabled()
    expect(catalogue.next_button).to_be_enabled()


def test_paging_through_everything_shows_each_product_exactly_once(catalogue: CataloguePage):
    """The classic pagination defects are a product shown twice and a product
    never shown. Collect every page and compare with the whole catalogue."""
    seen: list[str] = []
    seen += catalogue.product_names()
    catalogue.go_to_next_page()
    expect(catalogue.page_status).to_have_text("Page 2 of 3")
    seen += catalogue.product_names()
    catalogue.go_to_next_page()
    expect(catalogue.page_status).to_have_text("Page 3 of 3")
    seen += catalogue.product_names()

    assert len(seen) == CATALOGUE_SIZE
    assert len(set(seen)) == CATALOGUE_SIZE, "a product appeared on two pages"
    expect(catalogue.cards).to_have_count(CATALOGUE_SIZE - 2 * PAGE_SIZE)  # 2 on the last page
    expect(catalogue.next_button).to_be_disabled()


def test_previous_goes_back_a_page(catalogue: CataloguePage):
    first_page = catalogue.product_names()
    catalogue.go_to_next_page()
    assert catalogue.product_names() != first_page
    catalogue.go_to_previous_page()
    assert catalogue.product_names() == first_page


def test_changing_a_filter_returns_to_page_one(catalogue: CataloguePage):
    """Otherwise a shopper on page 3 who filters down to 3 results sees an empty page."""
    catalogue.go_to_next_page()
    catalogue.filter_by_category("Apparel")
    expect(catalogue.page_status).to_have_text("Page 1 of 1")
    expect(catalogue.cards).to_have_count(3)


# --------------------------------------------------------------------------
# Search (FR-CAT-02)
# --------------------------------------------------------------------------


def test_search_matches_product_names(catalogue: CataloguePage):
    catalogue.search("jacket")
    assert catalogue.product_names() == [PRODUCTS.JACKET.name]
    expect(catalogue.result_count).to_have_text("1 product")  # singular


def test_search_also_matches_descriptions(catalogue: CataloguePage):
    """Neither name contains "battery"; both descriptions do."""
    catalogue.search("battery")
    assert set(catalogue.product_names()) == {PRODUCTS.HEADPHONES.name, PRODUCTS.SPEAKER.name}


@pytest.mark.parametrize("term", ["mug", "MUG", "Mug", "mUg"])
def test_search_ignores_case(catalogue: CataloguePage, term):
    catalogue.search(term)
    assert catalogue.product_names() == [PRODUCTS.MUG.name]


def test_search_ignores_surrounding_spaces(catalogue: CataloguePage):
    catalogue.search("   notebook   ")
    assert catalogue.product_names() == [PRODUCTS.NOTEBOOK.name]


def test_a_search_with_no_matches_explains_itself(catalogue: CataloguePage):
    catalogue.search("unicorn saddle")
    expect(catalogue.cards).to_have_count(0)
    expect(catalogue.no_results).to_be_visible()
    expect(catalogue.result_count).to_have_text("0 products")
    expect(catalogue.next_button).to_be_disabled()


@pytest.mark.parametrize(
    "term",
    [
        pytest.param("<script>alert(1)</script>", id="script-tag"),
        pytest.param("' OR '1'='1", id="sql-fragment"),
        pytest.param("%", id="percent"),
        pytest.param("日本語", id="non-latin"),
        pytest.param("a" * 300, id="very-long"),
    ],
)
def test_hostile_or_unusual_search_terms_are_handled_calmly(catalogue: CataloguePage, term):
    """A basic security and robustness check: nothing is executed, nothing
    crashes, and the shopper simply sees "no products"."""
    dialogs = []
    catalogue.page.on("dialog", lambda dialog: (dialogs.append(dialog.message), dialog.dismiss()))

    catalogue.search(term)

    expect(catalogue.no_results).to_be_visible()
    expect(catalogue.error).to_be_hidden()
    assert dialogs == [], "the search term was executed as script"


# --------------------------------------------------------------------------
# Filters (FR-CAT-03)
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("category", "expected_count"),
    [("Electronics", 5), ("Home & Kitchen", 4), ("Apparel", 3), ("Books & Stationery", 2)],
)
def test_filter_by_category(catalogue: CataloguePage, category, expected_count):
    catalogue.filter_by_category(category)
    expect(catalogue.cards).to_have_count(expected_count)
    # Every tile shown really belongs to the category (not just "the count looks right").
    expect(catalogue.cards.get_by_test_id("product-category")).to_have_text(
        [category] * expected_count
    )


def test_in_stock_only_hides_sold_out_products(catalogue: CataloguePage):
    catalogue.show_in_stock_only()
    expect(catalogue.result_count).to_have_text("13 products")
    catalogue.search("webcam")
    expect(catalogue.no_results).to_be_visible()


def test_filters_combine(catalogue: CataloguePage):
    catalogue.filter_by_category("Electronics")
    catalogue.show_in_stock_only()
    catalogue.search("usb")
    assert catalogue.product_names() == [PRODUCTS.CHARGER.name]


def test_clear_filters_restores_the_full_catalogue(catalogue: CataloguePage):
    catalogue.filter_by_category("Apparel")
    catalogue.sort_by("Name: A to Z")
    catalogue.search("tee")
    expect(catalogue.cards).to_have_count(1)

    catalogue.clear_filters()

    expect(catalogue.result_count).to_have_text(f"{CATALOGUE_SIZE} products")
    expect(catalogue.search_box).to_be_empty()
    expect(catalogue.category_select).to_have_value("")
    expect(catalogue.sort_select).to_have_value("featured")


# --------------------------------------------------------------------------
# Sorting (FR-CAT-04)
# --------------------------------------------------------------------------


def test_sort_by_price_low_to_high(catalogue: CataloguePage):
    catalogue.sort_by("Price: low to high")
    prices = catalogue.prices()
    assert prices == sorted(prices)
    assert prices[0] == PRODUCTS.NOTEBOOK.price  # the cheapest product leads


def test_sort_by_price_high_to_low(catalogue: CataloguePage):
    catalogue.sort_by("Price: high to low")
    prices = catalogue.prices()
    assert prices == sorted(prices, reverse=True)
    assert prices[0] == PRODUCTS.JACKET.price  # the dearest product leads


def test_sort_by_name(catalogue: CataloguePage):
    catalogue.sort_by("Name: A to Z")
    names = catalogue.product_names()
    assert names == sorted(names, key=str.lower)
    assert names[0] == PRODUCTS.HEADPHONES.name  # "Aurora ..."


def test_sort_by_rating_puts_the_best_first(catalogue: CataloguePage):
    catalogue.sort_by("Top rated")
    assert catalogue.product_names()[:2] == [PRODUCTS.BOOK.name, PRODUCTS.MUG.name]


def test_sorting_is_kept_across_pages(catalogue: CataloguePage):
    """Page 2 must continue where page 1 stopped, not start a new order."""
    catalogue.sort_by("Price: low to high")
    last_of_page_one = catalogue.prices()[-1]
    catalogue.go_to_next_page()
    assert catalogue.prices()[0] >= last_of_page_one


# --------------------------------------------------------------------------
# The address bar mirrors the filters (FR-CAT-07)
# --------------------------------------------------------------------------


def test_filters_are_written_to_the_address_bar(catalogue: CataloguePage):
    catalogue.filter_by_category("Apparel")
    catalogue.sort_by("Price: high to low")
    expect(catalogue.page).to_have_url(re.compile(r"\?category=Apparel&sort=price-desc$"))


def test_a_shared_link_restores_the_same_view(page: Page):
    catalogue = CataloguePage(page).open(q="e", category="Apparel", sort="price-asc", in_stock="1")
    expect(catalogue.search_box).to_have_value("e")
    expect(catalogue.category_select).to_have_value("Apparel")
    expect(catalogue.sort_select).to_have_value("price-asc")
    expect(catalogue.in_stock_checkbox).to_be_checked()
    assert catalogue.product_names() == [
        PRODUCTS.TEE.name,
        PRODUCTS.BEANIE.name,
        PRODUCTS.JACKET.name,
    ]


def test_the_view_survives_a_reload(catalogue: CataloguePage):
    catalogue.filter_by_category("Books & Stationery")
    catalogue.page.reload()
    expect(catalogue.category_select).to_have_value("Books & Stationery")
    expect(catalogue.cards).to_have_count(2)


# --------------------------------------------------------------------------
# Availability (FR-CAT-06)
# --------------------------------------------------------------------------


def test_a_sold_out_product_is_labelled_and_cannot_be_added(catalogue: CataloguePage):
    catalogue.search("webcam")
    card = catalogue.card(PRODUCTS.WEBCAM_SOLD_OUT.name)
    expect(card.stock_label).to_have_text("Out of stock")
    expect(card.add_button).to_be_disabled()


def test_low_stock_is_announced(catalogue: CataloguePage):
    catalogue.search("blanket")
    expect(catalogue.card(PRODUCTS.BLANKET_LOW_STOCK.name).stock_label).to_have_text("Only 3 left")


@pytest.mark.parametrize(
    ("stock", "label"),
    [(0, "Out of stock"), (1, "Only 1 left"), (5, "Only 5 left"), (6, "In stock")],
)
def test_stock_label_boundaries(page: Page, set_stock, stock, label):
    """Boundary value analysis (Module 02) applied through the UI: the label
    changes at 0|1 and at 5|6."""
    set_stock(PRODUCTS.PLANTER.id, stock)
    product = ProductPage(page).open_product(PRODUCTS.PLANTER)
    expect(product.stock_label).to_have_text(label)


# --------------------------------------------------------------------------
# Product detail page
# --------------------------------------------------------------------------


def test_a_tile_links_to_its_product_page(catalogue: CataloguePage):
    catalogue.search("headphones")
    catalogue.card(PRODUCTS.HEADPHONES.name).open()

    product = ProductPage(catalogue.page)
    expect(catalogue.page).to_have_url(re.compile(rf"{PRODUCTS.HEADPHONES.url}$"))
    expect(product.heading).to_have_text(PRODUCTS.HEADPHONES.name)
    expect(product.price).to_have_text("$129.00")
    expect(product.description).to_contain_text("30 hours of battery life")
    expect(product.breadcrumb.get_by_role("listitem")).to_have_text(
        ["Home", "Electronics", PRODUCTS.HEADPHONES.name]
    )


def test_the_breadcrumb_leads_back_to_the_category(page: Page):
    product = ProductPage(page).open_product(PRODUCTS.TEE)
    product.breadcrumb.get_by_role("link", name="Apparel").click()
    expect(CataloguePage(page).category_select).to_have_value("Apparel")


def test_reviews_show_an_average(page: Page):
    product = ProductPage(page).open_product(PRODUCTS.HEADPHONES)
    expect(product.reviews).to_have_count(2)
    expect(product.reviews_summary).to_have_text("2 reviews, average 4.5 out of 5")


def test_a_product_without_reviews_says_so(page: Page):
    product = ProductPage(page).open_product(PRODUCTS.TEE)
    expect(product.reviews_empty).to_be_visible()
    expect(product.reviews).to_have_count(0)


def test_an_unknown_product_is_a_404(page: Page):
    response = page.goto("/products/no-such-product")
    assert response is not None
    assert response.status == 404
    expect(page.get_by_role("heading", name="Page not found")).to_be_visible()


def test_prices_on_tiles_match_the_product_data(catalogue: CataloguePage):
    """Every displayed price has exactly two decimals and a dollar sign."""
    for text in catalogue.cards.get_by_test_id("product-price").all_inner_texts():
        assert re.fullmatch(r"\$\d{1,3}(,\d{3})*\.\d{2}", text), text
    assert Decimal("14.50") in catalogue.prices()  # the featured mug is on page 1
