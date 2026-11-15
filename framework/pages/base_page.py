"""BasePage: what every ForkMart page has in common."""

from __future__ import annotations

from typing import Self
from urllib.parse import urlencode

from playwright.sync_api import Page

from framework.components import Header


class BasePage:
    """Parent of all page objects.

    The conventions used throughout ``framework/pages``:

    * A page object receives a Playwright ``Page`` and never creates one.
    * **Locators are attributes** created in ``__init__``. Creating a locator
      does not touch the browser; it is only a description of how to find
      something, evaluated fresh every time it is used.
    * **Methods are things a shopper does** ("search", "add to cart", "place
      order"), named in the language of the business, not of the DOM.
    * **Assertions stay in the tests.** A page object exposes locators and
      values; the test decides what is expected. That keeps page objects
      reusable for both the happy path and the error cases.
    * Paths are relative. The context's ``base_url`` supplies the host, so the
      same page objects work against any environment.
    """

    #: Path of the page, relative to the base URL. Subclasses override it.
    path = "/"

    def __init__(self, page: Page) -> None:
        self.page = page
        self.header = Header(page)
        self.heading = page.get_by_role("heading", level=1)
        self.toasts = page.get_by_test_id("toast")
        self.flash_message = page.get_by_test_id("flash")

    def open(self, **query: str | int) -> Self:
        """Navigate straight to this page. Keyword arguments become the query string."""
        url = self.path + ("?" + urlencode(query) if query else "")
        self.page.goto(url)
        return self
