# Module 14: Cart and promotions

> **Part 5: E-commerce flows** · about 4 hours
> **Code:** [`tests/m14_cart_and_promotions/test_cart.py`](../../tests/m14_cart_and_promotions/test_cart.py)
> **Requirements:** `FR-CART-01` to `FR-CART-07`, `FR-PROMO-01` to `FR-PROMO-05`, `FR-PRICE-01` to `FR-PRICE-05` in [`docs/store-requirements.md`](../../docs/store-requirements.md)

The cart is the first place where the shop does **arithmetic with the shopper's money**. A wrong
total is not a cosmetic bug: undercharge and the business loses money, overcharge and you have a
refund, a support ticket and a lost customer. It is also where several rules meet (quantity limits,
stock, discounts, delivery thresholds), and defects hide in the *interactions* between them.

## Learning objectives

After this module you can:

1. Set up a test's starting state through the **API** and use the UI only for what the test is about.
2. Test numeric boundaries (0 | 1 and 10 | 11) through the UI, including what the screen shows after a *rejected* change.
3. Check totals two ways: exact examples, and an **invariant** recalculated by the test.
4. Test promotion codes: valid, case and spaces, refused (with a specific reason), replaced, removed.
5. Find rule interactions with a decision table (a discount that takes free delivery away).
6. Test persistence and isolation with browser contexts (two shoppers, one store).
7. Prove, with seeded defects, that these tests have teeth.

---

## 1. Fill the cart through the API, not the UI

Look at the docstring at the top of the test file. Every test that is **not about adding to the
cart** fills the cart with `shop_api.add_to_cart(...)` and then opens the cart page:

```python
@pytest.fixture
def cart_with_two_mugs(page: Page, shop_api: ForkMartApi) -> CartPage:
    shop_api.add_to_cart(MUG.id, 2)          # one HTTP call
    return CartPage(page).open()             # start exactly where the test's subject starts
```

Why? Compare two ways to test "a promo code takes 10% off":

| | Through the UI | Through the API, then the UI |
|---|---|---|
| Steps before the interesting part | home, product page, choose quantity, click add, open cart | one request |
| Time | seconds | milliseconds |
| Fails if the product page is broken | **yes**, so one defect fails 40 tests | no |
| Tells you what is wrong | poorly | precisely |

The principle is **test one thing**: a test about promo codes should fail only when promo codes are
broken. The *only* tests that click through the product page are those whose subject *is* adding
(`test_adding_from_the_product_page`, `test_adding_the_same_product_again_increases_the_line`).

Two fixtures make this possible (Module 11). `shop_api` shares the **browser's cookies**, so the
cart you fill by API is the cart the page shows. The plain `api` fixture has its *own* cookies and
would fill a different visitor's cart, which is exactly what the isolation test at the end relies on.

## 2. Adding and the badge (`FR-CART-01`)

Three behaviours, each one a possible defect:

* Adding a product **already in the cart** increases the line; it does not create a second line.
  The test asserts `lines` has count **1** *and* that the quantity is 5 (2 + 3).
* The header badge counts **units, not lines**: 3 mugs and 1 notebook are 2 lines but **4** items.
  The test also checks the *accessible name*, `"Cart, 4 items"`, because a screen-reader user hears
  that, not the digit (Module 19).
* Lines appear **in the order added**. A rule nobody states until it breaks.

`test_adding_from_the_product_page` also asserts `response.status == 201`. The page object's
`add_to_cart` returns the network response (Module 12) so a UI test can check the contract in the same
breath as the screen. The toast text is asserted as `"... to your cart.×"` because the toast's close
button contributes the `×` to its text; that is the real text, not a typo.

## 3. Quantities and boundary values (`FR-CART-02` to `FR-CART-05`)

The rules are: a whole number, at least 1 (`FR-CART-02`), at most 10 (`FR-CART-03`), and never more
than the stock (`FR-CART-04`). The boundary-value technique of Module 02 says to test each edge and
just beyond it. One parametrised test does that:

