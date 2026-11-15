"""The order summary box shown on the cart, checkout and order pages."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from playwright.sync_api import Locator, expect

from framework.utils.money import parse_money


@dataclass(frozen=True)
class Totals:
    """The amounts in a summary box, as numbers."""

    subtotal: Decimal
    discount: Decimal
    shipping: Decimal
    tax: Decimal
    total: Decimal


class OrderSummary:
    def __init__(self, root: Locator, busy_indicator: Locator | None = None) -> None:
        """
        Args:
            root: the summary box.
            busy_indicator: the element whose ``aria-busy`` attribute says the
                amounts are being recalculated. Defaults to the box itself.
        """
        self.root = root
        self.busy_indicator = busy_indicator or root
        self.subtotal = root.get_by_test_id("subtotal")
        self.discount = root.get_by_test_id("discount")
        self.shipping = root.get_by_test_id("shipping")
        self.tax = root.get_by_test_id("tax")
        self.total = root.get_by_test_id("total")

    def wait_until_priced(self) -> None:
        """Wait for a client-rendered summary to finish (re)calculating."""
        expect(self.busy_indicator).not_to_have_attribute("aria-busy", "true")
        expect(self.total).not_to_be_empty()

    def read(self) -> Totals:
        """Read every amount as a Decimal.

        Prefer ``expect(summary.total).to_have_text("$33.18")`` when you know
        the exact text: that assertion retries. Use ``read()`` when the test
        needs to *calculate* with what is on the page.
        """
        self.wait_until_priced()

        def amount(locator: Locator) -> Decimal:
            # The discount row is hidden when there is no discount, and the tax
            # row reads "Choose a country" until the shopper has chosen one.
            if not locator.is_visible():
                return Decimal("0.00")
            try:
                return abs(parse_money(locator.inner_text()))
            except ValueError:
                return Decimal("0.00")

        return Totals(
            subtotal=amount(self.subtotal),
            discount=amount(self.discount),
            shipping=amount(self.shipping),
            tax=amount(self.tax),
            total=amount(self.total),
        )
