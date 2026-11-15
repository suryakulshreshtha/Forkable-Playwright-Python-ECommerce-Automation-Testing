# Module 11: Framework architecture

> **Part 4: Framework design** · about 3 hours
> **Code:** [`tests/m11_framework_design/`](../../tests/m11_framework_design/test_framework_building_blocks.py) · the whole [`framework/`](../../framework/) package and the root [`conftest.py`](../../conftest.py)

A test suite of fifty tests is a collection of scripts. A suite of five hundred is a codebase, and it
needs design for the same reason any codebase does: so that a change in one place does not break
ten others. This module is about where things belong. [Module 12](12-page-object-model.md) then zooms
in on the biggest piece, page objects.

## Learning objectives

After this module you can:

1. Say what a test framework is, and what it is not.
2. Describe the layers of this repository and what each may depend on.
3. Explain why tests create their own data, and how reproducible, unique data is generated.
4. Explain why each worker owns its own store, and how that makes parallel runs safe.
5. Choose between the two API clients (`api` and `shop_api`) for a job.
6. Use setup shortcuts (API calls and fixtures) instead of clicking through the UI.
7. Recognise four common framework mistakes before you make them.

---

## 1. What a "framework" is

A framework is **the shared code that keeps individual tests short and readable**: configuration,
test data, a way to reach the system, helpers for pages, and fixtures that put the world in a
known state. Nothing grander. It is not a product you install, and it is not a goal in itself.

A good framework has one test of its own: **can a newcomer read a test and see what behaviour it
checks, without reading anything else?** Compare:

```python
# Hard to read: mechanics everywhere, intent nowhere
def test_checkout(page):
    page.goto("http://localhost:5055/")
    page.locator("li.card:nth-child(3) button").click()
    page.wait_for_timeout(1000)
    page.locator("#cart-link").click()
    ...

# Easy to read: the test says what it checks
def test_a_guest_can_buy_a_mug(page, shop_api):
    shop_api.add_to_cart(PRODUCTS.MUG.id)
    CartPage(page).open().proceed_to_checkout()
    order = CheckoutPage(page).checkout_as(new_shopper().email, new_address("US"))
    expect(order.status).to_have_text("Confirmed")
```

The second is not shorter because it hides things; it is shorter because the *mechanics* (locators,
waits, payment-frame handling) live in one place where they can be fixed once.

> **When not to build one.** For a single page and a dozen tests, a framework is overhead. Start
> with plain tests and fixtures; extract a page object when you copy the same locators a third
> time. Structure should follow need.

## 2. The layers

```text
 tests/            WHAT is checked.          Reads like the business requirement
   │
   ▼
 conftest.py       WHAT the test is given.   Fixtures: page, api, signed_in_page, set_stock ...
   │
   ▼
 framework/
   ├─ pages/       HOW to use a page         CartPage, CheckoutPage ...   (Module 12)
   ├─ components/  HOW to use a piece        ProductCard, Header, OrderSummary
   ├─ api/         HOW to talk to the API    ForkMartApi
   ├─ data/        WHAT to type              factories, products, cards
   ├─ utils/       small pure helpers        money, settled
   ├─ settings.py  WHERE things are          environment variables
   └─ live_server.py  a private store         for each worker
   │
   ▼
 Playwright        the driver                (you do not modify this)
```

One rule keeps it healthy: **dependencies point downwards only.** Tests may use anything below them.
Pages use components and Playwright. `settings` and `data` know about nothing above them. Nothing
in `framework/` imports from `tests/`. When you feel the urge to import "upwards", the code is in
the wrong layer.

### The repository at a glance

| Folder | Contains | Module |
|---|---|---|
| `store/` | **The system under test** (ForkMart). It is the "product", not part of the framework | the course's own app |
| `framework/` | Reusable test code, no tests | 11, 12 |
| `tests/` | The tests, one folder per module | 02 to 20 |
| `conftest.py` | Fixtures shared by every test | 06, 11 |
| `docs/` | Requirements and the store's reference | 01, 03 |
| `manual-testing/` | Plan, cases, charters, checklists | 03 |
| `exercises/` | Broken tests to fix | 10 |

