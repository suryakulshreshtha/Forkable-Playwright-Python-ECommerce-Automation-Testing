# Module 05: pytest fundamentals

> **Part 2: Python and pytest** · about 3 hours
> **Code:** [`tests/m05_pytest_basics/test_pytest_basics.py`](../../tests/m05_pytest_basics/test_pytest_basics.py)
> **Official documentation:** <https://docs.pytest.org/en/stable/>

**pytest** is the test runner for this whole course. It finds your tests, runs them, and reports
what happened. Playwright does not run tests by itself; pytest does, and Playwright is a library
the tests use to drive a browser. Getting fluent with pytest first means that, from Module 07
onward, the only new thing in any lesson is the browser.

This module needs no browser and no store, so every run finishes in a fraction of a second.

## Learning objectives

After this module you can:

1. Write a test in the Arrange / Act / Assert shape, and say how pytest finds it.
2. Read a failing assertion and know which side is which.
3. Assert that an error is raised, and inspect it.
4. Turn one test into many with `@pytest.mark.parametrize`, with readable names.
5. Select, skip and deselect tests from the command line.
6. Use `tmp_path`, `monkeypatch` and `capsys`.
7. Explain every line of `pyproject.toml`'s `[tool.pytest.ini_options]`.
8. Interpret pytest's exit code in a script or a pipeline.

---

## 1. What a test is

A test is a function that does something and then **asserts**: states what must be true. If an
assertion is false the test fails; if the function finishes, it passes.

```python
def test_parse_money_reads_a_price_from_page_text():
    text_on_page = "$1,234.50"  # Arrange: what the test needs
    amount = parse_money(text_on_page)  # Act:     the ONE thing under test
    assert amount == Decimal("1234.50")  # Assert:  what must be true afterwards
```

**Arrange, Act, Assert** (AAA) is a habit, not a library. It keeps a test short and focused: one
behaviour per test, so that when it fails, the name alone tells you what broke. Compare
`test_parse_money_reads_a_price_from_page_text` with `test_money`. Name tests as sentences that say
what should happen.

### How pytest finds tests

pytest searches by **naming convention**, so nothing needs registering:

| Looks for | Pattern |
|---|---|
| Files | `test_*.py` or `*_test.py` |
| Functions | `test_*` |
| Classes | `Test*` (with no `__init__`), and their `test_*` methods |

A helper function whose name does not start with `test_` is never run as a test, which is why
helpers can sit in the same file. This is also why a typo such as `tst_login` silently produces no
test at all; `--collect-only` (below) is how you catch that.

## 2. The assert statement

pytest rewrites plain `assert` statements so that a failure explains itself. You never need
`assertEqual` and its relatives. Here is a real failure, for a total with the wrong delivery charge:

```text
    def test_totals():
        expected = {"subtotal": "29.00", "shipping": "4.99", "tax": "2.32"}
        actual = {"subtotal": "29.00", "shipping": "0.00", "tax": "2.32"}
>       assert actual == expected
E       AssertionError: assert {'subtotal': ...'tax': '2.32'} == {'subtotal': ...'tax': '2.32'}
E
E         Omitting 2 identical items, use -vv to show
E         Differing items:
E         {'shipping': '0.00'} != {'shipping': '4.99'}
E         Use -v to get more diff
```

Read it like this: the `>` marker shows the failing line; the `E` lines are the explanation; the
**left** side of `==` is what you wrote first (`actual`), the **right** is the second (`expected`).
pytest hides identical entries and shows only the difference. Add `-v` for more detail.

Two habits make failures cheaper to understand:

* **Put the actual value on the left, the expected on the right**, every time, so you never have to
  work out which is which.
* **Add a message** when the bare values would not be enough:
  `assert total > 0, f"the order total should be positive, got {total}"`.

### Do not assert on floats or on huge strings blindly

Compare money as `Decimal`. For genuinely approximate numbers (a response time, a measurement) use
`pytest.approx`: `assert elapsed == pytest.approx(0.5, abs=0.1)`.

