# Module 22: A GitHub Actions pipeline

> **Part 7: CI/CD** · about 4 hours
> **Code:** [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), [`.github/dependabot.yml`](../../.github/dependabot.yml), [`.github/pull_request_template.md`](../../.github/pull_request_template.md)

Until now, "the tests pass" has meant *they passed on my machine*. A pipeline makes it mean *they passed on a clean
machine, for everyone, on every change*, and puts that fact next to the change where reviewers see it. This module
builds that pipeline for this repository and explains every line.

**What was and was not checked.** The workflow file was validated with `actionlint`, and every command in it was run
locally (Section 5). It has **not** been run on GitHub's servers, because that needs the repository to be published. Your first run is the
real test: Section 9 says what to look at.

## Learning objectives

After this module you can:

1. Explain continuous integration, continuous delivery and continuous deployment, and where tests sit in each.
2. Read and write a GitHub Actions workflow: events, jobs, steps, runners, actions, matrices, artifacts.
3. Design a pipeline in **tiers** (cheap checks first, expensive ones later) and justify the order.
4. Keep a pipeline secure: least-privilege permissions, no secrets in logs, pinned and updated dependencies.
5. Validate a workflow before pushing it, and read a failed run.
6. Reproduce every pipeline step on your own machine.

---

## 1. CI, CD and where tests fit

| Term | Meaning | Test's job |
|---|---|---|
| **Continuous integration (CI)** | every change is merged into the shared branch often, and each merge is built and tested automatically | the **gate**: a red build means "do not merge" |
| **Continuous delivery** | every change that passes is *ready* to release at the push of a button | proves the change is releasable |
| **Continuous deployment** | every change that passes is released automatically | the *only* human review left is the tests, so they must be trusted |

The more automatic the release, the more you depend on the suite being **reliable** (Module 20) and **effective**
(Module 20, Part B). A flaky suite in a continuous-deployment pipeline either blocks releases for nothing or learns to be ignored.

This repository is a course, not a product, so its pipeline stops at CI: it *tests*, it does not *deploy*.

## 2. GitHub Actions in one page

| Word | What it is | In `ci.yml` |
|---|---|---|
| **Workflow** | one YAML file in `.github/workflows/` | `ci.yml` |
| **Event** | what starts it | `push`, `pull_request`, `schedule`, `workflow_dispatch` |
| **Job** | a group of steps on one machine; jobs run in parallel unless one `needs` another | `lint`, `fast`, `ui`, `portability`, `defect-matrix` |
| **Runner** | the machine a job runs on, fresh for every job | `ubuntu-latest`, `macos-latest`, `windows-latest` |
| **Step** | one command (`run:`) or one reusable action (`uses:`) | `ruff check .` |
| **Action** | a packaged, versioned step written by someone else | `actions/checkout@v7` |
| **Matrix** | the same job repeated for each value in a list | the `browser` and `os` lists |
| **Artifact** | files a job keeps after it ends, downloadable from the run page | the reports and `test-results/` |

Two properties shape everything that follows:

* **Every job starts on a blank machine.** Nothing from your laptop exists there, and nothing from another job either
  (except what you upload and download). This is the point: it exposes "works on my machine".
* **Jobs are independent processes.** To share a result between jobs you pass it explicitly (artifacts, outputs).

Official documentation: <https://docs.github.com/en/actions>

## 3. The pipeline, tier by tier

```text
 push / pull request                      nightly (and "Run workflow")
 ───────────────────                      ────────────────────────────
 lint ────┐                               the same, plus:
          ├─▶ ui (Chromium)               ui in Chromium, Firefox and WebKit
 fast ────┘                               portability: fast tier on macOS and Windows
                                          defect-matrix: every seeded defect must make a test fail
```

The order is about **cost and feedback**:

| Job | What it does | Typical cost | Why it comes where it does |
|---|---|---|---|
| `lint` | `ruff check .`, `ruff format --check .` | seconds | cheapest, catches typos and style before anything runs |
| `fast` | `pytest -m "unit or api" -n auto` | seconds (15 s locally) | no browser: most logic bugs surface here |
| `ui` | `pytest -m ui -n auto --browser ...` | a minute or two | needs the first two to be green (`needs: [lint, fast]`), so a broken import does not burn browser minutes |
| `portability` | the fast tier on macOS and Windows | minutes | the course teaches both; this proves the commands work on both. Nightly only |
| `defect-matrix` | `scripts/defect_matrix.py --full` | about 13 minutes on the course's machine | measures whether the suite *notices* bugs (Module 20). Nightly only |

