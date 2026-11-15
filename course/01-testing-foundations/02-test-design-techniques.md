# Module 02: Test design techniques

> **Part 1: Testing foundations** · about 4 hours
> **Code:** [`tests/m02_test_design/`](../../tests/m02_test_design/) · **System under test:** [`store/domain.py`](../../store/domain.py)
> **Run:** `pytest tests/m02_test_design -v`

You have not learned Python yet, and that is fine. Read the test files in this module as
*structured English*: the tables in them are the point. Module 04 teaches the language, and you
will come back to these files then and find you can read every line.

## Learning objectives

After this module you can:

1. Derive test cases from a requirement with **equivalence partitioning** and **boundary value analysis**.
2. Build a **decision table** for rules that interact, and spot the columns nobody thought about.
3. Model a life cycle as a **state machine** and test its valid and invalid transitions.
4. Choose a strategy for **combinations** (all, pairwise, or risk-picked).
5. Explain the **oracle problem** and use invariants when exact expected values are impractical.
6. Use **error guessing** and experience-based checklists to add the cases techniques miss.

---

## Why design tests at all?

The cart accepts a quantity. A beginner tests `1`, sees it work, tests `5`, sees it work, and feels
done. Two tests, almost no information: `1` and `5` are handled by the same line of code.

Meanwhile the defects are sitting at `0`, at `10`, at `11`, at `2.5`, at an empty field. Test
design techniques are systematic ways of finding **the few inputs that are most likely to expose a
defect**. They are how you defeat principle 2 ("exhaustive testing is impossible") without relying
on luck.

Every technique in this module follows the same three steps:

```text
 requirement  ──▶  test CONDITIONS  ──▶  test CASES             ──▶  test code
 (the rule)        (what to cover)       (concrete inputs and         (Module 05 onwards)
                                          expected results)
```

---

## 1. Equivalence partitioning (EP)

### The idea

Divide all possible inputs into groups that the system **should treat in the same way**. Such a
group is an *equivalence class* (or partition). If one member of a class works, the others very
probably do too, so **test one representative of each class**.

### Worked example: cart quantity

The requirements say:

> **FR-CART-02** A line's quantity is a whole number of at least 1.
> **FR-CART-03** A line's quantity is at most 10.
> **FR-CART-04** A line's quantity never exceeds the units in stock.

Step 1: list the classes, **valid and invalid**.

| # | Class | Valid? | Representative | Expected |
|--:|---|:--:|---|---|
| 1 | Whole numbers from 1 to 10, within stock | valid | 5 | accepted |
| 2 | Whole numbers below 1 | invalid | −3 | rejected: `invalid_quantity` |
| 3 | Whole numbers above 10 | invalid | 25 | rejected: `quantity_limit` |
| 4 | More than the stock (but 10 or fewer) | invalid | 5 with 3 in stock | rejected: `insufficient_stock` |
| 5 | Anything when stock is zero | invalid | 1 with 0 in stock | rejected: `out_of_stock` |
| 6 | Not a whole number | invalid | 2.5 | rejected: `invalid_quantity` |
| 7 | Not a number at all | invalid | `"2"` (text), `True` | rejected: `invalid_quantity` |

Step 2: one test per class. Seven tests cover the input space where a naive tester's "1 and 5"
covered one-seventh of it.

In [`test_equivalence_and_boundaries.py`](../../tests/m02_test_design/test_equivalence_and_boundaries.py) that table is literally the test data:

```python
@pytest.mark.parametrize(
    ("quantity", "stock", "expected_code"),
    [
        pytest.param(-3, 100, "invalid_quantity", id="negative"),
        pytest.param(25, 100, "quantity_limit", id="above-per-order-limit"),
        pytest.param(5, 3, "insufficient_stock", id="more-than-in-stock"),
        pytest.param(1, 0, "out_of_stock", id="nothing-in-stock"),
        pytest.param(2.5, 100, "invalid_quantity", id="fraction"),
        pytest.param("2", 100, "invalid_quantity", id="text"),
        pytest.param(True, 100, "invalid_quantity", id="boolean"),
    ],
)
def test_one_representative_of_each_invalid_class_is_rejected(quantity, stock, expected_code):
    with pytest.raises(DomainError) as caught:
        validate_quantity(quantity, stock)
    assert caught.value.code == expected_code
```

