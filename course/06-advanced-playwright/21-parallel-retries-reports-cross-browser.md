# Module 21: Parallel runs, retries, reports and cross-browser

> **Part 6: Advanced Playwright** · about 4 hours
> **Code:** [`tests/m21_parallel_retries_reports/`](../../tests/m21_parallel_retries_reports/) · **Config:** [`pyproject.toml`](../../pyproject.toml), [`requirements.txt`](../../requirements.txt)

A suite that is correct but takes an hour will be run less often, and a suite that is run less often finds
bugs later. This module covers the four levers that decide how a suite behaves *in practice*: how many
tests run at once, what happens when one fails, what you can read afterwards, and which browsers it runs in.

Nearly everything below was run while writing it. Where something could **not** be run here, the text says so.

## Learning objectives

After this module you can:

1. Run tests in parallel with `pytest-xdist` and explain what makes a suite *safe* to parallelise.
2. Choose a worker count by measuring, not guessing.
3. Use `pytest-rerunfailures` without hiding flakiness: marker, filters, and the exit code that exposes retries.
4. Produce a terminal summary, a JUnit XML file and a one-file HTML report, and know which Playwright artefacts to keep.
5. Select tests by marker to build a *fast* run and a *thorough* run.
6. Run the same tests in Chromium, Firefox and WebKit, and say what is and is not shared between them.

---

## 1. Parallel runs with pytest-xdist

### How it works

`pytest -n 4` starts a **controller** and four **worker processes** (`gw0` to `gw3`). The controller collects
the tests, hands them out, and gathers the results; each worker is a separate Python process running its share.

Separate **processes** (not threads) matter: workers do not share memory, so module-level variables are
per-worker, and a test that quietly depends on a global being untouched is exactly the kind that breaks.
Inside a test, `os.environ["PYTEST_XDIST_WORKER"]` is the worker's name (`gw0`, `gw1`, ...) and
`PYTEST_XDIST_WORKER_COUNT` is how many there are. The `worker_id` fixture gives the same name, and
`"master"` when the run is not parallel (checked). `test_with_n_tests_run_in_separate_worker_processes` verifies the rest.

### What makes this suite safe to run in parallel

Parallel runs fail for one reason: tests that **share something mutable**. This course removes each shared thing on purpose:

| Shared thing | How it is isolated | Where |
|---|---|---|
| The store (stock, orders, accounts) | each worker starts **its own** store on a free port | `base_url` fixture, `framework/live_server.py` |
| The browser state | a fresh *context* per test | pytest-playwright |
| Test data | unique per test (`new_shopper()`) | Module 11 |
| The random seed | exported through the environment, so every worker uses the run's seed | `framework/data/factories.py` |
| Files | `tmp_path` is private per test | pytest |

Two things are shared by every worker and are worth knowing about: the `test-results/` folder (all artefacts
land in it, so keep test names distinct and clean it between runs) and the visual baselines in `__snapshots__/`
(two workers that both tried to *create* the same missing baseline could collide, so generate baselines once,
before a parallel run, or commit them). I have not provoked either problem here; they are the places to look first
if a parallel run misbehaves. Module 19 covers the baseline policy.

### Choosing the number of workers

More workers is not always faster. These are real timings for the same 83 browser tests
(`tests/m13_catalogue_and_search` and `tests/m14_cart_and_promotions`), one run each, on a machine with
**2 CPU cores**:

| Command | Time |
|---|---:|
| `pytest ... ` (no `-n`) | 26.3 s |
| `pytest ... -n 2` | 20.7 s |
| `pytest ... -n 4` | 22.0 s |

Two workers helped (about 21% less time); four were *slightly slower than two*, because four browsers were
fighting over two cores. One measurement per row is a rough picture, not a benchmark: the lesson is the shape.
With more cores the gain grows, but never in a straight line: starting a browser per worker and the controller's
own work are fixed costs. The Playwright documentation also warns that too high a process count may cause
unexpected behaviour. So:

* Start with `-n auto` (xdist picks the physical CPU count), or the number of cores.
* **Measure**, then change one thing at a time.
* A *slower* run with more workers is often also a *flakier* one (Module 20): browsers starved of CPU miss their timing.

On this machine the whole suite ran in about 81 to 95 seconds on four workers.

### Distribution modes

