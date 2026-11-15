# Module 20: Flaky tests and test effectiveness

> **Part 6: Advanced Playwright** · about 5 hours
> **Code:** [`tests/m20_reliability/`](../../tests/m20_reliability/) (`test_stable_by_design.py`, `test_seeded_defects.py`, `test_suite_health.py`) and [`scripts/defect_matrix.py`](../../scripts/defect_matrix.py)
> **Reference:** the seeded defects in [`docs/store-reference.md`](../../docs/store-reference.md#7-seeded-defects)

A test suite is only worth having if two things are true. **When it is red, something is really wrong**
(it is not *flaky*), and **when something is really wrong, it goes red** (it has *teeth*). Most teams
that abandon automation do so because the first property fails: nobody trusts a suite that cries wolf.
Fewer notice that the second can fail silently. This module deals with both.

## Learning objectives

After this module you can:

1. Define a **flaky** test and name the seven common causes.
2. Rewrite each cause into its stable form.
3. Explain why **retries hide** flakiness instead of fixing it, and what to do instead.
4. Measure a suite's **effectiveness** by seeding defects (hand-made *mutation testing*).
5. Read a **defect matrix** and say which layer protects which risk, and where there is only one net.
6. Enforce suite hygiene with tests **about the repository** (no sleeps, traceability, links).

---

## Part A: Flaky tests

### 1. What flaky means, and what it costs

A **flaky** test sometimes passes and sometimes fails **with no change to the code**. Flakiness is
corrosive in a specific way: the first time a red build is "just re-run it", the suite has taught the team
to ignore red. The second time, a genuine defect gets re-run, goes green by luck, and ships.

Flakiness is a **property of the test or its environment, never of "the browser being weird"**. It has
causes, and nearly all of them are on one list. `test_stable_by_design.py` contains one test per cause,
and each docstring shows the flaky version *and* the stable one.

### 2. The seven causes

| # | Cause | Flaky habit | Stable habit | Module |
|---|---|---|---|---|
| 1 | **Sleeping** instead of waiting | `time.sleep(1)` and hope | wait for the page to say it is finished | 09 |
| 2 | **Reading** a value before it settles | `assert total.inner_text() == "$48.49"` | a retrying assertion, `expect(total).to_have_text(...)` | 09 |
| 3 | **Navigating away** before a request landed | click "add", then `page.goto("/cart")` at once | wait for the response the click causes | 12 |
| 4 | **Shared test data** | `register("test@example.com")` | every test invents its own shopper | 11 |
| 5 | **Assuming a clean system** | `order["id"] == "FM-100001"` | assert the *shape*, and the *change* in a counter | 11 |
| 6 | **The real clock** | `countdown == "10:00"` | take control of time, or assert a pattern | 18 |
| 7 | **Ambiguous locators** | `.locator(".button").nth(3)` | say which one, in the shopper's words | 08 |

Walk through each:

**1. Sleeping.** `time.sleep(1)` is wrong in both directions: too short on a slow machine (flaky), too long on
a fast one (slow, always). The stable version waits **for a condition**, and the page provides one:

```python
catalogue.category_select.select_option("Apparel")
expect(catalogue.grid).to_have_attribute("aria-busy", "false")   # "I have finished updating"
expect(catalogue.cards).to_have_count(3)
```

No timeout is chosen by the test; the wait is as long as it needs and no longer. **This rule is enforced by a
test**: Section 9 shows the check that fails if any test or framework file contains a real `sleep` call.

**2. Reading too early.** `inner_text()` returns *whatever is on the screen this instant*; if the page is
mid-update, you read the old value. `expect(...).to_have_text(...)` **retries** until the text matches or
the timeout runs out (5 seconds by default in this project: `EXPECT_TIMEOUT_MS` in `framework/settings.py`, applied in `conftest.py`). The rule of thumb from Module 09:
*never assert on a value you read; assert on the locator.*

**3. Navigating away too soon.** Clicking *Add to cart* sends a request; navigating to `/cart` immediately
can cancel it, so the cart is sometimes empty. The `ProductCard` component's `add_to_cart()` waits for
the response (`expect_response`), so tests that *use* the component are stable and tests that click the raw
button and go elsewhere are not. **Page-object methods that cause a request must wait for it.**

**4. Shared data.** A hard-coded user works exactly once: the second run, or a parallel worker, tries to register
an email that is already taken. The `new_shopper()` factory (Module 11) invents a fresh person, with a *seed* recorded so a failure
can be replayed.

**5. Assuming a clean system.** `order["id"] == "FM-100001"` is true only if the test runs first. The
stable test asserts the *shape* (`re.fullmatch(r"FM-\d{6}", ...)`) and the **change**:

```python
stock_before = api.product(NOTEBOOK.id)["stock"]
...place an order for 2...
assert api.product(NOTEBOOK.id)["stock"] == stock_before - 2
```

*Relative* assertions survive in any order, in parallel, on a database someone else used yesterday.

**6. The real clock.** A countdown that reads `10:00` at load reads `09:59` on a slow machine.
`page.clock.install()` (Module 18) makes time the test's own: `fast_forward(1000)` is exactly one second.
Where you cannot control the clock, assert a *pattern* (`\d\d:\d\d`).

**7. Ambiguous locators.** "The fourth button" changes whenever a designer adds a button. The stable test
names the product: `home.featured(PRODUCTS.JACKET.name).add_to_cart()`. Playwright's *strictness* (it errors
when a locator matches several elements) is a gift here; do not "fix" it with `.first`.

