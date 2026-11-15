# Module 09: Actions, auto-waiting and assertions

> **Part 3: Playwright core** · about 4 hours
> **Code:** [`test_actions.py`](../../tests/m09_actions_and_waiting/test_actions.py) and [`test_waiting_and_assertions.py`](../../tests/m09_actions_and_waiting/test_waiting_and_assertions.py)
> **Official documentation:** <https://playwright.dev/python/docs/actionability> · <https://playwright.dev/python/docs/test-assertions>

You can now find elements. This module is about doing things to them and checking the result, and
about the one habit that separates reliable suites from flaky ones:

> **Wait for a condition. Never wait for an amount of time.**

## Learning objectives

After this module you can:

1. Perform the actions a shopper performs: type, select, tick, hover, press keys.
2. Explain **actionability checks**, and say what happens when an element is not ready.
3. Explain the difference between a **retrying** assertion and a one-off **read**.
4. Choose the right `expect(...)` assertion for text, state, attributes, counts, URL and title.
5. Wait for something that is not an element: a response, a URL change, a busy indicator.
6. Handle native dialogs and unpredictable overlays.
7. Set a timeout deliberately, for one thing, with a reason.

---

## 1. Why tests are flaky: a story in three lines

```python
page.get_by_role("button", name="Add to cart").click()
assert page.get_by_test_id("cart-count").inner_text() == "1"  # FLAKY
```

The click returns when the browser has *clicked*. The store answers a few milliseconds later and
*then* updates the badge. On a fast machine the answer wins the race and the test passes. On a busy
CI server `inner_text()` reads `"0"` and the test fails, with no change to the code. Two broken
fixes are popular: add `time.sleep(2)` (slow, and still wrong on a slow day) or retry the whole
test (hiding the cause). The correct fix is to let Playwright wait for the *condition*:

```python
expect(page.get_by_test_id("cart-count")).to_have_text("1")  # STABLE: retries until true
```

Everything below is the machinery that makes this possible.

## 2. Actions

An **action** changes the page. Each acts on a locator (Module 08).

| Action | Does | Notes |
|---|---|---|
| `fill(text)` | Replaces the value of an input in one go | Clears first; no need to call `clear()` |
| `clear()` | Empties an input | |
| `press_sequentially(text, delay=50)` | Types one key at a time | For widgets that react to real keystrokes |
| `press("Enter")` | Presses one key or combination (`"Control+A"`) | |
| `click()` / `dblclick()` | Clicks | Options: `button="right"`, `modifiers=["Shift"]` |
| `select_option(...)` | Chooses an option in a `<select>` | By value, `label=`, or `index=` |
| `check()` / `uncheck()` / `set_checked(bool)` | Ticks a checkbox or radio | `check()` does nothing if already ticked |
| `hover()` | Moves the mouse over an element | Opens hover menus |
| `focus()` | Gives keyboard focus | |
| `set_input_files(...)` | Chooses a file to upload | Module 17 |
| `drag_to(target)` | Drag and drop | |

### `fill` or `press_sequentially`?

`fill()` sets the whole value at once and fires the input events. It is right 95% of the time. A few
widgets listen for individual key presses: autocomplete boxes, masked inputs, the catalogue's
search-as-you-type field, which waits 300 ms after the last key before it searches (a **debounce**).
For those, type like a person:

```python
page.get_by_label("Search products").press_sequentially("mug", delay=50)
expect(cards).to_have_count(1)  # no Enter pressed; the page searches by itself
```

### Selecting, ticking, hovering

```python
sort.select_option("price-asc")  # by the <option value="...">
sort.select_option(label="Top rated")  # by the text a shopper reads
in_stock.check()
expect(in_stock).to_be_checked()
methods.get_by_role("radio", name="Express delivery").check()
nav.get_by_role("link", name="Shop", exact=True).hover()  # opens the category menu
```

A hover menu shows the typical pattern: the *Apparel* link exists but is hidden until you hover. You
do not wait or sleep; you hover, and then `apparel.click()` itself waits for the link to become
visible. Prefer `set_checked(wanted)` when the desired state is in a variable.

### The keyboard

Everything a shopper does with a mouse must also work with a keyboard, and a test can check that:

```python
page.keyboard.press("Tab")
expect(page.get_by_role("link", name="Skip to main content")).to_be_focused()
```

