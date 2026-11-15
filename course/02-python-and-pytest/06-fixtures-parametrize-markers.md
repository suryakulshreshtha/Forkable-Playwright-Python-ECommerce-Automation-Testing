# Module 06: Fixtures, parametrize and markers

> **Part 2: Python and pytest** · about 3 hours
> **Code:** [`tests/m06_fixtures_and_parametrize/`](../../tests/m06_fixtures_and_parametrize/) (`conftest.py` and `test_fixtures.py`)
> **Official documentation:** <https://docs.pytest.org/en/stable/how-to/fixtures.html>

If you keep one idea from Part 2, keep this one: **a fixture is how a test asks for what it needs.**
Everything Playwright gives you in pytest, the `page`, the `context` and the `browser`, arrives
as a fixture. The framework you build in Part 4 is mostly fixtures. This module uses a small
in-memory model of the store (no browser) so that you can see the mechanism without anything else
going on.

## Learning objectives

After this module you can:

1. Write a fixture, and explain why a test receives it by name rather than by calling it.
2. Put setup *and* teardown in one fixture with `yield`.
3. Choose a fixture **scope** (`function`, `module`, `session`) and justify it.
4. Write a **factory fixture** when a test needs several of something.
5. Decide where a fixture belongs: in the test file, a class, a folder `conftest.py`, or the root one.
6. Combine `parametrize` markers and parametrised fixtures, and predict how many tests result.
7. Register, apply and select by **markers**, including from the command line.
8. Use `--setup-show` and `--fixtures` to see what pytest is doing.

---

## 1. The problem fixtures solve

Without fixtures, every test begins with the same preparation:

```python
def test_cart_total():
    shop = Shop()  # set up
    shop.add_to_cart("s", 6, 2)  # more set up
    assert shop.quote(shop.cart("s")).subtotal == Decimal("29.00")
    # ... and clean up, if needed
```

Copy that into forty tests and one change means forty edits; forget the clean-up in one and a later
test inherits its mess. A **fixture** names the preparation once, and tests *ask for it by name*:

```python
@pytest.fixture
def shop() -> Shop:
    """A brand-new in-memory store for one test."""
    return Shop()


def test_every_test_gets_its_own_fresh_instance(shop):  # <- asking for it
    assert shop.orders == {}
```

pytest sees the parameter named `shop`, finds the fixture with that name, runs it, and passes the
result in. This is **dependency injection**: the test states what it needs and does not care how
it is built. That is why you can change how the store is created in one place and every test follows.

Three rules to remember:

* The **name** is the connection. A typo in the parameter produces `fixture 'sop' not found`.
* A fixture is built **fresh for each test** by default, so tests cannot affect each other.
* You never call a fixture yourself. If you write `shop()` in a test, pytest raises an error.

## 2. Fixtures can use other fixtures

```python
@pytest.fixture
def cart_with_two_mugs(shop: Shop) -> str:  # asks for `shop`
    session_id = "session-under-test"
    shop.add_to_cart(session_id, product_id=6, quantity=2)
    return session_id


def test_fixtures_build_on_other_fixtures(shop, cart_with_two_mugs):
    cart = shop.cart(cart_with_two_mugs)
    assert cart.lines == {6: 2}
```

The crucial detail is in the test: it asks for `shop` **and** `cart_with_two_mugs`, and both refer
to the **same** `Shop` object, because within one test a fixture is built once and shared. So the
mugs the second fixture added are visible to the test. pytest builds the fixtures in dependency order
and tears them down in reverse.

Compose small fixtures instead of writing one that does everything. `signed_in_page` in the root
`conftest.py` is built exactly this way.

## 3. Setup and teardown with `yield`

Often the preparation has an opposite: stop the server you started, delete the record you created,
restore the stock you changed. Use `yield` to split the fixture in two:

```python
@pytest.fixture
def tracked_resource():
    EVENTS.append("setup")  # runs BEFORE the test
    yield "the resource"  # <- the test receives this value and runs
    EVENTS.append("teardown")  # runs AFTER the test, even if the test failed
```

Teardown runs **even when the test fails or errors**, which is the whole point: a cleanup that is
skipped by a failure leaves the next test a corrupted world. The fixture `set_stock` in the root
`conftest.py` uses this to restore a product's stock after a test changed it.

> A fixture that raises *before* the `yield` is reported as an `E` (error), not an `F`. The test
> never started. If you see lots of `E`, look at the fixtures first.

### See it happen

`--setup-show` prints every setup and teardown, with a letter for the scope. This is real output
for three tests (the `_pw_...`, `_session_faker` and similar lines are fixtures supplied by the
plugins; they are trimmed here):