```python
@pytest.mark.parametrize(("typed", "message"), [
    pytest.param("10", "",  id="10-is-the-largest-allowed"),
    pytest.param("11", "You can buy at most 10 of this item per order.", id="11-is-refused"),
    pytest.param("0",  "Quantity must be a whole number of at least 1.", id="zero"),
    pytest.param("-1", "Quantity must be a whole number of at least 1.", id="negative"),
    pytest.param("1.5", "Quantity must be a whole number of at least 1.", id="fraction"),
])
```

Three details make this test stronger than "type 11 and see an error":

1. **Both sides of the edge.** `10` must be *accepted* and `11` *refused*. A test of only `11` would
   pass if the limit were wrongly set to 5.
2. **The message is asserted**, not just "an error appeared". A generic or wrong message is a bug
   (`FR-CART-05`: a rejected change "says why").
3. **State after the rejection** is checked: the input shows the last *valid* quantity (2) and the
   subtotal is unchanged (`$29.00`). A refusal that still changed the cart would be a worse bug than
   no error at all.

`id=` values give the test report readable names (`[chromium-11-is-refused]`), which is what you
read first when a run fails.

The stock rule has its own test: set the stock to 3 with the `set_stock` fixture, put 3 in the cart,
press **+**, and expect `"Only 3 left in stock."`. Never rely on whatever stock the seed data has;
**set the precondition you are testing**.

The remaining tests in this section cover the buttons (the **−** button is *disabled* at 1, so it is
not merely ignored), removing a line, the empty state, and the confirmation dialog.

### Testing a confirmation dialog

"Empty cart" asks the shopper to confirm. A native `confirm()` dialog is handled by a **listener**,
which the page object registers (`empty_cart(confirm=True)` accepts, `confirm=False` dismisses; see
Module 09, Section 7, for dialogs in general). The test checks *both* branches:

```python
cart.empty_cart(confirm=False)      # "Cancel": nothing may change
expect(cart.lines).to_have_count(1)
cart.empty_cart(confirm=True)       # "OK"
expect(cart.empty_state).to_be_visible()
```

Testing only "OK" misses the dangerous defect: a *Cancel* that empties the cart anyway.

## 4. Totals and delivery (`FR-PRICE-01` to `FR-PRICE-05`)

Money is displayed with a currency sign, two decimals and a thousands separator. The totals test is
a table of cases, each chosen for a reason:

| Case | Subtotal | Delivery | Why this case |
|---|---|---|---|
| `small-basket` | $12.00 | $4.99 | An ordinary basket; the free-delivery note says how much more to spend |
| `one-cent-short-of-free-delivery` | $49.99 | $4.99 | **Just below** the $50.00 boundary |
| `over-the-threshold` | $61.99 | Free | Above it |
| `thousands-separator` | $1,290.00 | Free | Formatting with a comma |

The notes follow the arithmetic too: "Spend $38.00 more" (50.00 − 12.00) and "Spend $0.01 more"
(50.00 − 49.99). The one-cent-short case checks the *low* side of the edge. The edge itself, a subtotal of
**exactly** $50.00, is where `>` versus `>=` is decided, and **no combination of ForkMart's products
adds up to exactly $50.00** (the prices are $12.00, $14.50, $19.99, $24.00, $27.25, $32.00, $34.00, $49.99
and higher; this was checked by brute force for baskets of up to six items). The browser therefore *cannot* reach
that value, and the seeded defect `free-shipping-boundary` (free delivery only *above* $50.00) is
caught by exactly one test in the whole suite, the unit test `exactly-on-the-threshold` in Module 02.
Run it and see (Section 8). The lesson: when a boundary cannot be reached through the product, test
it at the layer that can state the number directly, and **know that it is your only net**.

### Two ways to check a number

The totals test uses **expected values written down by a human**: you compute $54.98 yourself and
state it. That is the strongest check, but it means one hand calculation per case.

The next test uses an **invariant**:

```python
totals = cart.summary.read()           # parses the numbers on screen into Decimal values
assert totals.subtotal == 3 * TEE.price + PLANTER.price
assert totals.total == totals.subtotal - totals.discount + totals.shipping
```