## 3. Expecting an error

Some behaviours *are* errors: asking for 11 of an item that is limited to 10 must be refused. Test
that with `pytest.raises`, a context manager (Module 04) that passes only if the block raises:

```python
with pytest.raises(ValueError):  # any ValueError
    parse_money("call us for a price")

with pytest.raises(ValueError, match="No amount of money"):  # and the message matches this regex
    parse_money("")

with pytest.raises(DomainError) as caught:  # keep the exception to look inside
    validate_quantity(11, stock=100)
assert caught.value.code == "quantity_limit"
```

Notes: `match` is a *regular expression searched in the message*, not an equality check. Put **only
the call that should raise** in the `with` block. If you also put setup in there, an error in the
setup would make the test pass for the wrong reason.

## 4. One test, many cases: `parametrize`

When several cases differ only in their data, write the logic once and list the data:

```python
@pytest.mark.parametrize(
    ("text", "expected"),
    [("$14.50", "14.50"), ("$1,234.50", "1234.50"), ("-$2.90", "-2.90"), ("Free", "0.00")],
)
def test_parse_money(text, expected):
    assert parse_money(text) == Decimal(expected)
```

pytest runs the function four times and reports four tests, each named from its values, e.g.
`test_parse_money[$14.50-14.50]`. A failure points at the exact row. This is the engine behind the
boundary-value and decision-table tests of Module 02.

Give cases readable names with `pytest.param(..., id="...")`, which matters most when the values
are long or unprintable:

```python
(pytest.param("ada@example", id="no-top-level-domain"),)
(pytest.param("a" * 250 + "@example.com", id="longer-than-254"),)
```

Now `pytest -k "no-top-level"` selects exactly that case. You can attach a marker to one case with
`pytest.param(..., marks=pytest.mark.xfail)`, and stack several `parametrize` decorators to get
every combination. Module 06 covers that.

**A parametrised test is not a loop.** In a `for` loop the first failure stops the rest, and the
report shows one test. With `parametrize`, every case runs independently and each is reported.

## 5. Grouping tests in a class

```python
class TestLuhnCheck:
    def test_accepts_a_valid_number(self):
        assert luhn_valid("4242 4242 4242 4242")
```

A class is **only a way to group** related tests and to share fixtures (Module 06). There is no
`setUp` magic; pytest creates a new instance of the class for every test, so instance attributes
never leak between tests. Use classes when grouping aids reading, and plain functions otherwise.

## 6. Skipping and expected failures

| Marker | Meaning | Shown as |
|---|---|---|
| `@pytest.mark.skip(reason=...)` | Never run | `s` |
| `@pytest.mark.skipif(condition, reason=...)` | Skip when the condition holds (e.g. wrong OS) | `s` |
| `@pytest.mark.xfail(reason=..., strict=True)` | Known to fail: record it, do not turn the build red | `x` |

The **reason** is mandatory in spirit: a skipped test with no explanation is a test someone will
delete in a year. `xfail` deserves its own caution. A test marked `xfail(strict=True)` that suddenly
*passes* is reported as a **failure** (`XPASS(strict)`), which is exactly what you want: the defect
was fixed, so remove the marker. Without `strict=True` the unexpected pass is quietly tolerated and
the marker rots.

Skipping is a debt, not a solution. Every skip should have an owner and a reason you would be
comfortable reading aloud to the team.

## 7. Built-in fixtures: `tmp_path`, `monkeypatch`, `capsys`

A **fixture** is something pytest hands to a test when the test names it as a parameter. pytest
ships with several; Module 06 teaches you to write your own.

* **`tmp_path`**: a fresh, empty folder (a `pathlib.Path`) for this test alone, deleted later.
  Use it instead of writing into the repository.
