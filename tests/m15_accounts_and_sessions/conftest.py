"""Fixtures for Module 15: reusing a signed-in session."""

from pathlib import Path

import pytest
from playwright.sync_api import Browser

from framework.api import ForkMartApi
from framework.settings import settings


@pytest.fixture(scope="session")
def demo_storage_state(
    browser: Browser, base_url: str, tmp_path_factory: pytest.TempPathFactory
) -> Path:
    """Sign in ONCE per test session and save the browser's cookies to a file.

    ``storage_state`` is a snapshot of a context's cookies and localStorage.
    Any later context created with ``storage_state=<this file>`` starts life
    already signed in, so a hundred tests can share one login.

    Use this for read-only tests. Tests that change the account (place
    orders, edit the profile) should create their own shopper instead, or they
    will see each other's changes.
    """
    path = tmp_path_factory.mktemp("auth") / "demo-shopper.json"
    context = browser.new_context(base_url=base_url)
    ForkMartApi(context.request).login(settings.demo_email, settings.demo_password)
    context.storage_state(path=path)
    context.close()
    return path
