"""A client for ForkMart's REST API, built on Playwright's APIRequestContext."""

from .client import ApiError, ForkMartApi

__all__ = ["ApiError", "ForkMartApi"]