#### A real flake, found while writing this module

While measuring the defect matrix (Part B), one run reported **two** failing tests for `free-shipping-boundary`:
the expected Module 02 boundary test, and `test_browser_context_and_page_form_a_hierarchy` in Module 07, which has
nothing to do with delivery. Run alone, with the defect on, that test passed. A test that fails in one run and
passes in the next with the same code is a flake, so the rule from Section 6 applied: **keep the evidence, name
the cause**. The failure was reproduced by running the Module 07 tests repeatedly while two processes kept the CPUs
busy; the first repetition failed with:

```text
Locator.click: Error: strict mode violation:
  get_by_role("button", name="Add Ember Ceramic Mug to cart") resolved to 2 elements:
    1) ... aka get_by_test_id("featured-products").get_by_role("button", name="Add Ember Ceramic Mug to cart")
    2) ... aka get_by_test_id("recommendations-list").get_by_role("button", name="Add Ember Ceramic Mug to cart")
```

The home page shows the mug under *Featured products* and, once its data has arrived, again under *Top rated right
now*. On a fast machine the click happens before the second list exists (one match); on a busy one it happens after
(two matches). That is cause 7, an ambiguous locator, hiding behind a name that *looked* unique. The fix names the
section (`featured-products`) in every place the locator was used, and the explanation moved into Module 08.
After the fix, 15 repetitions of the Module 07 and 08 tests under the same CPU load produced no failure.

Two lessons beyond the cause itself: a suite you have only run on a quiet machine has not been tested for
flakiness; and a measurement tool (the matrix) is also a flake detector, because it runs the suite many times.

### 3. Other causes you will meet

The list above is where most of the problems are, but the full catalogue is longer:

| Cause | Symptom | Remedy |
|---|---|---|
| **Test order dependence** | passes alone, fails in the suite (or the reverse) | each test creates what it needs; run the tests in parallel (Module 21) and one at a time |
| **Leaked state** | a cookie, a stock level or a flag left by an earlier test | fixtures that *restore* (`set_stock` does); fresh contexts |
| **Environment** | passes locally, fails in CI (fonts, time zone, CPU speed, locale) | pin them (`en-US`, `UTC`), use the same container |
| **Resource starvation** | fails only when many workers run at once | fewer workers; do not share one slow dependency |
| **An unstable dependency** | a real third party is down | mock it (Module 18), keep one real contract check |
| **Animations and transitions** | click lands on a moving element | Playwright waits for stability; disable animations for screenshots |
| **Real randomness** | unseeded random data | seed it, and print the seed |

