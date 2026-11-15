"""Module 04: the Python a test engineer uses every day, as runnable examples.

Lesson: course/02-python-and-pytest/04-python-essentials-for-testers.md

Every test here demonstrates one language feature that appears again and
again in the rest of the course. Read the lesson with this file open, change
a value, and run it to see what happens:

    pytest tests/m04_python_essentials -v
"""

import json
import re
from dataclasses import dataclass, replace
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum
from pathlib import Path

import pytest

# --------------------------------------------------------------------------
# Values and types
# --------------------------------------------------------------------------


def test_strings_and_f_strings():
    product, price = "Ember Ceramic Mug", Decimal("14.50")

    # An f-string builds text from values. ":.2f" formats to two decimals.
    assert f"{product} costs ${price:.2f}" == "Ember Ceramic Mug costs $14.50"

    # Methods you will use constantly when checking text from a web page:
    assert "  SAVE20 ".strip() == "SAVE20"
    assert "save20".upper() == "SAVE20"
    assert product.lower().startswith("ember")
    assert "Mug" in product
    assert "a,b,c".split(",") == ["a", "b", "c"]
    assert "-".join(["2026", "11", "15"]) == "2026-11-15"


def test_why_money_is_never_a_float():
    # Binary floating point cannot store 0.1 exactly, so errors creep in.
    assert 0.1 + 0.2 != 0.3
    assert 0.1 + 0.2 == pytest.approx(0.3)  # fine for physics, not for invoices

    # Decimal stores decimal digits exactly. Always build it from a STRING.
    assert Decimal("0.1") + Decimal("0.2") == Decimal("0.3")
    assert Decimal(0.1) != Decimal("0.1")  # built from a float: the error comes along

    # Rounding to cents, half-up, the way a shop does it.
    tax = (Decimal("26.10") * Decimal("0.08")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    assert tax == Decimal("2.09")


def test_truthiness_and_none():
    # Empty things are "falsy"; this is how `if cart:` works.
    assert not []
    assert not ""
    assert not 0
    assert [0]  # a list with one item is truthy, even if the item is falsy

    # None means "no value". Compare with `is`, not `==`.
    promo_code = None
    assert promo_code is None
    assert (promo_code or "NO CODE") == "NO CODE"


# --------------------------------------------------------------------------
# Collections
# --------------------------------------------------------------------------


def test_lists_keep_order_and_can_be_sliced():
    prices = [Decimal("14.50"), Decimal("129.00"), Decimal("12.00")]
    assert prices[0] == Decimal("14.50")  # first
    assert prices[-1] == Decimal("12.00")  # last
    assert prices[:2] == [Decimal("14.50"), Decimal("129.00")]  # first two
    assert len(prices) == 3
    assert sum(prices) == Decimal("155.50")

    # sorted() returns a new list; this is how "is the page sorted?" is tested.
    assert sorted(prices) == [Decimal("12.00"), Decimal("14.50"), Decimal("129.00")]
    assert prices != sorted(prices)


def test_dictionaries_map_keys_to_values():
    order = {"id": "FM-100001", "status": "confirmed", "totals": {"total": "33.18"}}
    assert order["status"] == "confirmed"
    assert order["totals"]["total"] == "33.18"  # nested, exactly like JSON
    assert order.get("tracking_number") is None  # .get() does not raise for a missing key
    assert order.get("tracking_number", "not shipped") == "not shipped"
    with pytest.raises(KeyError):
        order["tracking_number"]  # [] does raise


def test_sets_ignore_order_and_duplicates():
    shown = ["Electronics", "Apparel", "Electronics"]
    assert set(shown) == {"Apparel", "Electronics"}
    # Set arithmetic answers "what is missing?" and "what is extra?" in one line.
    expected = {"Electronics", "Apparel", "Home & Kitchen"}
    assert expected - set(shown) == {"Home & Kitchen"}


def test_tuples_and_unpacking():
    row = ("Ember Ceramic Mug", Decimal("14.50"), 2)
    name, unit_price, quantity = row  # unpack into three names at once
    assert unit_price * quantity == Decimal("29.00")
    assert name == "Ember Ceramic Mug"


def test_comprehensions_transform_a_collection_in_one_line():
    price_texts = ["$14.50", "$129.00", "$12.00"]

    # [expression for item in collection if condition]
    prices = [Decimal(text.lstrip("$")) for text in price_texts]
    assert prices == [Decimal("14.50"), Decimal("129.00"), Decimal("12.00")]

    cheap = [price for price in prices if price < 20]
    assert cheap == [Decimal("14.50"), Decimal("12.00")]

    # all() and any() turn a collection of checks into one answer.
    assert all(price > 0 for price in prices)
    assert any(price > 100 for price in prices)

    # A dict comprehension.
    by_text = {text: Decimal(text.lstrip("$")) for text in price_texts}
    assert by_text["$12.00"] == Decimal("12.00")


def test_enumerate_and_zip():
    names = ["Mug", "Tee"]
    prices = [Decimal("14.50"), Decimal("19.99")]
    assert list(enumerate(names, start=1)) == [(1, "Mug"), (2, "Tee")]
    assert dict(zip(names, prices, strict=True)) == {
        "Mug": Decimal("14.50"),
        "Tee": Decimal("19.99"),
    }


# --------------------------------------------------------------------------
# Functions
# --------------------------------------------------------------------------


def line_total(unit_price: Decimal, quantity: int = 1) -> Decimal:
    """Return the price of one cart line.

    ``unit_price: Decimal`` is a *type hint*: documentation that tools can
    check. ``quantity: int = 1`` has a default, so callers may leave it out.
    """
    return unit_price * quantity


def test_functions_defaults_and_keyword_arguments():
    assert line_total(Decimal("14.50")) == Decimal("14.50")
    assert line_total(Decimal("14.50"), 2) == Decimal("29.00")
    # Keyword arguments make a call read like a sentence. Prefer them in tests.
    assert line_total(unit_price=Decimal("14.50"), quantity=3) == Decimal("43.50")


def test_args_and_kwargs_collect_extra_arguments():
    def describe(*args, **kwargs):
        return args, kwargs

    assert describe(1, 2, colour="red") == ((1, 2), {"colour": "red"})

    # The same stars UNPACK when calling. Page objects use this to pass options on.
    options = {"unit_price": Decimal("12.00"), "quantity": 4}
    assert line_total(**options) == Decimal("48.00")


def test_lambda_is_a_function_without_a_name():
    products = [("Mug", Decimal("14.50")), ("Jacket", Decimal("149.00")), ("Tee", Decimal("19.99"))]
    by_price = sorted(products, key=lambda product: product[1], reverse=True)
    assert [name for name, _ in by_price] == ["Jacket", "Tee", "Mug"]


# --------------------------------------------------------------------------
# Classes, dataclasses and enums
# --------------------------------------------------------------------------


class Cart:
    """A tiny class: data (``lines``) plus behaviour (``add``, ``total``).

    Page objects in Module 12 are classes built exactly like this one.
    """

    def __init__(self) -> None:
        self.lines: dict[str, int] = {}

    def add(self, name: str, quantity: int = 1) -> None:
        self.lines[name] = self.lines.get(name, 0) + quantity

    @property
    def item_count(self) -> int:
        """A property is read like an attribute but computed like a method."""
        return sum(self.lines.values())


def test_a_class_bundles_data_with_behaviour():
    cart = Cart()
    cart.add("Mug")
    cart.add("Mug", 2)
    cart.add("Tee")
    assert cart.lines == {"Mug": 3, "Tee": 1}
    assert cart.item_count == 4  # no parentheses: it is a property


@dataclass(frozen=True)
class Shopper:
    """A dataclass writes __init__, __repr__ and __eq__ for you. Ideal for test data."""

    name: str
    email: str
    password: str = "Sup3r-Secret!"


def test_dataclasses_make_test_data_readable():
    ada = Shopper("Ada Lovelace", "ada@example.test")
    assert ada.password == "Sup3r-Secret!"
    assert ada == Shopper("Ada Lovelace", "ada@example.test")  # compared by value

    # frozen=True means it cannot be changed by accident...
    with pytest.raises(AttributeError):
        ada.email = "other@example.test"  # type: ignore[misc]
    # ...and replace() makes a modified copy instead.
    weak = replace(ada, password="short")
    assert (weak.name, weak.password) == ("Ada Lovelace", "short")


class OrderStatus(str, Enum):
    CONFIRMED = "confirmed"
    SHIPPED = "shipped"


def test_enums_name_a_fixed_set_of_values():
    assert OrderStatus("shipped") is OrderStatus.SHIPPED
    assert OrderStatus.CONFIRMED.value == "confirmed"
    assert [status.value for status in OrderStatus] == ["confirmed", "shipped"]
    with pytest.raises(ValueError, match="'lost' is not a valid OrderStatus"):
        OrderStatus("lost")


def test_inheritance_shares_behaviour_between_classes():
    class BasePage:
        path = "/"

        def url(self, base: str) -> str:
            return base + self.path

    class CartPage(BasePage):  # CartPage "is a" BasePage
        path = "/cart"

    assert CartPage().url("http://shop.test") == "http://shop.test/cart"
    assert isinstance(CartPage(), BasePage)


# --------------------------------------------------------------------------
# Errors, files, JSON, regular expressions
# --------------------------------------------------------------------------


def test_exceptions_try_except_finally():
    events = []
    try:
        events.append("try")
        int("not a number")
        events.append("never reached")
    except ValueError as error:
        events.append(f"caught: {type(error).__name__}")
    finally:
        events.append("finally always runs")  # this is where cleanup goes
    assert events == ["try", "caught: ValueError", "finally always runs"]


def test_context_managers_clean_up_for_you(tmp_path: Path):
    # tmp_path is a pytest fixture: a fresh, empty folder for this one test.
    report = tmp_path / "report.txt"  # pathlib joins paths with "/" on every OS

    # "with" guarantees the file is closed, even if the block raises.
    with report.open("w", encoding="utf-8") as handle:
        handle.write("3 passed\n")

    assert report.exists()
    assert report.read_text(encoding="utf-8") == "3 passed\n"
    assert report.suffix == ".txt"
    assert report.name == "report.txt"


def test_json_is_how_apis_talk():
    body = '{"id": "FM-100001", "items": [{"name": "Mug", "quantity": 2}], "paid": true}'
    order = json.loads(body)  # text -> Python
    assert order["items"][0]["quantity"] == 2
    assert order["paid"] is True  # JSON true becomes Python True
    assert json.loads(json.dumps(order)) == order  # Python -> text -> Python


def test_regular_expressions_find_patterns_in_text():
    text = "Thank you. Your order FM-100042 will arrive in 3-5 days."

    match = re.search(r"FM-\d{6}", text)  # "FM-" followed by exactly six digits
    assert match is not None
    assert match.group(0) == "FM-100042"

    # Parentheses capture a part of the match.
    assert re.search(r"order (FM-\d+)", text).group(1) == "FM-100042"
    # fullmatch must match the whole string: use it for validation.
    assert re.fullmatch(r"FM-\d{6}", "FM-100042")
    assert not re.fullmatch(r"FM-\d{6}", "FM-10004")
