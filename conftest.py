"""Shared pytest configuration and fixtures for the whole course.

pytest loads this file automatically (the name ``conftest.py`` is special)
before it collects any tests. Fixtures defined here are available to every
test in the repository without an import. Module 06 explains fixtures;
Module 11 explains how these particular ones are designed.

The fixtures, from the outside in:

    base_url ............ where the store is (starts one if needed)   session
    browser_context_args  defaults for every browser context          session
    api_request / api ... a stand-alone API client, own cookies       per test
    shop_api ............ API client sharing the *browser's* cookies  per test
    shopper ............. data for a brand-new shopper                per test
    registered_shopper .. the same, already registered in the store   per test
    signed_in_page ...... a page whose browser is signed in           per test
    set_stock ........... change a product's stock, restored after    per test
    assert_snapshot ..... compare a screenshot with its baseline      per test

``page``, ``context``, ``browser``, ``playwright`` and ``new_context`` come
from the pytest-playwright plugin.
"""

from __future__ import annotations

import platform
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from playwright.sync_api import APIRequestContext, Locator, Page, Playwright, expect

from framework.api import ForkMartApi
from framework.data import DATA_SEED, Shopper, new_shopper
from framework.live_server import LiveServer
from framework.settings import settings
from framework.utils.visual import assert_matches_baseline
from store import bugs

# How long expect(...) retries before failing. One place to change it for all tests.
expect.set_options(timeout=settings.expect_timeout_ms)


# --------------------------------------------------------------------------
# Command-line options and the run header
# --------------------------------------------------------------------------


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--update-snapshots",
        action="store_true",
        default=False,
        help="Overwrite visual baselines with the screenshots from this run.",
    )


def pytest_report_header(config: pytest.Config) -> list[str]:
    """Extra lines printed at the top of every run: the facts you need to replay it."""
    target = config.getoption("--base-url") or config.getini("base_url") or settings.base_url
    return [
        f"forkmart: {'external store at ' + target if target else 'own store per test worker'}",
        f"forkmart seeded defects: {', '.join(sorted(bugs.active())) or 'none'}",
        f"test data seed: {DATA_SEED}  (replay with TEST_DATA_SEED={DATA_SEED})",
    ]


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Label every test with the layer of the test pyramid it belongs to.

    ``pytest -m unit`` then runs only the tests that need no browser and no
    store, ``-m api`` the HTTP-level tests and ``-m ui`` the browser tests.
    The layer is worked out from the fixtures a test asks for, so nobody has
    to remember to add the marker by hand.
    """
    browser_fixtures = {"page", "context", "new_context", "browser", "signed_in_page"}
    api_fixtures = {"api", "api_request", "playwright", "base_url"}
    for item in items:
        fixtures = set(getattr(item, "fixturenames", ()))
        if fixtures & browser_fixtures:
            item.add_marker(pytest.mark.ui)
        elif fixtures & api_fixtures:
            item.add_marker(pytest.mark.api)
        else:
            item.add_marker(pytest.mark.unit)


# --------------------------------------------------------------------------
# Where the store is
# --------------------------------------------------------------------------


@pytest.fixture(scope="session")
def base_url(pytestconfig: pytest.Config) -> Iterator[str]:
    """The address every relative URL is resolved against.

    This replaces the plugin's fixture of the same name. Order of precedence:

    1. ``pytest --base-url http://...`` on the command line
    2. ``base_url`` in pyproject.toml
    3. ``FORKMART_BASE_URL`` in the environment or .env
    4. otherwise: start a private store for this test session

    The scope is "session", and with pytest-xdist every worker process has its
    own session, so every worker gets its own store.
    """
    external = (
        pytestconfig.getoption("--base-url") or pytestconfig.getini("base_url") or settings.base_url
    )
    if external:
        yield str(external).rstrip("/")
        return
    with LiveServer(latency_ms=settings.latency_ms) as server:
        yield server.url


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict) -> dict:
    """Defaults for every browser context the suite creates.

    Pinning locale and time zone makes dates and number formats identical on
    every machine, whatever the developer's or the CI server's own settings.
    A single test can override them with
    ``@pytest.mark.browser_context_args(locale="de-DE", timezone_id="Europe/Berlin")``.
    """
    return {**browser_context_args, "locale": "en-US", "timezone_id": "UTC"}


# --------------------------------------------------------------------------
# API clients
# --------------------------------------------------------------------------


@pytest.fixture
def api_request(playwright: Playwright, base_url: str) -> Iterator[APIRequestContext]:
    """A stand-alone HTTP client with its own, empty cookie jar."""
    request_context = playwright.request.new_context(base_url=base_url)
    yield request_context
    request_context.dispose()


@pytest.fixture
def api(api_request: APIRequestContext) -> ForkMartApi:
    """ForkMart's API for a visitor who has no browser: use it for pure API tests."""
    return ForkMartApi(api_request)


