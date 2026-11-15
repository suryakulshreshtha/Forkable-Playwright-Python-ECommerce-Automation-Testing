# Module 03: Test documentation and bug reporting

> **Part 1: Testing foundations** · about 3 hours
> **Working documents:** [`manual-testing/`](../../manual-testing/README.md) · **Specification:** [`docs/store-requirements.md`](../../docs/store-requirements.md)

## Learning objectives

After this module you can:

1. Review a requirement and find what is missing, ambiguous or untestable.
2. Write a test plan that fits on a few pages and answers the questions that matter.
3. Write a manual test case that two people would execute identically.
4. Run a time-boxed exploratory session from a charter and record it usefully.
5. Write a bug report that gets fixed without a single follow-up question.
6. Explain traceability, and read a requirements traceability matrix.
7. Decide, with reasons, whether a check should be automated.

---

## 1. How much documentation?

Enough that the work could continue if you were away for a month, and no more. Documentation has a
cost: every page must be kept true, and an out-of-date document is worse than none because people
trust it.

| Document | Answers | Typical lifetime |
|---|---|---|
| Requirements review notes | What does the specification not say? | Until the questions are answered |
| Test plan | What will we test, how, and when are we done? | One release |
| Test cases | Exactly how is this checked? | As long as the feature exists |
| Exploratory charters and session notes | What did we investigate, and what did we learn? | One sprint, then archived |
| Bug reports | What is wrong, and how do I see it? | Until verified fixed |
| Traceability | Is every requirement tested? | Continuous, ideally generated |

In an automated suite, **well-named tests are documentation**. The function
`test_express_delivery_is_charged_even_on_a_large_order` states a requirement, proves it, and can
never silently go out of date, because it fails the day it stops being true.

---

## 2. Reviewing requirements: the cheapest testing there is

Before anything is built, a tester reads the specification and asks questions. This is *static
testing*, and it finds the most expensive class of defect (building the wrong thing) at the lowest
possible cost.

### What makes a requirement testable

| Quality | Bad | Better |
|---|---|---|
| **Specific** | "Delivery should be cheap for big orders" | "Standard delivery is free when the amount is $50.00 or more" |
| **Measurable** | "Search should be fast" | "Search results appear within 1 second for a catalogue of 10,000 products" |
| **Unambiguous** | "Orders over $50 ship free" (is $50.00 itself "over"? before or after discount? which method?) | FR-PRICE-04 and FR-PRICE-05 answer all three |
| **Complete** | "A shopper can cancel an order" | "...from Confirmed or Packed only; cancelling returns the items to stock" |
| **Consistent** | Two rules that contradict each other | One rule, or an explicit priority |

### Questions to ask of every requirement

Take the draft requirement *"Customers can apply a promo code for a discount."* A tester asks:

1. **Boundaries:** is there a minimum spend? Exactly at the minimum, does it apply?
2. **Combinations:** can two codes be used together? A code and free delivery?
3. **Invalid input:** what happens with an unknown code, an expired one, an empty box?
4. **Format:** does upper or lower case matter? Leading spaces?
5. **State:** if the basket changes afterwards and no longer qualifies, what happens to the code?
6. **Order of calculation:** is the discount applied before or after tax? Before or after the free-delivery check?
7. **Messages:** what exactly is the shopper told in each case?
8. **Who:** guests as well as signed-in shoppers?

Now read FR-PROMO-01 to FR-PROMO-05 and FR-PRICE-02, FR-PRICE-04 and FR-PRICE-06 in the
specification. Every one of those eight questions is answered there, because somebody asked. On a
real project, the answers do not exist until you ask.

A classic checklist of question words helps: **Who, What, When, Where, Why, How, What if, What
else, and What if not?**

### Acceptance criteria in Given / When / Then

Agile teams often capture a requirement as a **user story** with **acceptance criteria** in a
structured form that is nearly a test already:

```text
Story: As a shopper, I want free delivery on larger orders, so that I am encouraged to buy more.

Scenario: Order reaches the threshold exactly
  Given my cart contains goods worth $50.00 after discounts
  And   I have chosen standard delivery
  When  I view the order summary
  Then  the delivery charge is $0.00

Scenario: Order is one cent short
  Given my cart contains goods worth $49.99 after discounts
  When  I view the order summary
  Then  the delivery charge is $4.99
  And   I am told "Spend $0.01 more for free standard delivery."
```

**Given** sets up the state, **When** is the one action under test, **Then** is the observable
outcome. It is the same Arrange / Act / Assert shape you will write in code from Module 05 onwards.

---

## 3. The test plan

