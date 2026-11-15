# Module 13: Catalogue, search, filter and sort

> **Part 5: E-commerce flows** · about 4 hours
> **Code:** [`tests/m13_catalogue_and_search/test_catalogue.py`](../../tests/m13_catalogue_and_search/test_catalogue.py)
> **Requirements:** `FR-CAT-01` to `FR-CAT-07`, `NFR-SEC-01` in [`docs/store-requirements.md`](../../docs/store-requirements.md)

The catalogue is where most shopping journeys begin, and it is full of defects that survive a quick
look: a sort that is *nearly* right, a filter that forgets itself on page 2, a search that is
case-sensitive. "The page looks right" hides all of them. This module teaches you to test a listing
page properly, and shows how to pick assertions that notice what is *wrong* rather than only what is
*there*.

## Learning objectives

After this module you can:

1. Turn a requirement such as "sort by price" into assertions that cannot pass by accident.
2. Use **properties** (an *invariant* such as "the list is sorted") when you have no exact expected value.
3. Test pagination for the classic defects: duplicates, gaps and a lost filter.
4. Test search, including case, whitespace, no results and hostile input.
5. Test that filter and sort state live in the address bar, and can be shared.
6. Test stock labels with boundary values, using a fixture to control stock.
7. Show that a test would catch a bug, by switching a seeded defect on.

---

## 1. What can go wrong in a catalogue

Start a test plan with the failures that cost money or trust, not with the controls on the screen:

| Risk | Example | Customer impact |
|---|---|---|
| Wrong **sort** | "Price: high to low" shows low to high | Shopper concludes the cheapest option is the dearest |
| Wrong **search** | Case-sensitive; ignores descriptions; fails on a trailing space | "They do not sell it", so a lost sale |
| Lost or **duplicated** items | A product on two pages, or on none | Lost sales; confusion |
| **Filters** that do not combine, or lose state | Category + in-stock + search does not narrow | Wrong results, hard to trust |
| **Stale availability** | "In stock" for an item that is not | An order that cannot be fulfilled |
| **Unsafe** input | A search term runs as script | A security incident |
| **Unshareable** views | Filtered view is not in the URL | Cannot bookmark, share or use *Back* |

Each risk maps to requirements `FR-CAT-01` to `FR-CAT-07` and, for the unsafe case, `NFR-SEC-01`. The
test file's section headings follow the same order; the requirement ids are written next to them so
that traceability (Module 03) is a search away.

## 2. Assert something that can fail: count, content and order

The first test of the module checks the first page:

```python
def test_the_catalogue_lists_the_first_page_of_products(catalogue):
    expect(catalogue.cards).to_have_count(PAGE_SIZE)                       # 6 tiles
    expect(catalogue.result_count).to_have_text(f"{CATALOGUE_SIZE} products")
    expect(catalogue.page_status).to_have_text("Page 1 of 3")
    expect(catalogue.previous_button).to_be_disabled()                      # nothing before page 1
    expect(catalogue.next_button).to_be_enabled()
```

Every line checks a different failure. Notice the pairs: not only "Next is enabled" but also
"Previous is **disabled**". Navigation controls have two ends, and each end is a boundary.

A weaker test would assert only the count. The next one shows the cost of that:

```python
@pytest.mark.parametrize(("category", "expected_count"), [("Electronics", 5), ("Apparel", 3), ...])
def test_filter_by_category(catalogue, category, expected_count):
    catalogue.filter_by_category(category)
    expect(catalogue.cards).to_have_count(expected_count)
    expect(catalogue.cards.get_by_test_id("product-category")).to_have_text([category] * expected_count)
```

The count alone would pass if the filter showed the *wrong* five products. The second assertion checks
that **every tile shown really belongs to the category**. Whenever a test filters, ask: "if the
filter picked the wrong items, would this fail?" If not, add the assertion that makes it fail.

### The oracle problem and properties

For a sort, how do you know the expected order? You could hard-code the nine names, but then the test
breaks whenever the catalogue changes, and it duplicates the data it checks. This is the **oracle
problem** (Module 02): where does the expected value come from?

Often you do not need the exact answer; you need a **property** the answer must satisfy:

```python
def test_sort_by_price_low_to_high(catalogue):
    catalogue.sort_by("Price: low to high")
    prices = catalogue.prices()
    assert prices == sorted(prices)                       # the property: it is in order
    assert prices[0] == PRODUCTS.NOTEBOOK.price           # plus one anchor: the cheapest leads
```

`sorted(prices)` is computed in Python, from the page's own values, so the test needs no list of
expected prices and still catches any mis-ordering. The anchor assertion guards against a degenerate
pass (an empty list is "sorted"; so is a page that shows nothing). Property plus anchor is a very
effective pair, and it is the same idea as the *metamorphic* checks of Module 02.

