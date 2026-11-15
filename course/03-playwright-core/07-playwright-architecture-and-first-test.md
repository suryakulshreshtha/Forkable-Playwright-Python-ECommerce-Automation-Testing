# Module 07: Playwright architecture and your first test

> **Part 3: Playwright core** · about 3 hours
> **Code:** [`tests/m07_first_browser_tests/test_first_steps.py`](../../tests/m07_first_browser_tests/test_first_steps.py) and [`scripts/first_script.py`](../../scripts/first_script.py)
> **Official documentation:** <https://playwright.dev/python/docs/intro>

Until now you have tested functions. From here on you test a *website*: a program you cannot import
and call, running in a browser you must remote-control. This module explains what Playwright is
made of, so that the objects in every later lesson (`page`, `context`, `locator`) have a place in
your head, and then writes a first set of browser tests.

## Learning objectives

After this module you can:

1. Describe, in a few sentences, how a Python test makes a browser click a button.
2. Name the Playwright objects, and say what each represents and who owns it.
3. Explain what a **browser context** is and why it is the foundation of test isolation.
4. Write a test that opens a page, interacts with it, and asserts on the result.
5. Run it headed, slowed down, in another browser, and in another device profile.
6. Use Playwright without pytest, and say what pytest-playwright adds.
7. Choose between the synchronous and asynchronous APIs.

---

## 1. What Playwright is

**Playwright** is an open-source library from Microsoft for automating browsers. It is not a test
runner, and it is not a Python-only tool: the same engine is driven by libraries for JavaScript,
Python, Java and .NET, and the Python one is an official product, not a wrapper written by
volunteers. You write Python; Playwright makes a real browser do the work.

What it gives you that makes tests dependable (each is a later module):

| Feature | Why it matters | Module |
|---|---|---|
| **Auto-waiting** | Before acting, it waits until an element is visible, stable and enabled. No manual sleeps. | 09 |
| **Web-first assertions** | `expect(...)` retries until a condition is true or a timeout expires. | 09 |
| **Isolated contexts** | Every test gets a fresh, empty "profile" in milliseconds. | 07 |
| **Locators by role and text** | Find things the way a person describes them. | 08 |
| **Tracing** | A recording of a failed test you can scrub through. | 10 |
| **Network control** | Intercept, record and fake requests. | 18 |
| **One API, three engines** | Chromium, Firefox and WebKit. | 21 |

## 2. How it works

```text
 your test (Python)  ──►  Playwright library  ──►  driver  ──►  browser  ──►  the website
        pytest              playwright package    (Node.js)    Chromium /     ForkMart
                                                               Firefox /
                                                               WebKit
```

1. The `playwright` Python package is a thin client. It **starts a driver process**, a small Node.js
   program that ships *inside* the package (you did not have to install Node), and talks to it.
2. The driver launches the **browser** and controls it through the browser's own automation
   interface. Playwright ships tested builds of each engine, which is why `playwright install` is a
   separate step, and why a Playwright upgrade can require downloading the browsers again.
3. When your code says `page.get_by_role("button", name="Add to cart").click()`, the library sends
   the command to the driver; the driver finds the element, **waits** until it can be clicked, clicks
   it, and reports back. Your code continues only after the result returns.

So a Playwright "call" is a conversation across processes, which is why a misbehaving browser can
make a test hang and why Playwright time-limits almost everything.

Browser engines and the download are explained in
[Setup 3, step 4](../00-setup/03-project-and-environment-setup.md); you do not need to repeat it.

## 3. The objects, from the outside in

```text
Playwright                    the entry point; starts the driver
 └── BrowserType              .chromium / .firefox / .webkit
      └── Browser             one running browser process
           └── BrowserContext an isolated profile: cookies, storage, permissions, viewport
                └── Page      one tab
                     └── Frame        the page, or an iframe inside it
                          └── Locator a description of how to find an element, evaluated on use
```

| Object | Think of it as | Created by |
|---|---|---|
| `Browser` | The browser application, running | `playwright.chromium.launch()` |
| `BrowserContext` | A **brand-new private window with its own empty profile**: no cookies, no history, no logins | `browser.new_context()` |
| `Page` | One tab inside that window | `context.new_page()` |
| `Locator` | A *recipe* for finding an element, not the element itself | `page.get_by_role(...)` |

### The browser context is the heart of isolation

A context has its own cookies, `localStorage`, cache and permissions, and **nothing is shared between
two contexts**, even in the same browser. Creating one takes a few milliseconds, while launching a
whole browser takes a second or more. So the framework launches the browser once per run and a
fresh context for every test. Test A putting a mug in the cart cannot be seen by test B, whatever the
order, because they are in different contexts. Nothing to clean up, and nothing to leak.