`quantity.press("ArrowUp")` steps a number field. Keyboard tests are a cheap, effective accessibility
check (Module 19).

## 3. Actionability: Playwright checks before it acts

Before **every** action, Playwright performs *actionability checks* and waits until they all pass
(or the timeout expires):

| Check | Means | Needed by |
|---|---|---|
| **Attached** | The element is in the page | all |
| **Visible** | It has a size and is not `visibility:hidden` | click, hover, fill, check |
| **Stable** | It is not moving or animating (same position two frames in a row) | click, hover, check |
| **Receives events** | Nothing is on top of it at the click point | click, hover, check |
| **Enabled** | Not `disabled` | click, fill, check, select |
| **Editable** | Enabled and not read-only | fill, clear |

That table is the reason your tests contain no sleeps. Clicking a button that is still sliding in,
covered by a spinner, or disabled until a request finishes simply **waits**. And if it never
becomes ready, the action fails with a **specific reason**, which is what makes failures
diagnosable:

```python
expect(button).to_be_disabled()
with pytest.raises(PlaywrightTimeoutError):
    button.click(timeout=500)  # waits for "enabled"; it never is, so it times out
```

That is correct behaviour. A tool that clicked a disabled button anyway would "pass" on something a
shopper can never do.

> **`force=True` skips these checks. Do not use it** to make a failing test pass. A click that
> needed forcing means *a user could not have done it*: that is a bug in the site or the test. Find
> out which.

### Timeouts

| What | Default | Change it with |
|---|---|---|
| An action (`click`, `fill`...) | 30 s | `page.set_default_timeout(ms)` or `timeout=` on the call |
| An `expect(...)` assertion | 5 s | `expect.set_options(timeout=ms)` or `timeout=` on the call |

The course sets the `expect` timeout in one place, `conftest.py`, from the `EXPECT_TIMEOUT_MS`
setting. An action waiting 30 s is generous, so the exercises shorten it (to find failures fast).

## 4. Web-first assertions

```python
from playwright.sync_api import expect

expect(locator).to_have_text("1")
```

`expect(...)` is a **web-first assertion**: it checks the condition, and if it is false it checks
again, repeatedly, until it is true or the timeout expires, and only then fails. Compare:

| | `expect(badge).to_have_text("1")` | `assert badge.inner_text() == "1"` |
|---|---|---|
| Retries | **Yes**, until true or timeout | **No**, reads once, right now |
| On a slow page | Passes when the page catches up | Fails randomly |
| Failure message | Describes what it saw while waiting | `assert '0' == '1'` |

This is real output when it never becomes true (the timeout was shortened to 1 second):

```text
AssertionError: Locator expected to have text '99'
Actual value: 0
Call log:
  - Expect "to_have_text" get_by_test_id("cart-count") with timeout 1000ms
  - waiting for get_by_test_id("cart-count")
    11 × locator resolved to <span class="badge" data-testid="cart-count">0</span>
       - unexpected value "0"
```

Read it top to bottom: *what* you expected, what it *actually* saw, and that it tried **11 times**.
That is a very different message from an unexplained `assert '0' == '1'`. (Wording varies slightly
between Playwright versions.)

### Reads that do not retry

`inner_text()`, `text_content()`, `input_value()`, `get_attribute()`, `is_visible()`,
`is_checked()`, `count()` and `all_inner_texts()` answer for **this instant** and return at once.
`test_reading_a_value_immediately_is_a_race` proves it: it holds a request back so that the reviews
cannot have loaded, and shows `count()` returning `0` while `expect(...).to_have_count(3)` is still
waiting, and then correct once the request is released.

Use a plain read only when the page is already **settled**, for instance after waiting for a
"finished" signal (Section 6), or when you are collecting values to compute with.

### The assertions you will use most

