# Module 24: Capstone project

> **Part 8: Capstone** · about 12 to 16 hours, spread over a week or two · **Assessed by the rubric in Section 8**
> **You will use:** everything. Each part below names the module it draws on.

Twenty-three modules taught you the pieces. This one asks you to put them together on a problem you choose, in a form you could show an interviewer:
a **plan**, a set of **manual test cases and bug reports**, an **automated suite** that is stable and has teeth, a **pipeline** that runs it, and a **short
report** that is honest about what it does not cover.

The capstone is yours to do alone or in a pair. Nothing in this repository checks it for you, except the tools you already have (pytest, ruff, the health tests, the defect matrix, CI).
Where a check can be run by a command, the command is given.

## Learning objectives

After this capstone you can:

1. Turn a requirement into a risk-based test strategy and a test plan.
2. Design manual test cases, run exploratory sessions, and write reports a developer can act on.
3. Build a layered, readable, parallel-safe automated suite with the framework from Module 11 and 12.
4. **Show**, not claim, that the suite detects defects, by seeding one of your own.
5. Run the suite in a pipeline and explain every part of the result.
6. Write a short, honest assessment of what the suite does and does not protect.

---

## 1. The brief

> You have joined **ForkMart** as its first dedicated tester. The team ships weekly. Last month a customer was charged for delivery on a basket that should have shipped free,
> and last week a screen-reader user could not subscribe to the newsletter. The product owner asks you for three things by Friday:
> *a test plan she can read in ten minutes; evidence that the main journeys work; and a regression suite the team can run before every release without a tester in the room.*

Choose **one scope** (or agree another with your instructor). The requirement ids are in [`docs/store-requirements.md`](../../docs/store-requirements.md).

| Scope | Journey | Requirements to start from | Why it is a good capstone |
|---|---|---|---|
| **A. Help and pickup** | a shopper asks for help, subscribes, and finds a store | `FR-SUP-01`, `FR-SUP-02`, `FR-NEWS-01`, `FR-STORE-01` | file uploads, validation, a native API (geolocation), accessibility |
| **B. Reorder with a promotion** | a returning shopper signs in, rebuilds a basket, applies a code, chooses delivery or pickup | `FR-AUTH-*`, `FR-CART-*`, `FR-PROMO-*`, `FR-PRICE-*` | money, boundaries, state held on both client and server |
| **C. Pay and recover** | pay by card or wallet, survive a decline, cancel an order | `FR-PAY-*`, `FR-CHK-*`, `FR-ORDER-*` | iframe, pop-up, dialogs, state transitions |
| **D. Your own site** | a small public or personal e-commerce site you are allowed to test | the ones you write | applying everything to something you did not build. Agree it first: do not test a site you have no permission to test |

Scopes A to C use ForkMart, so the application behaves the same for everyone and you can switch defects on. Scope D is harder and needs more of Part 1 (requirements from scratch).

> **The suite already tests these areas.** Do **not** copy the tests in `tests/`. Build your own from the requirements, then compare. Where your tests and the course's differ, find out why: sometimes you caught something; sometimes you missed it.

## 2. Part 1: Strategy and plan (Modules 01 to 03)

**Deliverables** (in a `capstone/` folder you create, as Markdown):

1. `capstone/risk-assessment.md`: a table of at least **10 risks** for your scope, each with *likelihood*, *impact*, a score, and the **layer** (unit, API, UI, manual) where you will test it. Say what you chose **not** to test and why.
2. `capstone/test-plan.md`: one to two pages, using [`manual-testing/test-plan.md`](../../manual-testing/test-plan.md) as a model: scope, out of scope, approach by layer, environments, entry and exit criteria, the schedule, and the risks to the plan itself.
3. `capstone/traceability.md`: a table mapping each requirement id in your scope to the test cases and automated tests that will check it. (You will complete it in Part 3.)

**Check:** a colleague who has not read the course can say, after reading the plan, what you will test, what you will not, and when you will be finished.

## 3. Part 2: Manual testing and bug reports (Modules 01 to 03)

**Deliverables:**