It reads the displayed parts and recalculates the total in Python from `FR-PRICE-07`. It cannot tell
you whether $59.97 is the *right* subtotal for the basket (the first assertion does that from the
product data), but it will catch *any* basket where the parts and the total disagree, with no
hand-computed answer. Use exact examples to pin known cases and invariants to cover the rest.
Both rely on `Decimal`, never `float` (Module 04): `0.1 + 0.2 != 0.3` is not a bug you want in a
price check.

## 5. Promotion codes (`FR-PROMO-01` to `FR-PROMO-05`)

Work through the rules as a checklist, one test or one parametrised row each:

| Rule | Test |
|---|---|
| A percentage code adds a **discount row** and changes the total (`WELCOME10` on $29.00 gives −$2.90, total $31.09) | `test_a_percentage_code_adds_a_discount_row` |
| Codes ignore **case and surrounding spaces** (`FR-PROMO-01`) | `test_codes_ignore_case_and_spaces` with three spellings |
| Refusals are **specific**: unknown, expired, empty, below the minimum (`FR-PROMO-02`, `-03`) | `test_codes_that_are_refused_explain_why` |
| A refusal changes **nothing**: no discount row, same total, no *Remove* button | same test |
| `FREESHIP` makes standard delivery free (`FR-PRICE-05`) | `test_freeship_makes_standard_delivery_free` |
| The minimum is inclusive: **exactly $100** works | `test_save20_at_exactly_the_minimum_spend` |
| A code that stops qualifying stays attached, says why, and **returns** when the basket qualifies again (`FR-PROMO-04`) | `test_a_code_stops_applying_when_the_basket_no_longer_qualifies` |
| A second code **replaces** the first (`FR-PROMO-05`) | `test_a_new_code_replaces_the_old_one` |
| A code can be **removed** | `test_removing_a_code` |

Three of these deserve a closer look.

**The refused-code test checks the aftermath.** It would be easy to assert only that the message
appears. The test also asserts that the discount row is hidden, the total is still `$33.99`
(29.00 + 4.99) and no *Remove code* button is shown. A refused code that still took 20% off while
displaying an error would pass a message-only test.

**The "exactly $100" test is a boundary value.** `FR-PROMO-03` says $100.00 *or more*, so the edge
must be inclusive. The Haven Linen Throw Blanket ($68.00) plus *The Testing Mindset* ($32.00) is exactly
$100.00, and the test asserts the subtotal first (`$100.00`) so that a change to the catalogue
prices fails loudly *there* instead of confusing the promo assertion. The other side of the edge
($99.99) is a unit test in Module 02 (`save20-one-cent-short`) because no ForkMart basket totals
$99.99, and the unit layer can state it directly. Where a boundary needs a basket you cannot build,
test it where you can.

**The "stops qualifying" test is a state-change test.** It walks the same cart through
$101.50 → $87.00 → $101.50 and checks the discount row appear, vanish and reappear. A test that only
checked "apply code when the basket is already below the minimum" cannot find the defect where the
code is silently dropped when the basket shrinks.

## 6. When rules interact: free delivery and discounts (`FR-PRICE-04`)

`FR-PRICE-04` says standard delivery is free when **subtotal minus discount** is $50.00 or more. Note
*after* the discount. This is a **rule interaction**, and the two tests that follow are the most
valuable in the file.

Draw the decision table (Module 02):

| Subtotal | Code | Subtotal − discount | Delivery |
|---|---|---|---|
| $58.00 | none | $58.00 | Free |
| $58.00 | WELCOME10 | $52.20 | Free |
| $46.00 | WELCOME10 | $41.40 | $4.99 |
| $54.50 | none | $54.50 | Free |
| $54.50 | WELCOME10 | $49.05 | $4.99 |

The last two rows are the surprising ones: a shopper with $54.50 of goods qualifies for free delivery,
*applies a discount code*, and now pays $4.99 for delivery. The shop still wins (they pay less
overall), but the screen must explain it: the free-delivery note changes to "Spend $0.95 more for free
standard delivery." Both situations are tests: one walks the same cart across the threshold by *changing
quantity* (`test_a_discount_can_take_free_delivery_away_again`), the other by *applying the code*
(`test_a_discount_can_push_the_basket_just_under_the_free_delivery_line`).

Casual clicking almost never finds this, because testers rarely choose a basket exactly in the narrow
band where the rules interact. The decision table finds it by construction.