`--dist` decides *how tests are handed to workers*. With `-n` the default is `load`: any free worker takes the next test.

| Mode | Idea | When to use it |
|---|---|---|
| `load` (default with `-n`) | any worker takes the next test | the normal choice; needs fully independent tests |
| `loadfile` | all tests of one **file** go to the same worker | files that share an expensive module-level fixture |
| `loadscope` | tests of one module or class stay together | the same, at class level |
| `loadgroup` | tests with the same `@pytest.mark.xdist_group` stay together | tests that *must* share a worker |
| `worksteal` | like `load`, but idle workers take work from busy ones | very uneven test durations |
| `each` | every test runs on **every** worker | rarely: checking each environment |

`loadfile` is covered by a test (`test_loadfile_keeps_every_test_of_a_file_on_the_same_worker`).

#### An honest caveat about `loadgroup`

Per the xdist documentation, `--dist loadgroup` keeps tests with the same `xdist_group` name on one worker.
**In this course's pinned versions (pytest 9.2.0 with pytest-xdist 3.8.0) I could not make it work.**
A small experiment: four tests marked `@pytest.mark.xdist_group(name="shared")`, each recording
`os.environ["PYTEST_XDIST_WORKER"]`, run with `pytest -n 2 --dist loadgroup`. In three runs out of three, two of the four
ran on `gw0` and two on `gw1`: not grouped. Looking inside, xdist appends the group name to
`item._nodeid`, but with pytest 9.2.0 `item.nodeid` is built from a different internal attribute (`_id`), so the suffix the
scheduler needs never appears. That is my reading of the cause, from inspecting the installed code, and the
behaviour may differ in other version combinations; check the xdist release notes before relying on `loadgroup`.

What to take from it, which matters more than the bug:

1. **Pin and test your versions.** An option can exist, be documented and accepted, and still do nothing.
2. **Design out the need.** This suite never needs `xdist_group`, because each worker owns its whole store.
3. A claim you have not seen fail and then pass is a belief. (Module 20, again.)

Exercise 4 gives you the ten-line experiment to repeat on your own versions.

### Try it

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Serial | `pytest tests/m13_catalogue_and_search` | `pytest tests\m13_catalogue_and_search` |
| Two workers | `pytest tests/m13_catalogue_and_search -n 2` | `pytest tests\m13_catalogue_and_search -n 2` |
| One per core | `pytest -n auto` | `pytest -n auto` |
| Keep files together | `pytest -n 2 --dist loadfile` | `pytest -n 2 --dist loadfile` |
| How many cores? | `python -c "import os; print(os.cpu_count())"` | `python -c "import os; print(os.cpu_count())"` |

---

## 2. Retries with pytest-rerunfailures

Module 20 argued that retries *hide* flakiness. They still have a place, as a **bounded, visible** safety net.
Every behaviour below is checked by a test in `test_retries_and_reports.py`; each test runs a second pytest on
a throw-away file, so the claims fail loudly if a plugin changes.

| What you want | Command or code | What happens |
|---|---|---|
| Retry every failure once | `pytest --reruns 1` | a test failing then passing is reported as passed, and the summary says `1 passed, 1 rerun` |
| Retry one test only | `@pytest.mark.flaky(reruns=2)` | no command-line option needed; other tests are not retried |
| Wait between attempts | `--reruns-delay 1` | seconds between attempts |
| Retry only certain errors | `--only-rerun TimeoutError` | other failures fail at once. Repeat the flag for several |
| Retry everything except | `--rerun-except AssertionError` | the mirror image |
| **Expose retries to the pipeline** | `--fail-on-flaky` | the run exits with **code 7** if any test passed only after a retry |
| See which tests were retried | `-rR` | a `RERUN ...` line per retried test |

Three observations from the tests, each worth remembering:

1. **A test that always fails still fails** after its retries (`1 failed, 2 rerun`): retries cost time on a real defect too.
2. **The summary word "rerun" is the evidence.** A green run that says `1 rerun` contains a flaky test.
3. **`--fail-on-flaky` turns the evidence into a rule.** Without it a retried pass looks identical to a clean pass
   to any tool that only reads the exit code; with it, the pipeline can fail, or warn, on exactly the case Module 20 worries about.

### A policy that works