This is also how you model several people at once, which is hard in a tool that has one browser
profile: `new_context()` twice gives you Alice and Bob in the same test.

### A locator is a recipe

`page.get_by_role("button", name="Add Ember Ceramic Mug to cart")` does **not** search the page when
you write it. It creates a `Locator`: a description. The search happens each time you *use* the
locator (`.click()`, `expect(...)`), against the page as it is at that moment. That is why a locator
stays valid after the page re-renders, and why Playwright can retry. Module 08 covers locators in
depth.

## 4. The pytest-playwright plugin

You could write tests by calling Playwright directly (Section 8), but you would then have to launch
and close browsers, contexts and pages yourself, in every test. The **pytest-playwright** plugin does
it through fixtures (Module 06):

| Fixture | Scope | What the test receives |
|---|---|---|
| `playwright` | session | The Playwright entry point |
| `browser_type`, `browser` | session | The chosen engine, one running browser |
| `context` | function | A fresh `BrowserContext` for this test |
| `page` | function | One new tab inside that context |
| `new_context` | function | A factory for *extra* contexts |
| `browser_context_args` | session | A dictionary of options for every context (the course sets locale and time zone) |

For each test the plugin creates a context and a page, hands you the page, and **closes both
afterwards**, even when the test fails. That is the whole lifecycle, and you can watch it with
`--setup-show` exactly as you did in Module 06.

It also adds command-line options. These are the ones you will use daily:

| Option | Effect |
|---|---|
| `--headed` | Show the browser window (the default is headless: no window) |
| `--slowmo 500` | Pause 500 ms between actions, so a human can follow |
| `--browser firefox` | Use another engine (`chromium`, `firefox`, `webkit`); repeat it to run in several |
| `--browser-channel chrome` | Use the Chrome (or `msedge`) installed on your computer |
| `--device "iPhone 13"` | Emulate a device: viewport, user agent, touch |
| `--base-url http://...` | Where relative URLs such as `"/"` point |
| `--tracing on` / `retain-on-failure` | Record a trace (Module 10) |
| `--screenshot only-on-failure` | Save a picture when a test fails |
| `--video retain-on-failure` | Record a video; keep it only for failures |

The course's `pyproject.toml` already turns on tracing and screenshots for failures (Module 05).

## 5. Your first tests, line by line

Open [`test_first_steps.py`](../../tests/m07_first_browser_tests/test_first_steps.py). The simplest
test is just this:

```python
from playwright.sync_api import Page, expect


def test_the_home_page_opens(page: Page):
    page.goto("/")
    expect(page).to_have_title("ForkMart | Everyday goods for curious testers")
    expect(page.get_by_role("heading", level=1)).to_have_text("Everyday goods for curious testers")
```

* **`page: Page`** asks for the plugin's fixture. The `: Page` is a type hint that makes your editor
  suggest every method; it is not required to run.
* **`page.goto("/")`** navigates. The address is *relative*: the host and port come from the
  `base_url` fixture (Module 06), which starts a private store for the run unless you point it at an
  external one. A test that never mentions a host name runs unchanged on your laptop, in CI and against
  staging. It waits until the page has loaded.
* **`expect(page).to_have_title(...)`** is a **web-first assertion**. If the title is not right
  *yet*, it keeps checking until it is or until five seconds pass. That retry is what replaces
  `sleep()`, and you will use it hundreds of times. Module 09 explains it fully.
* **`get_by_role("heading", level=1)`** finds the page's `<h1>` the way a screen-reader user
  would.

The next tests add an interaction and a consequence:

```python
def test_adding_a_product_updates_the_cart_badge(page: Page):
    page.goto("/")
    badge = page.get_by_test_id("cart-count")
    expect(badge).to_have_text("0")

    # Name the section as well as the product: once the "Top rated" list has loaded,
    # the mug can appear there too (Module 08, "Narrowing down").
    featured = page.get_by_test_id("featured-products")
    featured.get_by_role("button", name="Add Ember Ceramic Mug to cart").click()

    expect(badge).to_have_text("1")  # appears a moment later; expect() keeps looking
```

Note the shape: **look, act, look again.** Assert the starting state (`0`) so that the test proves
something changed, then act, then assert the result. The click returns as soon as it has clicked;
the *store's* answer arrives asynchronously, and `expect` is what waits for it.

### Address assertions and regular expressions

```python
expect(page).to_have_url(re.compile(r"/products$"))
```