## 7. Persistence and isolation (`FR-CART-06`, `FR-CART-07`)

Three tests prove the cart belongs to the right person and stays put:

* **Survives a reload and other pages.** Reload, then visit `/products` and check the badge is 2.
* **Survives signing in.** A guest fills a cart, then signs in. The cart must still be there. This is
  a famous e-commerce defect, because sign-in creates a new session and the old cart can be
  orphaned. The test uses the `registered_shopper` fixture (a user created through the API) and waits
  for the post-login URL before opening the cart.
* **Two shoppers never see each other's carts.** This is the privacy test:

```python
def test_two_shoppers_never_see_each_others_carts(new_context):
    alice, bob = new_context().new_page(), new_context().new_page()
    ProductPage(alice).open_product(MUG).add_to_cart(quantity=4)
    expect(CartPage(alice).open().lines).to_have_count(1)
    expect(CartPage(bob).open().empty_state).to_be_visible()
```

Each `new_context()` is a separate browser context: its own cookies and storage, so effectively a
**different person** (Module 07). This is Playwright's most useful trick for multi-user scenarios:
chat, collaborative editing, privacy, "an admin sees what a customer ordered" all use two contexts in
one test.

## 8. Does this test have teeth? Real results

Three seeded defects belong to this module. Each was switched on in turn, running only this module
(39 tests) on the pinned versions; these are the real results:

| Defect | What it breaks | Tests that fail |
|---|---|---|
| `cart-badge` | The header counts *lines*, not units | `test_the_badge_counts_units_not_lines`, `test_the_cart_survives_a_reload_and_other_pages` (2) |
| `qty-limit` | The server accepts more than 10 per line | `test_quantity_limits_in_the_cart[...-11-is-refused]` (1) |
| `promo-min-spend` | SAVE20 works below its $100 minimum | `test_codes_that_are_refused_explain_why[...-below-minimum-spend]`, `test_a_code_stops_applying_when_the_basket_no_longer_qualifies` (2) |

Read this table as a test-effectiveness review (more in Module 20):

* `free-shipping-boundary` is not in the table because **none of this module's tests fails** with it on
  (Section 4 explains why that is unavoidable here); the Module 02 unit test is its only net.
* `qty-limit` is caught by **one** test, so it has a single safety net. The other half of the rule,
  that *separate additions* cannot sneak past 10 (`FR-CART-03`), is not tested in the browser at all.
  It is tested at the API layer by `test_adding_twice_cannot_sneak_past_the_limit` in Module 16. That is
  the right place, because it is fast and exact; but you should *know* where each half of a rule lives.
* The **second** `cart-badge` failure is a surprise: the reload test also asserts the badge count, so it
  catches the defect as a side effect. A failure in a test whose name says nothing about the badge
  makes diagnosis harder. This is the cost of an assertion that checks something other than the test's
  stated subject (a test should have one reason to fail).

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Switch on one defect | `FORKMART_BUGS=cart-badge pytest tests/m14_cart_and_promotions` | `$env:FORKMART_BUGS = "cart-badge"; pytest tests\m14_cart_and_promotions` |
| Switch it off again | (it applied to that command only) | `Remove-Item Env:FORKMART_BUGS` |

