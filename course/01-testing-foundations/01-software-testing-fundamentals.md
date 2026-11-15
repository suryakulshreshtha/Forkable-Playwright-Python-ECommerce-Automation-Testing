# Module 01: Software testing fundamentals

> **Part 1: Testing foundations** · about 2.5 hours · no code yet
> **You need:** the store running in your browser (`python -m store`, then <http://127.0.0.1:5055>)

## Learning objectives

After this module you can:

1. Explain what testing is for, and what it cannot do.
2. Distinguish error, defect and failure; verification and validation; QA, QC and testing.
3. State the seven testing principles and give an e-commerce example of each.
4. Place a given check at the right **level** (unit, integration, system, acceptance) and name its **type**.
5. Explain the test pyramid and why it shapes every decision in this course.
6. Describe where testing happens in a software life cycle, including "shift left".
7. Rank the features of an online shop by risk.

---

## 1. What testing is

A shop's checkout shows a total of $36.31. Is that right?

You cannot answer by looking. You need to know what the total **should** be (two mugs at $14.50,
$4.99 delivery, 8% tax on the goods), work it out, and compare. That is the whole of testing in one
sentence:

> **Testing is comparing what a system does with what it should do, in order to learn something
> you can act on.**

Three things follow from that sentence.

- **You need an "ought".** The source of expected results is called a **test oracle**: a
  specification, a calculation, a previous version, a competing product, common sense. This
  repository's oracle is [docs/store-requirements.md](../../docs/store-requirements.md). When there
  is no oracle, the first testing task is to get one, usually by asking questions.
- **The product of testing is information**, not "quality". Testers do not put quality in; they
  tell the team where it is missing, so that people who can fix it know where to look and people
  who must decide whether to release know what they are risking.
- **It is an investigation.** Running prepared checks is part of it. Noticing that the cart badge
  says 2 when you added four things is the other part, and no script told you to look.

### Why bother?

| Without testing | Real consequence for a shop |
|---|---|
| Tax rounded the wrong way | Thousands of orders each a cent out: an accounting and legal problem |
| The last item can be sold twice | A customer is charged for something that cannot be delivered |
| Checkout broken in Safari | Every iPhone visitor fails to buy, silently |
| One customer can open another's order by changing a number in the address | A reportable data breach |

The cost of a defect grows the later it is found. A wrong rule spotted while reading the
specification costs a conversation. The same rule found in production costs refunds, support
calls, an urgent fix, and trust.

---

## 2. Vocabulary that prevents arguments

### Error, defect, failure

```text
 a person makes an   ──▶   which puts a    ──▶   which, when that code runs,
 ERROR (mistake)           DEFECT (bug,           may cause a FAILURE
                           fault) in the          (visibly wrong behaviour)
                           code or document
```

A programmer misreads "at least $50" as "more than $50" (**error**), and writes `>` where `>=` was
needed (**defect**). Nothing visible happens until a shopper's basket comes to exactly $50.00 and
is charged for delivery (**failure**).

Two lessons hide in this chain. A defect can sit in code for years without a failure, because
nobody happened to hit the triggering condition, which is why testers hunt for conditions
deliberately. And defects exist in documents too: a contradiction in a specification is a defect
you can find without running anything.

ForkMart contains this exact defect, switched off by default. You will switch it on in Module 20.

### Verification and validation

| | Question | Example |
|---|---|---|
| **Verification** | Are we building the product **right**? Does it match the specification? | The spec says free delivery from $50.00; the store charges at $50.00. Verification fails |
| **Validation** | Are we building the **right** product? Does it meet the user's actual need? | The store matches the spec perfectly, but shoppers abandon carts because delivery cost appears only on the last page. Validation fails |

Automated tests are strong at verification. Validation needs people: usability sessions,
exploratory testing, talking to customers.

### QA, QC and testing

| Term | Is about | Example |
|---|---|---|
| **Quality assurance (QA)** | The *process*: preventing defects | Agreeing that every change needs a reviewed pull request with passing tests |
| **Quality control (QC)** | The *product*: detecting defects | Checking a release candidate against its acceptance criteria |
| **Testing** | One QC activity: evaluating by observing behaviour | Running the checkout tests |

Job titles blur these. A "QA engineer" usually does testing, some QC and, increasingly, the
automation engineering this course teaches. An **SDET** (software development engineer in test) is
a tester who builds the automation and its infrastructure as a software engineer would.

### Static and dynamic testing

- **Static testing** examines something *without running it*: reviewing requirements, reading
  code, running a linter. `ruff check .` in this repository is static testing.
- **Dynamic testing** runs the software and observes it. Everything in `tests/` is dynamic.

Static testing is cheaper per defect found, because it works before the code exists. Reading the
specification and asking "what happens at exactly $50.00?" is a test.

---

## 3. The seven testing principles

These come from the ISTQB Foundation syllabus, the most widely used testing certification. They are
worth knowing by heart because each one corrects a common wrong belief.

| # | Principle | The wrong belief it corrects | On ForkMart |
|--:|---|---|---|
| 1 | **Testing shows the presence of defects, not their absence** | "All tests pass, so there are no bugs" | 800 green tests say those 800 conditions work. They say nothing about the 801st |
| 2 | **Exhaustive testing is impossible** | "We should test every combination" | 14 products, each at a quantity from 0 to 10, with 5 promo states, 3 delivery methods and 4 countries, is 11¹⁴ × 60: about 23 quadrillion baskets. At a million tests a second that is over 700 years. You must **choose** |
| 3 | **Early testing saves time and money** | "Testing starts when coding ends" | A missing rule ("what if stock runs out during checkout?") is cheapest to fix while it is still a sentence |
| 4 | **Defects cluster together** | "Bugs are spread evenly" | Most defects live in a few complicated areas: here, pricing and checkout. Test those harder |
| 5 | **Tests wear out** (the "pesticide paradox") | "Our regression suite keeps finding bugs" | Run the same tests for ever and they stop finding anything new. Add tests, vary data, explore |
| 6 | **Testing depends on context** | "There is one right way to test" | A shop needs heavy pricing and payment tests. A game needs different ones. A pacemaker, very different ones |
| 7 | **Absence of errors is a fallacy** | "Bug-free means good" | A flawless checkout nobody can find their way through is still a failed product |

Principle 2 is the reason test **design** exists as a skill: Module 02 teaches how to choose a
small number of tests that find most of the defects.

---

## 4. Levels of testing

A **level** is defined by *how much* of the system is involved.

| Level | What is tested | Who usually writes it | ForkMart example | In this repo |
|---|---|---|---|---|
| **Unit** (component) | One function or class, in isolation | Developers | `price_cart()` returns the right tax for a $19.99 basket | `tests/m02_test_design/` |
| **Integration** | Parts working together across an interface | Developers, SDETs | `POST /api/cart/items` validates, updates the cart in the store's memory and returns the priced cart | `tests/m16_api_testing/` |
| **System** (end to end) | The whole product, as a user meets it | Testers, SDETs | A guest searches, adds to cart, pays and sees a confirmation, in a browser | `tests/m12` to `m17` |
| **Acceptance** | Does it satisfy the customer's need? | Product owners, users, testers | "As a shopper I get free delivery on larger orders" demonstrated to the business | [manual-testing/test-cases.md](../../manual-testing/test-cases.md) |

The higher the level, the more a test proves about real use, and the more it costs: slower to
run, harder to write, more ways to fail for reasons unrelated to what it checks, and harder to
diagnose when it does fail.

---

## 5. Types of testing

A **type** is defined by *what quality* is examined. Types and levels are independent: you can test
security at unit level and performance at system level.

### Functional: does it do the right thing?

| Type | Purpose | Example |
|---|---|---|
| **Smoke** | A quick, shallow pass over the vital functions: is this build worth testing at all? | Home loads, a product can be bought, sign-in works |
| **Sanity** | A narrow, quick check that one specific change works | After a tax fix: three baskets, three countries |
| **Regression** | Re-check that what used to work still works after a change | The whole automated suite on every commit |
| **Re-test** (confirmation) | Check that one reported defect is really fixed | Re-run the steps from the bug report |
| **Exploratory** | Simultaneous learning, test design and execution | A 60-minute charter on the cart |

Regression and re-testing are often confused. Re-testing asks "is *this bug* gone?". Regression
testing asks "did fixing it *break something else*?". You need both after every fix.

### Non-functional: how well does it do it?

| Type | Question | Covered in |
|---|---|---|
| **Usability** | Can people work out how to use it? | Manual sessions |
| **Accessibility** | Can people with disabilities use it? | Module 19 |
| **Compatibility** | Does it work across browsers, devices, screen sizes? | Modules 18, 21 |
| **Performance** | Is it fast enough, under how much load? | Out of scope (see the test plan) |
| **Security** | Can it be misused? Is data protected? | Basic checks in Modules 13, 15, 16, 18 |
| **Localisation** | Are languages, dates, currencies right for each market? | Module 18 |
| **Reliability** | Does it cope when things around it fail? | Module 18 |

### By knowledge of the inside

| Approach | You design tests from | Strength |
|---|---|---|
| **Black-box** | The specification and the outside behaviour only | Tests what users experience; survives rewrites of the code |
| **White-box** | The code's structure: branches, paths | Reaches code that black-box tests miss |
| **Grey-box** | Mostly the outside, with some inside knowledge | Practical: knowing the cart is drawn from an API tells you what to wait for |

This course is mostly black-box and grey-box.

---

## 6. The test pyramid

Mike Cohn's pyramid is the most useful single picture in test automation.

```text
                 /\
                /  \         UI / end-to-end        few      slow      prove real journeys work
               /----\
              /      \       API / integration      more     fast      prove the contract and rules
             /--------\
            /          \     unit                   many     instant   prove every rule and boundary
           /____________\
```

Why this shape?

| | Unit | API | UI |
|---|---|---|---|
| Speed of one test | under a millisecond | tens of milliseconds | around half a second and up |
| When it fails, the cause is | obvious: one function | fairly clear: one endpoint | anywhere in the whole system |
| Can fail for unrelated reasons | almost never | rarely | most often (timing, layout, the network) |
| Confidence that a real user can use the product | low | medium | high |

So: **push each check down to the lowest level that can prove it**, and keep UI tests for what only
a browser can show.

Take the rule "standard delivery is free from $50.00":

- Three **unit** tests prove the boundary: $49.99, $50.00, $50.01. Cost: microseconds.
- One **API** test proves that the cart endpoint returns that calculated delivery charge.
- One **UI** test proves that the page displays it and that the "Spend $0.01 more" hint appears.

Testing all three boundary values again through the browser would add twenty times the run time
and no new information. Teams that do it anyway end up with the **ice-cream cone**: a few unit
tests, a mass of slow, fragile UI tests, and a suite nobody trusts.

You will see the pyramid in this repository's numbers. Run:

```text
pytest --collect-only -q -m unit | tail -1
pytest --collect-only -q -m api  | tail -1
pytest --collect-only -q -m ui   | tail -1
```

(On Windows PowerShell, replace `| tail -1` with `| Select-Object -Last 1`.) The markers are added
automatically, by a few lines in `conftest.py` that look at which fixtures a test uses.

---

## 7. Testing in the software life cycle

### The test process (STLC)

Whatever the project, testing work has the same stages. In an agile team they happen every sprint,
for every story, often within a day.

| Stage | Activity | Output in this repository |
|---|---|---|
| Analysis | Read the requirements. Ask what is missing or ambiguous | Questions; a better specification |
| Planning | Decide scope, approach, risks, exit criteria | [manual-testing/test-plan.md](../../manual-testing/test-plan.md) |
| Design | Derive test conditions and cases with design techniques | [manual-testing/test-cases.md](../../manual-testing/test-cases.md), test functions |
| Implementation | Prepare data and environment; write automation | `framework/`, `tests/` |
| Execution | Run; compare actual with expected; report defects | Test reports, [bug reports](../../manual-testing/bug-report-template.md) |
| Completion | Evaluate exit criteria; record what was learned | Release sign-off checklist |

### Shift left, and shift right

In a **waterfall** project testing was a phase near the end, and defects were found when they were
most expensive to fix. **Shift left** means moving testing activities earlier:

- testers review requirements and ask the awkward questions before coding starts;
- developers write unit tests with the code;
- every commit is tested automatically by a CI pipeline (Module 22), so a defect is found minutes
  after it is written, by the person who wrote it, while they still remember why.

**Shift right** is the complement: learning from production through monitoring, error tracking and
gradual roll-outs, because some problems only appear with real users and real data.

### Where automation fits

Automation is not a level, a type or a phase. It is a *way of executing* checks. It is excellent at
repeating a precise comparison thousands of times without boredom, and incapable of noticing
anything it was not told to look for. A sensible division of labour:

| Automate | Keep for people |
|---|---|
| Regression checks, on every change | Exploring new features |
| Rules with exact expected results | "Does this feel right?" |
| Combinations too numerous to do by hand | Usability and visual judgement |
| Cross-browser repetition | Deciding what matters and what to test next |

---

## 8. Risk: deciding what matters

You cannot test everything (principle 2), so test what matters most first. **Risk** is the chance
that something goes wrong multiplied by how bad it would be:

> risk = likelihood × impact

A product-risk analysis for ForkMart, scoring each from 1 (low) to 3 (high):

| Feature | Likelihood of defects | Impact of a defect | Risk | Consequence for testing |
|---|:--:|:--:|:--:|---|
| Pricing: tax, discounts, delivery | 3 (many interacting rules) | 3 (wrong money) | **9** | Deepest coverage, mostly at unit level |
| Payment and order placement | 2 | 3 (lost sales, charged without an order) | **6** | Every failure path, API and UI |
| Stock and order life cycle | 2 | 3 (overselling) | **6** | State-transition tests |
| Accounts and order privacy | 2 | 3 (data exposure) | **6** | Access-control tests |
| Search and catalogue | 2 | 2 (products not found) | 4 | Good coverage |
| Newsletter sign-up | 1 | 1 | 1 | A couple of tests |

Compare this with the number of tests each area has in `tests/` and you will find the same order.
Risk-based testing is not a document you write and forget; it is the reason one folder has 190
tests and another has three.

---

## Try it

No code in this module. Use the running store.

1. **Find the oracle.** Put 2 × Ember Ceramic Mug in the cart, go to checkout and choose *United
   States*. Before you look at the page's total, calculate it from
   [docs/store-requirements.md](../../docs/store-requirements.md) (rules FR-PRICE-01 to FR-PRICE-08). Compare.
2. **Classify.** For each check, name its level and its type:
   a) calling `price_cart()` with a $49.99 basket; b) running the whole suite after a tax fix;
   c) tabbing through checkout without a mouse; d) repeating the steps of a fixed bug report.
