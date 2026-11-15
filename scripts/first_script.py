"""Playwright without pytest: the "library" way (Module 07).

    python scripts/first_script.py              run headless
    python scripts/first_script.py --headed     watch it

pytest-playwright does all of this for you through its fixtures. Seeing it
written out once makes the fixtures much less mysterious:

    sync_playwright()   starts the Playwright driver process
    .launch()           starts a browser
    .new_context()      opens an isolated profile (cookies, storage)
    .new_page()         opens a tab
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from playwright.sync_api import expect, sync_playwright

from framework.live_server import LiveServer


def main() -> None:
    headed = "--headed" in sys.argv

    # Start a private copy of the demo store, then drive a browser against it.
    with LiveServer() as store, sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=not headed, slow_mo=400 if headed else 0)
        context = browser.new_context(base_url=store.url)
        page = context.new_page()

        page.goto("/")
        print("Title:", page.title())

        featured = page.get_by_test_id("featured-products")  # the mug is also in "Top rated"
        featured.get_by_role("button", name="Add Ember Ceramic Mug to cart").click()
        expect(page.get_by_test_id("cart-count")).to_have_text("1")
        print("Cart badge:", page.get_by_test_id("cart-count").inner_text())

        page.get_by_test_id("cart-link").click()
        expect(page.get_by_test_id("total")).to_have_text("$19.49")  # 14.50 + 4.99 delivery
        print("Estimated total:", page.get_by_test_id("total").inner_text())

        # Always close what you opened. (pytest-playwright does this for you.)
        context.close()
        browser.close()
    print("Done.")


if __name__ == "__main__":
    main()
