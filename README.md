<!-- forkable-card:start (added by apply_cards.py; re-run it to update) -->
![E-Commerce QA with Playwright: learn QA and test automation on a bundled online shop with eight seeded bugs, using Python, Playwright and pytest](docs/assets/forkable-card.png)
<!-- forkable-card:end -->

# Forkable-Playwright-Python-ECommerce-Automation-Testing

[![CI](https://github.com/suryakulshreshtha/Forkable-Playwright-Python-ECommerce-Automation-Testing/actions/workflows/ci.yml/badge.svg)](https://github.com/suryakulshreshtha/Forkable-Playwright-Python-ECommerce-Automation-Testing/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/github/license/suryakulshreshtha/Forkable-Playwright-Python-ECommerce-Automation-Testing)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![Playwright](https://img.shields.io/badge/tested%20with-Playwright-45ba4b)

**A free, self-contained course that teaches QA and test automation by testing a real (demo) online shop with Python, Playwright and pytest.**
Fork it, run it, break it, fix it. Everything you need (the shop, the tests, the explanations, the commands for macOS, Linux and Windows) is in this repository.

> The badge and clone links point at `suryakulshreshtha`, the account that hosts this repository. If you fork it, replace that name with yours in the badge lines ([`docs/publishing-to-github.md`](docs/publishing-to-github.md)). The CI badge stays grey until the workflow has run once.

## What you get

* **ForkMart**, a small Flask online shop that runs on your machine: catalogue, search, cart, promotion codes, accounts, checkout, payments, orders, and a JSON API. It also has **eight seeded defects** you can switch on to find out whether your tests notice them.
* **24 modules** that go from *what is a test?* to a CI pipeline, each with objectives, explanation, runnable code, exercises, a self-check with answers, common mistakes and links to the official documentation.
* **A real test suite**: 896 tests (498 unit, 90 API, 308 browser) in `tests/`, written to be read.
* **Manual testing** material (test plan, test cases, checklists, exploratory charters, a bug-report template) next to the automation.
* **A framework** (`framework/`): fixtures, page objects, components, an API client and data factories.
* **CI** for GitHub Actions and an optional Dockerfile.

## Who it is for

Manual testers moving into automation, developers who want to test properly, students, and anyone building the "SDET" skill set. You need no programming or testing background; Setup 1 lists what you need.

## Quick start

You need Python 3.11 or newer and git ([Setup 2](course/00-setup/02-install-the-toolchain.md) walks through installing them). Then, in a terminal:

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| 1. Get the code | `git clone https://github.com/suryakulshreshtha/Forkable-Playwright-Python-ECommerce-Automation-Testing.git` | the same |
| 2. Enter the folder | `cd Forkable-Playwright-Python-ECommerce-Automation-Testing` | the same |
| 3. Create a virtual environment | `python3 -m venv .venv` | `python -m venv .venv` |
| 4. Activate it | `source .venv/bin/activate` | `.venv\Scripts\Activate.ps1` |
| 5. Install the packages | `python -m pip install -r requirements.txt` | the same |
| 6. Install the browsers | `python -m playwright install` | the same |
| 7. Check the setup | `python scripts/check_environment.py` | `python scripts\check_environment.py` |
| 8. Run the quick checks | `pytest -m smoke` | the same |

Step 1 works once your copy is published; until then, use the folder you already have. Problems? [Setup 5: Troubleshooting](course/00-setup/05-troubleshooting.md). Every command, side by side, is in the [command cheat sheet](course/appendix/a-command-cheat-sheet.md).

The tests start the shop themselves. To look at it in your own browser: `python -m store`, then open <http://127.0.0.1:5055>.

## The course

Start with the [syllabus](course/SYLLABUS.md), then work through the modules in order.

**Start here**

* [Syllabus](course/SYLLABUS.md)

**Setup**

* [Setup 1: Prerequisites and how the course works](course/00-setup/01-prerequisites.md)
* [Setup 2: Install the toolchain](course/00-setup/02-install-the-toolchain.md)
* [Setup 3: Project and environment setup](course/00-setup/03-project-and-environment-setup.md)
* [Setup 4: Editor and Git basics](course/00-setup/04-editor-and-git-basics.md)
* [Setup 5: Troubleshooting](course/00-setup/05-troubleshooting.md)

**Part 1: Testing foundations**

* [Module 01: Software testing fundamentals](course/01-testing-foundations/01-software-testing-fundamentals.md)
* [Module 02: Test design techniques](course/01-testing-foundations/02-test-design-techniques.md)
* [Module 03: Test documentation and bug reporting](course/01-testing-foundations/03-test-documentation-and-bug-reporting.md)

**Part 2: Python and pytest**

* [Module 04: Python essentials for testers](course/02-python-and-pytest/04-python-essentials-for-testers.md)
* [Module 05: pytest fundamentals](course/02-python-and-pytest/05-pytest-fundamentals.md)
* [Module 06: Fixtures, parametrize and markers](course/02-python-and-pytest/06-fixtures-parametrize-markers.md)

**Part 3: Playwright core**

* [Module 07: Playwright architecture and your first test](course/03-playwright-core/07-playwright-architecture-and-first-test.md)
* [Module 08: Locators](course/03-playwright-core/08-locators.md)
* [Module 09: Actions, auto-waiting and assertions](course/03-playwright-core/09-actions-auto-waiting-assertions.md)
* [Module 10: Debugging, codegen and the Trace Viewer](course/03-playwright-core/10-debugging-codegen-trace-viewer.md)

**Part 4: Framework design**

* [Module 11: Framework architecture](course/04-framework-design/11-framework-architecture.md)
* [Module 12: The Page Object Model](course/04-framework-design/12-page-object-model.md)

**Part 5: E-commerce flows**

* [Module 13: Catalogue, search, filter and sort](course/05-ecommerce-flows/13-catalogue-search-filter-sort.md)
* [Module 14: Cart and promotions](course/05-ecommerce-flows/14-cart-and-promotions.md)
* [Module 15: Authentication and sessions](course/05-ecommerce-flows/15-authentication-and-sessions.md)
* [Module 16: API testing](course/05-ecommerce-flows/16-api-testing.md)
* [Module 17: Checkout, payments and orders](course/05-ecommerce-flows/17-checkout-payments-orders.md)

**Part 6: Advanced Playwright, reliability and speed**

* [Module 18: Network mocking and emulation](course/06-advanced-playwright/18-network-mocking-and-emulation.md)
* [Module 19: Visual and accessibility testing](course/06-advanced-playwright/19-visual-and-accessibility-testing.md)
* [Module 20: Flaky tests and test effectiveness](course/06-advanced-playwright/20-flaky-tests-and-test-effectiveness.md)
* [Module 21: Parallel runs, retries, reports and cross-browser](course/06-advanced-playwright/21-parallel-retries-reports-cross-browser.md)

**Part 7: CI/CD**

* [Module 22: A GitHub Actions pipeline](course/07-ci-cd/22-github-actions-pipeline.md)
* [Module 23 (optional): Containers with Docker](course/07-ci-cd/23-docker-and-containers.md)

**Part 8: Capstone**

* [Module 24: Capstone project](course/08-capstone/24-capstone-project.md)

**Appendices**

* [Appendix A: Command cheat sheet](course/appendix/a-command-cheat-sheet.md)
* [Appendix B: Glossary](course/appendix/b-glossary.md)
* [Appendix C: Official documentation](course/appendix/c-official-documentation.md)

## Repository map

| Path | What it holds |
|---|---|
| `course/` | the lessons above |
| `store/` | ForkMart, the application under test (Flask), with its seeded defects |
| `framework/` | the reusable automation code: pages, components, API client, data, utilities |
| `tests/` | the test suite, one folder per module (`m07_...`, `m13_...`) |
| `exercises/` | broken tests to fix, and solutions |
| `manual-testing/` | test plan, test cases, checklists, charters, bug-report template |
| `docs/` | the shop's requirements and reference, and the publishing guide |
| `scripts/` | environment check, the defect matrix, a first script |
| `.github/` | the CI workflow, Dependabot settings, pull-request template |
| `conftest.py`, `pyproject.toml`, `requirements.txt` | pytest fixtures, tool settings, pinned packages |

## What was verified, and what was not

* The suite, linting, the defect matrix and the workflow file's syntax were run on Linux with Python 3.13, system Chrome and the pinned package versions in `requirements.txt`.
* **Not run:** Firefox and WebKit, macOS and Windows, a real GitHub Actions run, and the Docker image. The lessons that cover them say so where it matters.

## Contributing

Corrections are welcome: [CONTRIBUTING.md](CONTRIBUTING.md).

## About, topics and bio

Ready-to-paste About text, topics (hashtags), a short bio and badge lines are in [`docs/publishing-to-github.md`](docs/publishing-to-github.md).

## Credit and licence

Created by **Anti Errorist**. Released under the [MIT licence](LICENSE): use it, teach with it, adapt it, keep the copyright notice.