### The workflow, section by section

**Triggers.**

```yaml
on:
  push:
    branches: [main]
  pull_request:
  schedule:
    - cron: "17 3 * * *"
  workflow_dispatch:
```

`push` to `main` and every `pull_request` are the gate. `schedule` is a cron expression in **UTC**: minute 17 of hour 3, every day.
An odd minute is deliberate, because many projects schedule on the hour and GitHub's queue is busiest then. `workflow_dispatch`
adds a *Run workflow* button, which is how you run the nightly jobs on demand.

**Permissions.**

```yaml
permissions:
  contents: read
```

The automatic token each run receives can do whatever the repository and organisation allow by default. This line reduces it to *reading
the code*. The workflow never pushes, comments or releases, so it should not be able to. **Least privilege** means that a compromised
step or a malicious pull request can do the least possible harm.

**Concurrency.**

```yaml
concurrency:
  group: ci-${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
```

If you push twice in a minute, the first run is cancelled: its answer is already out of date. The group name is per workflow *and* per branch, so
different branches do not cancel each other.

**Environment.**

```yaml
env:
  PYTHON_VERSION: "3.13"
```

One place to change the version. The course was verified with Python 3.13; `pyproject.toml` says `>=3.11`, which means 3.11 and 3.12 are *intended* to work but
**have not been run**. Add them to a matrix if you need them, and read the first run's output.

**Checkout and Python.**

```yaml
- uses: actions/checkout@v7
- uses: actions/setup-python@v7
  with:
    python-version: ${{ env.PYTHON_VERSION }}
    cache: pip
```

A blank runner has no copy of your code; `checkout` fetches it. `setup-python` installs the interpreter, and `cache: pip` saves downloaded packages
between runs (keyed on `requirements.txt`, so changing a pin refreshes it). The two actions' major versions (`@v7`) are those I found current when this was
written, by reading mirrors of their documentation and dependency-update pull requests, since GitHub's own pages were not reachable
from where the course was built. **Check the Marketplace pages for the current major versions before you publish.** Dependabot (Section 7) will propose
updates afterwards.

**Installing the browser.**

```yaml
- run: python -m playwright install --with-deps ${{ matrix.browser }}
```

`playwright install` downloads the browser; `--with-deps` also installs the operating-system libraries it needs (fonts, graphics libraries), which a blank
Linux runner lacks. Playwright's own CI documentation advises *against* caching the browser binaries, because restoring the cache takes about as long as
downloading them, and system libraries cannot be cached anyway, so this workflow does not.

**The matrix.**

```yaml
strategy:
  fail-fast: false
  matrix:
    browser: ${{ github.event_name == 'schedule' && fromJSON('["chromium", "firefox", "webkit"]') || fromJSON('["chromium"]') }}
```

An expression picks the list: three browsers on the nightly run, one otherwise. `fail-fast: false` matters: by default the first failing
combination cancels the others, and you would never learn that *only WebKit* is broken.

**Running the tests.**

```yaml
run: >
  pytest -m ui -n auto
  --browser ${{ matrix.browser }}
  --reruns 1 --only-rerun TimeoutError -rR
  --junitxml=report-${{ matrix.browser }}.xml
  --html=report-${{ matrix.browser }}.html --self-contained-html
```

