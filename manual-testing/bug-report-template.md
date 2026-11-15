# Bug reports

A bug report has one job: to get the defect **understood and fixed with the least possible
back-and-forth**. Its readers are a developer who has never seen the problem and a product owner
deciding how urgent it is. Everything below serves those two readers.

## The template

```markdown
### Title
<What is wrong, where, under what condition. Specific enough to tell it from every other bug.>

| Field        | Value |
|--------------|-------|
| ID           | BUG-000 |
| Reported by  | <name>, <date> |
| Build        | <version / commit / how the system was started> |
| Environment  | <browser + version, operating system, screen size, test environment> |
| Severity     | Critical / High / Medium / Low |
| Priority     | <set by the product owner> |
| Requirement  | <id from the specification, if there is one> |
| Reproducible | Always / Sometimes (n of m attempts) / Once |

### Preconditions
<The state needed before step 1: signed in or not, what is in the cart, which data.>

### Steps to reproduce
1. <One action per step, with the exact values used.>
2. ...

### Expected result
<What should happen, and WHY you expect it: quote the requirement.>

### Actual result
<What happened instead. Exact text of messages. Numbers, not adjectives.>

### Evidence
<Screenshot, video, Playwright trace, console errors, the API request and response.>

### Analysis (optional, but valued)
<What you tried in order to narrow it down. Where it does NOT happen.>
```

## Rules of thumb

1. **One defect per report.** Two problems in one report means one gets fixed and the report gets closed.
2. **The title is a sentence, not a category.** "Cart bug" tells nobody anything.
3. **Reproduce it before you report it,** starting from a clean state, following your own steps literally.
4. **Find the smallest case.** If it fails with one item, do not report it with twelve.
5. **Report facts; label guesses as guesses.** "Tax shows $1.59" is a fact. "The tax module is broken" is a guess.
6. **Say what you expected and why.** Without a reference to the specification, "wrong" is an opinion.
7. **Narrow it down.** Does it happen in another browser? Through the API as well as the UI? With other data? Each answer saves the developer an hour.
8. **Stay neutral.** Describe the software, never the person who wrote it.

## The same bug, reported three ways

The defect: with `FORKMART_BUGS=tax-rounding`, tax is truncated to the cent instead of rounded half-up.

### Poor

> **Tax is wrong**
>
> The tax at checkout is wrong. Please fix asap!!

Which tax? What basket, what country, what did it show, what should it have shown? The developer's
first action will be to write back and ask, and a day is lost.

### Better, but still costing the reader time

> **Checkout shows the wrong tax for a tee**
>
> I added a tee and went to checkout, chose US, and the tax was $1.59. I think it should be $1.60.

It can be reproduced, but only by guessing the quantity and delivery method. It does not say why
$1.60 is right, or whether other baskets are affected. Is this one unlucky product or every order?

### Good

> ### Tax is rounded down instead of half-up (US: $19.99 basket shows tax $1.59, expected $1.60)
>
> | Field | Value |
> |---|---|
> | ID | BUG-101 |
> | Reported by | A. Tester, 2026-11-15 |
> | Build | ForkMart 1.0, started with `FORKMART_BUGS=all python -m store` |
> | Environment | Chrome 153 on macOS 15, 1440 × 900 |
> | Severity | **Critical**: customers are charged an incorrect amount on most orders |
> | Requirement | FR-PRICE-08 (amounts are rounded half-up to whole cents), FR-PRICE-06 |
> | Reproducible | Always (5 of 5) |
>
> **Preconditions:** store freshly started; not signed in; cart empty.
>
> **Steps to reproduce**
> 1. Open `/products/everyday-cotton-tee` and click **Add to cart** (quantity 1, $19.99).
> 2. Open `/checkout`.
> 3. Choose delivery method **Collect from store** (so that delivery is $0.00).
> 4. Choose country **United States**.
>
> **Expected result:** Tax **$1.60**, total **$21.59**. US tax is 8% (FR-PRICE-06):
> 19.99 × 0.08 = 1.5992, which rounds half-up to 1.60 (FR-PRICE-08).
>
> **Actual result:** Tax **$1.59**, total **$21.58**.
>
> **Evidence:** screenshot attached. The API agrees with the page:
> `GET /api/cart?shipping_method=pickup&country=US` returns `"tax": "1.59"`.
>
> **Analysis**
> - Also wrong for GB: 19.99 × 0.20 = 3.998, shows $3.99, expected $4.00.
> - **Correct** for 2 × Ember Ceramic Mug to the US: 29.00 × 0.08 = 2.32 exactly, shows $2.32.
> - So the error appears only when the third decimal would round **up**: consistent with the
>   amount being truncated rather than rounded. This is a guess about the cause, not a finding.
> - The same value comes from the API, so the defect is on the server, not in the page.

A developer can reproduce this in under a minute, knows which rule is broken, knows where it does
*not* happen, and has been handed a strong hint about the cause without it being claimed as fact.

## From bug report to regression test

A fixed bug should never come back unnoticed. The steps of a good report translate almost line for
line into an automated test, at the lowest level that shows the defect:

```python
def test_tax_is_rounded_half_up():
    # BUG-101: 8% of 19.99 is 1.5992; truncation gave 1.59.
    quote = price_cart([(Decimal("19.99"), 1)], None, "pickup", "US")
    assert quote.tax == Decimal("1.60")
```

That exact case lives in `tests/m02_test_design/test_pricing_combinations.py`. Write the test
first, watch it fail against the broken build, then watch it pass against the fix: only then do you
know the test detects this bug.

## Bug life cycle

```text
New ──▶ Triaged ──▶ In progress ──▶ Fixed ──▶ Verified ──▶ Closed
         │                            ▲          │
         ├──▶ Rejected (not a bug,    └──────────┘ Reopened: the fix did not work
         │    duplicate, cannot reproduce)
         └──▶ Deferred (accepted, scheduled for later)
```

The tester's part does not end at "New". **Verifying** a fix means re-running the original steps,
then testing *around* the fix, because the most common side effect of fixing one bug is creating
another next to it.