Two sort tests are worth reading closely:

* `test_sort_by_name` compares with `sorted(names, key=str.lower)`: it states how names should be
  ordered (case-insensitively) and fails if the store disagrees.
* `test_sorting_is_kept_across_pages` checks that page 2 *continues* where page 1 ended: the first
  price on page 2 is no lower than the last on page 1. Sorting must apply to the **whole result set**
  (`FR-CAT-04`), not to each page, which is a mistake developers make when they sort *after* slicing.

## 3. Pagination: the classic defects

Pagination fails in three predictable ways, so test for those:

| Defect | Test |
|---|---|
| A product shown **twice** (once per page) | Collect all pages and compare the *set* with the list |
| A product **never** shown | The total across pages equals the catalogue size |
| A **filter lost** or a page out of range | Change a filter while on page 3 and check the result |

```python
def test_paging_through_everything_shows_each_product_exactly_once(catalogue):
    seen = []
    seen += catalogue.product_names()
    catalogue.go_to_next_page()
    expect(catalogue.page_status).to_have_text("Page 2 of 3")      # <- wait for the new page
    seen += catalogue.product_names()
    ...
    assert len(seen) == CATALOGUE_SIZE
    assert len(set(seen)) == CATALOGUE_SIZE, "a product appeared on two pages"
```

`len(seen) == N` finds *missing* items; `len(set(seen)) == N` finds *duplicates*. Both are needed.
Note the `expect(page_status)` line after each click: it is the **synchronisation point**. Without it
the test could read page 1's names a second time before page 2 had loaded (Module 09).

`test_changing_a_filter_returns_to_page_one` is a requirement stated as a test (`FR-CAT-05`): go to
page 2, filter to three products, and make sure you see "Page 1 of 1" rather than an empty page 2 of
nothing.

## 4. Search

Search is a string-matching feature, and string matching has a standard list of failure modes. Work
through it as a checklist:

| Check | Test | Why |
|---|---|---|
| Matches in the **name** | `search("jacket")` | The obvious case |
| Matches in the **description** | `search("battery")` finds both products whose *descriptions* mention it | Requirement `FR-CAT-02`; a second place to look |
| **Case** | `"mug"`, `"MUG"`, `"Mug"`, `"mUg"` | Case sensitivity is a very common defect |
| **Whitespace** | `"   notebook   "` | Users paste with spaces |
| **No match** | `"unicorn saddle"` | Must explain itself, not show a blank page |
| **Unusual or hostile** | `<script>`, `' OR '1'='1`, `%`, `日本語`, 300 characters | Robustness and security |
| **Singular and plural** | `"1 product"` vs `"2 products"` | Small copy bugs read as carelessness |

### Why four spellings of "mug"

The case test is parametrised over four spellings. That looks excessive until you break the product on
purpose. Switch on the seeded defect `search-case` (Section 8) and the search becomes case-sensitive.
Run the module and see which variants fail:

```text
FAILED test_search_ignores_case[chromium-MUG]
FAILED test_search_ignores_case[chromium-mUg]
        (the variants "Mug" and "mug" still pass)
```

Why do two of the four still pass with a broken search? `"Mug"` matches the product's *name*
("Ember Ceramic **Mug**") exactly, and `"mug"` matches the lowercase word in its *description*
("Hand-glazed stoneware **mug** that keeps ..."). With a case-sensitive search, each finds the
product by luck. Only the unnatural spellings `"MUG"` and `"mUg"` expose the defect.

If you had tested only `"Mug"` (the way the name is written) or only `"mug"` (the way people type),
the defect would slip through untouched. **A test with one "natural" example proves nothing about
case.** Choose inputs that would *distinguish* a correct implementation from a plausible wrong one.
This is error guessing (Module 02) applied to test data. It is also why exercise 3 exists.

### Hostile input

```python
dialogs = []
catalogue.page.on("dialog", lambda dialog: (dialogs.append(dialog.message), dialog.dismiss()))
catalogue.search("<script>alert(1)</script>")
expect(catalogue.no_results).to_be_visible()
expect(catalogue.error).to_be_hidden()
assert dialogs == [], "the search term was executed as script"
```

