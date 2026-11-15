# Module 04: Python essentials for testers

> **Part 2: Python and pytest** · about 3 hours
> **Code:** [`tests/m04_python_essentials/test_python_for_testers.py`](../../tests/m04_python_essentials/test_python_for_testers.py)

You do not need to be a programmer to start this course, but you do need about twenty features of
Python. This module teaches exactly those and nothing else. Every feature appears again later, so
if something feels abstract now, it will feel obvious by Module 12.

Already comfortable with Python? Skim the section headings, run the tests in Section 10, and move
on to [Module 05](05-pytest-fundamentals.md).

## Learning objectives

After this module you can:

1. Explain why money is a `Decimal`, never a `float`, and write the code that proves it.
2. Choose between a list, a dictionary, a set and a tuple for a given job.
3. Write a function with default and keyword arguments, and call it readably.
4. Model test data with a `dataclass` and a fixed set of values with an `Enum`.
5. Write a small class, and explain what `self` is.
6. Handle an error with `try`/`except`/`finally`, and use `with` for anything that must be closed.
7. Read JSON, build file paths, and match text with a regular expression.
8. Read a Python traceback from the bottom up.

---

## 1. How to use this module

Reading about code teaches a fraction of what running it teaches. Keep two things open: this
lesson, and the file [`test_python_for_testers.py`](../../tests/m04_python_essentials/test_python_for_testers.py).
Each test in that file is a runnable example of one idea. Run the lot:

```text
pytest tests/m04_python_essentials -v
```

Then change a value inside one assertion so it is wrong, run it again, and read how pytest
describes the failure. Breaking examples on purpose is the fastest way to learn what they do.

For quick experiments, use the **REPL**, Python's interactive prompt, where each line you type is
executed immediately:

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Start the REPL (venv active) | `python` | `python` |
| Run a file | `python scripts/first_script.py` | `python scripts\first_script.py` |
| Leave the REPL | <kbd>Ctrl</kbd>+<kbd>D</kbd> or `exit()` | <kbd>Ctrl</kbd>+<kbd>Z</kbd> then <kbd>Enter</kbd>, or `exit()` |

```text
>>> 0.1 + 0.2
0.30000000000000004
>>> "  SAVE20 ".strip()
'SAVE20'
```

Python's own tutorial is excellent and free: <https://docs.python.org/3/tutorial/>. Treat it as the
reference for this module.

## 2. Values and types

Everything in Python is a value with a **type**. The ones you will meet most:

| Type | Example | Use in testing |
|---|---|---|
| `str` | `"Ember Ceramic Mug"` | Text read from a page: names, messages, URLs |
| `int` | `3` | Counts: cart quantity, number of results |
| `Decimal` | `Decimal("14.50")` | **Money.** Never `float` |
| `bool` | `True`, `False` | Checkbox state, "is it visible?" |
| `None` | `None` | "There is no value" |

### Strings and f-strings

An **f-string** puts values inside text. Anything in braces is evaluated, and after a colon you can
say how to format it: `:.2f` means "two decimal places".

```python
product, price = "Ember Ceramic Mug", Decimal("14.50")
f"{product} costs ${price:.2f}"  # 'Ember Ceramic Mug costs $14.50'
```

Text methods are how you clean up what a page shows before comparing it: `.strip()` removes
surrounding whitespace, `.lower()` and `.upper()` change case, `.startswith()` and `in` test for
content, `.split(",")` and `"-".join(parts)` break text apart and put it back together.

### Why money is never a float

Computers store a `float` in binary, and most decimal fractions (0.1, 0.2, 0.01) have no exact
binary form, so they are stored as the nearest approximation. The errors are tiny and they add up:

```text
>>> 0.1 + 0.2
0.30000000000000004
>>> from decimal import Decimal
>>> Decimal(0.1)               # built from a float: the approximation comes along
Decimal('0.1000000000000000055511151231257827021181583404541015625')
>>> Decimal("0.1") + Decimal("0.2")     # built from strings: exact
Decimal('0.3')
```

> **Rule:** build a `Decimal` from a **string** (`Decimal("0.1")`), never from a float
> (`Decimal(0.1)`). The framework helper `parse_money("$1,234.50")` does the conversion for you.

Rounding is a related trap. Python's built-in `round()` rounds halves *to the nearest even number*
(`round(2.5)` is `2`, `round(3.5)` is `4`), and it works on floats that were already slightly off
(`round(0.125, 2)` is `0.12`). A shop rounds half *up*, so the store uses
`quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`. Module 02 showed a real defect in this area.
Official reference: <https://docs.python.org/3/library/decimal.html>.

### Truthiness and `None`

