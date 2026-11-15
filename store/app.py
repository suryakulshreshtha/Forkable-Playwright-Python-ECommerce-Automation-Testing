"""Application factory for ForkMart.

``create_app()`` builds a brand-new Flask application with its own private
:class:`~store.state.Shop`. The test suite calls it once per test worker, so
workers running in parallel never share carts, stock or orders.
"""

from __future__ import annotations

import os

from flask import Flask, jsonify, render_template, request

from . import bugs
from .api import api
from .domain import format_money
from .state import Shop
from .web import web


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def create_app(
    *,
    latency_ms: int | None = None,
    test_hooks: bool | None = None,
) -> Flask:
    """Create a ForkMart application.

    Args:
        latency_ms: artificial delay on the "slow" endpoints (reviews,
            recommendations, payments). Defaults to ``FORKMART_LATENCY_MS`` or 250.
        test_hooks: expose ``/api/test/...`` endpoints that reset data, set
            stock and move orders through their life cycle. Defaults to
            ``FORKMART_TEST_HOOKS`` (on unless set to ``0``). A real shop would
            never ship these to production; a test environment usually has them.
    """
    app = Flask(__name__)
    app.config.update(
        # A fixed key is fine for a demo that stores nothing of value. A real
        # application reads its secret from the environment or a vault.
        SECRET_KEY=os.environ.get("FORKMART_SECRET_KEY", "forkmart-demo-key-not-a-secret"),
        SESSION_COOKIE_NAME="forkmart_session",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,  # refuse request bodies over 5 MB
        LATENCY_MS=_env_int("FORKMART_LATENCY_MS", 250) if latency_ms is None else latency_ms,
        TEST_HOOKS=(
            os.environ.get("FORKMART_TEST_HOOKS", "1") != "0" if test_hooks is None else test_hooks
        ),
    )
    app.json.sort_keys = False  # keep the field order the API was written with
    app.extensions["forkmart"] = Shop()
    app.jinja_env.filters["money"] = format_money

    app.register_blueprint(web)
    app.register_blueprint(api)

    def wants_json() -> bool:
        return request.path.startswith("/api/")

    @app.errorhandler(404)
    def not_found(_error):
        if wants_json():
            return jsonify(error={"code": "not_found", "message": "Resource not found."}), 404
        return render_template("not_found.html"), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        if wants_json():
            message = "Method not allowed for this resource."
            return jsonify(error={"code": "method_not_allowed", "message": message}), 405
        return render_template("not_found.html"), 405

    @app.errorhandler(413)
    def too_large(_error):
        message = "The request is too large."
        if wants_json():
            return jsonify(error={"code": "too_large", "message": message}), 413
        return message, 413

    @app.after_request
    def no_caching_for_dynamic_content(response):
        # Shopping pages and API answers change constantly; never cache them.
        if not request.path.startswith(("/static/", "/img/")):
            response.headers["Cache-Control"] = "no-store"
        return response

    app.logger.debug("ForkMart started with seeded defects: %s", sorted(bugs.active()))
    return app
