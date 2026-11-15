# Module 08: Locators

> **Part 3: Playwright core** · about 3 hours
> **Code:** [`tests/m08_locators/test_locators.py`](../../tests/m08_locators/test_locators.py)
> **Official documentation:** <https://playwright.dev/python/docs/locators>

Most test failures that are not real bugs come from one cause: the test could not find, or found the
wrong, element. This is the most important module in Part 3. A good locator survives a redesign; a
bad one breaks the day someone renames a CSS class.

## Learning objectives

After this module you can:

1. Choose the most resilient locator for any element, and defend the choice.
2. Explain a role and an **accessible name**, and find them for a real element.
3. Use `get_by_role`, `get_by_label`, `get_by_text`, `get_by_test_id` and the other built-ins.
4. Narrow a search by chaining, `filter`, `first`/`last`/`nth`, `and_` and `or_`.
5. Explain **strict mode** and fix a "strict mode violation".
6. Reach into an `iframe` with `frame_locator`.
7. Explain why a locator never goes stale.

---

## 1. What a locator is

A locator is a **description** of how to find an element; creating one does not touch the browser.
Each time you act on it (`.click()`) or assert on it (`expect(...)`), Playwright searches the page *at
that moment*, waits for a match, and uses it. Two consequences matter every day:

* A locator can be created **before** the page exists, and it **never goes stale**, even after the
  page re-renders. (`test_a_locator_is_lazy_and_never_stale` creates one first and uses it after a
  filter rebuilds the grid.)
* It can **retry**. If the element is not there yet, Playwright keeps looking until the timeout.

Other tools hand you a *reference to an element* that dies when the page changes ("stale element"). A
Playwright locator hands you the *recipe* for finding it again.

## 2. Think like a user, not like the DOM

A shopper does not say "the second `<div>` inside `.card-grid`". They say "the *Add to cart* button
on the mug". Playwright's built-in locators are named for the second kind of description, and the
documentation ranks them. The course's order of preference, most resilient first:

| # | Locator | Finds | Use for |
|---|---|---|---|
| 1 | `get_by_role(role, name=...)` | What it **is** and what it is **called** | Buttons, links, headings, inputs: the default |
| 2 | `get_by_label(text)` | A form field by its visible label | Form fields |
| 3 | `get_by_placeholder(text)` | A field by placeholder | Fields with no label (itself a smell) |
| 4 | `get_by_text(text)` | An element by its text | Non-interactive text, such as a banner |
| 5 | `get_by_alt_text(text)` | An image by its `alt` | Images |
| 6 | `get_by_title(text)` | An element by its `title` attribute | Iframes, icon buttons |
| 7 | `get_by_test_id(id)` | `data-testid="..."` | A contract with the developers |
| 8 | `page.locator("css")` / `xpath=...` | Markup structure | **Last resort** |

The higher up the list, the more your test says what the user sees and the less it depends on how
the page is built. A test that finds the checkout button by role and name passes when the developers
switch from `<button>` to `<a role="button">`, restyle it, or move it. A test that finds it by
`div.row:nth-child(3) > .btn-primary` fails at the first redesign.

There is a second payoff, easy to miss: **a good role locator is an accessibility check.** If
`get_by_role("button", name="Add to cart")` cannot find the control, then a screen-reader user
cannot find it either. You are testing accessibility every time you use the first row of this table.

## 3. Roles and accessible names

Every element exposes a **role** (what kind of thing it is) and an **accessible name** (what it is
called) to assistive technology. Playwright searches by these.

| Role | Typical element | Example |
|---|---|---|
| `button` | `<button>`, `<input type=submit>` | `get_by_role("button", name="Subscribe")` |
| `link` | `<a href>` | `get_by_role("link", name="Browse all products")` |
| `heading` | `<h1>`…`<h6>` | `get_by_role("heading", level=1)` |
| `textbox` | `<input type=text>`, `<textarea>` | `get_by_role("textbox", name="Email address")` |
| `checkbox`, `radio` | the matching `<input>` | `get_by_role("checkbox", name="In stock only")` |
| `combobox` | `<select>` | `get_by_role("combobox", name="Category")` |
| `navigation`, `main`, `banner` | `<nav>`, `<main>`, `<header>` | `get_by_role("navigation", name="Main")` |
| `dialog`, `alert` | a dialog, a status message | `get_by_role("alert")` |