Each row of the list is one test. This "table of cases, one test body" style is called a
**parametrised test**, and you will use it constantly.

### Rules for partitioning well

- **Invalid classes matter most.** Programs are written for the valid case; the invalid cases are
  where thought ran out.
- **One invalid value per test.** If a test uses quantity −3 *and* a sold-out product and is
  rejected, you do not know which rule rejected it, or whether the other works at all.
- **Partition outputs too.** The delivery charge has three outcome classes: full price, free
  because of the amount, free because of a code. Make sure some test produces each.
- **Look for hidden classes.** The class "whole numbers" hides a trap in Python: `True` counts as
  the number 1. The store rejects it explicitly; the test proves it.

---

## 2. Boundary value analysis (BVA)

### The idea

Defects cluster at the **edges** of equivalence classes, because that is where a programmer has to
choose between `<` and `<=`, and where "from 1 to 10" becomes "from 0 to 9" by accident. So test
**on each boundary and immediately either side of it**.

### Worked example: quantity again

```text
    invalid  │            valid             │  invalid
  ... -1   0 │ 1   2   ...   ...   9   10   │ 11   12 ...
           ▲   ▲   ▲                ▲   ▲     ▲
           └───┴───┴── test these ──┴───┴─────┘
```

| Boundary | Just outside | On it | Just inside |
|---|---|---|---|
| Lower (1) | 0 → rejected | 1 → accepted | 2 → accepted |
| Upper (10) | 11 → rejected | 10 → accepted | 9 → accepted |

Six values. (Testing only the boundary and its outside neighbour, four values, is called
*two-value* BVA; adding the inside neighbour is *three-value* BVA and catches a few more kinds of
mistake, such as `== 10` written instead of `<= 10`.)

### Worked example: a boundary in money

> **FR-PRICE-04** Standard delivery is free when (subtotal − discount) is $50.00 or more.

The smallest step in money is one cent, so the neighbours of $50.00 are $49.99 and $50.01:

```python
@pytest.mark.parametrize(
    ("subtotal", "expected_shipping"),
    [
        pytest.param("49.99", "4.99", id="one-cent-below"),
        pytest.param("50.00", "0.00", id="exactly-on-the-threshold"),
        pytest.param("50.01", "0.00", id="one-cent-above"),
    ],
)
def test_free_delivery_threshold(subtotal, expected_shipping):
    quote = price_cart([(Decimal(subtotal), 1)])
    assert quote.shipping == Decimal(expected_shipping)
```

The middle case is the one that matters. A programmer who wrote `>` instead of `>=` passes the
other two. This is not hypothetical: ForkMart has that defect built in, and in Module 20 you will
switch it on and watch exactly one of these three tests turn red.

### Boundaries are everywhere

| Kind | ForkMart example | Values to test |
|---|---|---|
| Numeric range | Quantity 1 to 10 | 0, 1, 2, 9, 10, 11 |
| Money threshold | Free delivery from $50.00; `SAVE20` from $100.00 | one cent either side |
| Text length | Password at least 8 characters | 7, 8, 9 characters |
| Collection size | Empty cart, one line, many | 0, 1, 2 lines |
| Dates and time | A card valid until the end of its expiry month | last month, this month, next month |
| File size | Attachment up to 1 MB | 1,048,575; 1,048,576; 1,048,577 bytes |
| Pagination | 14 products, 6 per page | pages 1, 3 (the last, with 2 items), 4 (past the end) |
| Derived values | The threshold applies **after** the discount | $52.00 with 10% off = $46.80 |

The last row deserves a second look. The boundary is not on the input (the subtotal) but on a
value computed from it. `test_a_discount_can_push_an_order_back_below_the_threshold` covers it.
Finding boundaries on derived values is what separates a good tester from a competent one.

### EP and BVA together

Use them as a pair. EP tells you which classes exist; BVA tells you which members of each class to
pick. A full design for "quantity" is the seven EP rows plus the six boundary values, and several
coincide.

---

## 3. Decision tables

### The idea