In an `if`, empty things count as false: `[]`, `""`, `0`, `{}`, `None`. That is why `if cart:` means
"if the cart has anything in it". `None` means "no value", and you compare to it with **`is`**, not
`==`: `if promo_code is None:`. The expression `promo_code or "NO CODE"` yields the left side if it
is truthy and the right side otherwise.

## 3. Collections

| Type | Written | Ordered | Duplicates | Reach for it when |
|---|---|---|---|---|
| `list` | `[1, 2, 3]` | yes | yes | A sequence whose order matters: product cards, table rows |
| `dict` | `{"id": "FM-1"}` | yes (insertion) | keys unique | Named fields: a JSON object, an order, a form |
| `set` | `{"a", "b"}` | no | no | "Which are present or missing?", ignoring order |
| `tuple` | `("Mug", 2)` | yes | yes | A small fixed group, and parametrised test cases |

**Lists** support indexing from either end (`prices[0]` is the first, `prices[-1]` the last),
slicing (`prices[:2]` is the first two), `len()` and `sum()`. `sorted(prices)` returns a *new*
sorted list and leaves the original alone, which is exactly how you test "is this page sorted by
price?": compare what the page shows with `sorted()` of the same values.

**Dictionaries** are Python's version of a JSON object, and nested ones read like JSON:
`order["totals"]["total"]`. Square brackets raise `KeyError` for a missing key; `.get("key")` returns
`None` instead, and `.get("key", default)` returns your default. Use `[]` when absence would be a
bug (you want the error), and `.get()` when absence is acceptable.

**Sets** answer set questions in one line, and are the right tool for "is anything missing or
extra?" because they ignore order and duplicates:

```python
expected = {"Electronics", "Apparel", "Home & Kitchen"}
shown = set(["Electronics", "Apparel", "Electronics"])
expected - shown  # {'Home & Kitchen'}: expected but not shown
shown - expected  # set(): shown but not expected
```

**Tuples** are lists that cannot change. **Unpacking** assigns the parts to names in one go:
`name, price, quantity = row`. You will see tuples constantly in `@pytest.mark.parametrize`.

### Comprehensions

A **comprehension** builds a new collection from an old one in a single readable line:

```python
prices = [Decimal(text.lstrip("$")) for text in ["$14.50", "$129.00", "$12.00"]]
cheap = [price for price in prices if price < 20]  # filter
by_text = {text: Decimal(text.lstrip("$")) for text in texts}  # a dict
```

Pair them with `all()` and `any()`, which turn many checks into one answer:
`all(price > 0 for price in prices)`. Use `enumerate(names, start=1)` to loop with a counter, and
`zip(names, prices, strict=True)` to walk two lists together. The `strict=True` makes Python raise an
error if the lists have different lengths, which in a test is almost always a bug you want to hear
about.

## 4. Functions

```python
def line_total(unit_price: Decimal, quantity: int = 1) -> Decimal:
    """Return the price of one cart line."""
    return unit_price * quantity
```

* `quantity: int = 1` gives the parameter a **default**; callers may leave it out.
* `unit_price: Decimal` and `-> Decimal` are **type hints**: documentation that editors and tools
  can check. Python does not enforce them at run time.
* The triple-quoted string right under the `def` is the **docstring**. Tools show it on hover.

Call functions with **keyword arguments** whenever it improves clarity:
`line_total(unit_price=Decimal("14.50"), quantity=3)` reads like a sentence.

`*args` collects extra positional arguments into a tuple and `**kwargs` collects extra keyword
arguments into a dictionary. The same stars *unpack* when calling: `line_total(**options)` passes a
dictionary as keyword arguments. Page objects use this to hand options through to Playwright.

A **lambda** is a function with no name, handy for one-liners such as a sort key:
`sorted(products, key=lambda product: product[1], reverse=True)` sorts by the second item.

## 5. Classes, dataclasses and enums

A **class** bundles data with the functions that use it. Page objects in Module 12 are classes.

```python
class Cart:
    def __init__(self) -> None:  # runs when you write Cart()
        self.lines: dict[str, int] = {}  # data belonging to THIS cart

    def add(self, name: str, quantity: int = 1) -> None:
        self.lines[name] = self.lines.get(name, 0) + quantity

    @property
    def item_count(self) -> int:  # read like an attribute: cart.item_count
        return sum(self.lines.values())
```

**`self`** is the object the method was called on. When you write `cart.add("Mug")`, Python runs
`Cart.add(cart, "Mug")`, so `self` is `cart`. A **property** is a method you read without
parentheses.

A **dataclass** writes the boring parts (`__init__`, `__repr__`, `__eq__`) for you, which makes it
ideal for test data. `frozen=True` forbids changing a field after creation, protecting a shared
fixture from being altered by one test; `dataclasses.replace(obj, field=...)` makes a modified copy.