```text
SETUP    S pytestconfig
        SETUP    F shop
        SETUP    F cart_with_two_mugs (fixtures used: shop)
        tests/.../test_fixtures.py::test_fixtures_build_on_other_fixtures ...
        TEARDOWN F cart_with_two_mugs
        TEARDOWN F shop
        SETUP    F tracked_resource
        tests/.../test_fixtures.py::test_setup_has_run_by_the_time_the_test_starts .
        TEARDOWN F tracked_resource
    SETUP    M expensive_catalogue
        tests/.../test_fixtures.py::test_a_module_scoped_fixture_is_built_once .
    TEARDOWN M expensive_catalogue
TEARDOWN S pytestconfig
```

Notice `cart_with_two_mugs` is torn down **before** `shop` (reverse order), and the indentation shows
the scope: `S` session (outermost), `M` module, `F` function (innermost).

## 4. Scope: how long a fixture lives

| `scope=` | Built | Typical use | Danger |
|---|---|---|---|
| `"function"` (default) | once per test | Almost everything. Fresh state. | Slow if setup is expensive |
| `"class"` | once per test class | Rare | |
| `"module"` | once per file | A read-only lookup built from a heavy source | State leaks between tests in the file |
| `"package"` | once per package | Rare | |
| `"session"` | once per run | Starting a server; opening a browser; reading settings | State leaks across *everything* |

```python
@pytest.fixture(scope="module")
def expensive_catalogue() -> dict[int, Decimal]:
    EVENTS.append("catalogue built")
    return {product.id: product.price for product in Shop().products.values()}
```

The rule of thumb is the heart of test-suite design:

> **Use the narrowest scope that is fast enough.** Widen it only for things that are expensive to
> create **and** that tests do not modify.

A wide-scope fixture that tests *do* modify is how tests come to depend on each other: test B only
passes if test A ran first and left the cart in a certain state. Such a suite works on your machine,
then fails in parallel or in a different order, and the failure is miserable to diagnose
(Module 20 returns to this).

The course applies the rule consistently. The store process is `session`-scoped, because starting it
takes a second. The browser *context* and *page* are `function`-scoped, because a fresh context is
cheap and guarantees isolation. Read `base_url` in the root `conftest.py` to see the first; Module 11
explains why the second costs almost nothing.

## 5. Factory fixtures: when one is not enough

A fixture returns one thing. If a test needs several baskets, return a **function** that builds them:

```python
@pytest.fixture
def make_basket(shop: Shop):
    counter = 0

    def _make(**quantities_by_product_id: int) -> str:
        nonlocal counter
        counter += 1
        session_id = f"basket-{counter}"
        for key, quantity in quantities_by_product_id.items():
            shop.add_to_cart(session_id, int(key.removeprefix("p")), quantity)
        return session_id

    return _make


def test_a_factory_fixture_builds_as_many_as_the_test_needs(shop, make_basket):
    small = make_basket(p13=1)  # one notebook
    large = make_basket(p1=1, p10=1)  # headphones and a jacket
    assert small != large
```

`nonlocal` lets the inner function change `counter` from the enclosing function. Factories are how
you give a test **exactly** the data it needs. In the framework, `new_shopper()` and `set_stock`
follow the same pattern.

## 6. Where a fixture lives (and who can see it)

pytest looks for a fixture by name, starting nearest to the test and moving outward:

| Defined in | Visible to |
|---|---|
| The test class | That class only |
| The test file | That file |
| A `conftest.py` in a folder | Every test in that folder and below it |
| The root `conftest.py` | Every test in the repository |
| A plugin (such as `pytest-playwright`) | Everything |

A fixture closer to the test **overrides** one of the same name farther away, which lets one module
customise an inherited fixture without touching the others. The module's own
[`conftest.py`](../../tests/m06_fixtures_and_parametrize/conftest.py) shows the layering: the `shop`
fixture exists only there, so no other module can see it. A `conftest.py` is discovered
automatically; you never import it.

> **Guideline:** keep a fixture as close as possible to the tests that use it. Promote it to a
> higher `conftest.py` only when a second module genuinely needs it.

Fixtures defined inside a class (`TestOrderLifecycle.token` and `.order` in the test file) are
visible to that class only, and may use `self`. They are tidy for a small story that has a few
steps, such as "place an order, then cancel it".

Two commands show what is available at any point:

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Fixtures visible to a folder | `pytest --fixtures tests/m06_fixtures_and_parametrize` | `pytest --fixtures tests\m06_fixtures_and_parametrize` |
| Setup and teardown order | `pytest tests/m06_fixtures_and_parametrize --setup-show -k tracked` | `pytest tests\m06_fixtures_and_parametrize --setup-show -k tracked` |

### The fixtures this course provides

You have not used a browser yet, but you can already read the list. They are defined in the root
`conftest.py` and are the foundation of everything after Module 07:

| Fixture | Scope | Gives the test |
|---|---|---|
| `base_url` | session | The store's address; starts a private store unless you point at an external one |
| `page`, `context`, `browser` | function / session | From `pytest-playwright`: a fresh page and isolated context |
| `api` | function | An API client with its own cookies |
| `shop_api` | function | An API client sharing the browser's cookies |
| `shopper` / `registered_shopper` | function | Data for a new shopper / one already registered |
| `signed_in_page` | function | A page whose browser is signed in |
| `set_stock` | function | Change a product's stock, restored afterwards |
| `assert_snapshot` | function | Compare a screenshot with an approved baseline |

## 7. Parametrisation, continued

Module 05 introduced `@pytest.mark.parametrize`. Three more things to know.

**Stacked decorators multiply.** Two markers produce every combination, here 3 x 3 = 9 tests:

```python
@pytest.mark.parametrize("quantity", [1, 5, 10])
@pytest.mark.parametrize("product_id", [6, 11, 13])
def test_stacked_parametrize_runs_every_combination(shop, product_id, quantity): ...
```

Use that for genuine combinations, and check the count with `--collect-only`: combinations grow
fast, and a suite that should have 40 tests but has 4,000 is slow for no benefit.

**A fixture can be parametrised too.** Every test that uses it runs once per value, without the
test mentioning parametrisation at all:

```python
@pytest.fixture(params=["US", "GB", "DE", "IN"])
def country(request: pytest.FixtureRequest) -> str:
    return request.param
```