A test plan is an agreement, written before testing starts, about **scope**, **approach**,
**resources**, **risks** and **what "done" means**. Its value is mostly in the thinking it forces
and in the surprises it prevents ("you never tested on mobile?" is a much better conversation
before the release than after).

Read [manual-testing/test-plan.md](../../manual-testing/test-plan.md) now. It is the real plan for
this repository. Its sections, and the question each answers:

| Section | Question |
|---|---|
| Objectives | Why are we testing? What decision will the results inform? |
| Scope: in and **out** | What will we test? What will we deliberately not test, and why? |
| Approach | Which levels, types and techniques? What is automated? |
| Environment and data | Where do tests run, with what data, and how is it controlled? |
| Entry and exit criteria | When can testing start? When is it finished? |
| Risks | What could go wrong with the product or the testing, and what will we do about it? |
| Deliverables | What will exist at the end? |
| Defect management | How are severity and priority defined? |

Two points beginners miss:

- **Out-of-scope is a decision, not an omission.** Writing "performance: not tested, because..."
  makes the risk visible to the people who own it.
- **"All tests pass" is not an exit criterion.** Zero tests also all pass. Exit criteria talk about
  *coverage of requirements and risks* and about *open defects*.

### Entry and exit criteria: definition of ready, definition of done

| | Meaning | Example |
|---|---|---|
| **Entry criteria** | Conditions before testing is worth starting | The build installs; the smoke tests pass |
| **Exit criteria** | Conditions for calling testing complete | Every in-scope requirement is covered; no open Critical or High defects |

---

## 4. Test cases

### Anatomy

Open [manual-testing/test-cases.md](../../manual-testing/test-cases.md) and look at **TC-SMOKE-01**.

| Part | Why it is there |
|---|---|
| **ID** | A stable handle. "TC-SMOKE-01 failed at step 8" is unambiguous |
| **Title** | The outcome being verified, readable in a list of 500 |
| **Requirements** | Traceability: which lines of the specification this proves |
| **Priority** | Which cases to run when there is only time for some |
| **Preconditions** | The starting state. Without it, results are not repeatable |
| **Test data** | Exact values. "A valid card" is not test data; `4242 4242 4242 4242` is |
| **Steps** | One action each, in order |
| **Expected result** per step | What a pass looks like, observable and specific |
| **Automated by** | Where the same check runs without a person |

### What good and bad look like

| Weak | Why it fails | Strong |
|---|---|---|
| "Check the cart works" | Cannot fail; two testers would do different things | "Set quantity to 11 and press Tab → 'You can buy at most 10 of this item per order.' is shown and the quantity returns to 10" |
| "Enter valid details" | Which details? Results differ by country | "Enter postcode `94107`, country **United States**" |
| "The total should be correct" | Correct according to whom? | "Total changes to $36.31" |
| A 40-step case covering five features | One early failure blocks everything; a failure says little | Five focused cases |
| "See TC-12 for setup" chains | One change breaks many cases | Self-contained preconditions |

A useful test: **could a new colleague run this case on their first day and reach the same
verdict as you?**

### Positive, negative, and edge

For every feature write all three kinds:

- **Positive** ("happy path"): valid input, expected success. *Sign in with the right password.*
- **Negative**: invalid input, expected *graceful refusal*. *Wrong password → a clear message, no crash, nothing revealed.*
- **Edge / boundary**: the extremes of what is valid. *A password of exactly 8 characters.*

Negative cases usually outnumber positive ones, and find more.

### Priorities

| Priority | Run | Typical content |
|---|---|---|
| P1 | Every build (smoke) | Can a customer buy? Is the money right? |
| P2 | Every release (regression) | Every feature's main and error paths |
| P3 | When the area changes | Rarely used features, cosmetic checks |

In the automated suite the same idea is expressed with **markers**: `pytest -m smoke` runs the P1 set.

---

## 5. Exploratory testing

Scripted cases confirm what you already know to check. They cannot find the bug nobody imagined.
**Exploratory testing** can: you design and run tests at the same moment, letting each result
suggest the next.

It is disciplined by three things, all shown in
[manual-testing/exploratory-charters.md](../../manual-testing/exploratory-charters.md):

| | |
|---|---|
| **Charter** | "Explore *area* with *resources/techniques* to discover *information*." A mission, not a script |
| **Time box** | 60 to 90 minutes, uninterrupted, then stop and report |
| **Session notes** | What you did, found, could not answer, and would do next |

Read the worked session in that file. Notice that it records a dead end (no basket of seed prices
totals exactly $50.00), the follow-up test that narrowed each bug down (is it the page or the
server?), and a question for the team. Those are what make a session reviewable.

### Session-based test management in one paragraph