* **Local:** no retries. You want to see every failure.
* **Pull-request pipeline:** at most one retry, **only for errors that can be transient** (for example `--only-rerun TimeoutError`),
  and make retried passes visible with `-rR` (and, if the team agrees, `--fail-on-flaky`).
* **A retried test gets a ticket.** Fix it or quarantine it (Module 20).
* **Never** put `@pytest.mark.flaky` on a test to make a red build green and move on.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Retry once, list the retried tests | `pytest --reruns 1 -rR` | `pytest --reruns 1 -rR` |
| Retry only timeouts | `pytest --reruns 1 --only-rerun TimeoutError` | `pytest --reruns 1 --only-rerun TimeoutError` |
| Fail the build if anything needed a retry | `pytest --reruns 1 --fail-on-flaky; echo $?` | `pytest --reruns 1 --fail-on-flaky; $LASTEXITCODE` |

---

## 3. Reports

### What you get without any plugin

| Output | How | Good for |
|---|---|---|
| The terminal summary | `-ra` (already on in `pyproject.toml`) lists every test that did not simply pass | you, at your desk |
| The slowest tests | `--durations=10` | finding what to speed up. Setup and teardown count too: in one run of Module 13 two of the three slowest entries were *setup* phases |
| **JUnit XML** | `--junitxml=report.xml` | CI systems, which read it to show test results in their own interface |
| Playwright artefacts | `--tracing`, `--screenshot`, `--video` (`on`, `off` or a "retain/only on failure" value) | explaining *why* a test failed (Module 10) |

This project turns on `--tracing=retain-on-failure` and `--screenshot=only-on-failure`, writing to `test-results/`.
By default, per the Playwright documentation, tracing, video and screenshots are all **off**: a CI run that
should keep evidence needs them switched on, as `pyproject.toml` does.

### An HTML report with pytest-html

```text
pytest --html=report.html --self-contained-html
```

`--self-contained-html` puts the styles and script inside the one file, so you can email it or upload it as a
build artefact. A test checks that the report is produced, lists the passed and failed tests by name, and does not
link an external stylesheet. One limit from the plugin's own documentation: images added as *files or links*
are still linked, so a self-contained report may not show screenshots that sit beside it.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| HTML report | `pytest --html=report.html --self-contained-html` | `pytest --html=report.html --self-contained-html` |
| JUnit XML | `pytest --junitxml=report.xml` | `pytest --junitxml=report.xml` |
| Open the HTML report | `open report.html` (macOS) / `xdg-open report.html` (Linux) | `start report.html` |
| Slowest 5 tests | `pytest --durations=5` | `pytest --durations=5` |

`report.html`, `report.xml` and `test-results/` are generated files: they are ignored by `.gitignore`.
Module 22 shows how CI uploads them.

---

## 4. Choosing what to run

Running everything every time is the safest and the slowest option. Markers let you build tiers. These are the real counts
in this repository today (`pytest --collect-only -q -m "<expression>"`):

| Expression | Tests | What it is |
|---|---:|---|
| *(everything)* | 896 | the full suite |
| `unit` | 498 | no browser, no store: pure logic and tooling checks |
| `api` | 90 | the store over HTTP |
| `ui` | 308 | a real browser |
| `unit or api` | 588 | the fast tier: no browser at all |
| `smoke` | 9 | the checks that must pass before anything else is worth running |
| `a11y` | 24 | accessibility checks |
| `visual` | 3 | screenshot comparisons |

The `unit`, `api` and `ui` markers are added **automatically** by `conftest.py` from the fixtures a test uses (Module 06),
so nobody has to remember to mark a test. `smoke` and `a11y` are applied by hand. Two markers are *declared* but not used yet:
`regression` and `slow` select no tests today. A marker nobody applies selects nothing, which is why `-m "not slow"` runs
everything. If you want a tier, **mark the tests**, then check the count as above.

A sensible split for a team:

| When | What | Why |
|---|---|---|
| Every commit, locally | `pytest -m "unit or api"` | seconds, no browser |
| Every pull request | `pytest -n auto`, one browser | the real safety net |
| Nightly | all tests, all browsers, with `-rR` | the slow, wide check |
| Before a release | everything, plus a human exploratory session (Module 03) | automation proves what you thought of |

---

## 5. Cross-browser testing