### 4. Retries hide the problem

`pytest --reruns 2` (Module 21) makes a failed test run again and report "passed" if the second try
succeeds. It is tempting and sometimes useful, but it **removes the signal**:

* A test that passes on the third try is *still flaky*; you have only stopped hearing about it.
* Retries make a suite slower and its red/green less meaningful.
* A real defect that appears 1 time in 3 sails through.

A sensible policy: **no blanket retries**. Allow one retry in CI *and report every retried test* so the
list of flaky tests is visible (`-rR` lists them, and `--fail-on-flaky` makes the run exit with code 7 when a test
passed only after a retry; both are verified in Module 21), then fix or **quarantine** (mark `@pytest.mark.skip(reason="flaky: see issue #42")`
or move to a separate, non-blocking job) each one *with a ticket*. Quarantine is a short-term parking
space with an owner, not a graveyard.

### 5. Prove a test is stable: repeat it

You cannot *see* flakiness in one run. Run the test many times:

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Ten runs of the stability module | `for i in $(seq 1 10); do pytest tests/m20_reliability/test_stable_by_design.py -q -p no:cacheprovider; done` | `1..10 \| ForEach-Object { pytest tests\m20_reliability\test_stable_by_design.py -q -p no:cacheprovider }` |
| Same, in parallel | add `-n 4` | add `-n 4` |
| Stress it | run under load (many workers, a busy laptop) | the same |