3. **Hunt.** Stop the store and restart it with defects switched on:

   | macOS / Linux | Windows (PowerShell) |
   |---|---|
   | `FORKMART_BUGS=all python -m store` | `$env:FORKMART_BUGS="all"; python -m store` |

   Spend twenty minutes trying to find something that contradicts the specification. Write down
   what you did, what you expected and what happened. (Afterwards, on Windows, clear the variable
   with `Remove-Item Env:FORKMART_BUGS`.)

## Exercises

1. Write one e-commerce example of your own for each of the seven principles.
2. Extend the risk table with three more ForkMart features (wishlist, support form, pickup points).
   Justify each score in one sentence.
3. The rule "a password needs at least 8 characters, a letter and a digit" must be tested. Say what
   you would test at unit level, at API level and at UI level, and what you would deliberately
   **not** repeat at the higher levels.
4. A colleague says: "We have 100% of our tests passing, so we can release." Write a three-sentence
   reply using two of the principles.

## Check your understanding

<details><summary>1. A programmer types <code>&gt;</code> instead of <code>&gt;=</code>. Nobody notices for a year. Which of error, defect and failure have occurred?</summary>

An **error** (the mistake) and a **defect** (the wrong operator in the code). No **failure** yet:
a failure needs the defective code to run under the triggering condition and produce a visibly
wrong result.
</details>

