# Exploratory testing charters

Scripted test cases confirm what you already expect. **Exploratory testing** is how you discover
what nobody expected: designing a test, running it and learning from the result all at once, with
each result suggesting the next test. It is disciplined, not random. The discipline comes from
three things:

| Element | Meaning |
|---|---|
| **Charter** | A one-sentence mission: *Explore* (an area) *with* (resources or techniques) *to discover* (the information you are after) |
| **Time box** | A fixed session, usually 60 to 90 minutes, uninterrupted |
| **Session notes** | What you tried, what you found, what you would look at next. Without notes it did not happen |

## Heuristics: where to look

A heuristic is a rule of thumb that suggests tests. Keep these in your head while you explore.

| Heuristic | Ask yourself | On ForkMart |
|---|---|---|
| **Boundaries** | What are the smallest, largest, first and last allowed values, and what lies just past them? | Quantity 0, 1, 10, 11. A basket of $49.99, $50.00, $50.01 |
| **Goldilocks** | Too small, too big, just right | A 0-byte attachment, exactly 1 MB, 1 MB + 1 byte |
| **CRUD** | Can I create, read, update and delete it, in every order? | Add to cart, view, change quantity, remove, add again |
| **Interruptions** | What if I stop half-way? Back button, reload, close the tab, lose the network | Reload during checkout. Press Back after placing an order |
| **Sequence** | What if I do the steps in an unusual order, or twice? | Apply a code, then empty the cart, then refill it. Click **Place order** twice |
| **Two of everything** | Two tabs, two users, two browsers | Change the cart in one tab while the other shows checkout |
| **Follow the money** | Wherever an amount appears, recalculate it yourself | Cart total against checkout total against invoice |
| **Starve it** | Take away something it needs | Block the reviews request. Refuse location access. Go offline |
| **Input zoo** | Long text, no text, spaces only, emoji, right-to-left text, HTML, quotes | Search box, name fields, the support message |
| **Follow the data** | Does what I entered here appear correctly everywhere else? | Address on checkout, on the confirmation, on the invoice |

## Charters for ForkMart

| # | Charter | Time |
|--:|---|--:|
| 1 | Explore **pricing in the cart and at checkout** with **baskets on either side of every threshold and every promo code** to discover **totals that disagree with a hand calculation** | 90 min |
| 2 | Explore **the catalogue** with **unusual search terms and every filter and sort combination** to discover **products that are missing, duplicated or in the wrong order** | 60 min |
| 3 | Explore **checkout** with **interruptions: reload, Back, two tabs, a slow network** to discover **ways to lose a cart, pay twice, or order without paying** | 90 min |
| 4 | Explore **accounts and orders** with **two shoppers in two browsers** to discover **anything one shopper can see or change that belongs to the other** | 60 min |
| 5 | Explore **the whole store** with **a keyboard only, then at phone width** to discover **anything that cannot be reached, read or operated** | 60 min |
| 6 | Explore **quantity and stock rules** with **direct API calls** (see the API reference) to discover **rules the page enforces but the server does not** | 60 min |

## Session sheet (copy this for each session)

```text
CHARTER      Explore ... with ... to discover ...
TESTER       ...                         DATE  ...        DURATION  ... min
BUILD        ForkMart 1.0, started with: python -m store
ENVIRONMENT  Browser and version, operating system, screen size

TIME SPENT   Testing ...%   Investigating and reporting bugs ...%   Setup ...%

NOTES        (time-stamped, in the order things happened)
  00:00
  00:10

BUGS         (one line each, with the id of the full report)

QUESTIONS    (things the specification does not answer)

NEXT TIME    (ideas this session produced but did not have time for)
```

## A worked example

```text
CHARTER      Explore pricing in the cart and at checkout with baskets on either side of every
             threshold and every promo code to discover totals that disagree with a hand calculation
TESTER       A. Tester                   DATE  2026-11-15   DURATION  75 min
BUILD        ForkMart 1.0, started with: FORKMART_BUGS=all python -m store
ENVIRONMENT  Chrome 153, macOS, 1440 x 900

TIME SPENT   Testing 60%   Investigating and reporting bugs 30%   Setup 10%

NOTES
  00:00  Plan: the spec has thresholds at $50.00 (free delivery) and $100.00 (SAVE20), and
         rounding in tax. Build baskets that land exactly on, one cent under and one cent over.
  00:05  Speaker alone = $49.99. Delivery $4.99, "Spend $0.01 more". Correct.
  00:09  Need exactly $50.00. Notebook 12.00 x 3 + Mug 14.50 = 50.50. No. 34.00 + 12.00 = 46.00.
         No basket of seed prices seems to sum to exactly 50.00 without a promo... try a promo:
         59.00 Coffee Set with WELCOME10 = 53.10. No.
         Idea: use the API to learn what the server thinks; or find 50.00 by search:
         19.99 + 19.99 + ... no. Parking this: ask the developers for a product priced $50.00 in
         the test data, or check this boundary at unit level instead.     -> see QUESTIONS
  00:20  Tax. Tee $19.99 to the US: 8% = 1.5992. Expect $1.60. Page shows $1.59.   BUG-101
  00:28  Confirmed with pickup delivery so nothing else is in the total. Total shows $21.58,
         should be $21.59. Tried GB: 3.998, expect $4.00, shows $3.99. Consistent: rounding down.
  00:40  SAVE20 with 2 mugs ($29.00). Spec says refused under $100. It was ACCEPTED. Discount
         -$5.80.                                                                    BUG-102
  00:52  Is the SAVE20 check missing only in the UI? Applied through the API: also accepted.
         So the server rule is missing, not just the page.
  01:05  FREESHIP + express: delivery stays $14.99. Correct per FR-PRICE-05.
  01:10  Cart badge showed 2 after I added 3 mugs and a notebook... reloaded: 2. The cart page
         lists 4 units. Out of charter, logged briefly.                             BUG-103

BUGS
  BUG-101  Tax is rounded down instead of half-up (wrong totals for most baskets)
  BUG-102  SAVE20 is applied below its $100.00 minimum spend
  BUG-103  Header badge counts cart lines, not units, after a page load

QUESTIONS
  - No combination of seed products totals exactly $50.00. How should the on-the-boundary case
    of FR-PRICE-04 be tested through the UI? (It is covered at unit level.)

NEXT TIME
  - Same charter, restricted to promo + threshold interactions after the fixes
  - Charter 6: is the 10-per-line limit enforced by the API?
```

Notice what the notes contain: the reasoning (*why* those baskets), a dead end honestly recorded,
the moment each bug was found, the follow-up test that narrowed each bug down, and a question for
the team. That is what makes exploratory testing reviewable and repeatable.

The observation at 00:09 is a real property of ForkMart's seed data, and the reason the exact
free-delivery boundary is verified by a unit test rather than a browser test: see
`tests/m02_test_design/test_equivalence_and_boundaries.py::test_free_delivery_threshold`.