Real result: **10 runs of that module, 7 tests passed in every run.** That is evidence, not proof; a flake that
strikes 1 run in 50 needs more repetitions than ten. (The `pytest-repeat` plugin automates the loop; it is not one of
this project's dependencies, so the shell loop above is what the course uses.) Whatever the tool, the principle is:
**a new test that has been run once has barely been tested.**

### 6. Debugging a flaky test

When one does fail intermittently:

1. **Keep the evidence.** The suite already records a trace and a screenshot for failed tests
   (`--tracing=retain-on-failure`, `--screenshot=only-on-failure` in `pyproject.toml`). Open the trace (Module 10).
2. **Look at the last action and what the page was doing.** A request still in flight? An element moving? A spinner?
3. **Name the cause from the lists above**, then reproduce it on purpose: slow the network (Module 18), run at
   `-n 8`, lower the CPU.
4. **Fix the cause, not the symptom.** Not a longer timeout, not a retry.
5. **Run the repair 20 times.**

The six broken tests in [`exercises/`](../../exercises/README.md) are practice for exactly this.

---

## Part B: Does the suite have teeth?

### 7. Mutation testing, by hand

A green run proves nothing about **detection**. The only way to find out whether your tests would notice a
bug is to put a bug in and look. Researchers call this **mutation testing**: automatically change the code
(`>` to `>=`, `+` to `-`), run the suite for each change (a *mutant*), and count the mutants that make a
test fail (*killed*) versus those that do not (*survived*). A surviving mutant is a hole.

ForkMart gives you the manual version. Eight realistic defects, each a switch (`store/bugs.py`):

| Defect | What goes wrong | Requirement |
|---|---|---|
| `free-shipping-boundary` | Free delivery starts just *above* $50.00 | `FR-PRICE-04` |
| `tax-rounding` | Tax is rounded *down* instead of half-up | `FR-PRICE-08` |
| `promo-min-spend` | `SAVE20` works below $100 | `FR-PROMO-03` |
| `qty-limit` | More than 10 of one product accepted | `FR-CART-03` |
| `sort-price-desc` | "High to low" sorts low to high | `FR-CAT-04` |
| `search-case` | Search becomes case-sensitive | `FR-CAT-02` |
| `cart-badge` | The badge counts lines, not units | cart badge rule |
| `a11y-label` | The newsletter field loses its label | `NFR-A11Y-01` |

Switch one on for any command with an environment variable (several with commas, all with `all`):

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| One defect | `FORKMART_BUGS=tax-rounding pytest` | `$env:FORKMART_BUGS = "tax-rounding"; pytest` |
| Two defects | `FORKMART_BUGS=tax-rounding,qty-limit pytest` | `$env:FORKMART_BUGS = "tax-rounding,qty-limit"; pytest` |
| Off again | (it applied to that command only) | `Remove-Item Env:FORKMART_BUGS` |

A misspelt name is an **error**, not a silent no-op (`test_a_misspelt_defect_name_is_an_error_not_a_silent_no_op`):
a typo that quietly runs the *healthy* store would give you a green result and a false conclusion. The
same suspicion applies to your own work.

### 8. The detectors: a test of the test

`test_seeded_defects.py` holds one tiny **detector** per defect (for example, "a $50.00 basket ships free")
and proves **three things** for each:

| Proof | Test | If it failed |
|---|---|---|
| With no defect, the detector passes | `test_detector_passes_on_a_healthy_store` | a false alarm |
| With **its** defect, the detector fails | `test_detector_catches_its_defect` | the switch does nothing |
| With that defect, **every other** detector still passes | `test_a_defect_trips_only_its_own_detector` | defects are tangled, so a red result points nowhere |

Another test, `test_every_seeded_defect_has_a_detector`, makes sure a ninth defect cannot be added without a detector.
The point of the file is the *method*: before you trust a check, make it fail on purpose and make sure it
fails **for the right reason only**.

### 9. The defect matrix: run the whole suite once per defect

The script runs pytest once per defect, with that defect on, and reports which were **caught** (at least one
test failed) and which **missed** (the whole suite stayed green):

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Fast: unit and API tests only | `python scripts/defect_matrix.py` | `python scripts\defect_matrix.py` |
| Everything, including browser tests | `python scripts/defect_matrix.py --full` | `python scripts\defect_matrix.py --full` |
| One defect | `python scripts/defect_matrix.py tax-rounding` | `python scripts\defect_matrix.py tax-rounding` |
| Pass options to pytest | `python scripts/defect_matrix.py --full -- -n 4 --browser-channel chrome` | the same |

It does one more thing that is easy to miss: **it runs a baseline first, with no defect, and refuses to continue
if the baseline is red.** Without this, a suite that already fails would show every defect as "caught" and the
matrix would be worth nothing. (A measurement tool has to protect itself from that kind of error.)

#### Real results

Both runs below used the pinned versions on a two-core Linux machine. The fast run was a single process with no browser; the full run used four workers and the system's Chrome (`--browser-channel chrome`). Firefox and WebKit were not run. The suite was green at each baseline.

**Fast mode** (unit and API tests only; the baseline took 23.4 s and each defect run 22.6 to 24.4 s):

| Defect | Result | Failing tests |
|---|---|---:|
| `free-shipping-boundary` | caught | 1 |
| `tax-rounding` | caught | 5 |
| `promo-min-spend` | caught | 3 |
| `qty-limit` | caught | 7 |
| `sort-price-desc` | caught | 1 |
| `search-case` | caught | 2 |
| `cart-badge` | **missed** | 0 |
| `a11y-label` | **missed** | 0 |

**Full mode** (the whole suite; the baseline took 92.5 s and each defect run 88.5 to 92.2 s):

| Defect | Result | Failing tests |
|---|---|---:|
| `free-shipping-boundary` | caught | **1** |
| `sort-price-desc` | caught | 3 |
| `cart-badge` | caught | 3 |
| `tax-rounding` | caught | 6 |
| `promo-min-spend` | caught | 5 |
| `qty-limit` | caught | 8 |
| `search-case` | caught | 10 |
| `a11y-label` | caught | 14 |

(Counts are tests that failed when the defect was on, as the script printed them in the run described above, excluding the detector file
because that file switches defects on and off itself.)

#### How to read it

1. **Layers have jobs.** The two defects the fast mode misses are *about what the browser shows*: a badge in
   the header, a label in the footer. No unit or API test could notice them, and the browser tests do. That is the
   test pyramid (Module 01) as a measurement: the layers are not redundant; each protects a different thing.
2. **Count the nets, not only the catches.** `free-shipping-boundary` is "caught", but by **one** test in a suite of
   hundreds, and it cannot be reached through the browser at all (Module 14: no ForkMart basket totals exactly
   $50.00). If that one test were weakened, the matrix would show a miss. A risk with a single net deserves a
   second one, or a conscious decision.
3. **Many failures from one defect are one finding.** `a11y-label` fails 14 tests, from a single missing label.
   Judge by *root cause*, not by the number of reds. (Module 19 explains why.)
4. **A defect caught in an unexpected module is information.** `qty-limit` also fails
   `test_inspecting_the_exception_object` in Module 05, a teaching test about `pytest.raises` that happens to call
   the real `validate_quantity(11, ...)`. That is a *coupling* between a lesson and a product rule: harmless here,
   a nuisance in a real suite.
5. **A miss is a to-do.** If a defect survives, write the test that kills it, switch the defect on, and watch it
   fail. That is test-driven development applied to your tests.

Mutation testing for real code is done by tools; for Python, `mutmut` is one (see Further reading). They work by running
the tests once per mutant, so they cost a lot of time on a big suite, which is why they are usually pointed at the
most critical modules. The idea you have learned here is the same.

### 10. Tests about the repository

A course repository (and a real one) rots in specific ways. `test_suite_health.py` guards against them with checks
that read files and run in milliseconds:

| Check | What rots without it |
|---|---|
| Every test file's `Lesson:` line points at a lesson that exists | a lesson is renamed and 20 files point at nothing |
| **Requirements are traceable both ways** | a requirement nothing verifies; a test quoting an id that was deleted |
| No test or framework file calls `sleep` or `wait_for_timeout` | flakiness creeps back in through a "quick fix" |
| Every lesson is linked from `README.md` | a lesson nobody can find |
| Every relative Markdown link resolves | a learner is sent nowhere |

Two of these deserve a closer look.

**The sleep detector reads the code, not the text.** A plain text search for `sleep` would flag *this module's own
docstrings*, which show the bad habit on purpose. So the detector parses each file into a syntax tree (`ast`) and looks
for **real calls**, and a test proves both halves: a docstring that mentions
`time.sleep(1)` is ignored, and `time.sleep(1)` and `page.wait_for_timeout(500)` in real code are found
(`test_the_sleep_detector_ignores_docstrings_but_catches_real_calls`). **A checker needs tests as much as the thing it checks.**

**Traceability is enforced.** `test_requirements_are_traceable_in_both_directions` reads every requirement id in
`docs/store-requirements.md` (expanding ranges such as `FR-CART-01 to FR-CART-07`), and fails if any id is
verified by no automated test or manual test case, or if any test, page or script quotes an id that does not exist.
This is the **requirements traceability matrix** of Module 03, made executable.

## 11. Run it

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Whole module | `pytest tests/m20_reliability -v` | `pytest tests\m20_reliability -v` |
| Only the health checks (fast) | `pytest tests/m20_reliability/test_suite_health.py` | `pytest tests\m20_reliability\test_suite_health.py` |
| The defect matrix | `python scripts/defect_matrix.py` | `python scripts\defect_matrix.py` |

## Exercises

1. **Explore first.** Switch on `search-case` and `sort-price-desc` and use the store by hand for ten
   minutes. Which defect would you have noticed without a test? Which would have shipped? (Be honest: this is why
   automation exists.)
2. **Observe a sleep.** Copy `test_cause_1_sleeping_instead_of_waiting` into a scratch file *outside* `tests/` (the sleep check
   would reject it inside) and replace the `aria-busy` wait with `time.sleep(0.05)`. Run it 20 times and write down how
   many runs fail. Repeat with `time.sleep(1)` and compare both the failures and the run time. What do the two numbers
   tell you about choosing a "safe" sleep?
3. **Run the matrix.** Run `python scripts/defect_matrix.py` and then `--full`. Reproduce the two tables of
   Section 9 (your counts may differ a little as the suite evolves; the *shape* should not). Which defect has only
   one net?
4. **Add a second net.** Pick that defect. Write a second test that would catch it at a different layer, if
   one exists. If none can (Module 14), write two sentences explaining why, and say where the risk is accepted.
5. **Make your own mutant.** In `store/domain.py`, change one comparison (`>=` to `>`, say, one of the few you find by
   searching for `>=`). Run the unit and API tests. Did anything fail? If not, write the test that makes it fail, then
   restore the change. (Not one of the eight seeded defects? Then you found a hole nobody planted.)
6. **Break the traceability.** Add a made-up id, `FR-CART-99`, to a comment in a test file. Which health test fails,
   and which of its two assertion messages appears? Remove it.
7. **A new cause.** Think of an eighth cause of flakiness not in Section 2 or 3 (hint: file downloads, a test that
   leaves a file behind, a test that depends on the working directory). Describe the flaky and stable forms.
8. **Policy.** Write the one-paragraph flaky-test policy for a team of six: retries, quarantine, owners, time limits.

## Check your understanding

1. What is a flaky test, and why is it worse than a failing one?
2. Why is `time.sleep(1)` flaky *and* slow?
3. Why are relative assertions (`stock_before - 2`) more stable than absolute ones?
4. Why do retries hide flakiness?
5. What are the three proofs in `test_seeded_defects.py`, and what does each protect against?
6. Why does the defect matrix run a baseline first?
7. What does "caught by one test" tell you?
8. Why does the sleep detector use the syntax tree and not a text search?

<details>
<summary>Answers</summary>

1. One that sometimes passes and sometimes fails without any code change. It teaches the team to ignore red,
   which is worse than a reliably red test that is believed.
2. Too short on a slow machine (fails), too long on a fast one (wastes time, every run).
3. They hold regardless of order, parallel workers, or what other tests left in the shared system.
4. A test that passes on the retry is still flaky, but nobody sees it; and a real intermittent defect is
   retried into a green build.
5. No false alarm on a healthy store; the detector really notices its defect; and no other detector trips (so a red
   result points to a real cause).
6. If the suite already fails with no defect, every defect run would look "caught", and the numbers would mean nothing.
7. The defect is protected by a single net; weaken that test and the defect ships. It deserves a second net or a decision.
8. Text search flags docstrings that merely show the bad habit; the syntax tree finds only real calls.
</details>

## Common mistakes

* **Fixing flakiness with a longer timeout or a retry.**
* **Using `sleep`** (and having no automated check that forbids it).
* **Reading a value, then asserting on it** instead of asserting on the locator.
* **Assuming order, a clean database or the current time.**
* **Treating "all green" as proof of quality.**
* **Never seeing a test fail** (not on purpose, not by a seeded defect).
* **Counting reds instead of root causes.**
* **Quarantining without an owner or a ticket.**
* **Measuring with a broken baseline.**

## Key takeaways

* Flakiness has causes, and about seven of them cover most cases: sleeping, early reads, early navigation,
  shared data, assumed state, the real clock, ambiguous locators.
* Wait for conditions, assert on locators, isolate data, control time, name what you mean.
* Retries are a bandage with a bill: report them and fix the cause.
* A suite's value is its **ability to fail for the right reasons**; measure it by seeding defects.
* Read a defect matrix by layer and by *number of nets*.
* Test the repository itself: sleeps, traceability, links.

## Further reading

* Playwright, best practices (the language-neutral guide): <https://playwright.dev/docs/best-practices>
* Playwright, auto-waiting: <https://playwright.dev/python/docs/actionability>
* Google Testing Blog, "Flaky Tests at Google and How We Mitigate Them": <https://testing.googleblog.com/2016/05/flaky-tests-at-google-and-how-we.html>
* Martin Fowler, "Eradicating Non-Determinism in Tests": <https://www.martinfowler.com/articles/nonDeterminism.html>
* Mutation testing for Python (`mutmut`; it needs fork support, so on Windows run it inside WSL): <https://mutmut.readthedocs.io/>
* Python `ast`: <https://docs.python.org/3/library/ast.html>

## Next

[Module 21: Parallel runs, retries, reports and cross-browser](21-parallel-retries-reports-cross-browser.md)
