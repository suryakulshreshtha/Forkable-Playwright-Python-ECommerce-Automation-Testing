"""Configuration for the test suite.

Values come from environment variables. For convenience on your own machine
they can also be written in a file named ``.env`` in the repository root
(copy ``.env.example`` to get started). A real environment variable always
wins over the file, which is what you want in CI.

Why not hard-code these in the tests?
    * the same suite must run against your laptop, CI and a shared test
      environment without editing code;
    * passwords and tokens must never be committed to Git. ``.env`` is listed
      in ``.gitignore``; ``.env.example`` (no real secrets) is committed.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

#: The repository root (the folder that contains pyproject.toml).
ROOT = Path(__file__).resolve().parent.parent

# Reads KEY=value lines into os.environ. Silently does nothing if there is no
# .env file. override=False keeps real environment variables in charge.
load_dotenv(ROOT / ".env", override=False)


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    try:
        return int(raw) if raw else default
    except ValueError:
        raise ValueError(f"{name} must be a whole number, got {raw!r}") from None


@dataclass(frozen=True)
class Settings:
    #: Address of an already running store. Empty means "start one for me".
    base_url: str
    #: Credentials of the shopper that exists in every fresh store.
    demo_email: str
    demo_password: str
    #: How long ``expect(...)`` keeps retrying before it fails, in milliseconds.
    expect_timeout_ms: int
    #: Artificial delay of the store's slow endpoints when the suite starts it.
    latency_ms: int


def load_settings() -> Settings:
    return Settings(
        base_url=os.environ.get("FORKMART_BASE_URL", "").strip().rstrip("/"),
        demo_email=os.environ.get("FORKMART_DEMO_EMAIL", "demo@forkmart.test"),
        demo_password=os.environ.get("FORKMART_DEMO_PASSWORD", "Demo1234!"),
        expect_timeout_ms=_int("EXPECT_TIMEOUT_MS", 5000),
        latency_ms=_int("FORKMART_LATENCY_MS", 250),
    )


settings = load_settings()