## 3. Configuration

Nothing environment-specific is hard-coded. [`framework/settings.py`](../../framework/settings.py)
reads **environment variables**, with an optional `.env` file for convenience on your own machine:

| Setting | Meaning | Default |
|---|---|---|
| `FORKMART_BASE_URL` | An already-running store to test. Empty means "start a private one" | empty |
| `EXPECT_TIMEOUT_MS` | How long `expect(...)` retries | `5000` |
| `FORKMART_DEMO_EMAIL` / `_PASSWORD` | A shopper that exists in every fresh store | `demo@forkmart.test` / `Demo1234!` |
| `FORKMART_LATENCY_MS` | Delay the store adds to slow endpoints | `250` |
| `TEST_DATA_SEED` | Replays generated test data | random |

Why environment variables? The same suite must run on your laptop, on CI and against a shared test
environment **without editing code**, and passwords and tokens must never be committed. `.env` is
in `.gitignore`; `.env.example` (no secrets) is committed. A real environment variable always wins
over the file, which is what you want in CI.

The `base_url` fixture then picks the address, in this order: `--base-url` on the command line,
`base_url` in `pyproject.toml`, `FORKMART_BASE_URL`, and finally **a private store started for the
session**. That last default is the one that makes `pytest` work on a fresh clone with nothing running.

## 4. Test data

> **Rule 1: every test creates the data it needs.** A test that relies on a shopper another test
> left behind passes or fails depending on the order tests run in. And the order changes the moment
> you run in parallel.

> **Rule 2: generated data must be unique and reproducible.** Unique, so two tests never register
> the same e-mail. Reproducible, so a failure in CI can be replayed with the same values.

[`framework/data/factories.py`](../../framework/data/factories.py) applies both:

```python
shopper = new_shopper()                      # a brand-new, valid shopper
shopper = new_shopper(password="short")      # override only what THIS test is about
berlin  = new_address("DE", city="Berlin")   # a valid address in a given country
```

* **Unique:** each e-mail gets a random suffix, and ends in `@forkmart.test`. `.test` is a reserved
  domain: mail to it can never reach a real person. (Never use a real-looking address in test data:
  one day a test will send it a message.)
