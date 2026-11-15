"""Knowing when a whole page has finished loading its own data.

``page.goto()`` returns when the browser's ``load`` event fires. But a modern
page fetches more data after that (reviews, recommendations, the cart), so
"loaded" and "ready" are different moments.

The tempting shortcut, ``page.wait_for_load_state("networkidle")``, waits until
the network has been quiet for half a second. Playwright's documentation
discourages it for tests: pages that poll or stream never go quiet, and the
test then waits for something other than what it cares about.

ForkMart offers a better signal. Every region that loads data afterwards is
rendered by the server with ``aria-busy="true"`` and flips it to ``"false"`` when
it has finished (the ARIA attribute meant for exactly this). So "the page is
ready" can be asked directly: *is anything still busy?*
"""

from playwright.sync_api import Page, expect


def wait_until_settled(page: Page) -> None:
    """Wait until no region of the page reports ``aria-busy="true"``.

    Safe to call on any page, including ones with nothing to load (it then
    returns at once). It cannot pass too early: busy regions are busy in the
    HTML the server sends, before any script runs.
    """
    expect(page.locator("[aria-busy='true']")).to_have_count(0)