EP and BVA look at one input at a time. Business rules **combine** conditions: delivery is free
*if* the method is standard *and* (the amount is high enough *or* a code says so). A decision table
lists every combination of conditions and the required outcome for each. It is the best tool there
is for finding the combination nobody specified.

### Worked example: the delivery charge

Conditions: the delivery method (standard, express, pickup), whether the discounted amount reaches
$50.00, and whether `FREESHIP` is applied.

| | R1 | R2 | R3 | R4 | R5 | R6 |
|---|:--:|:--:|:--:|:--:|:--:|:--:|
| **Delivery method** | standard | standard | standard | express | express | pickup |
| **Amount ≥ $50.00** | no | yes | no | yes | no | – |
| **`FREESHIP` applied** | no | no | yes | yes | no | – |
| **→ Delivery charge** | $4.99 | $0.00 | $0.00 | $14.99 | $14.99 | $0.00 |

"–" means "does not matter": pickup is free whatever the other conditions are, so those
combinations are **collapsed** into one column.

R4 is the column to notice. A shopper has a large basket *and* a free-delivery code, and still pays
$14.99 because express is never free (FR-PRICE-05). Somebody building the table asks "what about
express with FREESHIP?", and that question, asked before the code is written, is worth more than
the test.

In [`test_decision_tables.py`](../../tests/m02_test_design/test_decision_tables.py) each column is
one line of data, with the rule number in its name:

```python
DELIVERY_RULES = [
    pytest.param("standard", "20.00", None, "4.99", id="R1-standard-small-order"),
    pytest.param("standard", "60.00", None, "0.00", id="R2-standard-over-threshold"),
    pytest.param("standard", "20.00", "FREESHIP", "0.00", id="R3-standard-freeship"),
    pytest.param("express", "60.00", "FREESHIP", "14.99", id="R4-express-is-never-free"),
    pytest.param("express", "20.00", None, "14.99", id="R5-express-small-order"),
    pytest.param("pickup", "20.00", None, "0.00", id="R6-pickup"),
]
```

### How to build one

1. List the **conditions** (inputs that affect the outcome) and the values each can take.
2. List the **actions** (outcomes).
3. Write a column for every combination. With *n* yes/no conditions that is 2ⁿ columns.
4. Fill in the outcome for each from the specification. **Where the specification is silent, you
   have found a gap. Ask.**
5. Collapse columns that differ only in a condition that does not matter.
6. One test per remaining column.

### A table where order matters: card authorisation

FR-PAY-05 says the checks run in a fixed order and the first failure wins. That gives a table with
a staircase shape:

| Number passes Luhn | Expiry parses | Not expired | Security code OK | Provider | → Result |
|:--:|:--:|:--:|:--:|:--:|---|
| no | – | – | – | – | `invalid_number` |
| yes | no | – | – | – | `invalid_expiry` |
| yes | yes | no | – | – | `expired_card` |
| yes | yes | yes | no | – | `invalid_cvc` |
| yes | yes | yes | yes | declines | `card_declined` |
| yes | yes | yes | yes | no funds | `insufficient_funds` |
| yes | yes | yes | yes | approves | `approved` |

and one extra test for the ordering itself: a card that is wrong in three ways reports only the
first (`test_the_first_failing_check_wins`).

> **The Luhn check.** Card numbers carry a check digit. Starting from the right, double every
> second digit; if doubling gives two digits, add them together; sum everything; a valid number's
> total is divisible by 10. It catches typing mistakes, not fraud. `4242 4242 4242 4242` passes;
> change the last digit to 1 and it fails, which is how the "invalid number" test card is made.

---

## 4. State transition testing

### The idea

Some things have a **life cycle**: what you can do next depends on what has already happened. An
order that has shipped cannot be cancelled; one that is merely confirmed can. Model the life cycle
as a **state machine**: states, events, and the transitions events cause.

### Worked example: the order life cycle (FR-ORDER-04)

```text
                 pack              ship               deliver              return
  CONFIRMED ───────────▶ PACKED ───────────▶ SHIPPED ───────────▶ DELIVERED ───────────▶ RETURNED
      │                    │
      │ cancel             │ cancel
      ▼                    ▼
  CANCELLED ◀──────────────┘
```