Count sessions, not test cases. After each session, a short **debrief** with a lead covers: what
was tested, what was found, what got in the way, and what remains. Three numbers describe a
session's quality: the share of time spent **testing**, on **bug investigation**, and on **setup**.
A session that was 70% setup tells you the environment needs fixing more than the product does.

### When to explore

- A new feature, before writing automated tests for it: learn where the risk is first.
- After a risky change, around the area that changed.
- Regularly, to counter the pesticide paradox (principle 5).
- Whenever a bug is found: bugs cluster (principle 4), so look next to it.

---

## 6. Bug reports

The complete guide, the template and a three-way comparison of the same bug reported badly,
adequately and well are in
[manual-testing/bug-report-template.md](../../manual-testing/bug-report-template.md). Read it fully;
this is the skill by which other people will judge your work every day.

The essentials:

1. **Title:** what is wrong, where, under what condition. Specific enough to be unique.
2. **Environment and build:** so it can be reproduced on the same thing.
3. **Preconditions and numbered steps,** with exact data.
4. **Expected result, with the requirement** that justifies it.
5. **Actual result:** facts, exact messages, numbers.
6. **Evidence:** screenshot, trace, API response.
7. **Analysis:** where it does *not* happen. Each "also fails in..." or "works when..." halves the search.

### Severity and priority

| | Decided by | Question | Scale used here |
|---|---|---|---|
| **Severity** | The tester proposes | How bad is the effect on the product? | Critical, High, Medium, Low |
| **Priority** | The product owner decides | How soon must it be fixed? | P1 now, P2 this release, P3 later |

They are independent:

| | High priority | Low priority |
|---|---|---|
| **High severity** | Tax is wrong on every order | A crash in a feature used once a year by one administrator |
| **Low severity** | The company name is misspelt on the home page | A label is two pixels out of line on a rarely visited page |

### Isolating a bug: the tester's detective work

Before reporting, spend five minutes shrinking the problem:

- **Simplify.** Does it fail with one item in the cart? With no promo code? Remove steps until it stops failing.
- **Vary one thing.** Another product, another country, another browser, signed in or not.
- **Change the layer.** Call the API directly ([docs/store-reference.md](../../docs/store-reference.md#5-rest-api)).
  If the API returns the wrong tax, the defect is on the server; if the API is right and the page
  is wrong, it is in the page. That one fact routes the bug to the right person.
- **Find the boundary.** Fails at quantity 11? Try 10 and 12.

---

## 7. Traceability

**Traceability** is the ability to follow a requirement forwards to the tests that verify it, and a
test backwards to the requirement that justifies it.

| Direction | Question it answers | Symptom when missing |
|---|---|---|
| Forwards (requirement → tests) | Is everything we promised tested? | A feature ships that nobody tested |
| Backwards (test → requirement) | Why does this test exist? May I delete it? | Hundreds of tests nobody dares to remove |

The traditional tool is a **requirements traceability matrix** (RTM): a table with requirements
down the side and tests across the top. A small extract:

| Requirement | Unit | API | UI | Manual |
|---|---|---|---|---|
| FR-PRICE-04 free delivery from $50.00 | `test_free_delivery_threshold` | `test_the_cart_can_be_priced_for_a_destination` | `test_cart_totals` | TC-PRICE-01 |
| FR-ORDER-04 order life cycle | `test_invalid_transition_is_refused` (24 cases) | `test_an_order_can_be_cancelled_only_before_it_ships` | `test_the_order_page_follows_the_order_life_cycle` | TC-ORDER-01 |
| FR-AUTH-05 vague sign-in failure | | `test_wrong_credentials_are_401_with_one_message` | `test_sign_in_is_refused_with_one_deliberately_vague_message` | TC-AUTH-02 |

A hand-maintained matrix goes stale within weeks. This repository does it differently: the
requirement identifiers are written in the tests' own docstrings and in the manual test cases, and
**a test checks the links**. Open
[`tests/m20_reliability/test_suite_health.py`](../../tests/m20_reliability/test_suite_health.py)
and read `test_requirements_are_traceable_in_both_directions`. It fails if a requirement in the
specification is quoted by no test, and if any test quotes an identifier that does not exist.

Search for a requirement yourself:

| macOS / Linux | Windows (PowerShell) |
|---|---|
| `grep -rn "FR-PRICE-04" tests manual-testing store` | `Get-ChildItem tests,manual-testing,store -Recurse -File \| Select-String "FR-PRICE-04"` |

---

## 8. From manual case to automated test

Automating is translating. Put TC-PRICE-02 step 2 next to its automated twin:

| Manual test case | Automated test |
|---|---|
| Preconditions: cart holds 1 × Everyday Cotton Tee; delivery "Collect from store" | `price_cart([(Decimal("19.99"), 1)], None, "pickup", ...` |
| Step: choose **United States** | `... "US")` |
| Expected: tax $1.60 | `assert quote.tax == Decimal("1.60")` |

The automated version is at **unit** level: it does not open a browser, because the rule under
test is arithmetic. That choice is the pyramid from Module 01 in action.

### Should this check be automated?

Use the scoring table in [manual-testing/checklists.md](../../manual-testing/checklists.md#3-is-this-check-worth-automating).
The short version: automate what is **repeated**, **exact**, **stable** and **important**, at the
**lowest level** that can prove it. Do not automate a check that needs human judgement, will run
once, or covers a feature still changing every day.

A worked decision:

| Check | Repeated? | Exact? | Stable? | Verdict |
|---|:--:|:--:|:--:|---|
| Tax for every country | every release | yes | yes | Automate, unit level |
| A guest can buy with a card | every build | yes | yes | Automate, UI level, marked `smoke` |
| The checkout "feels trustworthy" | sometimes | no | – | Manual, with real users |
| A one-off data migration check | once | yes | – | Manual, or a throwaway script |
| A banner whose design changes weekly | yes | yes | no | Manual for now; automate when it settles |

---

## Try it

1. **Run a test case.** Start the store and execute TC-SMOKE-01 by hand, recording Pass or Fail per
   step. Time yourself. Then run its automated twin and compare the times:

   ```text
   pytest tests/m12_page_objects -k guest
   ```

2. **Run a charter.** Restart the store with defects on (`FORKMART_BUGS=all`), pick charter 1 or 2,
   set a 45-minute timer and fill in a session sheet.
3. **Write a report.** Take one thing you found and write it up with the template. Then check it
   against the eight rules of thumb in the bug-report guide.
4. **Trace.** Pick any requirement id. Find the unit, API and UI tests that quote it.

## Exercises

1. Review this draft requirement and write at least eight questions: *"Shoppers can save products
   to a wishlist."* (The store has a simple wishlist on the product page; compare your questions
   with what it actually does.)
2. Write a complete manual test case, in the format of `test-cases.md`, for FR-SUP-02 (attachment
   type and size). Include the boundary at 1 MB.
3. Rewrite this bug report so that a developer could act on it without asking anything:
   *"Search doesn't work properly, sometimes I can't find the mug."*
   (With `FORKMART_BUGS=search-case` active you can reproduce what the reporter probably saw.)
4. Assign severity and a recommended priority to each seeded defect in
   [docs/store-reference.md](../../docs/store-reference.md#7-seeded-defects), with one sentence of justification each.
5. Write Given / When / Then acceptance criteria for FR-ORDER-03 (stock is re-checked when the order is placed).

## Check your understanding

<details><summary>1. Why list what is out of scope in a test plan?</summary>

Because an untested area is a risk somebody must knowingly accept. Writing it down turns an
accidental omission into a visible decision with a reason.
</details>

<details><summary>2. What is wrong with the expected result "the page displays correctly"?</summary>

It is not observable in a way two people would agree on, so it cannot fail. An expected result must
name what is seen: a text, a value, a state.
</details>

<details><summary>3. A typo in the checkout button reads "Place odrer". Severity? Priority?</summary>

Low severity (nothing is broken; the button works) and usually high priority (it is on the most
important button in the shop and makes the site look untrustworthy at the moment of payment).
</details>

<details><summary>4. You found that the tax is wrong on the checkout page. What one extra check tells the team where the defect is?</summary>

Ask the API for the same priced cart. If the API also returns the wrong tax, the defect is on the
server; if the API is right, the page is displaying it wrongly.
</details>

<details><summary>5. What does backwards traceability protect you from?</summary>

Tests that nobody can explain. If a test traces to no requirement, either the requirement is
undocumented or the test is obsolete; both are worth knowing.
</details>

## Common mistakes

- Test cases that describe an intention ("verify login") rather than actions and results.
- Expected results copied from what the system currently does, instead of from the specification.
- Bug reports that mix several problems, or that state a guessed cause as fact.
- Exploratory testing with no charter and no notes, which is just clicking around.
- A traceability spreadsheet maintained by hand, already out of date.

## Key takeaways

- The cheapest test is a question about a requirement, asked before the code exists.
- A test case is a recipe with observable expected results; a charter is a mission with notes.
- A bug report exists to be acted on: reproducible steps, expected-with-reason, actual, evidence.
- Severity is about impact; priority is about urgency; they are set by different people.
- Keep traceability inside the tests themselves and let a machine check it.

## Next

[Module 04: Python essentials for testers](../02-python-and-pytest/04-python-essentials-for-testers.md)