* **`monkeypatch`**: temporarily changes something (an environment variable, an attribute) and puts
  it back when the test ends. The test below proves the framework reads its settings correctly,
  without touching your real `.env`:

  ```python
  def test_monkeypatch_changes_the_environment_for_one_test_only(monkeypatch):
      monkeypatch.setenv("EXPECT_TIMEOUT_MS", "9000")
      monkeypatch.setenv("FORKMART_BASE_URL", "http://staging.example.test/")
      settings = load_settings()
      assert settings.expect_timeout_ms == 9000
      assert settings.base_url == "http://staging.example.test"  # trailing slash removed
  ```

* **`capsys`**: captures what the code printed, so you can assert on it.

## 8. Doctests: examples that are also tests

The `>>>` examples inside `framework/utils/money.py`'s docstrings are real Python sessions. The last
test of this module runs them with the standard `doctest` module, so the documentation can never
drift from the behaviour. It is the same idea as a well-named test: documentation that fails when
it stops being true.

## 9. Running pytest: the options you will use daily

Run these inside the repository with your virtual environment active. They behave identically on
both operating systems apart from path separators.

| I want to... | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run everything | `pytest` | `pytest` |
| Run a folder | `pytest tests/m05_pytest_basics` | `pytest tests\m05_pytest_basics` |
| Run one file | `pytest tests/m05_pytest_basics/test_pytest_basics.py` | `pytest tests\m05_pytest_basics\test_pytest_basics.py` |
| Run one test | `pytest "tests/m05_pytest_basics/test_pytest_basics.py::test_parse_money"` | `pytest "tests\m05_pytest_basics\test_pytest_basics.py::test_parse_money"` |
| One line per test | `pytest -v` | `pytest -v` |
| Quieter output | `pytest -q` | `pytest -q` |
| Select by name | `pytest -k "luhn and not dashes"` | `pytest -k "luhn and not dashes"` |
| Select by marker | `pytest -m "smoke and not slow"` | `pytest -m "smoke and not slow"` |
| List tests, do not run | `pytest --collect-only -q` | `pytest --collect-only -q` |
| Stop at first failure | `pytest -x` | `pytest -x` |
| Re-run only what failed | `pytest --lf` | `pytest --lf` |
| Show `print` output | `pytest -s` | `pytest -s` |
| Shorter failure reports | `pytest --tb=short` | `pytest --tb=short` |
| Ten slowest tests | `pytest --durations=10` | `pytest --durations=10` |
| Debugger on failure | `pytest --pdb` | `pytest --pdb` |

Wrap an expression in quotes so that the shell does not interpret `and`, `or`, `not` or brackets.
`-k` matches against test names and class names, case-insensitively, so `-k "luhn and not dashes"`
selects the Luhn tests except `test_accepts_dashes_as_separators`:

```text
$ pytest tests/m05_pytest_basics -k "luhn and not dashes" --collect-only -q
tests/m05_pytest_basics/test_pytest_basics.py::TestLuhnCheck::test_accepts_a_valid_number
tests/m05_pytest_basics/test_pytest_basics.py::TestLuhnCheck::test_rejects_a_number_with_one_wrong_digit
tests/m05_pytest_basics/test_pytest_basics.py::TestLuhnCheck::test_rejects_things_that_are_not_card_numbers[]
...
6/52 tests collected (46 deselected)
```

### Reading the summary

```text
...................................ssx..............                     [100%]
=========================== short test summary info ============================
SKIPPED [1] ...:171: Example of an unconditional skip: reported as 's', never run.
XFAIL ...::test_known_limitation_documented_as_an_expected_failure - Known limitation: ...
49 passed, 2 skipped, 1 xfailed in 0.08s
```

`.` passed, `F` failed, `E` error in a fixture (the test never started), `s` skipped, `x` expected
failure, `X` unexpected pass. The list under "short test summary info" appears because of `-ra`,
configured in `pyproject.toml`. Your timing and total will differ.

### Exit codes

When pytest finishes it returns a number to the shell. Scripts and CI pipelines read it, so
it is the real definition of "the build is green":

