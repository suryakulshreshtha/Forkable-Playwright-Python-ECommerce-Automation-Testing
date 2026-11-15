"""ForkMart: the demo e-commerce store that this course tests.

It is a small Flask application with an in-memory data store. It exists so
that every lesson has a realistic, stable, offline target:

* ``store.domain``  pure business rules (pricing, promotions, payments, ...)
* ``store.state``   catalogue, shoppers, carts and orders, held in memory
* ``store.api``     the JSON REST API under ``/api``
* ``store.web``     the HTML pages a shopper sees
* ``store.bugs``    deliberate, switchable defects for practice

Start it with ``python -m store`` and open http://127.0.0.1:5055
"""

from .app import create_app

__all__ = ["create_app"]
__version__ = "1.0.0"