As a **state table**: rows are states, columns are events, each cell is the resulting state or
"✗" for *not allowed*.

| State ↓ / Event → | pack | ship | deliver | cancel | return |
|---|:--:|:--:|:--:|:--:|:--:|
| **Confirmed** | Packed | ✗ | ✗ | Cancelled | ✗ |
| **Packed** | ✗ | Shipped | ✗ | Cancelled | ✗ |
| **Shipped** | ✗ | ✗ | Delivered | ✗ | ✗ |
| **Delivered** | ✗ | ✗ | ✗ | ✗ | Returned |
| **Cancelled** | ✗ | ✗ | ✗ | ✗ | ✗ |
| **Returned** | ✗ | ✗ | ✗ | ✗ | ✗ |

6 states × 5 events = 30 cells: **6 valid** transitions and **24 invalid** ones.

### What to test

| Coverage | Meaning | Tests here |
|---|---|--:|
| All states | Visit every state at least once | covered by the next row |
| **All valid transitions** | Exercise every arrow | 6 |
| **All invalid transitions** | Try every ✗ and check it is refused | 24 |
| A long path | Walk the longest route start to finish | 1 |

The 24 "✗" cells are where the embarrassing defects live: *cancelled an order that was already
delivered*, *returned an order that never shipped*. They are also the ones people forget, because
the diagram only draws the arrows that exist.

[`test_state_transitions.py`](../../tests/m02_test_design/test_state_transitions.py) generates all
24 from the table instead of writing them by hand:

```python
INVALID = [
    (state, event)
    for state, event in itertools.product(OrderStatus, ORDER_EVENTS)
    if (state, event) not in {(s, e) for s, e, _ in VALID}
]
```

Read it as: "every pairing of a state with an event, except those in the list of valid ones".
Notice that the list of valid transitions is written out **in the test file**, from the
specification, rather than imported from the code under test. If the test borrowed the code's own
table, a transition wrongly added to the code would be wrongly accepted by the test as well.

Other state machines on ForkMart worth modelling: a cart line (absent → present → changed →
removed), a session (guest → signed in → signed out), a promo code (none → applied → applied but
not qualifying → removed), a payment (none → authorised → spent).

---

## 5. Combinations

Pricing depends on the basket, the promo code, the delivery method and the country, all at once.
There are three honest strategies, and
[`test_pricing_combinations.py`](../../tests/m02_test_design/test_pricing_combinations.py) uses all three.

### 5.1 Worked examples

A few baskets calculated by hand, with the arithmetic written in the test so a reviewer can check it:

```python
def test_worked_example_mugs_to_the_us_with_welcome10():
    """
    2 x Ember Ceramic Mug @ 14.50            subtotal   29.00
    WELCOME10: 10% of 29.00                  discount    2.90
    26.10 is below 50.00, standard           delivery    4.99
    US tax 8% of 26.10 = 2.088 -> 2.09       tax         2.09
    29.00 - 2.90 + 4.99 + 2.09               total      33.18
    """
```

Worked examples are the best documentation of a rule that exists. Choose them so that each
exercises several rules at once, including a rounding step.

### 5.2 All combinations, or pairwise

Four promo states × three delivery methods × four countries is 48 combinations. At unit level each
takes microseconds, so this repository simply runs all 48, for four different baskets: 192 tests in
a fraction of a second.

When combinations are too many or too slow (browser × operating system × language × payment
method × device), use **pairwise testing**: choose a set of cases in which every *pair* of values
appears together at least once. Most combination defects are triggered by two factors interacting,
not five, so pairwise finds most of them with a small fraction of the tests. Tools generate the
set; the idea is what you need to know.

| Factors | All combinations | Pairwise needs about |
|---|--:|--:|
| 3 browsers × 3 systems × 4 languages × 3 payment methods | 108 | 12 |

### 5.3 Invariants and the oracle problem

To check 192 totals you need 192 expected totals. Where do they come from? If the test computes
them with the same formula as the production code, it proves only that the code equals itself. This
is the **oracle problem**: an automated check is only as good as its source of expected results.

