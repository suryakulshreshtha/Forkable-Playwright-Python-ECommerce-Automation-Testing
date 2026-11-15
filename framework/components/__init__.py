"""Components: pieces of UI that appear on more than one page.

A page object models a whole page. A component models a *part* of a page,
rooted at one locator, so the same class can describe the header on every
page or each of the six product tiles in a grid.
"""

from .header import Header
from .order_summary import OrderSummary, Totals
from .product_card import ProductCard

__all__ = ["Header", "OrderSummary", "ProductCard", "Totals"]