<details><summary>2. Why is "we tested everything" never true?</summary>

Principle 2: the number of possible inputs, sequences and environments is effectively infinite even
for a small system. Testing is always sampling, so the skill is choosing a sample that is likely to
reveal defects.
</details>

<details><summary>3. What is the difference between re-testing and regression testing?</summary>

Re-testing confirms that a specific reported defect is fixed, by repeating the failing steps.
Regression testing checks that the change did not break behaviour that previously worked elsewhere.
</details>

<details><summary>4. Your team has 20 unit tests and 600 browser tests that take 50 minutes and fail randomly a few times a week. Name the shape and the remedy.</summary>

The ice-cream cone (an inverted pyramid). Remedy: move rule and boundary checks down to unit and
API level, keep browser tests for real journeys and browser-only behaviour, and delete UI tests
that merely repeat what lower levels already prove.
</details>

<details><summary>5. The checkout matches its specification exactly, yet half of all shoppers give up on it. Is that a verification or a validation problem?</summary>

Validation: the product was built right, but it is not the right product for its users.
</details>

## Common mistakes

- **Treating "tests pass" as "no bugs".** Passing tests only speak for the conditions they check.
- **Testing only the "happy path".** Most defects are in what happens when something is wrong:
  declined card, empty cart, sold-out item.
- **Automating everything through the UI** because that is how a person would check it.
- **Starting to test without an oracle,** then arguing about whether a behaviour is a bug.
- **Spreading effort evenly** instead of by risk.

## Key takeaways

- Testing produces information by comparing behaviour with an expectation; it needs an oracle.
- You can never test everything, so design tests deliberately and spend effort where risk is.
- Levels describe how much of the system is involved; types describe which quality is examined.
- The pyramid: many fast unit tests, fewer API tests, few UI tests. Push checks down.
- The earlier a defect is found, the cheaper it is. Reading a requirement critically is a test.

## Next

[Module 02: Test design techniques](02-test-design-techniques.md)