A page address contains a host and perhaps query parameters you do not care about. A regular
expression (Module 04) says "ends with `/products`". `to_have_url` accepts a string for an exact
match too, and a pattern when only part matters.

### Navigation helpers and the response

`page.go_back()`, `page.go_forward()` and `page.reload()` behave like the browser buttons.
`page.goto()` also **returns the response** to the document request, so you can check the HTTP
status without any other tool:

```python
response = page.goto("/this-page-does-not-exist")
assert response.status == 404
expect(page.get_by_role("heading", name="Page not found")).to_be_visible()
```

The second line checks the HTTP layer, the third what the user sees. A custom "not found" page that
accidentally returns status 200 would confuse search engines; one check each catches both.

## 6. Isolation, demonstrated

Two tests in the file prove the point of Section 3:

```python
def test_adding_a_product_updates_the_cart_badge(page): ...  # puts a mug in ITS cart


def test_every_test_starts_with_a_clean_browser(page):
    page.goto("/")
    expect(page.get_by_test_id("cart-count")).to_have_text("0")
```

The second passes whether it runs before or after the first, because each test has its own context
and so its own cookies. Run it in a different order or in parallel and nothing changes. That
property is worth more than any other in a large suite.

To prove that two tabs of the **same** context *do* share a session, `test_browser_context_and_page_form_a_hierarchy`
opens a second tab and sees the cart contents; `test_two_shoppers_in_one_test` uses `new_context()`
twice and sees them separated. Two shoppers is how you test anything involving more than one person:
stock contention, an admin and a customer, a gift being shared.

## 7. Seeing what the browser is doing

Test code runs in milliseconds, which is useless for learning. Watch it instead:

| Goal | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Show the window | `pytest tests/m07_first_browser_tests --headed` | `pytest tests\m07_first_browser_tests --headed` |
| …slowed down | `pytest tests/m07_first_browser_tests --headed --slowmo 400` | `pytest tests\m07_first_browser_tests --headed --slowmo 400` |
| One test | `pytest tests/m07_first_browser_tests -k badge --headed --slowmo 600` | `pytest tests\m07_first_browser_tests -k badge --headed --slowmo 600` |
| In Firefox | `pytest tests/m07_first_browser_tests --browser firefox` | `pytest tests\m07_first_browser_tests --browser firefox` |
| In WebKit | `pytest tests/m07_first_browser_tests --browser webkit` | `pytest tests\m07_first_browser_tests --browser webkit` |
| With installed Chrome | `pytest tests/m07_first_browser_tests --browser-channel chrome` | `pytest tests\m07_first_browser_tests --browser-channel chrome` |
| Phone profile | `pytest tests/m07_first_browser_tests --device "iPhone 13"` | `pytest tests\m07_first_browser_tests --device "iPhone 13"` |

`--slowmo` is a learning aid and a debugging aid. **Never** use it to make a flaky test pass:
that conceals a missing wait (Module 20).

Headed mode needs a display. On a server or in CI there is none, which is why headless is the default.

## 8. Playwright without pytest

Everything the fixtures do is written out in
[`scripts/first_script.py`](../../scripts/first_script.py). The core is these lines:

```python
with LiveServer() as store, sync_playwright() as playwright:  # start a store and the driver
    browser = playwright.chromium.launch(headless=True)  # start a browser
    context = browser.new_context(base_url=store.url)  # a fresh, isolated profile
    page = context.new_page()  # a tab

    page.goto("/")
    featured = page.get_by_test_id("featured-products")  # the mug is also in "Top rated"
    featured.get_by_role("button", name="Add Ember Ceramic Mug to cart").click()
    expect(page.get_by_test_id("cart-count")).to_have_text("1")

    context.close()  # close what you opened
    browser.close()
```

Run it, then read it twice:

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Headless | `python scripts/first_script.py` | `python scripts\first_script.py` |
| Watch it | `python scripts/first_script.py --headed` | `python scripts\first_script.py --headed` |

This **library** style is what you would use to automate a task (take screenshots, scrape a page,
fill a form daily) that is not a test. For testing, pytest-playwright gives you the runner, the
fixtures, the options and the reports, so you use the library through the plugin.

## 9. Synchronous or asynchronous?

Playwright for Python has two interfaces with the same methods:

| | Import | Style |
|---|---|---|
| **Sync** | `from playwright.sync_api import ...` | Ordinary code: `page.click(...)` |
| **Async** | `from playwright.async_api import ...` | `await page.click(...)` inside `async def` |

This course uses **sync** throughout. It reads top to bottom like the steps of a manual test, which
suits test code, and it is what `pytest-playwright` provides. Use async only if the code under test
must share an event loop with other asynchronous Python. Do not mix the two in one test: calling the
sync API from inside a running asyncio loop raises an error telling you to use the async one.

