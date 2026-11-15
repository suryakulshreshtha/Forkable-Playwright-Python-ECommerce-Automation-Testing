"""The parts of ForkMart's seed catalogue that tests rely on.

A test needs to know *something* about the system's data to check it: that
the mug costs $14.50, that the webcam is sold out. Writing those facts here,
once, means a price change in the store breaks one line and not forty tests.

This is "golden" test data: a fixed, documented data set that the test
environment is always loaded with. The alternative is for each test to create
its own products through an admin API, which ForkMart does not have.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from types import SimpleNamespace


@dataclass(frozen=True)
class Product:
    id: int
    slug: str
    name: str
    price: Decimal
    category: str

    @property
    def url(self) -> str:
        return f"/products/{self.slug}"


def _p(id_: int, slug: str, name: str, price: str, category: str) -> Product:
    return Product(id_, slug, name, Decimal(price), category)


#: Use as ``PRODUCTS.MUG``, ``PRODUCTS.TEE`` and so on.
PRODUCTS = SimpleNamespace(
    HEADPHONES=_p(
        1, "aurora-wireless-headphones", "Aurora Wireless Headphones", "129.00", "Electronics"
    ),
    TRACKER=_p(2, "pulse-fitness-tracker", "Pulse Fitness Tracker", "79.50", "Electronics"),
    SPEAKER=_p(3, "nimbus-bluetooth-speaker", "Nimbus Bluetooth Speaker", "49.99", "Electronics"),
    CHARGER=_p(4, "volt-usb-c-charger-65w", "Volt USB-C Charger 65W", "34.00", "Electronics"),
    #: Seeded with zero stock.
    WEBCAM_SOLD_OUT=_p(5, "lumen-4k-webcam", "Lumen 4K Webcam", "99.00", "Electronics"),
    MUG=_p(6, "ember-ceramic-mug", "Ember Ceramic Mug", "14.50", "Home & Kitchen"),
    COFFEE_SET=_p(
        7, "drift-pour-over-coffee-set", "Drift Pour-Over Coffee Set", "59.00", "Home & Kitchen"
    ),
    #: Seeded with only 3 in stock.
    BLANKET_LOW_STOCK=_p(
        8, "haven-linen-throw-blanket", "Haven Linen Throw Blanket", "68.00", "Home & Kitchen"
    ),
    PLANTER=_p(
        9, "sprout-herb-planter-trio", "Sprout Herb Planter Trio", "27.25", "Home & Kitchen"
    ),
    JACKET=_p(10, "trailhead-rain-jacket", "Trailhead Rain Jacket", "149.00", "Apparel"),
    TEE=_p(11, "everyday-cotton-tee", "Everyday Cotton Tee", "19.99", "Apparel"),
    BEANIE=_p(12, "summit-merino-beanie", "Summit Merino Beanie", "24.00", "Apparel"),
    NOTEBOOK=_p(
        13,
        "waypoint-dot-grid-notebook",
        "Waypoint Dot-Grid Notebook",
        "12.00",
        "Books & Stationery",
    ),
    BOOK=_p(
        14,
        "the-testing-mindset-paperback",
        "The Testing Mindset (Paperback)",
        "32.00",
        "Books & Stationery",
    ),
)

#: How many products the seed catalogue holds, and how many fit on one page.
CATALOGUE_SIZE = 14
PAGE_SIZE = 6