`request` is a built-in fixture describing the test that asked; `request.param` is the current value.
Choose a parametrised **fixture** when many tests should run for every value (every country, every
browser; Module 21's cross-browser matrix is this idea) and a parametrised **test** when the cases
belong to a single test.

**One case can carry its own marker or id.** This table is a decision table in code, each row named
for the rule it checks:

```python
@pytest.mark.parametrize(
    ("product_id", "quantity", "expected_code"),
    [
        pytest.param(5, 1, "out_of_stock", id="sold-out-webcam"),
        pytest.param(6, 11, "quantity_limit", id="more-than-10"),
        pytest.param(6, 0, "invalid_quantity", id="zero", marks=pytest.mark.smoke),
    ],
)
def test_adding_to_cart_can_be_refused(shop, product_id, quantity, expected_code): ...
```

The test also asserts `shop.cart("s").lines == {}`: **a refused operation must leave the state
unchanged.** That second assertion is the kind of check that finds real bugs.

## 8. Markers: labels you can select by

A **marker** is a label on a test. You apply it with `@pytest.mark.<name>` and select with `-m`:

```python
@pytest.mark.smoke
def test_a_marker_labels_a_test_so_it_can_be_selected(): ...
```

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Only smoke tests | `pytest -m smoke` | `pytest -m smoke` |
| Smoke but not slow | `pytest -m "smoke and not slow"` | `pytest -m "smoke and not slow"` |
| Either marker | `pytest -m "smoke or regression"` | `pytest -m "smoke or regression"` |
| Which markers exist | `pytest --markers` | `pytest --markers` |

Markers are **registered** in `pyproject.toml` (`markers = [...]`) and the project runs with
`--strict-markers`, so a misspelt marker is an error at collection time rather than a test that is
silently never selected. To add a category, register it first.

Markers apply at three levels: a **function**, a **class** (all its methods), or a whole **module**
with `pytestmark = pytest.mark.regression` at the top of the file.

The course uses markers in two ways:

* **By hand**, for intent: `smoke` (must pass before anything else is worth running), `regression`,
  `slow`, `a11y`, `visual`.
* **Automatically**, for the test pyramid. A hook in the root `conftest.py`,
  `pytest_collection_modifyitems`, inspects the fixtures each test requests and adds `unit`, `api`
  or `ui`, so nobody has to remember. `pytest -m unit` runs everything that needs no browser and no
  store, and finishes in seconds.

> **Smoke tests** are the shortest list of checks that tell you whether the build is usable at all:
> the catalogue loads, an item can be added to a cart, an order can be placed. A suite where
> everything is "smoke" has no smoke tests.

## 9. Autouse fixtures: use sparingly

`@pytest.fixture(autouse=True)` applies a fixture to every test in its scope without being asked for.
It suits housekeeping that every test truly needs (resetting a clock, clearing a log). It also hides
what a test depends on, so a test seems to behave by magic. For that reason the course asks for
fixtures by name everywhere except one place: [`exercises/conftest.py`](../../exercises/conftest.py)
uses `autouse` to give the practice exercises a short three-second timeout, which is exactly the
kind of housekeeping it suits. Prefer asking by name.

## 10. Try it

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m06_fixtures_and_parametrize -v` | `pytest tests\m06_fixtures_and_parametrize -v` |
| See the lifecycle | `pytest tests/m06_fixtures_and_parametrize --setup-show -k "module_scoped"` | `pytest tests\m06_fixtures_and_parametrize --setup-show -k "module_scoped"` |
| Count the parametrised tests | `pytest tests/m06_fixtures_and_parametrize --collect-only -q -k stacked` | `pytest tests\m06_fixtures_and_parametrize --collect-only -q -k stacked` |
| Run the smoke-marked test | `pytest tests/m06_fixtures_and_parametrize -m smoke -v` | `pytest tests\m06_fixtures_and_parametrize -m smoke -v` |

Expect 32 passed in about two seconds.

## Exercises

1. **Predict, then check.** Run `--collect-only -q` on the module. Without scrolling, how many tests
   do you expect from `test_a_parametrised_fixture_multiplies_the_test`? From the stacked test? Check
   your arithmetic.
2. **Watch teardown.** Add `assert False` to the end of `test_setup_has_run_by_the_time_the_test_starts`
   and run with `--setup-show`. Does `TEARDOWN F tracked_resource` still appear? Remove the line.
3. **Write a fixture.** Add `cart_with_a_jacket` (product 10) to the module's `conftest.py`, and a
   test that checks the subtotal. Make it use `shop`.
4. **Write a factory.** Extend `make_basket` so it also accepts `promo="SAVE20"` and applies it with
   `shop.apply_promo(session_id, promo)`. SAVE20 needs a subtotal of at least $100, so test it with
   `make_basket(p1=1, p10=1, promo="SAVE20")` (a $278.00 basket). Read the promo rules in
   [`docs/store-requirements.md`](../../docs/store-requirements.md), work out the expected discount
   by hand, and only then compare it with `shop.quote(...)`.
5. **Choose a scope.** For each, say function, module or session, and why: (a) the running store,
   (b) a fresh shopper's e-mail address, (c) the list of country codes read from a file, (d) a signed-in
   browser page.
6. **Misspell a marker.** Write `@pytest.mark.smok` on a test and run `pytest`. What error do you get,
   and which `pyproject.toml` setting produced it?

## Check your understanding

1. Why does a test receive a fixture by naming it as a parameter instead of calling a function?
2. Two fixtures in one test both depend on `shop`. How many `Shop` objects exist for that test?
3. What does code after the `yield` do when the test fails?
4. Why is `scope="session"` risky for a fixture that tests modify?
5. You have `@parametrize` with 4 values on a test and `@parametrize` with 5 values stacked above it.
   How many tests run?
6. When would you choose a parametrised fixture over `@pytest.mark.parametrize`?
7. How does `pytest -m unit` work when nobody wrote `@pytest.mark.unit`?

<details>
<summary>Answers</summary>

1. pytest decides when, in what order and how often to build it, shares one instance within a
   test, and guarantees teardown. A direct call would give you none of that.
2. One. Within a single test, a fixture is built once and shared by everything that asks for it.
3. It still runs. Teardown is guaranteed whether the test passes, fails or errors.
4. Everything shares one instance, so one test's changes are visible to the others and results come
   to depend on order. Safe only for things that are expensive and read-only.
5. 20 (4 x 5).
6. When many tests, in many files, should each run for every value (every country, every browser),
   and the values should not be repeated on each test.
7. A hook (`pytest_collection_modifyitems`) in the root `conftest.py` adds the marker from the
   fixtures each test requests.
</details>

## Common mistakes

* **Over-wide scope** to "save time", giving shared state and order-dependent tests.
* **One giant fixture** that sets up the world. Compose small ones.
* **Cleanup in the test body** instead of after `yield`: skipped when the test fails.
* **Calling a fixture** like a function. Request it by name.
* **`autouse` everywhere.** Dependencies become invisible.
* **A fixture with a hidden dependency on another test's work.** Each fixture must build everything
  it needs.
* **Forgetting to register a marker**, then wondering why `--strict-markers` complains.

## Key takeaways

* A fixture is a named, reusable piece of setup and teardown that tests request by name.
* `yield` separates setup from teardown, and teardown always runs.
* Scope trades speed against isolation. Default to the narrowest that is fast enough.
* Factories produce several of a thing; parametrisation produces many tests from one.
* Markers describe a test, and `-m` selects by them. Register every marker.
* Put a fixture as close to its tests as you can.

## Further reading

* Fixtures: <https://docs.pytest.org/en/stable/how-to/fixtures.html>
* Fixture reference (scopes, `request`, ordering): <https://docs.pytest.org/en/stable/reference/fixtures.html>
* Markers: <https://docs.pytest.org/en/stable/how-to/mark.html>
* `conftest.py`: <https://docs.pytest.org/en/stable/reference/fixtures.html#conftest-py-sharing-fixtures-across-multiple-files>

## Next

You now have everything Python and pytest offer that the course needs. Time to open a browser:
[Module 07: Playwright architecture and your first test](../03-playwright-core/07-playwright-architecture-and-first-test.md)