One answer is to assert **properties that must hold for every basket**, whatever the exact numbers:

```python
# The total is always exactly the sum of its parts.
assert quote.total == quote.subtotal - quote.discount + quote.shipping + quote.tax
# Nothing is ever negative, and a discount never exceeds what was bought.
assert min(quote.subtotal, quote.discount, quote.shipping, quote.tax, quote.total) >= 0
assert quote.discount <= quote.subtotal
# Delivery is either free or the method's list price: there is no third value.
assert quote.shipping in (D("0.00"), SHIPPING_METHODS[method][1])
# A promo code can only ever make an order cheaper (or leave it unchanged).
assert quote.total <= price_cart(lines, None, method, country).total
```

Invariants do not replace worked examples: a consistently wrong tax rate satisfies every one of
them. The combination is what is strong. A few exact examples pin the numbers; invariants sweep the
whole space for anything inconsistent.

A related trick is a **metamorphic** check: you may not know the right answer, but you know how it
must *change* when the input changes. Adding an item can never make the goods cheaper
(`test_adding_an_item_never_makes_the_goods_cheaper`).

### 5.4 Rounding: a boundary inside a calculation

> **FR-PRICE-08** Every amount is rounded half-up to whole cents.

To test rounding, choose inputs whose unrounded result lands just above, exactly on and just below
half a cent, so that different rounding rules give different answers:

| Price | Country | Unrounded tax | Half-up | Truncated | Banker's rounding |
|---:|---|---:|---:|---:|---:|
| $19.99 | US 8% | 1.5992 | **1.60** | 1.59 | 1.60 |
| $0.25 | DE 19% | 0.0475 | **0.05** | 0.04 | 0.05 |
| $0.25 | IN 18% | 0.0450 | **0.05** | 0.04 | 0.04 |
| $14.50 | US 8% | 1.1600 | **1.16** | 1.16 | 1.16 |

Only the third row, an exact half cent, separates half-up from banker's rounding (which rounds an
exact half to the nearest *even* digit). The last row cannot tell any rule from another: a test
using only "nice" prices would pass with broken rounding. **Test data must be chosen to make the wrong implementations fail.**

---

## 6. Experience-based techniques

Techniques derive tests from the specification. Experience finds what the specification forgot.

### Error guessing

Ask "what would a tired programmer get wrong here?" and "what has broken on every project I have
seen?". A starter list:

| Category | Guesses for a shop |
|---|---|
| Nothing | Empty field, empty cart, zero quantity, no country chosen, no search results |
| Too much | 300-character search, 10,000-character message, 100 lines in the cart |
| Wrong shape | Letters in a quantity, a fraction, a negative number, spaces only |
| Special characters | `'`, `"`, `<script>`, `%`, emoji, non-Latin text, a name such as O'Brien |
| Twice | Double-click **Place order**, apply the same code twice, register the same email |
| Out of order | Open checkout with an empty cart, reuse an old payment, press Back after paying |
| Change underneath | Stock sells out while the item is in the cart; a code expires mid-session |
| Somebody else's | Open another shopper's order by changing the number in the address |

Many of these became tests in later modules. `O'Brien` is a real one: this repository's shopper
factory once produced email addresses containing an apostrophe, which the store rightly rejected,
and a test failed about once in fifty runs. See the comment in `framework/data/factories.py`.

### Exploratory testing and checklists

Covered in [Module 03](03-test-documentation-and-bug-reporting.md) with charters and session notes.

---

## Choosing a technique

| The requirement talks about... | Reach for |
|---|---|
| A range, a limit, a minimum, a maximum, "at least", "up to" | EP + BVA |
| "If ... and ... then", several rules that interact, discounts, eligibility | Decision table |
| Status, life cycle, "can only ... when", workflows, sessions | State transition |
| Many independent options (browser, country, method) | Pairwise / all combinations with invariants |
| A calculation | Worked examples + boundary cases for rounding |
| Nothing: the requirement is missing | Error guessing, exploratory testing, and a question to the product owner |

Real features need several at once. Checkout uses all of them.

---

## Try it