This is a small, honest security check for `NFR-SEC-01` ("text from users is displayed as text and
never interpreted as HTML or script"). If the page wrote the term into the HTML unescaped, the
`alert(1)` would run and open a **dialog**, which the listener records. The test registers the
listener *before* searching (Module 10) and asserts that no dialog occurred. It does not make the
site secure: real security testing is a discipline of its own. But it catches the most basic
mistake in thirty milliseconds, and a long input, `%` and non-Latin text check that the page copes
calmly with the unexpected.

## 5. Filters and combinations

Two filters (category, in-stock-only) plus search and sort are four controls that interact. You will
not test every combination, but you should test that **they combine** (`FR-CAT-03`):

```python
def test_filters_combine(catalogue):
    catalogue.filter_by_category("Electronics")
    catalogue.show_in_stock_only()
    catalogue.search("usb")
    assert catalogue.product_names() == [PRODUCTS.CHARGER.name]
```

One test with all three engaged finds the defect where applying one filter resets another. It is the
pragmatic version of combinatorial testing (Module 02): pick a *combined* scenario, not all 2⁴.

`test_clear_filters_restores_the_full_catalogue` goes the other way: apply everything, then check
that "Clear filters" returns **every** control to its default (empty search box, no category, sort
back to "featured"), not merely that the count is right.

## 6. The address bar is part of the feature

`FR-CAT-07` says a filtered view must be reflected in the URL so that it can be bookmarked, shared and
reloaded. Three tests cover the three behaviours:

```python
expect(page).to_have_url(re.compile(r"\?category=Apparel&sort=price-desc$"))      # state -> URL

catalogue = CataloguePage(page).open(q="e", category="Apparel", sort="price-asc", in_stock="1")
expect(catalogue.category_select).to_have_value("Apparel")                          # URL -> state

catalogue.page.reload()
expect(catalogue.category_select).to_have_value("Books & Stationery")               # survives reload
```

`open(**query)` on the page object (Module 12) is the tool: it **deep-links straight to the state
under test**, skipping four clicks, and it exercises the direction "URL to state" at the same time.
Deep links are also the fastest way to set up a test of a *different* feature, such as the tile
buttons, from a specific state.

## 7. Availability, and boundary values through the UI

`FR-CAT-06` defines the stock label in ranges: more than 5 is "In stock", 1 to 5 is "Only *n* left", 0 is
"Out of stock". Those are *equivalence classes* with boundaries at 0 | 1 and 5 | 6, exactly the
Module 02 technique, and the UI test applies it:

```python
@pytest.mark.parametrize(("stock", "label"),
    [(0, "Out of stock"), (1, "Only 1 left"), (5, "Only 5 left"), (6, "In stock")])
def test_stock_label_boundaries(page, set_stock, stock, label):
    set_stock(PRODUCTS.PLANTER.id, stock)                      # an API call: milliseconds
    product = ProductPage(page).open_product(PRODUCTS.PLANTER)
    expect(product.stock_label).to_have_text(label)
```

Four cases, each one **just either side of a boundary**, and each set up with `set_stock` (Module 11)
rather than a warehouse. The same rule has a unit-level version in Module 02; having both is
deliberate (Section 9). The related test checks that a sold-out tile's button is *disabled*:
**showing "Out of stock" is not enough if the button still works.**

Product detail pages get their own checks: the tile links to the right page, the breadcrumb
(`Home > Electronics > Aurora Wireless Headphones`) is correct and leads back to the category,
reviews show a count and an average ("2 reviews, average 4.5 out of 5"), a product *without* reviews
says so, and an unknown product address is a real **404**.

The last test is a small guard on **presentation**: every price on a tile must match
`\$\d{1,3}(,\d{3})*\.\d{2}`, which is a dollar sign, thousands separators, and exactly two decimals.
`re.fullmatch` (Module 04) is the right call: it demands the *whole* text match.

## 8. Does this test have teeth? Switch a defect on

A passing suite tells you nothing about whether it *could* fail. ForkMart can break itself on demand
(Module 20 covers this fully). Two defects belong to this module:

| Defect | Symptom | Caught by |
|---|---|---|
| `sort-price-desc` | "Price: high to low" actually sorts low to high | `test_sort_by_price_high_to_low` |
| `search-case` | Search only matches when the case is identical | `test_search_ignores_case[MUG]` and `[mUg]`, plus four other tests that search in a case that differs from the product name (6 in all) |

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Switch on one defect | `FORKMART_BUGS=sort-price-desc pytest tests/m13_catalogue_and_search` | `$env:FORKMART_BUGS = "sort-price-desc"; pytest tests\m13_catalogue_and_search` |
| Switch it off again | (it applied to that command only) | `Remove-Item Env:FORKMART_BUGS` |

Run it, watch the right test go red, then read the failure. If your own change to a test makes it
*stop* failing under the defect, you have weakened it.

## 9. Which layer should check this?

The sort and stock rules are also checked at lower layers: boundary values in Module 02's unit tests,
the sort order in Module 16's API tests. Why test them again in the browser? Because the **browser
test proves different things**: that the sort *control is wired to the right parameter*, that
the label is *displayed*, that the URL updates. The rule belongs at the lowest layer that can check it
(cheap and exhaustive); the browser tests check **the wiring and the presentation** (few and
representative). If every conceivable search variant were a browser test, the suite would crawl, so the browser
tests here pick a representative handful and leave the exhaustive variations to the faster layers.

## 10. Try it

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m13_catalogue_and_search -v` | `pytest tests\m13_catalogue_and_search -v` |
| Watch the paging test | `pytest tests/m13_catalogue_and_search -k paging --headed --slowmo 500` | `pytest tests\m13_catalogue_and_search -k paging --headed --slowmo 500` |
| Just the smoke test | `pytest tests/m13_catalogue_and_search -m smoke` | `pytest tests\m13_catalogue_and_search -m smoke` |
| Look at the store | `python -m store`, then open <http://127.0.0.1:5055/products> | the same |

Expect 44 tests to pass.

## Exercises

1. **Explore first.** Open the store and spend 15 minutes on the catalogue with a charter (Module 03):
   *"Explore search and filters with unusual input to discover how the page handles it."* Write down
   three behaviours you are unsure are correct. Check each against `FR-CAT-02`.
2. **Break it, watch it.** Switch on `sort-price-desc` and `search-case` (one at a time), run the
   module, and list the failing tests. Which *single* test would you remove if you wanted the defect
   to go unnoticed? (This is the question a weakened test answers.)
3. **A test with no teeth.** Change `test_search_ignores_case` so that it uses only `"Mug"`. Run it with
   `search-case` on. What happens? Restore it.
4. **Write one.** Add a test that sorts by "Name: A to Z" and checks that going to page 2 and back to
   page 1 keeps the order. Which requirement does it relate to?
5. **Find a missing case.** The module has no test for searching a *category name* (for example
   "apparel"). Read `FR-CAT-02`. Is it required? Decide, write the test or a note explaining why not.
6. **Pagination arithmetic.** With 14 products and six to a page, there are 3 pages, the last with 2.
   Change `PAGE_SIZE` thinking: what edge cases appear at 12 products? At 13? At 0? Which would you add?
7. **Locator review.** Open `framework/pages/catalogue_page.py` and, for each locator, say which of
   Module 08's rules it follows.

## Check your understanding

1. Why does `to_have_count(5)` alone not prove a category filter is right?
2. What is a property-based check for a sort, and why add an anchor?
3. What two assertions do you need to prove that every product appears exactly once across pages?
4. Why is one spelling of a search term not enough to test case-insensitivity?
5. What does the hostile-input test assert, and what does it deliberately *not* claim?
6. Why use `open(category=..., sort=...)` instead of clicking the controls?
7. Why test the stock label boundaries 0|1 and 5|6?
8. Why does the same rule appear in unit tests, API tests and a browser test?

<details>
<summary>Answers</summary>

1. It would pass if the filter returned the wrong five products. Also assert that each tile shows the
   chosen category.
2. Compare the page's values with `sorted(...)` of themselves (the property), and also check a known
   first item (the anchor) so that an empty or degenerate list cannot pass.
3. `len(seen) == N` (nothing missing) and `len(set(seen)) == N` (no duplicates).
4. A defective, case-sensitive search still matches the spelling that happens to equal the stored
   text. You need spellings that would *fail* in a wrong implementation.
5. That no script ran (no dialog opened), nothing crashed, and the shopper sees "no products". It does
   not claim the site is secure; it is a cheap check for the most basic injection mistake.
6. It reaches the state under test in one step, and it also tests the "URL to state" behaviour.
7. Boundaries are where off-by-one defects live: the class changes at those values.
8. Each layer proves something different: the rule (unit), the contract (API), the wiring and display
   (browser). The rule is tested exhaustively low and minimally high.
</details>

## Common mistakes

* **Asserting the count but not the content.**
* **A single, natural example** for a case or whitespace rule.
* **Reading the page straight after a click** instead of waiting for the new state (here:
  `page_status`).
* **Hard-coding the expected sorted list** instead of asserting the property.
* **Testing only the happy search** and none of: no results, spaces, unusual characters.
* **Testing the 60 variations in the browser** when one parametrised unit test would do.
* **Forgetting to restore stock** after a test changed it (use `set_stock`).
* **Treating the URL as an implementation detail.** It is a feature.

## Key takeaways

* Ask of every filter or sort test: *"if the feature were wrong, would this fail?"*
* Prefer properties (sorted, unique, belongs to category) plus an anchor to hard-coded expectations.
* Pagination: no duplicates, no gaps, filters reset the page, both ends of the navigation.
* Search: name, description, case, whitespace, empty result, hostile input.
* The URL is part of the feature; deep-link to set up a state.
* Switch a seeded defect on to prove that a test has teeth.

## Further reading

* ARIA search landmark and forms: <https://www.w3.org/WAI/ARIA/apg/patterns/landmarks/examples/search/>
* OWASP on cross-site scripting: <https://owasp.org/www-community/attacks/xss/>
* Playwright assertions: <https://playwright.dev/python/docs/test-assertions>

## Next

[Module 14: Cart and promotions](14-cart-and-promotions.md)