```python
@dataclass(frozen=True)
class Shopper:
    name: str
    email: str
    password: str = "Sup3r-Secret!"


weak = replace(Shopper("Ada Lovelace", "ada@example.test"), password="short")
```

An **`Enum`** names a fixed set of allowed values, so a typo becomes an error instead of a silent
bug: `OrderStatus("lost")` raises `ValueError` where the string `"lost"` would just sit there.

**Inheritance** lets one class reuse another: `class CartPage(BasePage)` has everything `BasePage`
has and can add or override. Prefer a shallow hierarchy; one level of `BasePage` is plenty.

## 6. Errors, files, JSON and regular expressions

### Exceptions

An **exception** is Python's way of saying something went wrong. You can handle one:

```python
try:
    amount = parse_money(text)
except ValueError as error:  # only the error type you expect
    amount = None
finally:
    cleanup()  # runs whether or not there was an error
```

Catch the **narrowest** exception you can. A bare `except:` hides every bug, including typos,
and a test that swallows errors cannot fail, which makes it worthless.

### `with` and files

A **context manager** (`with`) guarantees cleanup, even if the block raises. You use it for files
now and for Playwright's `expect_response`, `expect_popup` and `pytest.raises` later.

```python
from pathlib import Path

report = tmp_path / "report.txt"  # "/" joins paths on every operating system
with report.open("w", encoding="utf-8") as handle:
    handle.write("3 passed\n")
report.read_text(encoding="utf-8")  # '3 passed\n'
```

Use `pathlib.Path` instead of gluing strings with `"\\"` or `"/"`. It is the reason this course's
code runs unchanged on macOS and Windows. Always pass `encoding="utf-8"` when opening text files,
because Windows' default is not UTF-8. Reference: <https://docs.python.org/3/library/pathlib.html>.

### JSON

APIs speak JSON, and `json.loads` / `json.dumps` convert between text and Python values. JSON's
`true`, `false` and `null` become `True`, `False` and `None`.

```python
order = json.loads('{"id": "FM-100001", "paid": true}')
order["paid"] is True  # True
```

### Regular expressions

A **regular expression** (regex) describes a pattern of text. Use it when you know the *shape* of
what you are looking for but not the exact value, such as an order number.

| Pattern | Means |
|---|---|
| `FM-` | those literal characters |
| `\d` | one digit; `\d{6}` exactly six; `\d+` one or more |
| `.` | any one character (`\.` is a literal dot) |
| `( )` | capture this part: `group(1)` |
| `^` `$` | start / end of the text |

* `re.search(pattern, text)` finds the pattern anywhere; it returns a match or `None`.
* `re.fullmatch(pattern, text)` requires the *whole* text to match, so use it to validate.

Write patterns as **raw strings** (`r"FM-\d{6}"`) so that Python leaves the backslashes alone.
Playwright accepts regexes in many places (`expect(page).to_have_url(re.compile(r"/orders/FM-\d+"))`),
which is why this matters. Reference: <https://docs.python.org/3/howto/regex.html>.

## 7. Reading a traceback

When Python fails it prints a **traceback**. Read it **from the bottom**: the last line says *what*
went wrong; the lines above say *where*, innermost call last. A genuine one, with paths shortened:

```text
Traceback (most recent call last):
  File "demo.py", line 8, in <module>
    print(order_total(["$14.50", "call us"]))
  File "demo.py", line 5, in order_total
    return sum(parse_money(text) for text in texts)
  File "framework/utils/money.py", line 42, in parse_money
    raise ValueError(f"No amount of money found in {text!r}")
ValueError: No amount of money found in 'call us'
```

1. **Last line:** `ValueError: No amount of money found in 'call us'`. The type and the message.
2. **The line above it** is where it was raised: `money.py`, line 42.
3. **Work upward** to find who called it with bad input: `order_total` at line 5, then line 8.

pytest shows the same information, with the source code and the values of your variables. Reading
the bottom line first solves most failures in under a minute.

## 8. Modules and imports

A file is a **module**; a folder with `__init__.py` is a **package**. `from decimal import Decimal`
imports one name; `import re` imports the module and you write `re.search`. In this repo
`from framework.pages import CartPage` works because `pyproject.toml` puts the repository root on
Python's search path (`pythonpath = ["."]`, explained in Module 05).

Keep imports at the top of the file, in three groups separated by blank lines (standard library,
third-party, your own). `ruff` sorts them for you.

## 9. Style: what `ruff` enforces

The project uses **ruff**, a very fast linter and formatter, configured in `pyproject.toml`. A
**linter** reads code without running it and reports likely mistakes (unused imports, undefined
names, a mutable default argument); a **formatter** rewrites layout so nobody argues about it.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Report problems | `ruff check .` | `ruff check .` |
| Fix what is safely fixable | `ruff check . --fix` | `ruff check . --fix` |
| Reformat | `ruff format .` | `ruff format .` |