### What Playwright gives you

Playwright drives three engines: **Chromium** (the engine of Chrome and Edge), **Firefox** and **WebKit** (the engine of Safari).
`pytest-playwright` selects them with `--browser`:

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Install all three | `python -m playwright install chromium firefox webkit` | `python -m playwright install chromium firefox webkit` |
| Run in Firefox | `pytest --browser firefox` | `pytest --browser firefox` |
| Run in all three | `pytest --browser chromium --browser firefox --browser webkit` | `pytest --browser chromium --browser firefox --browser webkit` |
| Use installed Chrome | `pytest --browser-channel chrome` | `pytest --browser-channel chrome` |
| Emulate a phone | `pytest --device "iPhone 11 Pro"` | `pytest --device "iPhone 11 Pro"` |
| Watch it run | `pytest --headed --slowmo 300` | `pytest --headed --slowmo 300` |

Giving `--browser` several times **multiplies** the tests. Checked at collection time (no browser is needed for that):
Module 07's tests number 27 with three `--browser` flags, three times the number with one, and each test id ends with the browser's name in brackets,
for example `test_the_home_page_opens[chromium]`. That is also why you see `[chromium]` in every test id in this course.

Per-test control comes from two markers that `pytest-playwright` provides:

```python
@pytest.mark.only_browser("chromium")     # this test runs only in Chromium
def test_something_chromium_specific(page): ...

@pytest.mark.skip_browser("webkit")       # run everywhere except WebKit, and say why in a comment
def test_something_webkit_cannot_do(page): ...
```

### What I could not check

**Firefox and WebKit were not run for this course.** The environment this repository was built and verified in cannot download
browsers, so every result in these lessons came from the system's installed Chrome (`--browser-channel chrome`).
Do not assume the whole suite is green in the other two: run it and read the failures. Expect them to cluster in a few
places, and treat each as a finding:

* **Visual baselines.** Screenshots differ between engines and operating systems. The baseline file names include the
  platform (for example `chromium-linux`), so each engine and OS needs its own baseline. Module 19 explains.
* **Rendering-dependent assertions**, such as exact pixel sizes or font metrics.
* **Browser features that differ** (permissions, some APIs, clipboard).
* **Timing.** WebKit and Firefox can be slower on a CI machine, which exposes missing waits.

### Is it worth it?

Cross-browser runs multiply cost by the number of browsers. A pragmatic split: run the **full** suite in one browser on every
pull request, and run the **smoke** tier (9 tests here) or the full suite in all three nightly. Choose the browsers by
**your users' analytics**, not by habit: a site whose visitors are 60% on Safari should not test WebKit only once a month.

---

## 6. Run it

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| This module's tests | `pytest tests/m21_parallel_retries_reports -v` | `pytest tests\m21_parallel_retries_reports -v` |
| Same, in parallel | `pytest tests/m21_parallel_retries_reports -n 2` | `pytest tests\m21_parallel_retries_reports -n 2` |

They take about nine seconds serially, and about five with `-n 2`, because each of the 15 tests starts a second, small pytest.

## Exercises

1. **Measure your machine.** Find your core count, then time `pytest tests/m13_catalogue_and_search` with no `-n`, then `-n 2`,
   `-n 4` and `-n auto` (add `--browser-channel chrome` if you use installed Chrome). Make a three-column table
   (command, time, passed) and say where adding workers stopped helping.
2. **Make a flake visible.** Write `test_flaky_demo.py` in a scratch folder (not in `tests/`) with a module-level counter and a test that fails on its first attempt.
   Run it with no options, with `--reruns 1`, with `--reruns 1 -rR` and with `--reruns 1 --fail-on-flaky`. For each run, write down the summary line and the exit code.
3. **A filtered retry.** Add a second test that raises `AssertionError` and one that raises `TimeoutError`. Predict, then check, which one
   `--reruns 2 --only-rerun TimeoutError` retries, and which `-rR` lines you will see.
4. **Test the claim I could not.** On your machine, write four tests marked `@pytest.mark.xdist_group(name="shared")` that each append
   `os.environ["PYTEST_XDIST_WORKER"]` to a file. Run `pytest -n 2 --dist loadgroup` three times. Do the four share a worker?
   Write down your pytest and pytest-xdist versions next to the answer.
