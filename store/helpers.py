"""Small helpers shared by the web pages and the REST API."""

from __future__ import annotations

import secrets
import time

from flask import current_app, session

from .state import Shop, User


def shop() -> Shop:
    """The one :class:`~store.state.Shop` that belongs to this Flask app."""
    return current_app.extensions["forkmart"]


def _sync_epoch() -> None:
    """Forget cookies that were issued before the last ``Shop.reset()``."""
    if session.get("epoch") != shop().epoch:
        session.clear()
        session["epoch"] = shop().epoch


def session_id() -> str:
    """Return this browser's session id, creating one on first use.

    The id lives in Flask's signed session cookie. The cart is stored on the
    server under this id, so a cart survives signing in and signing out
    (requirement FR-CART-06).
    """
    _sync_epoch()
    if "sid" not in session:
        session["sid"] = secrets.token_hex(16)
    return session["sid"]


def current_user() -> User | None:
    """The signed-in shopper, or ``None`` for a guest."""
    _sync_epoch()
    user_id = session.get("user_id")
    return shop().users.get(user_id) if user_id else None


def simulate_latency() -> None:
    """Pause briefly, the way a call to a real back-end service would.

    Without this every response would arrive within a millisecond and you
    would never see a loading state. The delay comes from ``FORKMART_LATENCY_MS``
    (default 250 ms).
    """
    delay_ms = current_app.config.get("LATENCY_MS", 0)
    if delay_ms > 0:
        time.sleep(delay_ms / 1000)
