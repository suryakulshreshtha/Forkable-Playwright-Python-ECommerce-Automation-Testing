# Module 12: The Page Object Model

> **Part 4: Framework design** · about 3 hours
> **Code:** [`tests/m12_page_objects/test_page_objects.py`](../../tests/m12_page_objects/test_page_objects.py) · [`framework/pages/`](../../framework/pages/) · [`framework/components/`](../../framework/components/)
> **Official documentation:** <https://playwright.dev/python/docs/pom>

By now your tests contain locators: `get_by_role("button", name="Add to cart")`. That is fine for ten
tests. With two hundred, the same locator appears in thirty of them, and the day the button is
renamed, thirty tests fail for one reason and you edit thirty files. The **Page Object Model** (POM)
solves exactly this: **each page's locators and actions live in one class, and tests use the class.**

## Learning objectives

After this module you can:

1. Explain what a page object is, and what problem it solves.
2. Write one: locators as attributes, methods named for what a shopper does.
3. Explain why assertions stay in the tests.
4. Split a repeating or shared piece of a page into a **component**.
5. Make a method return the *next* page, and deep-link with `open()`.
6. Decide where waiting logic belongs.
7. Recognise a bloated or leaky page object.

---

## 1. The problem

Here is a checkout written with raw Playwright, as in Modules 07 to 09:

```python
def test_checkout(page):
    page.goto("/checkout")
    page.get_by_label("Email address").fill("a@example.test")
    page.get_by_label("Full name").fill("Ada Lovelace")
    page.get_by_label("Street address").fill("12 Analytical Row")
    page.get_by_label("Town or city").fill("London")
    page.get_by_label("Postcode").fill("SW1A 1AA")
    page.get_by_label("Country").select_option("GB")
    page.frame_locator("iframe[title='Secure card payment']").get_by_label("Card number").fill("4242 ...")
    # ... eight more lines of card form, a pop-up, a wait ...
```

Every test that buys something repeats all of that. Three problems follow:

* **Duplication.** Rename "Postcode" to "ZIP / postal code" and every checkout test breaks.
* **Noise.** The *intent* ("a guest buys a mug") is buried under *mechanics* (frames, labels, waits).
* **Knowledge in the wrong place.** Only the person who wrote it knows the card form is an iframe.

## 2. The idea

> A **page object** is a class that models one page (or one part of a page). It *owns the locators*
> and offers *methods that are things a person does*. Tests use the methods and never touch a locator.

Compare the Module 12 test file's opening test with the raw version above. This is the whole
"pay" section, in its real form:

```python
checkout = CheckoutPage(page)
checkout.fill_contact(shopper.email)
checkout.fill_address(address)
checkout.pay_by_card(CARD_VALID)
expect(checkout.payment_status).to_have_text("Card ending 4242 authorised.")
order = checkout.place_order()
```

There is not a single locator in the test. It reads as a description of what a shopper does. When
the checkout page is redesigned, **only `framework/pages/checkout_page.py` changes**, and every test
that buys something keeps working.

## 3. Anatomy of a page object

Open [`cart_page.py`](../../framework/pages/cart_page.py). Its shape is the shape of every page object
in the repository:

```python
class CartPage(BasePage):
    path = "/cart"                                            # (1) where the page lives

    def __init__(self, page: Page) -> None:
        super().__init__(page)                                # (2) gets header, heading, toasts ...
        self.empty_cart_button = page.get_by_role("button", name="Empty cart")   # (3) locators
        self.promo_input       = page.get_by_label("Promo code")                  #     as attributes
        self.promo_message     = page.get_by_test_id("promo-message")
        self.summary = OrderSummary(page.get_by_test_id("order-summary"), self.root)   # (4) a component

    def apply_promo(self, code: str) -> None:                 # (5) a method = a thing a shopper does
        self.promo_input.fill(code)
        self.apply_promo_button.click()
```

The conventions, each with its reason:

