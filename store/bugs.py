"""Seeded defects: switchable, deliberate bugs for practice.

A test suite that never fails teaches you nothing about whether it *can* fail.
ForkMart therefore ships with a small set of realistic defects that are OFF by
default and can be switched on with one environment variable::

    FORKMART_BUGS=free-shipping-boundary      one defect
    FORKMART_BUGS=tax-rounding,search-case    several defects
    FORKMART_BUGS=all                         every defect at once

Two ways to use them (both are covered in Module 20):

* **Does my suite have teeth?**  Switch a defect on, run the tests, and check
  that at least one test goes red. A defect that no test notices is a hole in
  your coverage.
* **Bug hunt.**  Ask a friend to start the store with a defect you have not
  looked up, then find it by exploratory testing and write the bug report.

Every place in the code where a defect is wired in is marked with the comment
``SEEDED DEFECT`` so that you can read exactly what changes.
"""

from __future__ import annotations

import os

ENV_VAR = "FORKMART_BUGS"

#: defect name -> what goes wrong (the *symptom*, as a shopper would see it)
SEEDED_DEFECTS: dict[str, str] = {
    "free-shipping-boundary": (
        "Free standard delivery starts just above $50.00 instead of at exactly $50.00."
    ),
    "tax-rounding": "Tax is rounded down to the cent instead of half-up.",
    "promo-min-spend": "SAVE20 is accepted and applied below its $100.00 minimum spend.",
    "qty-limit": "The server accepts more than 10 of one product in a cart line.",
    "sort-price-desc": "Sorting by 'Price: high to low' returns low to high.",
    "search-case": "Product search only matches when upper/lower case is identical.",
    "cart-badge": "The cart badge in the header counts lines instead of units.",
    "a11y-label": "The newsletter email field loses its accessible label.",
}

_active: frozenset[str] = frozenset()


def parse(raw: str | None) -> frozenset[str]:
    """Turn the environment variable's text into a set of defect names."""
    names = {name.strip().lower() for name in (raw or "").split(",") if name.strip()}
    if "all" in names:
        return frozenset(SEEDED_DEFECTS)
    unknown = sorted(names - SEEDED_DEFECTS.keys())
    if unknown:
        raise ValueError(
            f"Unknown seeded defect(s): {', '.join(unknown)}. "
            f"Choose from: {', '.join(sorted(SEEDED_DEFECTS))} (or 'all')."
        )
    return frozenset(names)


def activate(names: frozenset[str] | set[str] | list[str] | tuple[str, ...]) -> None:
    """Switch on exactly the given defects (an empty collection switches all off)."""
    global _active
    wanted = frozenset(names)
    unknown = sorted(wanted - SEEDED_DEFECTS.keys())
    if unknown:
        raise ValueError(f"Unknown seeded defect(s): {', '.join(unknown)}")
    _active = wanted


def active() -> frozenset[str]:
    """The defects that are switched on right now."""
    return _active


def is_on(name: str) -> bool:
    """True when the named defect is switched on."""
    if name not in SEEDED_DEFECTS:
        raise KeyError(f"{name!r} is not a seeded defect")
    return name in _active


# Read the environment once, when the store is imported.
activate(parse(os.environ.get(ENV_VAR)))
