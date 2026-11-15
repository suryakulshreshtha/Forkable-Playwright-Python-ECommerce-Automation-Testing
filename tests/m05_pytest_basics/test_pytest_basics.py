"""Module 05: pytest fundamentals.

Lesson: course/02-python-and-pytest/05-pytest-fundamentals.md

pytest finds tests by convention, so there is nothing to register:

* files named ``test_*.py`` (or ``*_test.py``)
* functions named ``test_*``
* classes named ``Test*`` (without an ``__init__``), and their ``test_*`` methods

Try these while you read:

    pytest tests/m05_pytest_basics                 run this folder
    pytest tests/m05_pytest_basics -v              one line per test
    pytest tests/m05_pytest_basics -k "money"      only tests whose name contains "money"
    pytest tests/m05_pytest_basics -x              stop at the first failure
    pytest tests/m05_pytest_basics --collect-only  list tests without running them
"""

import doctest
import sys
from decimal import Decimal

import pytest

from framework.utils import money as money_module
from framework.utils.money import format_money, parse_money
from store.domain import DomainError, is_valid_email, luhn_valid, validate_checkout

# --------------------------------------------------------------------------
# The shape of a test: Arrange, Act, Assert
# --------------------------------------------------------------------------


def test_parse_money_reads_a_price_from_page_text():
    # Arrange: set up what the test needs.
    text_on_page = "$1,234.50"

    # Act: do the one thing under test.
    amount = parse_money(text_on_page)

    # Assert: check the outcome. A plain `assert` is all pytest needs: when it
    # fails, pytest shows both sides of the comparison.
    assert amount == Decimal("1234.50")


def test_assertions_on_collections_show_exactly_what_differs():
    # Change one value to see pytest's diff of two lists or dictionaries.
    assert [parse_money(text) for text in ("$1.00", "Free", "-$2.90")] == [
        Decimal("1.00"),
        Decimal("0.00"),
        Decimal("-2.90"),
    ]


def test_an_assertion_message_explains_a_failure_to_the_next_reader():
    total = parse_money("Total: $33.18")
    assert total > 0, f"the order total should be positive, got {total}"


# --------------------------------------------------------------------------
# Expecting an error
# --------------------------------------------------------------------------


def test_expecting_an_exception():
    # The test passes only if the block raises ValueError.
    # Deliberately broad here, to show the simplest form. The next test adds `match`,
    # which is what you should normally do (ruff's PT011 says so).
    with pytest.raises(ValueError):  # noqa: PT011
        parse_money("call us for a price")


def test_expecting_an_exception_with_a_specific_message():
    # `match` is a regular expression searched for in the error message.
    with pytest.raises(ValueError, match="No amount of money found"):
        parse_money("")


def test_inspecting_the_exception_object():
    from store.domain import validate_quantity

    with pytest.raises(DomainError) as caught:
        validate_quantity(11, stock=100)
    # After the block, `caught.value` is the exception that was raised.
    assert caught.value.code == "quantity_limit"
    assert "at most 10" in caught.value.message


# --------------------------------------------------------------------------
# One test function, many cases
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("$0.00", "0.00"),
        ("$14.50", "14.50"),
        ("$1,234.50", "1234.50"),
        ("-$2.90", "-2.90"),
        ("Free", "0.00"),
        ("free", "0.00"),
        ("  $5.00  ", "5.00"),
        ("Subtotal $29.00", "29.00"),
    ],
)
def test_parse_money(text, expected):
    """Each tuple is reported as a separate test, with its values in the name."""
    assert parse_money(text) == Decimal(expected)


@pytest.mark.parametrize(
    ("amount", "expected"),
    [("0", "$0.00"), ("14.5", "$14.50"), ("1234.5", "$1,234.50"), ("0.005", "$0.01")],
)
def test_format_money(amount, expected):
    assert format_money(amount) == expected


@pytest.mark.parametrize(
    "email",
    ["ada@example.com", "first.last+tag@sub.example.co.uk", "a@b.io"],
)
def test_valid_emails(email):
    assert is_valid_email(email)


@pytest.mark.parametrize(
    "email",
    [
        pytest.param("", id="empty"),
        pytest.param("plainaddress", id="no-at-sign"),
        pytest.param("ada@", id="no-domain"),
        pytest.param("ada@example", id="no-top-level-domain"),
        pytest.param("ada @example.com", id="space"),
        pytest.param("a" * 250 + "@example.com", id="longer-than-254"),
        pytest.param(None, id="none"),
    ],
)
def test_invalid_emails(email):
    """pytest.param(..., id=...) gives a case a readable name in the report."""
    assert not is_valid_email(email)


# --------------------------------------------------------------------------
# Grouping tests in a class
# --------------------------------------------------------------------------