5. **A report for a human.** Produce `report.html` and `report.xml` for Module 13. Open the HTML, filter to failures (there should be none),
   then switch on a defect (`FORKMART_BUGS=search-case`, Module 20) and produce it again. Compare what a reader sees.
6. **Cross-browser, as far as you can.** Run `python -m playwright install firefox`, then `pytest tests/m07_first_browser_tests --browser firefox`.
   List what failed, if anything, and classify each failure with the four bullet points of Section 5.
7. **Design a pipeline.** Using the table in Section 4, write the exact `pytest` command for a pull-request job and for a nightly job, and say
   how long you expect each to take on your machine, based on exercise 1.
8. **Mutation check.** In `tests/m21_parallel_retries_reports/test_retries_and_reports.py`, change `"1 passed, 1 rerun"` in one assertion to
   `"1 passed"`. Does a test fail? Why or why not? (Run it: the answer is a lesson about substring assertions.) Then restore it, and
   write the stricter assertion that would have caught the mutation.

## Check your understanding

1. Why does running tests in parallel use separate processes, and what does that mean for a module-level variable?
2. Name three things this suite isolates so that `-n` is safe.
3. Why can four workers be slower than two?
4. What does a green run that prints `1 rerun` tell you?
5. What does `--fail-on-flaky` change, and what exit code does it use?
6. When would you use `--only-rerun`, and for which errors?
7. What does `--self-contained-html` do, and what can it not embed?
8. Why does `-m "not slow"` select every test in this repository?
9. Why is "I ran it only in Chrome" an important sentence in a test report?

<details>
<summary>Answers</summary>

1. Workers are processes so they do not share memory; a module-level variable exists once *per worker*, so a test cannot rely on it being shared or untouched across the suite.
2. Any three of: the store (one per worker), the browser context (one per test), test data (unique per test), the random seed (shared via the environment), files (`tmp_path`).
3. Four browsers on two cores compete for CPU; the overhead of more processes outweighs the gain, and starved browsers are also more prone to timing failures.
4. That a test failed once and passed on a retry: it is flaky, and the run is green only because of the retry.
5. A run in which every test eventually passed still exits with a non-zero code, 7, if any test needed a retry, so a pipeline can see it.
6. When a failure may be transient, for example `TimeoutError`; it stops retries of genuine assertion failures, which a retry will not cure.
7. It puts the styles and script inside the one HTML file. It cannot embed images that are added as files or links; those stay external.
8. Because no test carries the `slow` marker, so the expression excludes nothing.
9. Because browsers differ; a result is only as wide as the environments it was run in.
</details>

## Common mistakes

* **More workers = faster.** Measure.
* **Retrying to get green** (`--reruns 3` everywhere, nothing reported).
* **Trusting an option because it is documented** and accepted, without seeing it work.
* **Tests that share state** and "only fail with `-n`".
* **A marker nobody applies** (`slow`, `regression`) used as if it selected something.
* **Cross-browser by default**, with no reason, on every commit.
* **Committing generated reports** (`report.html`, `test-results/`).
* **Claiming "tested in all browsers"** when only one was run.

## Key takeaways

* `-n` runs worker *processes*; the suite is parallel-safe because every worker owns a whole store and every test owns its data.
* Choose the worker count by measuring; past the core count, you buy flakiness.
* Retries are bounded and visible: `--only-rerun`, `-rR`, `--fail-on-flaky` (exit code 7).
* JUnit XML is for machines, `pytest-html` for people, Playwright traces for diagnosis.
* Tiers by marker: fast on every commit, thorough nightly. Check the counts.
* `--browser` can be repeated; say honestly which browsers a result covers.

## Further reading

* pytest-xdist, distribution: <https://pytest-xdist.readthedocs.io/en/stable/distribution.html>
* pytest-rerunfailures: <https://pytest-rerunfailures.readthedocs.io/latest/>
* pytest-html, user guide: <https://pytest-html.readthedocs.io/en/stable/user_guide.html>
* Playwright for Python, test runners and CLI options: <https://playwright.dev/python/docs/test-runners>
* pytest, markers: <https://docs.pytest.org/en/stable/how-to/mark.html>

## Next

[Module 22: A GitHub Actions pipeline](../07-ci-cd/22-github-actions-pipeline.md)