This is Module 21 applied: parallel workers, **one** retry **only** for timeouts, every retry listed, a machine-readable report and a human-readable one.
(`>` is YAML's "folded" style: the lines are joined into one command.)

**Keeping the evidence.**

```yaml
- uses: actions/upload-artifact@v7
  if: ${{ !cancelled() }}
  with:
    name: ui-${{ matrix.browser }}
    path: |
      report-${{ matrix.browser }}.xml
      report-${{ matrix.browser }}.html
      test-results/
    if-no-files-found: ignore
    retention-days: 14
```

A failing step normally stops the job, so the upload step would never run, and the evidence (traces, screenshots, reports) would be lost exactly when you need it. `if: ${{ !cancelled() }}` means
"run this even if an earlier step failed, unless the run was cancelled". `retention-days` limits how long the files are kept.
Download the artifact from the run page, unzip it, and open a failed test's trace with `playwright show-trace` (Module 10).

## 4. Secrets, tokens and what can go wrong

> The statements about GitHub's behaviour in this section (log masking, secrets and fork pull requests, `pull_request_target`)
> are GitHub's documented behaviour as I know it; I could not open GitHub's pages from where this course was built.
> Read the security guidance in the Actions documentation before you rely on them.

This pipeline needs **no secrets**: the store runs inside the test process and no external service is called. That is a feature. Every secret is a thing to leak, rotate and explain.
When you do need one (a staging login, an API key):

| Rule | Why |
|---|---|
| Store it as a **repository secret** (Settings → Secrets and variables → Actions) and read it as `${{ secrets.NAME }}` | never in the YAML, `.env` or the code |
| Pass it to **one step** through `env:`, not to the whole job | fewer places it can be printed |
| Never `echo` it, and never run `env` or `set -x` in a step that has it | GitHub masks exact matches in logs, but a transformed value (base64, split in two) is not masked |
| Do not give secrets to pull requests from forks | GitHub does not, by default, for `pull_request`; do **not** work around this with `pull_request_target` unless you understand why it is dangerous: it runs with secrets in the context of the *base* repository, so running the contributor's code there hands them your secrets |
| Keep **saved login state** out of git | Module 15's `storage_state` file holds live session cookies. The course writes it to a temporary folder; if you save one inside the repository, `.gitignore` already excludes `playwright/.auth/` for that purpose |
| Keep `permissions:` minimal | as above |

**Pinning actions.** `actions/checkout@v7` follows a *tag*, which its owner can move. The strictest practice is to pin to a full commit
SHA (`@<40 hex characters>`) and let Dependabot update it. For first-party actions from `actions/` the major-version tag is a common compromise; for third-party actions, pin the SHA.

**Dependabot.** [`.github/dependabot.yml`](../../.github/dependabot.yml) asks for weekly pull requests when the actions or the pinned Python packages have newer
versions. For a test suite this is worth having for a specific reason: pins keep the suite **reproducible** (Module 21 shows a real surprise that depends on exact versions), and Dependabot
turns "upgrade" into a reviewed, tested pull request, instead of a silent drift. (This file has not been validated by GitHub yet; its first
weekly run will tell you.)

## 5. Validate and reproduce before you push

A pipeline you can only debug by pushing is slow to debug. Two habits fix that.

**1. Lint the workflow.** [`actionlint`](https://github.com/rhysd/actionlint) checks workflow files for mistakes GitHub would report only at run time.
It was run on `ci.yml` and reported nothing. To see that the check has teeth, I made a copy with a missing `@ref` on an action and a misspelt job name in
`needs:`; it reported both: *"specifying action 'actions/checkout' in invalid format because ref is missing"* and *"job 'ui' needs job 'fats' which does not exist"*.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Install | `python -m pip install actionlint-py` | `python -m pip install actionlint-py` |
| Run | `actionlint .github/workflows/ci.yml` | `actionlint .github\workflows\ci.yml` |

(Give the file name: with no argument `actionlint` looks for a git repository, and your folder only becomes one in
[`docs/publishing-to-github.md`](../../docs/publishing-to-github.md).)

**2. Run each step yourself.** Everything the workflow runs is an ordinary command:

| Job | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| `lint` | `ruff check . && ruff format --check .` | `ruff check .; ruff format --check .` |
| `fast` | `pytest -m "unit or api" -n auto -rR --junitxml=report-fast.xml` | the same |
| `ui` | `pytest -m ui -n auto --browser chromium --reruns 1 --only-rerun TimeoutError -rR --html=report-chromium.html --self-contained-html` | the same |
| `defect-matrix` | `python scripts/defect_matrix.py --full -- -n auto` | `python scripts\defect_matrix.py --full -- -n auto` |

These were run while writing this module. Results, on the course's verification machine (system Chrome in place of the downloaded Chromium, so `--browser-channel chrome` was added):

* `ruff check .` and `ruff format --check .`: clean.
* The `fast` command ran in about 15 seconds. When this module was written the course was unfinished, and it reported two failures, both from the
  repository-health tests of Module 20 (they fail until every lesson and the `README.md` exist). That is the check doing its job: **a pipeline also protects the documentation.**
* The `ui` flags (`--reruns 1 --only-rerun TimeoutError -rR --junitxml --html --self-contained-html`) were accepted, and the Module 07 tests passed (9 of 9), producing both report files.

The first run of this pipeline on GitHub may still show differences (a blank machine, a different CPU count, the downloaded Chromium instead of Chrome).
Those differences are the reason CI exists.

## 6. Reading a failed run

1. **Open the run** (the Actions tab, or the red cross next to a commit or pull request). Find the failed **job**, then the failed **step**.
2. **Read the last 30 lines of that step.** Expand the earlier lines only if you need them.
3. **Is it the code, the test or the environment?** Run the same command locally. If it passes locally, suspect: a missing dependency, the OS, the clock or time zone (this suite pins `UTC`), CPU speed (flakiness: Module 20),
   a visual baseline (below).
4. **Download the artifact** (`ui-chromium`) and open the trace of the failed test (Module 10).
5. **`-rR` lists retried tests.** A green run with a `RERUN` line contains a flaky test: open a ticket (Module 21).
6. **Re-run only the failed jobs** from the run page once you believe the failure was transient. If you need to do this more than rarely, you have a flaky test, not a flaky pipeline.

**A limit you should know about: visual tests in CI.** Visual baselines are not committed (they are platform-specific, Module 19), so on a fresh CI machine
the visual tests **create** their baselines and pass. They would catch a *change within one run*, such as a test that alters the page, but not a regression between commits.
To get real visual regression protection, generate the baselines in CI once, commit them, and compare from then on. Until then, treat the three `visual` tests as smoke checks.

## 7. Making the pipeline part of the workflow

* **Require it.** In the repository's *Settings → Branches* you can require the `lint`, `fast` and `ui` jobs to pass before merging. An optional check is a suggestion; a required one is a gate.
* **Show it.** The status badge for the README is:

  ```text
  ![CI](https://github.com/suryakulshreshtha/Forkable-Playwright-Python-ECommerce-Automation-Testing/actions/workflows/ci.yml/badge.svg)
  ```

  The course repository's own badge uses `suryakulshreshtha`; in your fork, use your account name ([`docs/publishing-to-github.md`](../../docs/publishing-to-github.md)).
* **Keep it fast.** A pull-request pipeline that takes 40 minutes gets bypassed. This one's PR path is `lint` and `fast` in parallel (seconds), then `ui` in one browser (the whole suite took about 90 seconds on four workers on the course's two-core machine).
  Move anything slow to the nightly run.
* **Treat red as stop.** When the main branch is red, fixing it comes before new work. A pipeline that is always red is the same as no pipeline.

## 8. Run it

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Validate the workflow | `actionlint .github/workflows/ci.yml` | `actionlint .github\workflows\ci.yml` |
| Everything the PR path runs | `ruff check . && ruff format --check . && pytest -n auto` | `ruff check .; ruff format --check .; pytest -n auto` |
| Just the fast tier | `pytest -m "unit or api" -n auto` | `pytest -m "unit or api" -n auto` |

## 9. After you publish: what to check on the first run

You cannot know in advance, so make the first run a checklist:

- [ ] All five jobs appear and the three PR jobs run; the nightly jobs show as skipped on a push.
- [ ] `lint` and `fast` are green. If `fast` fails, read the failing test names: they are the same ones you can run locally.
- [ ] `ui` installs the browser without error (`--with-deps` needs the runner to allow `apt`).
- [ ] The artifact `ui-chromium` exists and contains the HTML report.
- [ ] Click *Run workflow* to run the nightly jobs once. Expect to **investigate** the first Firefox, WebKit, macOS and Windows results (Module 21 explains why).
- [ ] Add the badge, and set the required checks.

## Exercises

1. **Break it on purpose.** Copy `ci.yml` to a scratch folder, introduce three different mistakes (a missing `@ref`, a job in `needs` that does not exist, an unknown key
   in `with:`), and run `actionlint` on the copy. Which does it find? Which does it not?
2. **Reproduce the pipeline locally.** Run the four commands of Section 5, in order, and fill in a table: command, time, result.
3. **Add Python 3.12.** Extend `fast` with a matrix of `python-version: ["3.12", "3.13"]`. Validate with `actionlint`. What must change in the step that uses `env.PYTHON_VERSION`?
4. **Add a path filter.** Make the `ui` job skip when only files under `course/` change. (Hint: `paths-ignore` under `pull_request`.) What is the risk of this, given that Module 20's health tests read the lessons?
5. **A secret, safely.** Design (on paper) how a staging password would reach a `ui` job: where it lives, which step sees it, what must never be logged.
6. **Read the schedule.** Write the `cron` for "weekdays at 06:30 UTC" and "every Sunday at 02:15 UTC". Explain why `0 * * * *` is a poor choice for a nightly job.
7. **Design for flakiness.** Decide, with reasons, whether this pipeline should use `--fail-on-flaky` on pull requests, and on the nightly run.
8. **Make the visual tests meaningful.** Write the steps (not code) to generate baselines in CI, commit them, and keep them current.

## Check your understanding

1. What is the difference between continuous delivery and continuous deployment?
2. Why does `ui` declare `needs: [lint, fast]`?
3. What does `permissions: contents: read` protect against?
4. Why does `upload-artifact` use `if: ${{ !cancelled() }}`?
5. Why is `fail-fast: false` set on the matrices?
6. Why is the nightly job's `cron` minute `17` and not `0`?
7. What can a pipeline protect that the tests themselves do not, in this repository?
8. Why do the visual tests pass on the first CI run, and what does that mean for their value?

<details>
<summary>Answers</summary>

1. Delivery: every passing change is *ready* to release at the push of a button. Deployment: every passing change is released automatically.
2. So that expensive browser jobs do not start (and use minutes) when the cheap checks already failed.
3. A compromised step or malicious pull request can only read the code; it cannot push, comment, or release with the workflow's token.
4. Without it, a failing step would stop the job before the upload, losing the traces and reports needed to diagnose it. `!cancelled()` still skips the upload when the run is cancelled.
5. So one failing browser or operating system does not cancel the others, and you see every result.
6. Many projects schedule on the hour, when GitHub's queue is busiest and runs can be delayed.
7. The documentation and repository structure: the Module 20 health tests fail if a lesson is missing, a link is broken, or a requirement has no test.
8. Baselines are not committed, so on a fresh machine each is created and compared with itself. They catch only changes within a single run; they are smoke checks until baselines are generated and committed from CI.
</details>

## Common mistakes

* **Pushing to debug the pipeline** instead of running the commands locally and linting the file.
* **Giving the workflow more permission than it needs.**
* **Putting a secret in the YAML, a log or a pull request from a fork.**
* **`pull_request_target` with code from the pull request.**
* **A moving target:** unpinned action versions or unpinned dependencies, so the pipeline changes while you are not looking.
* **Running everything on every push**, then bypassing the slow pipeline.
* **No artifact upload**, or an upload that is skipped when the job fails.
* **Retries that hide flakiness** (Modules 20 and 21).
* **Believing "green" without asking what ran.** A skipped job is not a passed job.

## Key takeaways

* A pipeline runs the same commands you run, on a blank machine, for everyone, on every change.
* Order jobs by cost: lint, fast tier, browsers, then nightly extras.
* Least privilege, no secrets where none are needed, pinned and updated dependencies.
* Validate the workflow with `actionlint` and reproduce each step locally before pushing.
* Always upload the evidence, especially when the run fails.
* Be explicit about what the pipeline has *not* been shown to do.

## Further reading

* GitHub Actions documentation: <https://docs.github.com/en/actions>
* Playwright for Python, continuous integration: <https://playwright.dev/python/docs/ci>
* actionlint: <https://github.com/rhysd/actionlint>
* pytest-playwright and Playwright CLI options: <https://playwright.dev/python/docs/test-runners>

## Next

[Module 23 (optional): Containers with Docker](23-docker-and-containers.md)