1. `capstone/test-cases.md`: at least **12 test cases**, built with the techniques of Module 02 (equivalence classes, boundaries, a decision table for any rule with two or more conditions). Each has an id, the requirement it covers, steps, data and expected result.
2. **Two exploratory sessions** of 45 minutes each, with charters (see [`manual-testing/exploratory-charters.md`](../../manual-testing/exploratory-charters.md)), and notes: what you tried, what you saw, what surprised you, questions.
3. **At least three bug reports** in the format of [`manual-testing/bug-report-template.md`](../../manual-testing/bug-report-template.md). Get real defects by asking a friend to start the store with a defect you have not read about
   (`FORKMART_BUGS=<name>`: see [`docs/store-reference.md`](../../docs/store-reference.md#7-seeded-defects)), then find it by exploration and report it **without** reading the defect list. If you work alone, pick a random name by shuffling the list with your eyes shut, and avoid reading `store/` while you test.

**Check:** a developer can reproduce each bug from your report alone, in under two minutes, on a fresh start.

## 4. Part 3: Automation (Modules 04 to 21)

**Deliverables**, in `tests/capstone/`:

1. **At least 15 automated tests** across **at least three layers**: unit (the pricing or validation rules in `store/domain.py`), API (`framework/api`), and UI (the page objects).
2. **At least one new page object or component** for something the framework does not yet model, with docstrings, following [`framework/pages/support_pages.py`](../../framework/pages/support_pages.py) as the style guide.
3. Uses of at least **four** of these, each justified in a comment: parametrisation, a custom fixture, a network mock (Module 18), an accessibility check (Module 19), a seeded API setup (Module 11), `storage_state` (Module 15), emulation of a device or locale.
4. Every test file begins with a docstring that includes the line `Lesson: course/08-capstone/24-capstone-project.md` (the repository's health tests require it), and every requirement id you quote must exist in the specification.

**Quality rules** (these are what the marks in Section 6 look for):

* **Independent:** each test creates its data (`new_shopper()`) and can run alone, in any order, in parallel (`-n 4`).
* **No `sleep`:** the health test fails if there is one. Wait for a *condition* (Module 09).
* **Assert the outcome, not the implementation:** what a shopper sees or what the API promises.
* **One reason to fail:** a test whose name has "and" in it usually has two.
* **Readable:** a stranger can tell from the test's name and body what is being protected.
* **Layered:** if a rule can be tested without a browser, it is; the browser carries only what needs one.

**Check:**

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Your tests pass, in parallel | `pytest tests/capstone -n 4` | `pytest tests\capstone -n 4` |
| They pass ten times in a row | `for i in $(seq 1 10); do pytest tests/capstone -q -n 4 \|\| break; done` | `1..10 \| ForEach-Object { pytest tests\capstone -q -n 4 }` |
| Style and imports are clean | `ruff check tests/capstone && ruff format --check tests/capstone` | the same |
| The repository's health tests still pass | `pytest tests/m20_reliability/test_suite_health.py` | `pytest tests\m20_reliability\test_suite_health.py` |

Finish `capstone/traceability.md` now. Any requirement with no test, or no test case, needs a sentence saying why.

## 5. Part 4: Does it have teeth? (Module 20)

Prove your suite notices bugs, in two steps.

**Step 1: run the existing defects.** `python scripts/defect_matrix.py --full` shows which of the eight seeded defects your **whole repository's** tests catch. That tests the course's suite, not yours. To measure *your* tests, run the matrix against your folder:

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Your tests only | `python scripts/defect_matrix.py --full -- tests/capstone -n 4` | `python scripts\defect_matrix.py --full -- tests\capstone -n 4` |

Record for each defect: caught or missed, and by how many of your tests. Explain each miss: is it a gap in your suite, or outside your scope?

**Step 2: seed a ninth defect of your own.** This is the strongest evidence you can give that you understand a defect, a detector and a suite. The four touch points:

1. `store/bugs.py`: add a name and a one-line symptom to `SEEDED_DEFECTS`.
2. The code where the defect belongs: wrap the faulty behaviour in `if bugs.is_on("<name>"):` and mark it with a `SEEDED DEFECT` comment.
3. `tests/m20_reliability/test_seeded_defects.py`: add a `check_...` function and an entry in `DETECTORS`. The three proofs (healthy passes, defect caught, others unaffected) then run for it automatically, and `test_every_seeded_defect_has_a_detector` fails until you do this.
4. Your own tests: add (or point to) the test that catches it, and run the matrix for that one defect.

A dry run of this procedure on a scratch copy of the repository, with a defect "collecting from a store is charged the standard delivery fee" (the shipping line in `store/domain.py`), worked as described: the seeded-defect tests passed, and
`python scripts/defect_matrix.py pickup-fee` reported it **caught**, by 67 failing tests in the fast tier, because pricing for pickup is checked in many places. Choose something **subtler** so that your test has to do the work.
Do not commit the experiment to the course's own `store/` unless you are extending the course: work on your fork.

**Deliverable:** `capstone/teeth.md`: the table from Step 1, and a description of the ninth defect: what it breaks, where, which test caught it, and what a *weaker* test would have missed.

## 6. Part 5: Pipeline and publication (Modules 22, 23)

1. Publish your work to your own repository ([`docs/publishing-to-github.md`](../../docs/publishing-to-github.md)): nothing is published until you decide to publish it.
2. Make the pipeline green. If a job fails, use Section 6 of Module 22 to find out why; do not delete the job.
3. Add the CI badge to your `README.md`.
4. Add a **second** job or step that your scope needs (a different browser, a nightly schedule, a `-m smoke` job, an uploaded report) and explain why.

**Check:** the pull request that adds `tests/capstone/` shows green checks, and a downloaded artifact contains the report.

## 7. Part 6: The report

`capstone/report.md`, at most **two pages**, for the product owner:

1. **What was tested**, and what the evidence is (counts, links to the plan and the cases).
2. **What was found** (the bug reports, ranked by severity).
3. **What the suite protects**, with the defect-matrix result as evidence.
4. **What it does not protect**: browsers not run, layers not covered, baselines not committed, anything you skipped. *An honest list here is worth more than a long list of tests.*
5. **Your recommendation**: ship, ship with known risks (which), or do not ship. Give your reasons in terms of risk.

## 8. Rubric

| Area | What earns the marks | Points |
|---|---|---:|
| **Strategy and plan** | Risks are specific and scored; layers chosen with reasons; out-of-scope is explicit; the plan is readable in ten minutes | 15 |
| **Manual testing** | Cases use real techniques and cover boundaries; exploratory notes are concrete; bug reports are reproducible and well-prioritised | 15 |
| **Automation design** | Layers used sensibly; page objects and fixtures follow the framework's style; no duplication of the course's tests; four techniques used with justification | 20 |
| **Test quality** | Independent, parallel-safe, no sleeps, strong assertions, ten consecutive green runs, lint clean | 15 |
| **Effectiveness** | Defect matrix recorded and explained; a well-chosen ninth defect with detector; a weak-versus-strong test comparison | 15 |
| **Pipeline and publication** | Green pipeline; badge; a justified extra job; no secrets or generated files committed | 10 |
| **Report and honesty** | Clear, brief, states what is *not* covered; the recommendation follows from the evidence | 10 |
| **Total** | | **100** |

**Grade bands** (for self-assessment): 90 or more: you could be hired on this; 75 to 89: solid, with identifiable gaps; 60 to 74: you know the tools but not yet the judgement; under 60: redo Part 3 with the quality rules in front of you.

**Penalties** (any one of these costs at least 10 points): a test with `sleep`; a hard-coded email or order id; a test that passes when its target feature is deleted; claiming something in the report you did not run.

## 9. Common mistakes in capstones

* **Writing tests before the plan**, then discovering you tested the easy things.
* **Counting tests** instead of **covering risks**.
* **Everything through the browser** because it feels like "real" testing.
* **Copying the course's tests** instead of designing yours.
* **Never seeing a test fail.** Break the code on purpose for every test, at least once.
* **A report that sounds sure.** "All 40 tests pass" is not a recommendation.
* **Leaving the pipeline red** and explaining it in the report.
* **Committing `.env`, `test-results/` or a saved login** to your public repository.

## 10. Where to go next

* **Make it your own**: replace ForkMart with a real project at work; start with Part 1.
* **Contribute back**: [`CONTRIBUTING.md`](../../CONTRIBUTING.md) explains how to propose a lesson fix, a new seeded defect or a new exercise.
* **Go deeper**: contract testing, performance testing, security testing, a mutation-testing tool on the Python code, a visual-testing service, test data management at scale. Each is a book of its own; the habits you practised here (small, independent, honest, measured) carry over.
* **Read** the [official-documentation index](../appendix/c-official-documentation.md) and keep it nearby.

## Key takeaways

* A plan states what you will *not* do as clearly as what you will.
* Layers, independence and readable names matter more than the number of tests.
* A suite you have not seen fail is a suite you have not tested.
* The most valuable sentence in any test report is the one that says what the tests do **not** cover.

## Next

You have reached the end of the course. Return to the [syllabus](../SYLLABUS.md) to check what you have covered, or the [command cheat sheet](../appendix/a-command-cheat-sheet.md) when you need a command fast.
