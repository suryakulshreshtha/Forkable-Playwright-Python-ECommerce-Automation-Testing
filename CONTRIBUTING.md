# Contributing

Thank you for helping to improve the course. This is a teaching repository, so the most valuable contribution is a **correction**: a command that does not work, a number that is wrong, an explanation that misleads.

## The one rule

**Every command, number and claim in a lesson must have been checked.** Run the command and paste what really happened. If you could not check something (another operating system, another browser), say so in the lesson rather than guessing. The same applies to your pull request description.

## What is welcome

| Contribution | Notes |
|---|---|
| Fix a mistake in a lesson | Say what was wrong and how you checked the fix. |
| A command that works on macOS, Linux or Windows differently from what is shown | Add it to the two-column table; state the system and version you ran it on. |
| A clearer explanation or a better example | Keep to the lesson's structure (objectives, concept, code, exercises, self-check, common mistakes, takeaways, official links). |
| A new exercise or self-check question | Include the answer. |
| A new seeded defect | The four steps are in [the capstone, Part 4](course/08-capstone/24-capstone-project.md). |
| A new test | It must fail when it should: show that with a seeded defect or a deliberate edit. |

Please open an issue first for anything large (a new module, a change of structure).

## Set up

Follow [Setup 3](course/00-setup/03-project-and-environment-setup.md). The pinned versions are in `requirements.txt`; use them so that your results match everyone else's.

## Before you open a pull request

| Check | Command (macOS / Linux and Windows) |
|---|---|
| Lint and format | `ruff check .` then `ruff format --check .` |
| Fast tests | `pytest -m "unit or api" -n auto` |
| The tests near your change | `pytest path/to/tests` |
| The whole suite, including the repository health tests | `pytest -n 4` |
| Workflow file, if you changed it | `actionlint .github/workflows/ci.yml` (Windows: `actionlint .github\workflows\ci.yml`) |

The health tests in `tests/m20_reliability/test_suite_health.py` also check the course material: every lesson must be linked from `README.md` (by its path), every relative link must resolve, and every test file must point at an existing lesson. If you add a lesson, add it to the README's course list and the [syllabus](course/SYLLABUS.md).

## Style

* **Python:** formatted by `ruff format`; comments explain *why*, not *what*. No `time.sleep` in tests: use Playwright's auto-waiting and web-first assertions ([Module 09](course/03-playwright-core/09-actions-auto-waiting-assertions.md)); a test enforces this.
* **Markdown:** British or American spelling is fine, but be consistent within a lesson. Show commands for macOS/Linux and Windows side by side, in a table. Link official documentation rather than copying it.
* **Tests:** one idea per test; the name says what is promised; no test depends on another.

## Commits and pull requests

* Commit under **your own** identity. Describe what changed and why, in plain words.
* One topic per pull request, with the template filled in (`.github/pull_request_template.md`).
* Do not commit `.env`, virtual environments, reports, traces or screenshots; `.gitignore` already excludes them.

## Credit

The course was created by **Anti Errorist** and is released under the [MIT licence](LICENSE). By contributing you agree that your contribution is released under the same licence. Contributors are credited through the repository's history.