| Code | Meaning |
|---|---|
| 0 | All tests passed (skips and xfails are fine) |
| 1 | Some tests failed |
| 2 | Run interrupted (for example by <kbd>Ctrl</kbd>+<kbd>C</kbd>) |
| 3 | Internal error in pytest |
| 4 | Command-line usage error |
| 5 | **No tests were collected** |

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Print the last exit code | `echo $?` | `echo $LASTEXITCODE` |

Code 5 deserves attention: a wrong path or a misspelt `-k` expression finds nothing, and a pipeline
that ignored the code would call that a success. CI must treat anything other than 0 as a failure.

## 10. The configuration file, line by line

All settings live in `pyproject.toml`, under `[tool.pytest.ini_options]`. Open it and follow along.

| Setting | What it does and why it is set |
|---|---|
| `minversion = "8.0"` | Refuses to run on a pytest too old for the features used. |
| `testpaths = ["tests"]` | Where `pytest` looks when you give no path. |
| `pythonpath = ["."]` | Adds the repository root to Python's import path so tests can `import framework` and `import store` without installing them. |
| `--import-mode=importlib` | Lets two files in different folders share a name (`test_api.py`), and avoids pytest editing `sys.path`. |
| `-ra` | After the run, list every test that did not simply pass, with the reason. |
| `--strict-markers` | A misspelt marker (`@pytest.mark.smok`) is an error, not a no-op that silently selects nothing. |
| `--strict-config` | Likewise for a misspelt option in this very file. |
| `--tracing=retain-on-failure` | Browser tests keep a Playwright trace only when they fail (Module 10). |
| `--screenshot=only-on-failure` | And a screenshot. |
| `--output=test-results` | Folder for those artefacts; it is in `.gitignore`. |
| `markers = [...]` | The registered markers and their meaning. Adding one is how you create a new category. |
| `filterwarnings = ["error"]` | Any Python warning fails the run, so a deprecation is noticed on the day it appears, not on the day a library removes the feature. |

On the command line, anything you pass **adds to** these defaults. `pytest -v` is
`pytest -ra --strict-markers ... -v`.

The `[tool.ruff]` section configures the linter; Module 04 introduced it, and Module 21 uses it in
the pipeline.

### Where settings come from: environment variables

A test suite should run unchanged on your laptop, in CI and against a shared test environment, so
nothing environment-specific is hard-coded. [`framework/settings.py`](../../framework/settings.py)
reads **environment variables**, and optionally a `.env` file for convenience (explained in
[Setup 3](../00-setup/03-project-and-environment-setup.md)). A real environment variable always wins
over the file. Setting one for a single command:

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| One command only | `EXPECT_TIMEOUT_MS=9000 pytest -m smoke` | `$env:EXPECT_TIMEOUT_MS = "9000"; pytest -m smoke` |
| Remove it afterwards | (nothing: it was only for that command) | `Remove-Item Env:EXPECT_TIMEOUT_MS` |

On Windows the variable stays set for the rest of that PowerShell session, which is the single
most common reason that "it behaves differently in this terminal".

