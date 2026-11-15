# Syllabus

**Course title:** Testing an E-Commerce Site with Python and Playwright: from manual test design to a CI pipeline
**Format:** self-paced, hands-on, one repository · **Language:** Python · **Browser automation:** Playwright for Python
**Application under test:** ForkMart, a small but realistic online shop that ships *inside* this repository, so every learner tests the same thing

## Course description

You will learn to test an online shop the way a professional team does. The course begins with *what to test and why* (test design, requirements, risk),
teaches the Python and pytest you need, then builds up Playwright skills and a maintainable automation framework, applies them to the flows an e-commerce site cannot afford to
get wrong (catalogue, cart, promotions, sign-in, checkout, payment, orders), and finishes with the part most courses leave out: making a suite
**reliable**, **provably effective**, **fast**, and **automatic** in a CI pipeline.

Every lesson follows the same shape: learning objectives, a concept explained from first principles, code you run and change, a table of commands for macOS/Linux and Windows,
exercises, a self-check with answers, common mistakes, key takeaways and links to the official documentation. You never need to leave the repository to learn anything the course promises to teach.

## Learning outcomes

By the end you can:

| # | Outcome | Modules |
|--:|---|---|
| 1 | Derive test cases from requirements with equivalence partitioning, boundary analysis, decision tables and state models; write a test plan and bug reports | 01 to 03 |
| 2 | Write clear Python and pytest tests with fixtures, parametrisation and markers | 04 to 06 |
| 3 | Automate a real browser with Playwright: locators, actions, auto-waiting, web-first assertions; debug with the Inspector, codegen and the Trace Viewer | 07 to 10 |
| 4 | Design a layered test framework (fixtures, page objects, components, API client, data factories) that stays readable at hundreds of tests | 11, 12 |
| 5 | Test the flows that carry money and trust: catalogue, cart, promotions, authentication, API, checkout, payments, orders | 13 to 17 |
| 6 | Control the network and the environment: mock, delay and fail requests; emulate devices, locales and time | 18 |
| 7 | Test accessibility and appearance, and know where automation stops | 19 |
| 8 | Recognise and remove the causes of flaky tests, **measure** whether a suite detects defects, and enforce hygiene with tests about the repository | 20 |
| 9 | Run tests in parallel, with bounded visible retries, reports, and across browsers | 21 |
| 10 | Build and secure a CI pipeline in GitHub Actions, optionally in containers | 22, 23 |
| 11 | Plan, build, measure and honestly report on a complete test effort of your own | 24 |

## Prerequisites

None in programming or testing. You need a computer you can install software on (Windows, macOS or Linux), an internet connection for the setup, and the patience to read
error messages to the end. The [first setup lesson](00-setup/01-prerequisites.md) lists the exact requirements.

## Structure and time

Times are **estimates**, written by the author from the amount of reading, running and exercise work in each lesson. They were not measured with learners; adjust after your first
two modules.

| Part | Lesson | Time |
|---|---|---:|
| **0. Setup** | [Setup 1: Prerequisites and how the course works](00-setup/01-prerequisites.md) | 20 min |
| | [Setup 2: Install the toolchain](00-setup/02-install-the-toolchain.md) | 30 min |
| | [Setup 3: Project and environment setup](00-setup/03-project-and-environment-setup.md) | 30 min |
| | [Setup 4: Editor and Git basics](00-setup/04-editor-and-git-basics.md) | 25 min |
| | [Setup 5: Troubleshooting](00-setup/05-troubleshooting.md) | reference |
| **1. Testing foundations** | [01 Software testing fundamentals](01-testing-foundations/01-software-testing-fundamentals.md) | 2.5 h |
| | [02 Test design techniques](01-testing-foundations/02-test-design-techniques.md) | 4 h |
| | [03 Test documentation and bug reporting](01-testing-foundations/03-test-documentation-and-bug-reporting.md) | 3 h |
| **2. Python and pytest** | [04 Python essentials for testers](02-python-and-pytest/04-python-essentials-for-testers.md) | 3 h |
| | [05 pytest fundamentals](02-python-and-pytest/05-pytest-fundamentals.md) | 3 h |
| | [06 Fixtures, parametrize and markers](02-python-and-pytest/06-fixtures-parametrize-markers.md) | 3 h |
| **3. Playwright core** | [07 Architecture and your first test](03-playwright-core/07-playwright-architecture-and-first-test.md) | 3 h |
| | [08 Locators](03-playwright-core/08-locators.md) | 3 h |
| | [09 Actions, auto-waiting and assertions](03-playwright-core/09-actions-auto-waiting-assertions.md) | 4 h |
| | [10 Debugging, codegen and the Trace Viewer](03-playwright-core/10-debugging-codegen-trace-viewer.md) | 3 h |
| **4. Framework design** | [11 Framework architecture](04-framework-design/11-framework-architecture.md) | 3 h |
| | [12 The Page Object Model](04-framework-design/12-page-object-model.md) | 3 h |
| **5. E-commerce flows** | [13 Catalogue, search, filter and sort](05-ecommerce-flows/13-catalogue-search-filter-sort.md) | 4 h |
| | [14 Cart and promotions](05-ecommerce-flows/14-cart-and-promotions.md) | 4 h |
| | [15 Authentication and sessions](05-ecommerce-flows/15-authentication-and-sessions.md) | 4 h |
| | [16 API testing](05-ecommerce-flows/16-api-testing.md) | 5 h |
| | [17 Checkout, payments and orders](05-ecommerce-flows/17-checkout-payments-orders.md) | 6 h |
| **6. Advanced Playwright** | [18 Network mocking and emulation](06-advanced-playwright/18-network-mocking-and-emulation.md) | 5 h |
| | [19 Visual and accessibility testing](06-advanced-playwright/19-visual-and-accessibility-testing.md) | 5 h |
| | [20 Flaky tests and test effectiveness](06-advanced-playwright/20-flaky-tests-and-test-effectiveness.md) | 5 h |
| | [21 Parallel runs, retries, reports and cross-browser](06-advanced-playwright/21-parallel-retries-reports-cross-browser.md) | 4 h |
| **7. CI/CD** | [22 A GitHub Actions pipeline](07-ci-cd/22-github-actions-pipeline.md) | 4 h |
| | [23 Containers with Docker](07-ci-cd/23-docker-and-containers.md) *(optional)* | 2 h |
| **8. Capstone** | [24 Capstone project](08-capstone/24-capstone-project.md) | 12 to 16 h |
| **Appendices** | [A Command cheat sheet](appendix/a-command-cheat-sheet.md) · [B Glossary](appendix/b-glossary.md) · [C Official documentation](appendix/c-official-documentation.md) | reference |

