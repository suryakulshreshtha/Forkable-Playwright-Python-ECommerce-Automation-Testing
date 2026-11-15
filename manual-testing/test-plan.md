# Test plan: ForkMart web store, release 1.0

> A test plan answers six questions before any testing starts: **what** is being tested, **what is
> not**, **how**, **by whom and when**, **what could go wrong**, and **how we will know we are
> done**. Keep it short enough that people read it. This one is complete and real: it describes how
> this repository tests ForkMart.

| | |
|---|---|
| Product | ForkMart web store 1.0 |
| Specification | [docs/store-requirements.md](../docs/store-requirements.md) |
| Document owner | QA lead |
| Status | Approved |

## 1. Objectives

1. Give the team evidence that a visitor can find a product, buy it and be charged the correct amount.
2. Find defects in the areas where a defect costs the most: pricing, payment, and order handling.
3. Leave behind an automated regression suite that re-checks all of the above on every code change in under five minutes.

## 2. Scope

### In scope

| Area | Requirements | Main risk |
|---|---|---|
| Catalogue: search, filter, sort, pagination | FR-CAT-01 to FR-CAT-07 | Shoppers cannot find products |
| Cart and promotion codes | FR-CART-01 to FR-CART-07, FR-PROMO-01 to FR-PROMO-05 | Wrong quantities or discounts |
| Pricing: delivery, tax, rounding | FR-PRICE-01 to FR-PRICE-08 | **Customers are charged the wrong amount** |
| Accounts and sessions | FR-AUTH-01 to FR-AUTH-08 | Account takeover, data exposure |
| Checkout and payments | FR-CHK-01 to FR-CHK-06, FR-PAY-01 to FR-PAY-07 | **Lost sales; payment taken without an order** |
| Orders: life cycle, cancellation, invoice | FR-ORDER-01 to FR-ORDER-07 | Overselling; one customer sees another's order |
| Support form, pickup points, newsletter | FR-SUP-01, FR-SUP-02, FR-STORE-01, FR-NEWS-01 | Low |
| Accessibility, responsive layout, localisation, resilience | NFR-A11Y-01, NFR-A11Y-02, NFR-RESP-01, NFR-I18N-01, NFR-SEC-01, NFR-REL-01, NFR-UX-01 | Legal exposure; excluded customers |

### Out of scope, and why

| Not tested | Reason |
|---|---|
| Load and performance | The store runs in memory on one machine; results would say nothing about production |
| Penetration testing | Needs a specialist. Basic security checks (output escaping, access control, open redirects) **are** in scope |
| Real payment providers | The provider is simulated. Integration with a real one would be tested against that provider's sandbox |
| Email delivery | No emails are sent |
| Browsers other than current Chromium, Firefox and WebKit | Agreed support policy |

Writing down what is out of scope matters as much as what is in. It turns "nobody thought about
performance" into "we decided not to test performance, and here is why".

## 3. Test approach

### 3.1 Levels: the test pyramid

| Level | What it checks | Tool | Share of tests | Typical speed |
|---|---|---|---:|---|
| Unit | Business rules in `store/domain.py`: every boundary, every rule combination | pytest | about 55% | under 1 ms each |
| API | The REST contract: status codes, error bodies, access control, state changes | pytest + Playwright `APIRequestContext` | about 15% | about 20 ms each |
| UI (end to end) | Real journeys in a real browser; what only a browser can show | pytest + Playwright | about 30% | about 0.5 s each |
| Exploratory | Whatever nobody thought to specify | A person, with charters | time-boxed | 60 to 90 minutes a session |

Rule of thumb used throughout: **test each rule at the lowest level that can prove it.** The
free-delivery threshold is proven by three unit tests. The UI then needs one test to show that the
page displays what the rule calculated, not three more.

### 3.2 Test types

| Type | How it is done here |
|---|---|
| Functional | All three automated levels, plus manual test cases for the main journeys |
| Regression | The whole automated suite, on every push and pull request |
| Smoke | Tests marked `smoke`: about ten checks that must pass before anything else is worth running |
| Cross-browser | The UI suite on Chromium, Firefox and WebKit in CI |
| Responsive | Selected journeys at 390 px wide and with a mobile device profile |
| Accessibility | axe-core scans of every page in both themes, keyboard-only journeys, plus a manual screen-reader pass each release |
| Visual | Screenshot comparison of stable components |
| Security (basic) | Access control on orders, session cookie flags, open redirect, output escaping |
| Resilience | Secondary services failing or slow, the browser offline |
| Localisation | Dates in three locales and time zones |

### 3.3 Test design techniques

Equivalence partitioning and boundary value analysis for every numeric rule; decision tables for
delivery, promotions and card authorisation; state-transition testing for the order life cycle;
exploratory testing guided by charters. See
[Module 02](../course/01-testing-foundations/02-test-design-techniques.md).

### 3.4 What gets automated

Automate a check when it is repeated every release, has a definite expected result, and is stable
enough that the test will not need rewriting next month. Keep it manual when it needs human
judgement (does this page *feel* trustworthy?), when it is a one-off, or while the feature is still
changing daily.

## 4. Test environment and data

| Item | Decision |
|---|---|
| Environment | Each test worker starts its own in-memory store on a free local port |
| Browsers | Playwright's bundled Chromium, Firefox and WebKit, version pinned in `requirements.txt` |
| Reference data | The seed catalogue, promotion codes and test cards in [docs/store-reference.md](../docs/store-reference.md#4-seed-data) |
| Created data | Every test creates its own shopper with a unique `@forkmart.test` address. No test depends on data left by another |
| Controlling state | Stock and order status are set through the test-hook endpoints |

## 5. Entry and exit criteria

**Testing starts when** the build installs, the store starts, and the smoke tests pass.

**Testing is complete when**

- every requirement in scope is covered by at least one automated test or executed manual test case;
- the automated suite passes on all three browser engines;
- no open defect of severity Critical or High remains; Medium and Low defects are triaged and accepted by the product owner;
- exploratory charters for the release have been run and their notes reviewed.

"All tests pass" is not, on its own, an exit criterion. A suite of zero tests passes too.

## 6. Risks

| Risk | Likelihood | Impact | Response |
|---|---|---|---|
| Pricing rules interact in ways nobody listed | Medium | High | Decision tables; invariant checks over every combination of promo, delivery and country |
| The suite passes but would not notice a real defect | Medium | High | Seeded-defect runs: each known defect must turn at least one test red |
| Flaky UI tests erode trust in the suite | Medium | High | No fixed sleeps; unique data per test; isolated store per worker; failures always traced |
| A browser-specific defect reaches users | Low | Medium | Cross-browser CI on every pull request |
| Accessibility regressions | Medium | Medium | Automated scans in CI; manual pass each release |

## 7. Deliverables

- This plan, the manual test cases, exploratory session notes and defect reports in this folder.
- The automated suite in `tests/` and the framework in `framework/`.
- For every CI run: an HTML report, a JUnit XML file, and a Playwright trace for each failed test.

## 8. Defect management

| Severity | Meaning | Example |
|---|---|---|
| Critical | Money or data is wrong, or nobody can buy | Tax calculated on the wrong amount |
| High | A main journey is blocked for some shoppers, with no workaround | Checkout fails for one country |
| Medium | A feature misbehaves but there is a workaround | Sort order wrong; the shopper can still find the product |
| Low | Cosmetic or minor inconvenience | Misaligned label |

**Severity** is how bad the effect is; the tester proposes it. **Priority** is how soon it should be
fixed; the product owner decides it. They differ more often than beginners expect: a spelling
mistake in the company name on the home page is low severity and high priority.