| # | Convention | Why |
|---|---|---|
| 1 | `path` is relative (`"/cart"`) | The host comes from `base_url`; the same classes work against any environment |
| 2 | A page object **receives** a `Page` and never creates one | The fixture owns the browser's lifecycle (Module 06) |
| 3 | **Locators are attributes**, created in `__init__` | Creating a locator does not touch the browser (Module 08), so this costs nothing. Tests can use them in `expect(cart.promo_message)` |
| 4 | Repeating or shared parts are **components** | One definition, reused (Section 4) |
| 5 | **Methods are named in the shopper's language** (`apply_promo`, `search`, `place_order`), not the browser's (`click_apply`) | Tests read like requirements; a method can change its mechanics without changing its name |
| 6 | **No assertions** (Section 6) | The test decides what is expected |
| 7 | `open()` navigates; query keywords become the query string | `CataloguePage(page).open(category="Electronics", sort="price-desc")` deep-links straight to the state under test |

### The base class

[`BasePage`](../../framework/pages/base_page.py) holds what every page shares: the header (cart
count, navigation), the `<h1>`, the toast area, and `open()`:

```python
def open(self, **query: str | int) -> Self:
    url = self.path + ("?" + urlencode(query) if query else "")
    self.page.goto(url)
    return self
```

It returns `self` (typed `Self`), so you can write `cart = CartPage(page).open()` and chain. Keep the
base class **small**. Everything in it is inherited by every page, so it should hold only what is
truly universal. A "shared" method that only three pages need does not belong there.

### Methods return the next page

Some actions navigate. Their page-object method **returns the page object of where you land**:

```python
def place_order(self) -> OrderPage:
    """Click "Place order" and wait to land on the confirmation page."""
    self.place_order_button.click()
    self.page.wait_for_url("**/orders/FM-*")
    return OrderPage(self.page)

order = checkout.checkout_as("guest@example.test", new_address("GB"))
expect(order.delivery_address).to_contain_text("United Kingdom")
```

The test now *follows the shopper*, and the editor autocompletes `order.` with `OrderPage`'s members.
Methods that do not navigate return `None`.

## 4. Components: pieces of pages

A page is made of pieces, some of which appear on many pages or many times on one. Model each
piece **once**, as a component.

| Component | Piece | Used by |
|---|---|---|
| `Header` | Navigation and the cart badge | Every page (through `BasePage`) |
| `ProductCard` | One product tile | Home page, catalogue, recommendations |
| `OrderSummary` | The totals box | Cart, checkout, order page |
| `CartLine` | One row of the cart table | Cart page |

The trick that makes a component work is that **its locators are relative to its own root**:

```python
class ProductCard:
    def __init__(self, root: Locator) -> None:
        self.root = root                                   # the one <li> of ONE product
        self.price      = root.get_by_test_id("product-price")
        self.add_button = root.get_by_role("button", name="Add")
```

`mug.add_button` can only ever find the mug's button, however many tiles are on the page. This is the
`filter` technique from Module 08 turned into a class. And since it only needs a locator to be
built from, one class describes every tile:

```python
mug    = home.featured(PRODUCTS.MUG.name)       # a ProductCard
jacket = home.featured(PRODUCTS.JACKET.name)    # another one, same class
expect(mug.price).to_have_text("$14.50")
first = ProductCard(home.recommendation_cards.first)      # built from any locator
```

**Composition over inheritance.** A page *has* a header (`self.header = Header(page)`); it is not a
kind of header. Reach for inheritance only for the true "is a" of `BasePage`. A deep chain such as
`CheckoutPage(PaymentPage(FormPage(BasePage)))` is where framework maintenance goes to die.

## 5. Where waiting belongs

A good page object **absorbs synchronisation details**, so tests do not have to know them. Two
real examples:

**Waiting for the cart to finish redrawing.** The cart page re-renders after every change, and
sets `aria-busy="true"` while it does. `CartPage.set_quantity` types, tabs out, then waits:

```python
def set_quantity(self, product_name: str, quantity: int | str) -> None:
    field = self.line(product_name).quantity_input
    field.fill(str(quantity))
    field.press("Tab")
    self.wait_until_loaded()               # expect(root).to_have_attribute("aria-busy", "false")
```

A test calling `cart.set_quantity("Ember Ceramic Mug", 3)` then asserts the new total, and the
page object has already made sure the redraw finished.

**Waiting for the request a click causes.** `ProductCard.add_to_cart` clicks and waits for the
server's answer:

```python
with page.expect_response(lambda r: r.url.endswith("/api/cart/items") and r.request.method == "POST"):
    self.add_button.click()
```

Without that wait, a test that adds a product and immediately navigates away can cancel the request
in flight, and the item silently never reaches the cart (the third flaky cause in Module 20).

A page object may therefore use `expect` **to synchronise**. What it must not do is *judge*.