class TestLuhnCheck:
    """A class is only a way to group related tests; there is no magic in it."""

    def test_accepts_a_valid_number(self):
        assert luhn_valid("4242 4242 4242 4242")

    def test_accepts_dashes_as_separators(self):
        assert luhn_valid("4242-4242-4242-4242")

    def test_rejects_a_number_with_one_wrong_digit(self):
        assert not luhn_valid("4242 4242 4242 4241")

    @pytest.mark.parametrize("number", ["", "4242", "abcd efgh ijkl mnop", "4" * 20])
    def test_rejects_things_that_are_not_card_numbers(self, number):
        assert not luhn_valid(number)


# --------------------------------------------------------------------------
# Skipping and expected failures
# --------------------------------------------------------------------------


@pytest.mark.skip(reason="Example of an unconditional skip: reported as 's', never run.")
def test_skipped_always():
    raise AssertionError("this line never runs")


@pytest.mark.skipif(sys.platform != "win32", reason="Only meaningful on Windows.")
def test_runs_on_windows_only():
    assert "\\" in str(__file__)


@pytest.mark.xfail(
    reason="Known limitation: parse_money does not understand accounting brackets, e.g. (2.90).",
    strict=True,
)
def test_known_limitation_documented_as_an_expected_failure():
    """xfail records a known defect without turning the build red.

    ``strict=True`` matters: on the day somebody fixes the limitation, this
    test starts passing, pytest reports that as a FAILURE ("XPASS(strict)"),
    and you are reminded to remove the marker.
    """
    assert parse_money("($2.90)") == Decimal("-2.90")


# --------------------------------------------------------------------------
# Built-in fixtures: tmp_path, monkeypatch, capsys
# --------------------------------------------------------------------------


def test_tmp_path_gives_every_test_its_own_empty_folder(tmp_path):
    export = tmp_path / "prices.csv"
    export.write_text("name,price\nMug,14.50\n", encoding="utf-8")
    rows = export.read_text(encoding="utf-8").splitlines()
    assert rows[1].split(",") == ["Mug", "14.50"]


def test_monkeypatch_changes_the_environment_for_one_test_only(monkeypatch):
    from framework.settings import load_settings

    monkeypatch.setenv("EXPECT_TIMEOUT_MS", "9000")
    monkeypatch.setenv("FORKMART_BASE_URL", "http://staging.example.test/")
    settings = load_settings()

    assert settings.expect_timeout_ms == 9000
    assert settings.base_url == "http://staging.example.test"  # trailing slash removed
    # When the test ends, monkeypatch puts the original environment back.


def test_a_bad_setting_fails_with_a_clear_message(monkeypatch):
    from framework.settings import load_settings

    monkeypatch.setenv("EXPECT_TIMEOUT_MS", "five seconds")
    with pytest.raises(ValueError, match="EXPECT_TIMEOUT_MS must be a whole number"):
        load_settings()


def test_capsys_captures_what_was_printed(capsys):
    print(format_money("33.18"))
    assert capsys.readouterr().out == "$33.18\n"


# --------------------------------------------------------------------------
# Checking a dictionary of validation errors
# --------------------------------------------------------------------------

VALID_CHECKOUT = {
    "email": "ada@example.com",
    "full_name": "Ada Lovelace",
    "address_line1": "12 Analytical Row",
    "city": "London",
    "postcode": "SW1A 1AA",
    "country": "GB",
    "shipping_method": "standard",
}


def test_a_complete_checkout_form_has_no_errors():
    assert validate_checkout(VALID_CHECKOUT) == {}


@pytest.mark.parametrize(
    ("field", "bad_value", "message"),
    [
        ("email", "not-an-email", "Enter a valid email address."),
        ("full_name", "A", "Enter your full name."),
        ("address_line1", "", "Enter the first line of your address."),
        ("city", " ", "Enter your town or city."),
        ("postcode", "!", "Enter a valid postcode (3 to 10 letters or digits)."),
        ("country", "FR", "Choose a country."),
        ("shipping_method", "teleport", "Choose a delivery method."),
    ],
)
def test_each_checkout_field_is_validated(field, bad_value, message):
    # {**a, key: value} copies a dictionary and changes one entry: the classic
    # "start from valid data, break exactly one thing" pattern.
    errors = validate_checkout({**VALID_CHECKOUT, field: bad_value})
    assert errors == {field: message}


def test_an_empty_form_reports_every_field():
    assert set(validate_checkout({})) == set(VALID_CHECKOUT)


# --------------------------------------------------------------------------
# Doctests: examples in documentation that are also tests
# --------------------------------------------------------------------------


def test_the_examples_in_the_money_module_docstrings_are_true():
    """The ``>>>`` examples in framework/utils/money.py are executed here."""
    results = doctest.testmod(money_module)
    assert results.attempted > 0
    assert results.failed == 0