Style rules worth adopting from day one: names in `snake_case`, classes in `CapWords`, constants in
`UPPER_CASE`; one blank line between methods, two between top-level definitions; and comments that
explain **why**, not what. Python's style guide is PEP 8: <https://peps.python.org/pep-0008/>.

## 10. Try it

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module's tests | `pytest tests/m04_python_essentials -v` | `pytest tests\m04_python_essentials -v` |
| Run one example | `pytest tests/m04_python_essentials -k money -v` | `pytest tests\m04_python_essentials -k money -v` |
| List the tests without running | `pytest tests/m04_python_essentials --collect-only -q` | `pytest tests\m04_python_essentials --collect-only -q` |

Expect `pytest ... -v` to report every test as `PASSED`. This module needs neither a browser nor the
store, so it is the fastest feedback loop in the course.

## Exercises

1. **Break the money test.** In `test_why_money_is_never_a_float`, change `Decimal("0.1")` to
   `Decimal(0.1)` in the assertion that compares sums. Predict the failure, run it, and explain the
   difference in your own words.
2. **Set arithmetic.** In the REPL, write the two set expressions that report which of
   `{"Apparel", "Electronics", "Home & Kitchen"}` a category filter failed to show when it displayed
   only `["Apparel", "Apparel"]`.
3. **Comprehension.** Given `texts = ["$14.50", "Free", "$129.00"]`, use `parse_money` (import it
   from `framework.utils.money`) in a comprehension to compute the total. Check it against a
   hand calculation.
4. **Dataclass.** Write a frozen dataclass `Address` with `street`, `city`, `postcode` and
   `country="GB"`, then create a copy with a different city using `replace`.
5. **Regex.** Write a pattern that matches order numbers like `FM-100042` but not `FM-1042` or
   `fm-100042`. Verify it with five positive and negative examples inside a parametrised test (you
   will learn the syntax in Module 05).
6. **Traceback.** Call `parse_money("")` in the REPL. Read the traceback bottom-up and say which
   line of `money.py` raised the error.

## Check your understanding

1. Why does `0.1 + 0.2 == 0.3` evaluate to `False`, and what do you use for prices instead?
2. What is the difference between `order["tracking"]` and `order.get("tracking")` when the key is
   absent? When would you want each?
3. Why compare to `None` with `is` rather than `==`?
4. What does `frozen=True` on a dataclass protect against, and how do you "change" such an object?
5. Which line of a traceback do you read first, and why?
6. Why must text files be opened with `encoding="utf-8"` on Windows?

<details>
<summary>Answers</summary>

1. Binary floating point cannot represent 0.1 or 0.2 exactly, so their sum is a nearby number. Use
   `Decimal`, built from strings.
2. `[]` raises `KeyError`; `.get()` returns `None` (or your default). Use `[]` when the key *must*
   exist so that its absence fails the test loudly; use `.get()` when absence is legitimate.
3. `is` tests identity, and there is only one `None`. `==` can be redefined by a class and give a
   surprising answer; `is None` cannot be fooled.
4. It stops a field being reassigned by accident, for example one test changing a shared fixture.
   Make a modified copy with `dataclasses.replace`.
5. The last line: it names the exception type and message. The lines above say where it came from.
6. Windows' default text encoding is not UTF-8, so non-ASCII characters (such as the Euro sign or an
   accented name) can be corrupted or raise an error. Stating the encoding removes the guesswork.
</details>

## Common mistakes

* **`Decimal(0.1)`** instead of `Decimal("0.1")`. The error is already baked in.
* **A bare `except:`** or `except Exception: pass`. Failures disappear and tests pass for the wrong
  reason.
* **`if x == None`** instead of `if x is None`.
* **A mutable default argument**, `def f(items=[])`. The same list is shared by every call. Use
  `None` and create the list inside. (`ruff` rule `B006` catches this.)
* **Building paths with string concatenation.** Use `Path`, so the code works on both operating
  systems.
* **Assuming `sorted()` changes the list.** It returns a new one; `list.sort()` changes in place.

## Key takeaways

* Money is `Decimal`, built from strings and rounded half-up on purpose.
* Pick the collection by the question you are asking: order, named fields, membership, fixed group.
* Dataclasses for data, enums for fixed choices, classes for behaviour.
* `with` guarantees cleanup; narrow `except` clauses keep tests honest.
* A traceback is read from the bottom.

## Further reading

* The Python Tutorial: <https://docs.python.org/3/tutorial/>
* `dataclasses`: <https://docs.python.org/3/library/dataclasses.html> · `enum`:
  <https://docs.python.org/3/library/enum.html>
* Regular expression HOWTO: <https://docs.python.org/3/howto/regex.html>

## Next

[Module 05: pytest fundamentals](05-pytest-fundamentals.md)