## 9. Try it

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m14_cart_and_promotions -v` | `pytest tests\m14_cart_and_promotions -v` |
| In parallel | `pytest tests/m14_cart_and_promotions -n 4` | `pytest tests\m14_cart_and_promotions -n 4` |
| Watch the promo tests | `pytest tests/m14_cart_and_promotions -k "code or promo" --headed --slowmo 500` | the same |
| Just the smoke test | `pytest tests/m14_cart_and_promotions -m smoke` | `pytest tests\m14_cart_and_promotions -m smoke` |

Expect **39 passed**. Add `--browser-channel chrome` if you did not install Playwright's own browsers
(Module 00).

## Exercises

1. **Explore first.** Open the store, add products, and spend 15 minutes with this charter (Module 03):
   *"Explore the cart and promotion codes with unusual sequences to discover inconsistent totals."*
   Try: apply a code, then change quantities, then reload. Write down every number you see change.
2. **Break it, watch it.** Switch on `cart-badge`, `qty-limit` and `promo-min-spend` one at a time.
   For each, list the failing tests. Which defect has only a single test guarding it?
3. **Remove the teeth.** In `test_quantity_limits_in_the_cart`, delete the `"10"` row. Run it with
   `qty-limit` on, then with a hypothetical limit of 5 in mind. What does the `"10"` row protect against?
4. **Find another exact boundary.** Section 5's test uses blanket + book for exactly $100.00. Find a
   different basket in `framework/data/products.py` that also totals exactly $100.00 (hint: a Python
   loop over `itertools.combinations_with_replacement` will find four-or-fewer-product answers) and
   explain why a test would prefer one basket over another (think: stock levels).
5. **Another interaction.** `FREESHIP` and `WELCOME10` do not stack (`FR-PROMO-05`). Which single test
   would you add to check that applying them in the *other* order gives the same result as the test
   that exists? Write it.
6. **Decision table.** Extend Section 6's table with express delivery (`FR-PRICE-03`). Which rows
   change? Which new test does the table suggest?
7. **Layering.** Which tests in this file could move to a lower layer without losing anything? Which
   must stay in the browser? Defend each choice.

## Check your understanding

1. Why do most cart tests fill the cart through the API?
2. Why is `shop_api` required, rather than `api`, to fill the cart a page will display?
3. Why test both `10` and `11` as quantities?
4. What three things must a test of a *refused* promo code check besides the message?
5. What does the "invariant" total test catch that an exact example does not, and vice versa?
6. Why is a shopper who applies a discount code possibly charged for delivery?
7. How does `new_context()` prove that carts are private?
8. A seeded defect makes 2 tests fail and you expected 1. What does the second failure tell you?

<details>
<summary>Answers</summary>

1. A test should fail for one reason. Filling through the UI makes 40 tests fail when the product page
   breaks, and takes seconds each time instead of milliseconds.
2. `shop_api` shares the browser's cookies, so it fills the *page's* visitor's cart. `api` has its own
   cookies and fills a different visitor's cart.
3. `10` proves the limit is not too low, `11` proves it is enforced. Each alone passes a wrong limit.
4. That no discount row appears, that the total is unchanged, and that no *Remove* control appears (the
   code was not attached).
5. The invariant checks *any* basket's parts against its total with no hand calculation, but cannot
   judge whether the subtotal is right. An exact example pins a known-correct value but covers one case.
6. Free delivery is judged on the subtotal *after* the discount (`FR-PRICE-04`), so a discount can drop
   the basket below $50.00.
7. Each context has its own cookies, so it is a different visitor. Alice's cart must not appear for Bob.
8. That another test asserts the same thing as a side effect. It helps catch the bug but makes
   diagnosis harder, because the failure name does not say what broke.
</details>

## Common mistakes

* **Driving the whole journey through the UI** to test one feature in the middle of it.
* **Asserting the error message but not the aftermath** (the cart must be unchanged).
* **Testing only one side of a boundary** (11 without 10).
* **`float` money**, which turns $0.10 + $0.20 into $0.30000000000000004.
* **Relying on seed stock**: set it explicitly with `set_stock`.
* **Testing each rule alone and never together** (the delivery-and-discount interaction).
* **Trusting a test's name** without reading what its body proves.
* **Sharing one browser context** between two "users".

## Key takeaways

* Start each test as close to its subject as possible: API setup, UI for the subject.
* Boundaries need both sides; rejections need an unchanged-state check; messages need exact text.
* Combine exact examples with invariants for money.
* Decision tables find the interactions (discount vs free delivery) that clicking does not.
* Two browser contexts are two shoppers; use them for privacy and multi-user tests.
* Switch a defect on and count the safety nets; one net is a finding.

## Further reading

* Playwright, browser contexts (isolation): <https://playwright.dev/python/docs/browser-contexts>
* Playwright, dialogs: <https://playwright.dev/python/docs/dialogs>
* Python `decimal`: <https://docs.python.org/3/library/decimal.html>
* OWASP Business Logic Testing: <https://owasp.org/www-project-web-security-testing-guide/>

## Next

[Module 15: Authentication and sessions](15-authentication-and-sessions.md)