@pytest.fixture
def shop_api(page: Page) -> ForkMartApi:
    """ForkMart's API *as the browser*: it shares the page's cookies.

    Whatever this client does (sign in, fill the cart) is what the page will
    show after its next navigation.
    """
    return ForkMartApi(page.request)


# --------------------------------------------------------------------------
# Shoppers
# --------------------------------------------------------------------------


@pytest.fixture
def shopper() -> Shopper:
    """Data for a shopper who does not exist in the store yet."""
    return new_shopper()


@pytest.fixture
def registered_shopper(playwright: Playwright, base_url: str) -> Shopper:
    """A shopper who has an account but is not signed in anywhere."""
    person = new_shopper()
    request_context = playwright.request.new_context(base_url=base_url)
    try:
        ForkMartApi(request_context).register(person)
    finally:
        request_context.dispose()
    return person


@pytest.fixture
def signed_in_page(page: Page, shopper: Shopper) -> Page:
    """A page whose browser context belongs to a freshly registered, signed-in shopper.

    Registration goes through ``page.request``, which stores the session
    cookie in the browser context. No login form is involved, so the tests
    that use this fixture do not fail when the login page has a bug: only the
    login tests do.
    """
    ForkMartApi(page.request).register(shopper)
    return page


# --------------------------------------------------------------------------
# Controlling the store's state
# --------------------------------------------------------------------------


@pytest.fixture
def set_stock(api: ForkMartApi) -> Iterator[Callable[[int, int], None]]:
    """Set a product's stock for one test; the original stock returns afterwards.

    Usage::

        def test_last_one(set_stock, ...):
            set_stock(PRODUCTS.MUG.id, 1)
    """
    originals: dict[int, int] = {}

    def _set(product_id: int, stock: int) -> None:
        originals.setdefault(product_id, api.product(product_id)["stock"])
        api.set_stock(product_id, stock)

    yield _set

    for product_id, stock in originals.items():
        api.set_stock(product_id, stock)


# --------------------------------------------------------------------------
# Visual comparison
# --------------------------------------------------------------------------


@pytest.fixture
def assert_snapshot(
    request: pytest.FixtureRequest, browser_name: str, output_path: str
) -> Callable[..., None]:
    """Compare a screenshot of a page or element with its approved baseline.

    Baselines are stored per browser and operating system, because fonts and
    anti-aliasing differ between them::

        tests/m19_visual_and_accessibility/__snapshots__/chromium-linux/cart-summary.png

    The first run on a new platform has nothing to compare against, so it
    saves the baseline and *skips* the test (reported honestly as skipped, not
    as passed). ``pytest --update-snapshots`` replaces existing baselines.
    """
    update = request.config.getoption("--update-snapshots")
    folder = (
        Path(request.node.path).parent
        / "__snapshots__"
        / (f"{browser_name}-{platform.system().lower()}")
    )

    def _assert(target: Page | Locator, name: str, *, max_diff_ratio: float = 0.001) -> None:
        # animations="disabled" finishes CSS animations; caret="hide" removes
        # the blinking text cursor. Both would otherwise cause random diffs.
        screenshot = target.screenshot(animations="disabled", caret="hide")
        outcome = assert_matches_baseline(
            screenshot,
            folder / f"{name}.png",
            update=update,
            max_diff_ratio=max_diff_ratio,
            failure_dir=Path(output_path),
        )
        if outcome == "created":
            pytest.skip(f"No baseline for '{name}' on this platform yet: saved one. Run again.")

    return _assert