## 11. Try it

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m05_pytest_basics -v` | `pytest tests\m05_pytest_basics -v` |
| See the summary of skips | `pytest tests/m05_pytest_basics -q` | `pytest tests\m05_pytest_basics -q` |
| Run only Luhn tests | `pytest tests/m05_pytest_basics -k luhn -v` | `pytest tests\m05_pytest_basics -k luhn -v` |
| Check that nothing is mis-named | `pytest tests/m05_pytest_basics --collect-only -q` | `pytest tests\m05_pytest_basics --collect-only -q` |

## Exercises

1. **Read a failure.** In `test_parse_money_reads_a_price_from_page_text`, change the expected value
   to `Decimal("1234.51")`. Run it and point to the `>` line, the `E` lines, and the left and right
   sides. Restore it.
2. **Add a row.** Add `("$0.99", "0.99")` and `("  Free  ", "0.00")` to `test_parse_money`. Predict
   whether each passes before you run. If one fails, decide whether the test or the function is
   wrong, and explain why.
3. **Document a limitation.** `parse_money` cannot read `"($2.90)"`. The test for that is `xfail`.
   Remove `strict=True` and run it; then restore it and make `parse_money` handle brackets so that
   the test reports `XPASS(strict)`. Remove the marker and move the case into `test_parse_money`.
4. **Name your cases.** Rewrite the `test_valid_emails` parametrisation with `pytest.param(..., id=...)`
   so that each case has a descriptive name, and select one with `-k`.
5. **Use `monkeypatch`.** Write a test that sets `FORKMART_DEMO_EMAIL` to something else and checks
   that `load_settings().demo_email` reflects it.
6. **Exit code.** Run `pytest -k thisnamematchesnothing` and read the exit code with the command from
   the table. Which code is it, and why would a CI pipeline care?

## Check your understanding

1. Which three naming conventions make pytest collect a test?
2. In `assert actual == expected`, which side is which in pytest's failure output, and what do you do
   to make a failure easier to read?
3. Why should only the call that is expected to fail be inside `pytest.raises`?
4. How does a parametrised test differ from a `for` loop inside a test?
5. What happens when an `xfail(strict=True)` test starts passing, and why is that useful?
6. What does exit code 5 mean, and what is the danger of ignoring it?
7. What does `--strict-markers` protect you from?

<details>
<summary>Answers</summary>

1. A file named `test_*.py` (or `*_test.py`), a function named `test_*`, or a method `test_*` in a
   class named `Test*`.
2. Left is the first expression, right the second. Keep the actual value on the left and the
   expected on the right consistently, and add a message when the values alone would not explain
   the failure.
3. Anything else inside the block that raised would make the test pass for the wrong reason, hiding a
   failure in the setup.
4. Each parametrised case is an independent test with its own name and result; in a loop the first
   failure ends the test and later cases are never reported.
5. pytest reports it as a failure. That tells the team that the known defect is fixed and the marker
   must be removed.
6. No tests were collected. A misspelt path or `-k` finds nothing; if the pipeline only looked for
   "no failures" it would report success for a run that checked nothing.
7. A misspelt marker in the code. Without it, `@pytest.mark.smok` on a test is accepted as a new,
   unregistered marker, and `pytest -m smoke` quietly never selects that test.
</details>

## Common mistakes

* **Several behaviours per test.** When it fails you cannot tell which broke. Split it.
* **`assert expected == actual`, sometimes the other way.** Pick one order and keep it.
* **Catching the exception yourself** with `try`/`except` in a test instead of `pytest.raises`: if
  nothing is raised, the test passes.
* **Relying on test order.** pytest does not promise it, and parallel runs (Module 21) shuffle it.
  Each test must stand alone.
* **Skipping instead of fixing**, and never coming back. Give every skip a reason.
* **Treating "0 tests ran" as success.** Check the exit code.
* **Leaving a variable set** in a PowerShell session and forgetting it is still there.

## Key takeaways

* A test is a function with an assertion. Name it as a sentence, and test one behaviour.
* Plain `assert` plus pytest's rewriting gives precise failure reports.
* `pytest.raises` for errors, `parametrize` for data, markers for categories.
* The exit code, not the colour of the output, is what a pipeline reads.
* `pyproject.toml` is the single place that makes pytest strict about typos and warnings.

## Further reading

* Get started: <https://docs.pytest.org/en/stable/getting-started.html>
* How to invoke pytest: <https://docs.pytest.org/en/stable/how-to/usage.html>
* Parametrize: <https://docs.pytest.org/en/stable/how-to/parametrize.html>
* Skip and xfail: <https://docs.pytest.org/en/stable/how-to/skipping.html>
* Configuration reference: <https://docs.pytest.org/en/stable/reference/customize.html>

## Next

[Module 06: Fixtures, parametrize and markers](06-fixtures-parametrize-markers.md)
