"""Settings for the exercises only."""

import pytest
from playwright.sync_api import Page


@pytest.fixture(autouse=True)
def fail_fast(page: Page) -> None:
    """Actions give up after 3 seconds here (the default is 30), so a broken
    exercise fails quickly and you spend your time on the diagnosis."""
    page.set_default_timeout(3000)