## 6. Why assertions stay in the tests

Consider a method `add_mug()` that also asserts the toast "Added Ember Ceramic Mug" appeared. It looks
convenient. But the next test wants to add a mug from a sold-out product and expects an error;
a different test expects a *different* toast. The helper cannot serve them, so you write a second
helper, and a third.

Page objects expose **locators and values**; tests make the assertions:

```python
cart.apply_promo("WELCOME10")
expect(cart.promo_message).to_have_text("WELCOME10 applied: 10% off your order.")

cart.apply_promo("NOSUCHCODE")
expect(cart.promo_message).to_have_text("Promo code not recognised.")
```

One page object serves the happy path and the error path, because it describes the page, not the
verdict. As a side benefit, every requirement is stated in a test, where a reader looks for it.

### Reading values to calculate with

Sometimes the test must do arithmetic on what the page shows. A component can return plain Python
values:

```python
totals = cart.summary.read()        # a frozen dataclass of Decimals
assert totals.subtotal == 2 * PRODUCTS.TEE.price + PRODUCTS.NOTEBOOK.price
assert totals.total == totals.subtotal - totals.discount + totals.shipping
```

`read()` waits until the summary has finished pricing first, then converts each amount with
`parse_money` (Module 04). Use `expect(...).to_have_text("$33.18")` when you know the exact text,
because it retries; use `read()` only when you need to calculate. Notice that the second assertion
checks the **relationship** between the amounts rather than a hard-coded total, a technique you will
meet again in Module 14.

## 7. A before-and-after, step by step

Take this test from Module 09:

```python
def test_empty_the_cart(page, shop_api):
    shop_api.add_to_cart(PRODUCTS.MUG.id)
    page.goto("/cart")
    page.once("dialog", lambda d: d.accept())
    page.get_by_role("button", name="Empty cart").click()
    expect(page.get_by_test_id("cart-empty")).to_be_visible()
```

To turn it into a page-object test:

1. **Find the page.** Everything happens on `/cart`: that is `CartPage`.
2. **Move each locator** to an attribute: `empty_cart_button`, `empty_state`.
3. **Name the action** the shopper performs: `empty_cart()`. Move the dialog handling inside, since
   "confirming" is part of the action (and add a `confirm` parameter so a test can cancel).
4. **Leave the assertion** in the test.

```python
def test_empty_the_cart(page, shop_api):
    shop_api.add_to_cart(PRODUCTS.MUG.id)
    cart = CartPage(page).open()
    cart.empty_cart()
    expect(cart.empty_state).to_be_visible()
```

The test shrank, got clearer, and gained a reusable `empty_cart()`. It is also now immune to a rename
of the button. Look at `CartPage.empty_cart` to see the final form, including `confirm=False`.

## 8. Warning signs

| Smell | Why it hurts | Fix |
|---|---|---|
| A page object with **hundreds of lines** | Everyone edits it; merge conflicts; nobody knows it | Split into components; one class per page |
| **Assertions** inside methods | Cannot serve the failure case | Move them into the test |
| Methods named `click_submit()`, `fill_email_field()` | Mechanics leak; names break with a redesign | `place_order()`, `fill_contact()` |
| `time.sleep` or `wait_for_timeout` inside | Flakiness hidden in the framework, where nobody looks | Wait for a condition |
| Page objects that **call each other** in cycles | Tangled | Return page objects; do not hold them |
| A **mega "flow" method** that does the whole journey for every test | A test cannot start in the middle or vary a step | Small methods; a flow helper such as `checkout_as()` only for tests that are about something else |
| **Public locators duplicated** in tests as well | The point is lost | If a test needs a locator, it is missing from the page object |
| A page object for a page with **one test** | Overhead | Wait until you duplicate |

A helper like `checkout_as(email, address)` (the whole happy path in one call) is useful, but it
is for tests *about something else* (the order page, the invoice). A test *about checkout* should
spell out the steps, so that it can vary them.

## 9. The model has limits

The POM is the standard pattern and works well. It is not the only one. Some teams prefer
function-based helpers or the **Screenplay** pattern, which models actors and their abilities.
Whatever the pattern, the principles are constant: **one place for each locator, intent in the tests,
mechanics out of sight.** If those hold, you are well structured.

It also does not make a bad locator good. A page object full of `div:nth-child(3)` is merely a
well-organised mess; the locator advice of Module 08 still applies inside the class.