| About | Assertion | Example |
|---|---|---|
| The page | `to_have_title`, `to_have_url` | `expect(page).to_have_url(re.compile(r"/cart$"))` |
| Text | `to_have_text`, `to_contain_text` | `expect(stock).to_have_text("Only 3 left")` |
| Several texts | `to_have_text([...])` | checks count and order together |
| Visibility | `to_be_visible`, `to_be_hidden` | `expect(error).to_be_hidden()` |
| State | `to_be_enabled`, `to_be_disabled`, `to_be_checked`, `to_be_editable`, `to_be_focused`, `to_be_empty` | |
| Values | `to_have_value` | an input's current value |
| Attributes | `to_have_attribute`, `to_have_class`, `to_have_css` | `expect(qty).to_have_attribute("max", "10")` |
| How many | `to_have_count` | `expect(cards).to_have_count(4)` |
| Accessibility | `to_have_accessible_name`, `to_have_role` | Module 08 |

Every one has a negative twin with `not_`: `expect(stock).not_to_have_text("In stock")`.
The negative form also retries (until the condition is *false*), so it waits correctly for something to
**disappear**. `to_be_hidden()` is true both for a hidden element and for one that does not exist.

`to_have_text` normalises whitespace and, with a string, matches the **whole** text; use
`to_contain_text` for part of it, or a regular expression (`re.compile`) when part of the text varies.

### Make failures explain themselves

```python
expect(
    page.get_by_role("button", name="Out of stock"),
    "a sold-out product must not be purchasable (FR-CAT-06)",
).to_be_disabled()
```

The optional first-argument message appears in the failure, and tying it to a requirement id turns a
red test into a statement about the business.

### Timeouts, deliberately

```python
expect(recommendations).to_have_count(3, timeout=10_000)  # this slow service gets 10 s
```

Raise the timeout for the **one** assertion that needs it, with a comment. Raising the global
timeout instead makes every *real* failure slower to report and every slow page look healthy.

## 5. Things that are not elements

Not everything to wait for is on the page.

### A response you are about to cause

```python
with page.expect_response("**/api/cart/items") as response_info:
    page.get_by_role("button", name="Add to cart").click()
response = response_info.value
assert response.status == 201
assert response.json()["item_count"] == 1
```

`expect_response` begins listening **before** the click (it is a context manager), so the response
cannot arrive in the gap between click and wait. The most common mistake is to click first and then
start waiting, which sometimes misses a fast response. `**` in the pattern is a *glob*; you can pass
a regex or a function too. The same shape works for `expect_request`, `expect_popup`,
`expect_download` and `expect_file_chooser`.

### A URL change

```python
page.get_by_role("button", name="Sign in").click()
page.wait_for_url("**/account")
```

or, usually better, `expect(page).to_have_url(...)`, which also retries.

### A busy indicator

When the UI offers a reliable "done" signal, wait on it. The catalogue grid sets `aria-busy="true"`
while it reloads, and `"false"` when it has finished:

```python
page.get_by_label("Category").select_option("Books & Stationery")
expect(grid).to_have_attribute("aria-busy", "false")
# Now the grid is settled, so a plain read is safe:
assert page.get_by_test_id("product-name").all_inner_texts() == [...]
```

`aria-busy` is a good thing to wait on because it belongs to the page's accessibility contract and is
unlikely to be removed by a redesign. If your site has no such signal, ask for one.

Because *every* region of ForkMart that loads data afterwards uses it, the framework offers one helper
for "the whole page is ready", [`wait_until_settled(page)`](../../framework/utils/settled.py). It
asserts that nothing on the page is still `aria-busy="true"`. Module 10 and Module 19 use it to
collect console errors and run accessibility scans on finished pages.

### What not to wait on

* **A fixed delay**: `time.sleep`, `page.wait_for_timeout`. The course's health test fails the build
  if it finds one (Module 20).
* **`networkidle`**: `wait_for_load_state("networkidle")` waits until no requests happen for 500 ms.
  Modern pages poll, stream and track, so it may never settle, and it hides what you are really
  waiting for. Playwright's own documentation discourages it for tests, which is why no test in
  this repository uses it.
* **"The page loaded"**: `goto()` already waits for the `load` event. The page *looking* ready is
  not the same as it *being* ready: assert on the thing you need.

## 6. Pages that answer without reloading

An older web page reloads on every submit, and you could wait for the load. Modern pages (the
newsletter form, the cart badge) send a request in the background and write the answer into the
page. There is **no navigation to wait for**, so wait for the *visible consequence*:

```python
email.fill("not-an-email")
page.get_by_role("button", name="Subscribe").click()
expect(message).to_have_text("Enter a valid email address.")
expect(email).to_have_attribute("aria-invalid", "true")
```