**Totals:** about 1.75 hours of setup, 83.5 hours for Parts 1 to 7 (without the optional Docker module), 12 to 16 hours for the capstone: roughly **100 hours** in all.

## Suggested pacing

| Plan | Pace | Duration | For whom |
|---|---|---|---|
| **Part-time** | 10 hours a week | about 10 weeks | working people |
| **Intensive** | 25 hours a week | about 4 weeks | a bootcamp or a sabbatical |
| **Semester course** | 3 hours of class and 4 hours of lab a week, with two modules in some weeks | 14 weeks | a university course |

A sensible week: **two** lessons, each read in one sitting and then *run*, plus the exercises. Do not read ahead without running: the learning is in the changing and rerunning.

### Fast tracks

| If you are... | Skim | Do carefully |
|---|---|---|
| **A tester who does not program** | nothing; start at Setup | Modules 04 to 06, then everything else in order |
| **A developer new to testing** | Module 04, much of 05 | Modules 01 to 03, 20 |
| **An automation engineer new to Playwright** | Modules 01 to 06 (do their exercises later) | 07 to 12, 18 to 22 |
| **A manager or product owner** | 07 to 12, 16 | 01 to 03, 20, 22, and the capstone report (Part 6 of Module 24) |

## How the repository maps to the lessons

```text
course/        the lessons (you are here)
tests/         the tests each lesson teaches, in folders m02 … m21; every file names its lesson
framework/     the reusable test framework built in Modules 11 and 12
store/         ForkMart, the application under test (read it, break it, fix it)
exercises/     broken tests to repair, with solutions
manual-testing/ the human side: plans, test cases, charters, checklists, bug-report template
docs/          the store's requirements and reference, and the publishing guide
scripts/       a first script, the environment checker, the defect matrix
```

Each lesson's header names the folder in `tests/` that goes with it, and each test file's docstring names its lesson, which a repository check enforces.

## Assessment

* **Formative:** the exercises and the "check your understanding" questions in every lesson (answers included).
* **Summative:** the [capstone](08-capstone/24-capstone-project.md), marked against a published rubric.
* **Automatic evidence:** the suite itself (`pytest`), the repository-health tests, the defect matrix, and the CI pipeline are all things you can run on your own work.

## What this course does not cover

Saying so is part of an honest syllabus. You will meet each of these in a real job, and the course does not teach them:

* **Performance, load and security testing** (they are mentioned and pointed at, not taught).
* **Native mobile apps.** Mobile *browsers* are emulated in Module 18; native apps need other tools.
* **Other languages and tools:** Playwright for JavaScript or TypeScript, Selenium, Cypress, and the BDD tools (Cucumber, behave).
* **Contract testing and test-management products.**
* **Firefox and WebKit results.** The lessons teach how to run them (Module 21), but the course's own results come from Chrome. See the honest notes in Modules 21 and 22.

## Official documentation

Collected, by topic, in [Appendix C](appendix/c-official-documentation.md).

## Course policies for your own repository

* **Honesty:** never report a result you did not run, never claim "tested in all browsers" when you ran one.
* **Attribution:** the work you publish is yours. Credit what you copy, and credit people who help.
* **Safety:** only test systems you own or have permission to test.