## 10. Try it

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m12_page_objects -v` | `pytest tests\m12_page_objects -v` |
| Watch the guest purchase | `pytest tests/m12_page_objects -k guest --headed --slowmo 500` | `pytest tests\m12_page_objects -k guest --headed --slowmo 500` |
| Just the smoke test | `pytest -m smoke tests/m12_page_objects` | `pytest -m smoke tests\m12_page_objects` |

Expect 9 passed. Watch the guest test: it walks the home page, search, product, cart, checkout and
order confirmation in a few seconds, and the test itself contains no locator.

## Exercises

1. **Read before you write.** Open `checkout_page.py`. Find (a) the iframe locator, (b) the method
   that handles the pop-up wallet, (c) a method that returns another page object. Why is (b) a good
   candidate for a page-object method rather than test code?
2. **Rename safely.** In `store/templates/cart.html`, change the label "Promo code" to "Discount code".
   Which tests fail? How many files must you edit to fix them, and why is the answer one? Undo the
   change.
3. **A new page object.** The store has a pickup-points page at `/stores`. Create
   `scratch/test_stores.py` containing a `StoresPage(BasePage)` with `path = "/stores"` and locators
   for the "Find my nearest pickup point" button, the result message and the list of stores
   (use `data-testid` values from `store/templates/stores.html`), plus a test that opens it and
   asserts that the list contains more than one pickup point. Which methods did you add?
4. **A new component.** Extract the cart's *promo form* (input, apply button, message, remove link)
   into a `PromoForm` component that `CartPage` composes. Keep every existing test passing.
5. **Return the next page.** Add `ProductPage.go_to_cart()` that clicks the header's cart link and
   returns a `CartPage`. That works today because `cart_page.py` does not import `product_page.py`.
   Suppose `CartPage.continue_shopping()` also had to return a `ProductPage`: the two modules would
   import each other. How would you avoid the cycle (hint: an import inside the method, plus
   `typing.TYPE_CHECKING` for the annotation), and why is a cycle a sign to rethink the design?
6. **Spot the smell.** Review: `def add_mug(self): self.add_button.click(); expect(self.toast).to_be_visible()`.
   List two problems and rewrite it.

## Check your understanding

1. What two things does a page object own?
2. Why are locators attributes rather than methods that create them on demand?
3. Why do page-object methods not assert?
4. What makes a component reusable for several tiles on one page?
5. What does `place_order()` return, and why?
6. Where does the code that waits for a redraw belong, and why?
7. When would you *not* create a page object?

<details>
<summary>Answers</summary>

1. The locators for the page, and the actions a shopper performs on it.
2. Creating a locator is free (it is only a description), so attributes are simple, readable
   (`cart.promo_message`) and usable directly in `expect(...)`.
3. Judging belongs to the test. An assertion in a method makes the method unusable for any case
   that expects something else.
4. Its locators are relative to its own root, so the same class works for whichever tile root it
   is given.
5. An `OrderPage`: the page the shopper lands on, so the test can continue from there.
6. In the page object (or component), so every test gets the synchronisation for free and a change
   to the mechanism is made in one place.
7. For a page tested once or twice, where there is no duplication yet. Add one when you repeat
   yourself.
</details>

## Common mistakes

* **Putting assertions in page objects.**
* **A page object per test** instead of per page.
* **Methods named after clicks**, not after intent.
* **Locators duplicated** in tests "just this once".
* **One enormous class** for the whole site.
* **Inheritance for reuse.** Use components.
* **Page objects that create their own browser** or read global state.
* **Sleeping** inside a page object.

## Key takeaways

* A page object = one page's locators + the things a shopper does there.
* Locators are attributes, methods use the shopper's language, assertions stay in tests.
* Components model repeating or shared pieces with locators relative to a root.
* Methods that navigate return the next page object.
* Waiting for redraws and responses belongs in the page object.
* Build one when you duplicate, and keep it small.

## Further reading

* Page object models: <https://playwright.dev/python/docs/pom>
* Martin Fowler on page objects: <https://martinfowler.com/bliki/PageObject.html>

## Next

Part 4 is done: you have a framework and the vocabulary to evolve it. Part 5 applies it to the real
flows of an e-commerce site, beginning with
[Module 13: Catalogue, search, filter and sort](../05-ecommerce-flows/13-catalogue-search-filter-sort.md)