The same applies to client-side validation. When the page rejects "11" by itself, no request is
sent, so there is no response to wait for. The test asserts what the shopper sees, **and**, for the
strongest check, proves nothing was sent (`test_client_side_validation_appears_without_a_request`
records the page's requests and asserts none went to `/api/cart/items`).

## 7. Surprises: dialogs and overlays

### Native dialogs

`alert`, `confirm` and `prompt` are not part of the page: they belong to the browser. Playwright
**dismisses** them by default (the answer "Cancel"), so a confirm-gated action silently does nothing.
To accept one, register a handler **before** the click that opens it:

```python
page.once("dialog", lambda dialog: dialog.accept())  # once: for the next dialog only
page.get_by_role("button", name="Empty cart").click()
```

The test also records `dialog.type` and `dialog.message` and asserts them: the *wording* of a
confirmation is part of the behaviour. Without the handler the click appears to do nothing, which is
the most baffling failure in this area: a test that "clicks and nothing happens" is very often a
dialog that was dismissed.

### Overlays that may appear at any time

A "10% off your first order!" pop-up covers the page at moments the test cannot predict. Do not
sprinkle "close the modal if it shows" through every test. Register a **locator handler** once:

```python
page.add_locator_handler(modal, close_modal)
page.get_by_role(
    "link", name="Browse all products"
).click()  # modal covers it; handler runs; click goes ahead
```

Whenever an overlay is **in the way of an action**, Playwright runs your handler and then retries
the action. It is the right tool for cookie banners, surveys and promotions. Keep one in a fixture
if every test needs it, and **never** use it to hide an overlay you should be testing.

## 8. A debugging checklist for "it did not work"

| Symptom | Likely cause | First thing to try |
|---|---|---|
| `Timeout ... waiting for locator` | Wrong locator, element never appears, or inside an iframe | Read the call log; run `--headed`; try the locator in the Inspector |
| `strict mode violation` | Locator matches several elements | Module 08 |
| Click "does nothing" | A dialog was dismissed, or the wrong element was clicked | Register a dialog handler; check the screenshot |
| `element intercepts pointer events` | Something covers it (a cookie banner, a spinner) | Wait for the cover to go, or add a locator handler |
| Passes alone, fails in the suite | State shared between tests | Module 20 |
| Fails only on CI | A race that a fast laptop hides | Replace the read with `expect`; open the trace (Module 10) |
| Passes only with a sleep | A missing wait for a real condition | Find the condition and wait for it |

## 9. Try it

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m09_actions_and_waiting -v` | `pytest tests\m09_actions_and_waiting -v` |
| Watch actions | `pytest tests/m09_actions_and_waiting/test_actions.py --headed --slowmo 500` | `pytest tests\m09_actions_and_waiting\test_actions.py --headed --slowmo 500` |
| Slow store, see waiting work | `FORKMART_LATENCY_MS=2000 pytest tests/m09_actions_and_waiting -v` | `$env:FORKMART_LATENCY_MS = "2000"; pytest tests\m09_actions_and_waiting -v` |
| Windows only: clear it afterwards | (not needed) | `Remove-Item Env:FORKMART_LATENCY_MS` |

The third row is the best demonstration in this module: slow the store down eightfold and watch
**the tests still pass** (the default is 250 ms), because they wait for conditions. A sleep-based
suite would fail on the first slow request. Push it past about 5 seconds and two tests start to
fail, because that is the `expect` timeout: Exercise 2 asks you to work out what that means.

## Exercises

1. **Race it.** In `test_reading_a_value_immediately_is_a_race`, replace the final `expect(...)` with
   `assert page.get_by_test_id("review").count() == 3`, placed straight after `held[0].continue_()`.
   Run it several times. Does it pass, fail, or flip? Explain what the click, the response and the
   read are each doing at that instant. Restore the `expect`.
2. **Find the breaking point.** The suite passes with `FORKMART_LATENCY_MS=3000`. Raise it to `6000`
   (using the table above) and run the module. Two tests in `test_waiting_and_assertions.py` fail with
   a call log saying "unexpected value". Which two, and why does a 6-second delay break a 5-second
   `expect` timeout? Is the right fix a longer *global* timeout, a longer timeout on *one assertion*
   (and which), or no change at all because the store is simply too slow? Defend your answer.
3. **Spot the bug.** Why is this wrong, and how do you fix it?
   ```python
   page.get_by_role("button", name="Add to cart").click()
   with page.expect_response("**/api/cart/items") as info:
       pass
   ```
4. **Write one.** Add a test that fills the quantity field with `0`, clicks "Add to cart", and asserts
   the validation message and `aria-invalid`. Predict the message from requirement `FR-CART-02` in
   [`docs/store-requirements.md`](../../docs/store-requirements.md), then check it against the page.
   If your prediction and the page disagree, which is wrong: the test, the page, or the requirement?
5. **Handle a dialog yourself.** Make the "Empty cart" test *dismiss* the dialog explicitly and
   assert that the cart is unchanged. Why is that a stronger test than relying on the default?
6. **Wait for a disappearance.** The reviews spinner (`reviews-loading`) goes away. Write the
   assertion that waits for that, and say why `not_to_be_visible` is not the only way to express it.
7. **Choose.** For each, name the best tool: (a) the cart badge changes after a click; (b) a download
   starts after a click; (c) the page redirects after login; (d) a pop-up covers the page.

## Check your understanding

1. What is the difference between `expect(x).to_have_text("1")` and `assert x.inner_text() == "1"`?
2. Name three actionability checks and say what Playwright does when one fails.
3. Why must `expect_response` be entered *before* the click?
4. Why is `time.sleep(2)` wrong even when it makes the test pass?
5. What happens to a `confirm()` dialog if you do nothing?
6. Why should you raise a timeout for one assertion rather than the global timeout?
7. When is it safe to use a plain read such as `all_inner_texts()`?
8. Why is `force=True` a warning sign?

<details>
<summary>Answers</summary>

1. `expect` retries until the condition holds or the timeout expires; `inner_text()` reads once, at
   that instant, so it races the page.
2. For example visible, stable, enabled, receives events, editable. It keeps retrying until all pass
   and fails with the reason if the timeout is reached.
3. Otherwise a fast response could arrive between the click and the start of listening, and be
   missed. The context manager starts listening first.
4. Too short on a slow day (the test fails for no reason), too long on every other day (it wastes
   time), and it conceals what you are really waiting for.
5. Playwright dismisses it (answers Cancel). The action behind it does not happen, so the click seems
   to do nothing.
6. A global increase makes every genuine failure take longer to report, and hides slow pages that
   deserve attention.
7. When the page is already settled: after waiting for a done signal, or when you only gather values
   to compute with.
8. It skips the checks that mirror what a real user can do. If forcing was needed, a user could not
   do it either: a bug in the site or in the test.
</details>

## Common mistakes

* **`assert locator.inner_text() == ...` / `assert locator.count() == ...`** straight after an action.
* **`time.sleep()` / `wait_for_timeout()`** to "give it a moment".
* **Waiting for `networkidle`.**
* **Starting `expect_response` after the click.**
* **`force=True`** to silence an actionability failure.
* **Ignoring dialogs**: a "click that does nothing" is often a dismissed confirm.
* **A global timeout of 60 s** because one page is slow.
* **Waiting for the wrong thing**: a spinner disappearing does not mean the data arrived. Assert on the data.
* **Several assertions racing each other.** Assert the *last* thing that must happen; earlier steps
  are then known to be complete.

## Key takeaways

* Playwright waits for the element to be ready before it acts.
* `expect(...)` retries; `inner_text()`, `count()` and `is_visible()` do not.
* Wait for conditions: a text, a state, a response, an `aria-busy` flag. Never for time.
* Register `expect_response` before the click that triggers it.
* Dialogs are dismissed unless you handle them; overlays have `add_locator_handler`.
* Make timeouts specific, and make failure messages self-explanatory.

## Further reading

* Auto-waiting and actionability: <https://playwright.dev/python/docs/actionability>
* Assertions: <https://playwright.dev/python/docs/test-assertions>
* Actions: <https://playwright.dev/python/docs/input>
* Events and waiting: <https://playwright.dev/python/docs/events>
* Dialogs: <https://playwright.dev/python/docs/dialogs>

## Next

[Module 10: Debugging, codegen and the trace viewer](10-debugging-codegen-trace-viewer.md)