* **Safe:** generated names can contain characters an e-mail forbids (O'Connor, Smith-Jones). The
  factory strips them. Without that, registration would fail for roughly one seed in fifty, which
  is a textbook flaky test. Data generators are a common source of flakiness.
* **Reproducible:** [Faker](https://faker.readthedocs.io/) is seeded. The seed is printed at the top
  of every run:

  ```text
  test data seed: 862783  (replay with TEST_DATA_SEED=862783)
  ```

  | | macOS / Linux | Windows (PowerShell) |
  |---|---|---|
  | Replay a run's data | `TEST_DATA_SEED=862783 pytest` | `$env:TEST_DATA_SEED = "862783"; pytest` |

* **Override only what matters.** `new_shopper(password="short")` says that the password is the point
  of this test; the name and e-mail are irrelevant, so they are invented. That is easier to read
  than a fully spelt-out record.

**Parallel runs.** Each worker under `pytest -n` is a separate process. For the printed seed to
mean anything, they must all use it, so `factories.py` puts the chosen seed into the environment
before the workers start (a test in this module pins that). The seed then replays the **values**
exactly in a single process; with several workers, which test lands on which worker can vary from
run to run, so the same values may be handed to different tests. Treat the seed as strong evidence,
not a time machine, and confirm a parallel-only failure by re-running with `-n 0` (no workers).

Product data comes from a **catalogue of constants** (`PRODUCTS.MUG.id`, `.name`, `.url`) instead of
magic numbers and strings in tests, so a renamed product changes one file.

## 5. Isolation: one store per worker

Tests that share a database fight over it: one empties the cart another is reading, one sets stock
to zero while another buys the same item. The classic remedies (carefully designed unique data,
transactions, cleanup scripts) are all fragile. This course takes a stronger approach:

> **Each worker process gets its own private copy of the whole store.**

[`framework/live_server.py`](../../framework/live_server.py) starts ForkMart in the test process on a
free port. The session-scoped `base_url` fixture (Module 06) creates one per worker, and stops it at
the end. With `pytest -n 4` there are four stores, four sets of stock and orders, and **no way for
workers to interfere**. `test_two_stores_do_not_share_any_state` proves it: set the mug's stock to 1
in one store and the other still has 250.

Inside a worker, tests still share that worker's store, which is why tests have **their own data**
(Rule 1) and why stock-changing tests use `set_stock`, which restores the original afterwards.

Real systems cannot always be copied this way. The same principles apply with larger tools:
containers per worker, a database per test class, unique tenants or accounts per test. What does not
change is the goal: *a test must not be able to see another test's state.*

### Test hooks

To put the store into a particular state quickly, ForkMart exposes endpoints under `/api/test/`:
reset all data, set a product's stock, advance an order through its life cycle. Real systems have
equivalents: a seeding script, an admin API, a database fixture. Two rules apply:

* **Use them for setup, never for the behaviour under test.** A test of ordering must place the
  order through the real path, not through a shortcut.
* **They must be switched off in production.** The store has a flag for that, and
  `test_test_hooks_can_be_switched_off_as_they_would_be_in_production` shows the endpoints returning
  `404` once disabled. A test back door left open on a live system is a serious vulnerability.

## 6. Two API clients, and who shares cookies

Playwright can send HTTP requests without a page (`APIRequestContext`). The framework wraps them in
`ForkMartApi`, and there are **two ways to obtain one**, with a difference you must understand:

| Fixture | Built from | Cookies | Use it for |
|---|---|---|---|
| `api` | `playwright.request.new_context()` | **Its own, separate** jar | Pure API tests: a visitor with no browser |
| `shop_api` | `page.request` | **Shared with the browser** | UI setup: whatever it does, the page will see |

```python
def test_shop_api_acts_as_the_browser(page, shop_api):
    shop_api.add_to_cart(PRODUCTS.MUG.id, quantity=3)      # one HTTP call
    page.goto("/")
    expect(page.get_by_test_id("cart-count")).to_have_text("3")    # the browser has them

def test_api_is_a_different_visitor(page, api):
    api.add_to_cart(PRODUCTS.MUG.id, quantity=3)           # a different visitor's cart
    page.goto("/")
    expect(page.get_by_test_id("cart-count")).to_have_text("0")    # the browser sees nothing
```

Choosing the wrong one is a classic confusing failure ("I added it, but the page shows an empty
cart"). Both tests above are kept as the memory aid.

The client has two layers: **low-level** methods (`get`, `post`) return the raw response so a
test can assert on a status code or an error body; **high-level** helpers (`add_to_cart`,
`place_order`) *insist on success* and raise `ApiError` with the URL, status and body when they do
not. That second behaviour matters for **setup**: a setup call that fails silently produces a
mysterious failure three steps later. `ApiError` subclasses `AssertionError`, so pytest reports it
as an ordinary test failure with a clear message.

## 7. Setup shortcuts: do not click what you are not testing

A test about the *cart page* should not first drive the home page, click a product, and wait for a
toast: that makes the cart test fail whenever the home page breaks. Set up with the API and test one
thing:

```python
def test_a_line_can_be_removed(page, shop_api):
    shop_api.add_to_cart(PRODUCTS.MUG.id, 2)       # setup: milliseconds, no browser
    cart = CartPage(page).open()
    cart.line(PRODUCTS.MUG.name).remove()          # the behaviour under test
```

Fixtures package the common setups:

| Fixture | State it provides | Why a fixture |
|---|---|---|
| `signed_in_page` | A browser already signed in as a fresh shopper | Skips the login form. Only the login tests fail when login breaks |
| `registered_shopper` | An account that exists, but nobody is signed in | For login and recovery tests |
| `set_stock(product_id, n)` | A product with exactly `n` in stock; restored afterwards | Tests "last one" without a warehouse |
| `shopper` | Data for someone who does not exist yet | For registration tests |

This is a general principle: **each test should fail for exactly one reason.** If twenty tests all
sign in through the form, one login bug makes twenty red tests and hides which one matters.

## 8. Determinism

A suite is only as trustworthy as it is repeatable. The root `conftest.py` pins what would otherwise
vary between machines:

```python
return {**browser_context_args, "locale": "en-US", "timezone_id": "UTC"}
```

Without it, a developer in Berlin sees `14,50 €` and `15.11.2026` while CI in Oregon sees `$14.50`
and `11/15/2026`, and a text assertion passes on one and fails on the other. A single test that
*wants* another locale says so explicitly with
`@pytest.mark.browser_context_args(locale="de-DE", timezone_id="Europe/Berlin")` (Module 18).

Other sources of non-determinism to control: the clock (Module 18's `page.clock`), random data
(seeded), network (mocked, Module 18), animation (`prefers-reduced-motion`), and test order (never
rely on it).

### Why a fresh browser context per test is cheap

You might worry that isolation costs time. Launching a **browser** takes a second or more, and the
plugin does it once for the whole session. Creating a **context** (a clean profile, Module 07)
inside a running browser is a matter of milliseconds, with no processes to start. So the framework
pays for the browser once and for isolation per test only a few milliseconds.

## 9. Automatic markers

A hook in the root `conftest.py` inspects the fixtures each test asks for and labels it `unit`
(no browser, no store), `api` (HTTP only) or `ui` (a browser). Nobody has to remember to add the
marker, and `pytest -m unit` always means what it says. The three tests at the end of the module
check that the labelling works.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Fast tests only | `pytest -m unit` | `pytest -m unit` |
| No browser needed | `pytest -m "unit or api"` | `pytest -m "unit or api"` |
| Browser tests only | `pytest -m ui` | `pytest -m ui` |

## 10. Four mistakes to avoid

1. **The "God" page object.** One class with every locator and action for the whole site. It grows
   to a thousand lines and everybody edits it at once. One page object per page, components for
   pieces that repeat (Module 12).
2. **The `utils.py` dumping ground.** A file of unrelated helpers that everything imports.
   Give a helper a home that names it (`money.py`, `settled.py`), and keep each small.
3. **Deep inheritance.** `CheckoutPage(PaymentPage(FormPage(BasePage)))` is hard to follow and hard
   to change. Prefer composition: a page *has* a header, it does not *inherit* one.
4. **Hiding assertions in helpers.** If `cart.add_mug()` also asserts the toast appears, tests that
   expect a different outcome (out of stock) cannot reuse it. Keep assertions in tests; helpers
   expose locators and values.

And a fifth that is easy to commit: **building the framework before the tests.** Grow it from
duplication you actually have.

## 11. Try it

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m11_framework_design -v` | `pytest tests\m11_framework_design -v` |
| See the layers' markers | `pytest tests/m11_framework_design --collect-only -q -m unit` | `pytest tests\m11_framework_design --collect-only -q -m unit` |
| Two stores at once | `pytest tests/m11_framework_design -k two_stores -v` | `pytest tests\m11_framework_design -k two_stores -v` |
| Point at your own running store | `python -m store` in one terminal, then `pytest --base-url http://127.0.0.1:5055 tests/m11_framework_design -k signed_in` | the same, in two PowerShell windows |

Expect 17 passed. In the last row you point the suite at a store **you** started, and it uses it
instead of starting its own. Both stores run the same code, so the tests pass either way.

## Exercises

1. **Draw it.** On paper, draw the layers for `test_signed_in_page_skips_the_login_form`. Which
   fixtures, factories, page objects and API calls take part, and in which order?
2. **Replay.** Run `pytest tests/m11_framework_design -k shopper` twice, noting the seed, then once
   with `TEST_DATA_SEED=<that seed>`. What stays the same, and what is still different (hint: the
   e-mail suffix)? Why is the suffix deliberately *not* reproducible?
3. **Prove isolation.** In a scratch file (create a folder `scratch/`, which `.gitignore` excludes,
   and not `tests/`, whose files must each name a lesson), write a test that sets the mug's stock to 0 with
   `set_stock`, and a second that asserts (through the `api` fixture) that the mug's stock is 250.
   pytest runs the node ids you list in the order you list them, so run it both ways:
   `pytest "f.py::test_sets_stock" "f.py::test_checks_stock"` and then the reverse. Both orders must
   pass. Now remove the restore step from a copy of `set_stock` and see one order fail: that is
   what shared state looks like.
4. **Pick a client.** For each, say `api` or `shop_api`: (a) check that `GET /api/products` returns
   14 products; (b) put a mug in the cart before opening `/cart`; (c) verify the API rejects an
   unauthenticated request with 401; (d) register a user so the browser is signed in.
5. **Spot the layer violation.** A page object imports `from tests.m14_cart_and_promotions import ...`.
   What is wrong, and where should the shared code live?
6. **Close the back door.** Start the store with test hooks off in one terminal, and send the reset
   request from another. What status do you get, and what would you get with the hooks on?

   | | macOS / Linux | Windows (PowerShell) |
   |---|---|---|
   | Terminal 1 | `FORKMART_TEST_HOOKS=0 python -m store` | `$env:FORKMART_TEST_HOOKS = "0"; python -m store` |
   | Terminal 2 | `curl -i -X POST http://127.0.0.1:5055/api/test/reset` | `curl.exe -i -X POST http://127.0.0.1:5055/api/test/reset` |

   (In PowerShell, plain `curl` is an alias of a different command, so type `curl.exe`.)

## Check your understanding

1. What is the test of a good framework?
2. In which direction may dependencies point, and why?
3. Why must every test create the data it needs?
4. Why do generated e-mail addresses end in `.test`?
5. What problem does one store per worker solve, and what does it not solve?
6. When would you use `api` rather than `shop_api`?
7. Why is it better to sign in through an API call than through the login form in most tests?
8. Why pin the locale and time zone?

<details>
<summary>Answers</summary>

1. A newcomer can read a test and see which behaviour it checks without reading anything else.
2. Downwards only (tests → fixtures → framework → Playwright). Upward imports mean code is in the
   wrong layer and create cycles.
3. A test that depends on another's leftovers passes or fails by execution order, which changes
   in parallel runs.
4. `.test` is a reserved domain: mail to it cannot reach a real person.
5. It stops workers interfering through shared data, so parallel runs are safe. It does not stop
   tests *within* a worker sharing state, so tests still need their own data.
6. For a pure API test with no browser, or when you deliberately want a separate visitor.
7. The test then fails only when the feature under test breaks, not when login breaks. Each test
   has one reason to fail.
8. So that dates and number formats are identical on every machine, making text assertions stable.
</details>

## Common mistakes

* **A test that quietly depends on the previous one.** Run it alone to find out.
* **Sharing one shopper across tests** "to save time."
* **Hard-coding `localhost:5055`** in a page object.
* **Using the wrong API client** and wondering why the page shows nothing.
* **Hiding the mechanics in a mega-fixture** that sets up "the usual state". A test must say what it
  needs.
* **Leaving test hooks reachable** on a real environment.
* **Generating random data without a seed**, so a failure cannot be replayed.

## Key takeaways

* A framework is shared code that keeps tests short; it grows from real duplication.
* Layers with one-way dependencies: tests → fixtures → pages/api/data → Playwright.
* Tests make their own, unique, reproducible data. Seeds are shared with parallel workers.
* One store per worker makes parallel runs safe; test hooks are for setup, not for the behaviour under test.
* Pick the API client by whose cookies you need.
* Set up with APIs, test one thing in the UI, and make everything deterministic.

## Further reading

* Playwright fixtures and test runners for Python: <https://playwright.dev/python/docs/test-runners>
* Playwright API testing: <https://playwright.dev/python/docs/api-testing>
* pytest fixtures: <https://docs.pytest.org/en/stable/how-to/fixtures.html>
* Faker: <https://faker.readthedocs.io/>

## Next

[Module 12: The Page Object Model](12-page-object-model.md)