The **name** usually comes from the element's text, its `<label>`, its `alt`, or an `aria-label`.
Because it need not equal the visible text, you must be able to see it. The store's tile buttons
*show* "Add to cart" but are **named** `Add Ember Ceramic Mug to cart`, from an `aria-label`:

```python
featured = page.get_by_test_id("featured-products")  # why this line? see the note below
button = featured.get_by_role("button", name="Add Ember Ceramic Mug to cart")
expect(button).to_have_text("Add to cart")  # what is visible
expect(button).to_have_accessible_name("Add Ember Ceramic Mug to cart")  # what it is called
```

That is a deliberate design: a screen-reader user hearing "Add to cart" four times in a row could not
tell the buttons apart, and it also gives the test a different name per product. If your own site has
four identical "Add to cart" buttons, the test difficulty is telling you something true about the
product.

A name per *product* is still not a name per *button*. The home page lists the mug in "Featured
products" and, once its data has arrived, again in "Top rated right now". Written without the first line,
`get_by_role("button", name="Add Ember Ceramic Mug to cart")` finds one button while the page is still
loading and two a moment later, and strict mode (Section 7) refuses to pick. A test written that way
passes on a fast machine and fails on a busy one, which is exactly the flake Module 20 is about. The
cure is to say where you mean, as the first line does.

### How `name=` matches

| Written | Meaning |
|---|---|
| `name="account"` | Case-**in**sensitive **substring**: matches "Create account" |
| `name="Shop", exact=True` | The **whole** name, case-**sensitive** |
| `name=re.compile(r"^top rated", re.IGNORECASE)` | A regular expression, for full control |

When a locator finds too many things, `exact=True` is usually the first, cheapest fix:
`get_by_label("Password")` matches both "Password" and "Confirm password" on the registration page;
`get_by_label("Password", exact=True)` matches one.

You can see roles and names yourself: in Chrome's DevTools open **Elements** → **Accessibility** to
read the computed role and name, and Module 10's codegen and Inspector suggest locators for you.

## 4. The other built-in locators

```python
page.get_by_label("Email address").fill("demo@forkmart.test")  # form fields
page.get_by_placeholder("Search by name or description")  # no label (a smell)
page.get_by_text("Flash offer:")  # static text
page.get_by_text(re.compile(r"Ends in \d\d:\d\d"))  # text that varies
page.get_by_alt_text("Ember Ceramic Mug")  # an image
page.get_by_title("Secure card payment")  # the title attribute (an iframe)
page.get_by_test_id("cart-count")  # data-testid="cart-count"
```

**Test ids.** Some elements have no good role or text: a number in a badge, one row among many. For
those, ask the developers to add `data-testid="..."`. It is an explicit **contract**: nobody renames
it by accident during a redesign. Use it for what really has no better handle; do not fall back to it
because it is easy. If your site uses another attribute, tell Playwright once with
`playwright.selectors.set_test_id_attribute("data-qa")`.

**`get_by_text` matches text, not tags**, and by default is a case-insensitive substring match.
Prefer it for content you are *checking*, and a role for things you *act on*.

## 5. CSS and XPath: the last resort

```python
page.locator("ul[data-testid='featured-products'] > li.card")
page.locator("xpath=//main//h1")
```

They work, and sometimes they are the only option: a legacy page with no roles, text or test ids. But
they describe the **markup**, not the experience. Rename a class or wrap a heading in a `<div>` and
they break though nothing a shopper can see has changed. If you must use one, make it **short**, anchor
it on something stable (a test id), and leave a comment explaining why a better locator was impossible.

> Brittle: `div.container > div:nth-child(2) > ul > li:nth-child(3) > button`
> Resilient: `get_by_test_id("featured-products").get_by_role("button", name="Add Ember Ceramic Mug to cart")`

## 6. Narrowing down

### Chaining: search inside another locator

```python
featured = page.get_by_test_id("featured-products")
featured.get_by_test_id("product-card")  # only the tiles in the featured list
```

