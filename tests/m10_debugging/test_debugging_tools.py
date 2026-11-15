"""Module 10: seeing what a test saw.

Lesson: course/03-playwright-core/10-debugging-codegen-trace-viewer.md

Most of Module 10 is about tools you drive by hand (the Inspector, codegen,
the Trace Viewer). This file covers the part you can automate: collecting
evidence while a test runs.

Useful commands while working through the lesson:

    pytest tests/m10_debugging --headed --slowmo 500      watch it happen
    PWDEBUG=1 pytest -s tests/m10_debugging -k console    step through in the Inspector
    pytest tests/m10_debugging --tracing on               record a trace for every test
    python -m playwright show-trace test-results/<folder>/trace.zip   open one
"""

import zipfile

from playwright.sync_api import Browser, Page, expect

from framework.data import PRODUCTS
from framework.utils import wait_until_settled


def test_collecting_console_messages_and_page_errors(page: Page):
    """A page can look fine while its JavaScript is throwing errors.

    Subscribing to "console" and "pageerror" turns those into something a
    test can assert on. Register the listeners BEFORE navigating.
    """
    console_errors: list[str] = []
    uncaught_errors: list[str] = []
    page.on(
        "console",
        lambda message: console_errors.append(message.text) if message.type == "error" else None,
    )
    page.on("pageerror", lambda error: uncaught_errors.append(str(error)))

    for path in ("/", "/products", PRODUCTS.MUG.url, "/cart", "/support", "/stores"):
        page.goto(path)
        # Let the page finish loading its own data before moving on, so an error
        # raised by a late response is caught. We wait for the page's own "I am
        # busy" flag rather than for network silence (see framework/utils/settled.py).
        wait_until_settled(page)

    assert console_errors == []
    assert uncaught_errors == []


def test_listening_for_failed_requests_and_error_responses(page: Page):
    """A broken image or a 500 from an API call does not always show on screen."""
    failed_requests: list[str] = []
    error_responses: list[tuple[int, str]] = []
    page.on("requestfailed", lambda request: failed_requests.append(request.url))
    page.on(
        "response",
        lambda response: (
            error_responses.append((response.status, response.url))
            if response.status >= 400
            else None
        ),
    )

    page.goto("/")
    expect(
        page.get_by_test_id("recommendations-list").get_by_test_id("product-card")
    ).to_have_count(3)

    assert failed_requests == []
    assert error_responses == []


def test_recording_a_trace_by_hand(browser: Browser, base_url: str, tmp_path):
    """A trace is a recording of everything: every action, a DOM snapshot
    before and after it, the network log and the console.

    Normally you let pytest record traces (--tracing retain-on-failure is this
    project's default). This test drives the same API directly, so you can see
    that there is nothing mysterious about it.
    """
    context = browser.new_context(base_url=base_url)
    context.tracing.start(screenshots=True, snapshots=True, sources=True)
    page = context.new_page()

    page.goto("/")
    page.get_by_role("link", name="Browse all products").click()
    expect(page.get_by_test_id("product-card")).to_have_count(6)

    trace_file = tmp_path / "trace.zip"
    context.tracing.stop(path=trace_file)
    context.close()

    # A trace is an ordinary zip archive. Open it with:  python -m playwright show-trace <file>
    assert zipfile.is_zipfile(trace_file)
    with zipfile.ZipFile(trace_file) as archive:
        assert any(name.endswith(".trace") for name in archive.namelist())


def test_screenshots_of_a_page_and_of_one_element(page: Page, tmp_path):
    page.goto(PRODUCTS.MUG.url)
    expect(page.get_by_test_id("review")).to_have_count(3)

    page.screenshot(path=tmp_path / "whole-page.png", full_page=True)
    page.get_by_test_id("product-detail").screenshot(path=tmp_path / "product-only.png")

    whole, part = (tmp_path / "whole-page.png", tmp_path / "product-only.png")
    assert whole.stat().st_size > part.stat().st_size > 0


def test_inspecting_what_playwright_sees(page: Page):
    """When a locator "should" match and does not, look at the page through
    Playwright's eyes instead of guessing."""
    page.goto("/login")
    form = page.get_by_test_id("login-form")

    # The accessibility tree of an element, as YAML: roles and names, which is
    # exactly what get_by_role() matches against.
    snapshot = form.aria_snapshot()
    assert '- textbox "Email address"' in snapshot
    assert '- button "Sign in"' in snapshot

    # The raw HTML is there too, for the cases where structure is the question.
    assert 'name="password"' in form.inner_html()