| What | Command (same on macOS and Windows) |
|---|---|
| Run the module's tests | `pytest tests/m02_test_design` |
| One line per test, with the case names | `pytest tests/m02_test_design -v` |
| Only the decision-table tests | `pytest tests/m02_test_design/test_decision_tables.py -v` |
| Only tests whose name mentions the threshold | `pytest tests/m02_test_design -k threshold -v` |

Then make a technique earn its keep:

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Switch on the off-by-one defect and rerun | `FORKMART_BUGS=free-shipping-boundary pytest tests/m02_test_design -q` | `$env:FORKMART_BUGS="free-shipping-boundary"; pytest tests/m02_test_design -q; Remove-Item Env:FORKMART_BUGS` |

Exactly one test fails: `test_free_delivery_threshold[exactly-on-the-threshold]`. The two tests
either side of the boundary pass. That single red line is boundary value analysis justified.

## Exercises

1. **EP and BVA.** FR-CHK-02 says a postcode is 3 to 10 characters (letters, digits, spaces or
   hyphens). List the equivalence classes and the boundary values. Compare with the postcode cases
   in `tests/m17_checkout_payments_orders/test_checkout.py`.
2. **Decision table.** Build the table for promotion codes: conditions are the code (`WELCOME10`,
   `SAVE20`, `FREESHIP`, `EXPIRED5`, unknown, empty) and whether the subtotal is at least $100.00.
   Which columns collapse? Check yourself against `test_decision_tables.py`.
3. **State machine.** Draw the states of a *promo code on a cart* (FR-PROMO-04 and FR-PROMO-05):
   none, applied and qualifying, applied but not qualifying. What events move between them? Which
   transitions does `tests/m14_cart_and_promotions/test_cart.py` exercise?
4. **Rounding.** Find a price and a country, other than those in the table above, for which
   truncation and half-up rounding give different tax. (Hint: you need the third decimal to be 5 or more.)
5. **Add a test.** In `test_equivalence_and_boundaries.py`, add a case to
   `test_password_rules` for a password of exactly 8 characters that is all digits. Predict the
   result before you run it.

## Check your understanding

<details><summary>1. A field accepts ages 18 to 65. Which values does three-value BVA test?</summary>

17, 18, 19 and 64, 65, 66.
</details>

<details><summary>2. Why should a test contain only one invalid value?</summary>

Because one rejection can hide another. If two things are wrong and the input is rejected, you
cannot tell which rule fired or whether the second rule works at all.
</details>

<details><summary>3. A rule has four independent yes/no conditions. How many columns has the full decision table, and what do you do about it?</summary>

2⁴ = 16. Then collapse columns where a condition makes no difference to the outcome, which usually
leaves far fewer.
</details>

<details><summary>4. A state machine has 5 states and 4 events, with 7 valid transitions. How many invalid transitions should be tested?</summary>

5 × 4 = 20 cells in the state table; 20 − 7 = 13 invalid transitions.
</details>

<details><summary>5. A test computes the expected total with the same formula the production code uses. What is wrong with that?</summary>

It is the oracle problem: the test would pass even if the formula is wrong, because both sides
share the mistake. Use hand-calculated worked examples, invariants, or an independent source.
</details>

<details><summary>6. Why is $14.50 a poor choice of price for testing tax rounding?</summary>

8% of 14.50 is exactly 1.16: nothing needs rounding, so every rounding rule gives the same answer
and a broken rule would not be detected.
</details>

## Common mistakes

- Testing only values from the middle of the valid class.
- Forgetting the invalid classes, or cramming several invalid values into one test.
- Drawing a state diagram and testing only its arrows.
- Deriving expected results from the code being tested.
- Choosing "nice" test data that cannot distinguish a right implementation from a wrong one.
- Re-testing every boundary through the UI instead of at unit level.

## Key takeaways

- EP reduces infinite inputs to a handful of classes; BVA aims at the edges, where defects are.
- Decision tables expose the combinations nobody specified. Building one is itself a test of the requirement.
- For life cycles, the invalid transitions matter as much as the valid ones.
- Combine exact worked examples with invariants to check large input spaces honestly.
- Choose data that would make a *wrong* implementation fail.

## Next

[Module 03: Test documentation and bug reporting](03-test-documentation-and-bug-reporting.md)