## 10. Try it

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m07_first_browser_tests -v` | `pytest tests\m07_first_browser_tests -v` |
| Watch the lifecycle | `pytest tests/m07_first_browser_tests -k clean_browser --setup-show` | `pytest tests\m07_first_browser_tests -k clean_browser --setup-show` |
| Run the script | `python scripts/first_script.py --headed` | `python scripts\first_script.py --headed` |

Expect 9 tests passing. The browsers open and close by themselves.

## Exercises

1. **Predict the lifecycle.** Run the `--setup-show` command. Which fixtures are `S` (session) and
   which `F` (function)? Find `context` and `page` and the order in which they are torn down.
2. **Break an assertion.** Change `to_have_text("1")` to `to_have_text("2")` in the badge test, run
   it, and read the failure. How long did it take to fail, and why? Restore it.
3. **Watch it.** Run the whole module with `--headed --slowmo 400`. Which test is easiest to follow,
   and which is hardest?
4. **Add a test.** Write a test that opens `/products`, clicks the first product's name, and asserts
   that the address now looks like a product page. (Hint: product addresses end in a *slug*, such as
   `/products/ember-ceramic-mug`, so use `re.compile(r"/products/[a-z-]+")`. Find the link with
   `page.get_by_test_id("product-card").first.get_by_role("link").first`; Module 08 explains why.)
5. **Two shoppers.** Using `new_context()`, write a test where Alice adds the *Ember Ceramic Mug* and
   Bob adds the *Trailhead Rain Jacket*, and assert that each sees a cart count of `1` in their own
   browser.
6. **Another engine.** Run the module with `--browser firefox` and `--browser webkit`. Do the results
   differ? (If the browsers are not installed, run `python -m playwright install firefox webkit`.)
7. **The script.** Change `scripts/first_script.py` so that it also takes a screenshot of the cart
   page (`page.screenshot(path="cart.png")`), then delete `cart.png`.

## Check your understanding

1. Which process actually controls the browser: your Python test, the `playwright` package, or the
   driver?
2. What does a browser context contain, and why is a new one created for every test?
3. Is `page.get_by_role(...)` a search? When is it evaluated?
4. Why use a relative address (`"/"`) in `page.goto`?
5. What does `expect(badge).to_have_text("1")` do if the text is currently `"0"`?
6. What would you use `new_context()` for?
7. Why does the course use the sync API?

<details>
<summary>Answers</summary>

1. The driver, a Node.js process bundled in the package, controls the browser; the Python code
   sends it commands.
2. Its own cookies, local storage, cache, permissions and viewport. A fresh one per test means no
   test can see another's data, and no cleanup is needed.
3. No. It creates a `Locator`, a description. The search happens each time the locator is used.
4. The host and port come from one place (`base_url`), so the same test runs against any
   environment.
5. It retries until the text becomes `"1"` or the timeout (five seconds in this course) passes, then
   fails with a message showing what it saw.
6. A second, independent visitor in the same test: two shoppers, or an admin and a customer.
7. It reads like the steps of a manual test and is what `pytest-playwright` provides.
</details>

## Common mistakes

* **`time.sleep()` after a click.** Use `expect(...)` on the thing that should change.
* **Asserting immediately with plain `assert`.** `assert badge.inner_text() == "1"` reads the text
  *once*, before the store has answered. Use `expect` (Module 09).
* **One shared context for the whole suite** "for speed". Tests then depend on each other.
* **Forgetting to close** a browser or context in a script. Use `with` or `close()`.
* **Hard-coding `http://localhost:5055`.** Use the relative address and `base_url`.
* **Mixing the sync and async APIs.**
* **Blaming Playwright for a flaky test** before checking for a missing wait.

## Key takeaways

* Your Python code talks to a bundled driver, which controls a real browser.
* **Browser → Context → Page → Locator.** A context is an isolated profile; one per test.
* A locator is a recipe, evaluated when used; `expect` retries until it is true.
* Look, act, look again.
* pytest-playwright is the glue: fixtures that open and close everything, and command-line options
  for headed, slow, other browser and other device.

## Further reading

* Writing tests: <https://playwright.dev/python/docs/writing-tests>
* Pytest plugin reference (fixtures and CLI options): <https://playwright.dev/python/docs/test-runners>
* Browser contexts: <https://playwright.dev/python/docs/browser-contexts>
* Library guide: <https://playwright.dev/python/docs/library>

## Next

[Module 08: Locators](08-locators.md)