Each step searches *within* the previous locator. This is how a human reads a page ("in the
featured list, the cards") and it keeps each locator short.

### `filter`: pick one among many

The pattern you will use more than any other in e-commerce testing, because a shop page is a list of
repeating cards:

```python
cards = page.get_by_test_id("product-card")
mug_card = cards.filter(has_text="Ember Ceramic Mug")

expect(mug_card.get_by_test_id("product-price")).to_have_text("$14.50")
mug_card.get_by_role("button").click()  # the button INSIDE the mug's card
```

Because the button is found *inside* the mug's card, it must be the mug's button, however many cards
the page shows or in which order. The same pattern selects a **row** in a table, a **line** in a
cart, an **item** in an order.

| `filter(...)` | Keeps items that... |
|---|---|
| `has_text="Mug"` / `has_not_text="Out of stock"` | contain / do not contain that text |
| `has=locator` | contain a descendant matching the locator |
| `has_not=locator` | contain **no** descendant matching it |

```python
sold_out = page.get_by_text("Out of stock", exact=True)
expect(cards.filter(has=sold_out)).to_have_count(1)  # the one sold-out product
expect(cards.filter(has_not=sold_out)).to_have_count(4)  # the others
```

### Position: `first`, `last`, `nth`

```python
names.first      names.last      names.nth(1)       # nth counts from 0
```

Positions are **fragile**: they change when the list is reordered. Use them only when the *order is
what you are testing*, as in "sorted by price, the first item is the cheapest":

```python
expect(names.first).to_have_text(PRODUCTS.NOTEBOOK.name)
```

### Checking a whole list at once

```python
expect(names).to_have_text(
    [
        "Aurora Wireless Headphones",
        "Nimbus Bluetooth Speaker",
        "Ember Ceramic Mug",
        "Trailhead Rain Jacket",
    ]
)
```

A list of expected texts verifies the **count and the order** in a single, retrying assertion.
Also see `to_have_count(n)`. Avoid `locator.all()` or `locator.count()` for assertions: they take a
snapshot **without waiting**, so on a page that is still loading they report the wrong number. Use
`expect(...).to_have_count()`.

### `and_` and `or_`

```python
subscribe = page.get_by_role("button").and_(page.get_by_text("Subscribe"))  # BOTH descriptions
state = page.get_by_role("link", name="Sign in").or_(page.get_by_role("button", name="Sign out"))
```

`and_` narrows; `or_` accepts either of two legitimate states, such as "Sign in" before login and
"Sign out" after. It is for genuinely alternative states, **not** to hide uncertainty about what the
page does. A test should know which state it expects.

## 7. Strict mode

Playwright **refuses to guess**. If an action's locator matches more than one element, it raises a
"strict mode violation":

```python
ambiguous = page.get_by_role("button", name="to cart")  # every tile's button contains "to cart"

with pytest.raises(Error, match="strict mode violation"):
    ambiguous.click()

expect(ambiguous).to_have_count(7)  # asserting on the whole set is fine
expect(ambiguous.first).to_be_enabled()  # so is choosing one on purpose
```

Other tools silently click the first match, so a test passes while clicking the wrong thing. Strict
mode turns that hidden bug into a loud one. When you see it:

1. **Make the locator more specific** (a fuller name, `exact=True`, a role instead of text).
2. **Scope it** by chaining or `filter` to the right region.
3. **Choose deliberately** with `first`/`nth` only if position is genuinely the point.

Do not "fix" it by adding `.first` to make the error go away. That recreates the silent bug.

## 8. Frames

An `<iframe>` is a **separate document** inside the page; the page's locators cannot see into it.
Card-entry forms are almost always iframes, because they come from the payment provider.

```python
expect(page.get_by_label("Card number")).to_have_count(0)  # invisible from the page

card_frame = page.frame_locator("iframe[title='Secure card payment']")
card_frame.get_by_label("Card number").fill("4242 4242 4242 4242")
```

`frame_locator` steps inside; from there everything works as usual. Module 17 uses this to pay.

## 9. Finding the right locator

When you are unsure how to describe an element:

1. Look for a role and name with DevTools' Accessibility pane.
2. Run **codegen**, which writes locators as you click, then *improve* what it proposes (Module 10).
3. Try the locator in the Inspector's **Pick locator**, which highlights what it matches.
4. If nothing good exists, ask for an accessible name or a `data-testid`. It helps everyone.

| Goal | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Terminal 1: start the store | `python -m store` | `python -m store` |
| Terminal 2: open codegen on it | `python -m playwright codegen http://127.0.0.1:5055` | `python -m playwright codegen http://127.0.0.1:5055` |
| Activate the venv in a new terminal first | `source .venv/bin/activate` | `.venv\Scripts\Activate.ps1` |

## 10. Try it

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m08_locators -v` | `pytest tests\m08_locators -v` |
| Watch one test | `pytest tests/m08_locators -k filter_by_text --headed --slowmo 600` | `pytest tests\m08_locators -k filter_by_text --headed --slowmo 600` |
| See strictness fail | `pytest tests/m08_locators -k strict_mode -v` | `pytest tests\m08_locators -k strict_mode -v` |

## Exercises

1. **Role hunt.** For each element on the home page, write the best locator without looking at the
   solutions: the "Browse all products" link, the newsletter e-mail field (it sits in the footer),
   the cart count, the third featured product's price. Test each with
   `expect(locator).to_be_visible()`.
2. **Make it fail, then fix it.** Write `page.get_by_role("button", name="Add")` and click it. Read
   the error: how many elements matched? Fix it three different ways.
3. **Brittle vs resilient.** Write one locator for the main navigation's "Support" link using a CSS
   chain and another with a role. A position-based chain that works today is
   `#site-nav > ul > li:nth-child(3) > a`. Note that the shorter, tempting `nav ul > li:nth-child(3) > a`
   matches **two** links, because the *Shop* submenu is a nested list, and strict mode reports it.
   Which of your two survives you wrapping the link in an extra `<span>`, or adding a new menu item
   before it? (Try it in `store/templates/base.html`, run both, and undo the change.)
4. **Filter.** On `/products?category=Apparel` assert the price of "Trailhead Rain Jacket" using
   `filter(has_text=...)`, never `nth`.
5. **A whole list.** On `/products?category=Apparel&sort=price-asc` assert the three product names in
   one `to_have_text([...])` assertion.
6. **Frame.** Add the mug to the cart through `shop_api`, open `/checkout`, and type the card number
   into the payment frame.
7. **Accessible names.** Using the Accessibility pane, find the accessible name of the cart link in
   the header. It is `Cart, 0 items`, not the visible "Cart 0". Which of
   `get_by_role("link", name="Cart")` and `get_by_role("link", name="Cart 0")` finds it, and what
   does that teach you about trusting the visible text?

## Check your understanding

1. Why can a Playwright locator not become "stale"?
2. Which locator would you reach for first, and why does it double as an accessibility check?
3. What is the difference between `name="Shop"` and `name="Shop", exact=True`?
4. What does strict mode protect you from, and why is `.first` a bad way to silence it?
5. How do you click the "Add to cart" button of one particular product among twelve identical cards?
6. Why use `expect(locator).to_have_count(3)` rather than `assert locator.count() == 3`?
7. Why can't `page.get_by_label("Card number")` find a field in the payment form?

<details>
<summary>Answers</summary>

1. A locator is a description that is evaluated each time it is used, so it always finds the
   element as the page is now.
2. `get_by_role` with an accessible name. If it cannot find a control, a screen-reader user cannot
   either.
3. The first is a case-insensitive substring match (it also matches "Workshop"); the second needs
   the whole name, exactly.
4. Clicking the wrong element silently. `.first` makes the error disappear without making the
   locator right; a different product might now be clicked.
5. Filter the cards by that product's text (`cards.filter(has_text=...)`) and find the button inside.
6. `count()` takes a snapshot without waiting and can report a half-loaded page; `expect` retries
   until the count is right or the timeout passes.
7. It is in an `iframe`, a separate document. Step into it with `frame_locator` first.
</details>

## Common mistakes

* **Copy-pasting codegen output** unreviewed, with long CSS chains or `nth` positions.
* **Locating by text that changes** (prices, dates, counts) when a role or test id is stable.
* **`.first` to escape a strict-mode error.**
* **XPath copied from DevTools** (`/html/body/div[2]/...`). It breaks on any layout change.
* **`locator.count()` or `.all()` in an assertion.** They do not wait.
* **`get_by_text` for buttons.** Use a role, which also confirms the control is exposed correctly.
* **Forgetting the iframe**, then wondering why a visible field "does not exist".
* **Asking developers for nothing.** A missing label is a defect to report, not to work around.

## Key takeaways

* A locator describes how to find an element and is evaluated when used. It never goes stale.
* Prefer role + name, then label, text, test id. CSS and XPath are the last resort.
* Describe elements as a user would; the test then survives redesign.
* Filter inside repeating items instead of counting positions.
* Strict mode is a feature: an ambiguous locator is a bug.
* Frames are separate documents: use `frame_locator`.

## Further reading

* Locators: <https://playwright.dev/python/docs/locators>
* Other locators and the test id attribute: <https://playwright.dev/python/docs/other-locators>
* ARIA roles reference: <https://www.w3.org/TR/wai-aria-1.2/#role_definitions>
* Accessible name computation: <https://www.w3.org/TR/accname-1.2/>

## Next

[Module 09: Actions, auto-waiting and assertions](09-actions-auto-waiting-assertions.md)
