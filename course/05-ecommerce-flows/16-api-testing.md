# Module 16: API testing

> **Part 5: E-commerce flows** · about 5 hours
> **Code:** [`tests/m16_api_testing/test_api.py`](../../tests/m16_api_testing/test_api.py)
> **Client:** [`framework/api/client.py`](../../framework/api/client.py) · **API reference:** [`docs/store-reference.md`](../../docs/store-reference.md#5-rest-api)

Behind every e-commerce page is an HTTP API that holds the real business rules: what a cart may
contain, who may see an order, whether a card is accepted. API tests check those rules **directly**,
without a browser, so they are fast (this module's 90 tests run in about six seconds on four
workers), precise and independent of how the page looks. In the test pyramid (Module 01) they are the
broad middle layer, and the best place to be *exhaustive*.

## Learning objectives

After this module you can:

1. Send requests with Playwright's `APIRequestContext` and judge status, headers and body.
2. Choose the right **HTTP status code** to expect, and say why it is that one.
3. Check a response's **contract** (fields and types) without hard-coding every value.
4. Test **validation** with a parametrised table of good and bad input.
5. Test **state**: that a refused request changes nothing, and that a token works once.
6. Test **authorisation** and **privacy** across two separate sessions.
7. Combine API set-up with a UI check (the hybrid test).

---

## 1. Playwright is also an HTTP client

You do not need `requests` or `httpx`. Playwright for Python ships an HTTP client,
`APIRequestContext`, which has a cookie jar like a browser's. Two fixtures expose it (Module 11):

| Fixture | Cookie jar | Use it for |
|---|---|---|
| `api` | **Its own**, empty | Pure API tests, where there is no browser (this module) |
| `shop_api` | **Shared with the page** | Setting up state for a browser test (Modules 14, 15, 17) |

Both are the same wrapper class, `ForkMartApi`, over a different client. The wrapper has two layers of
methods, and the module's docstring tells you when to use which:

```python
# Low level: returns the raw response and judges nothing. Use when the test is ABOUT the response.
response = api.post("/api/cart/items", {"product_id": MUG.id, "quantity": 11})
assert response.status == 422

# High level: insists on success and returns the parsed body. Use for set-up.
api.add_to_cart(MUG.id, 2)          # raises ApiError with the URL, status and body if it fails
```

Two facts about Playwright's client are worth knowing. First, it **does not raise on 4xx or 5xx
responses**: an error status is just a response you can examine, which is exactly what you need to test
errors. (The `response.ok` property is `True` for 200 to 299.) Second, passing a Python `dict` as `data`
sends **JSON** with the right `Content-Type`; the module uses a raw string only when it wants to send
*invalid* JSON on purpose (Section 7).

The official reference: <https://playwright.dev/python/docs/api-testing>.

## 2. Conventions: the first tests check the rules of the whole API

Before testing any feature, test the conventions that every client relies on:

* `test_health`: status 200, `{"status": "ok"}`, `Content-Type: application/json`, and
  `Cache-Control: no-store` (a stale cached health check hides an outage).
* `test_unknown_endpoints_answer_404_in_json_not_html`: a client that asks for `/api/no-such-thing` gets
  a **JSON error**, not a web page. Programs cannot parse an HTML 404.
* `test_a_wrong_http_method_answers_405`: `DELETE /api/products` is "method not allowed", not a crash
  and not a silent success.

And the shape of every error, captured once in a helper:

```python
def error_of(response) -> dict:
    body = response.json()
    assert set(body) == {"error"}, body                       # exactly one top-level key
    assert {"code", "message"} <= set(body["error"]), body    # code is for programs, message for people
    return body["error"]
```

Every test that expects an error calls `error_of(...)`, so a single envelope rule is enforced
everywhere without repeating it. This is the helper-function idea of Module 11 applied to assertions.

## 3. Status codes: choosing what to expect

A status code is a **promise to the client about what happened**. Learning to pick the right one
is half of API testing. ForkMart's table (in the reference) is typical:

| Code | Meaning in this API | Example test |
|---:|---|---|
| **200** | OK | patching a quantity |
| **201** | Created | adding a cart line, registering, placing an order |
| **204** | Done, nothing to return | logout |
| **400** | The *request itself* is malformed | `page=0`, `sort=cheapest` |
| **401** | You are not signed in, or the credentials are wrong | `/api/auth/me` as a guest |
| **402** | Payment refused or missing | a declined card, an order with no token |
| **404** | No such thing (including **other people's** orders) | unknown product id |
| **405** | The method is not available on this path | `DELETE /api/products` |
| **409** | Conflicts with the *current state* | sold out, duplicate email, cancelling a shipped order |
| **422** | Well-formed, but breaks a **business rule** | quantity 11, an unknown promo code |

The difficult pairs are **400 versus 422** and **409 versus 422**:

* `400` means "I could not even understand this" (the page number is `"two"`). `422` means "I understood
  it, and the answer is no" (a quantity of 11).
* `409` means "this *would* have worked a moment ago; the **state** of the world is the problem" (the
  stock ran out, the email is taken). `422` means the input is wrong whatever the state.

The tests pin both the number **and** the stable `code` string (`quantity_limit`, `insufficient_stock`),
because the number is coarse and the code is what client programs branch on.

Look at `test_an_unknown_sort_is_a_400_not_a_silent_default`. The name says what the *defect* would be:
a server that quietly falls back to a default sort when it is asked for `sort=cheapest`. That
looks friendly and hides client mistakes. A test that asserts a rejection documents a design decision.

## 4. Contracts: assert the shape, not every value

`test_product_list_shape` is a **contract test**. It does not check that the products are the right ones
(other tests do); it checks what a client program depends on:

```python
assert set(body) == {"items", "page", "per_page", "total", "pages"}
expected_types = {"id": int, "slug": str, "price": str, "rating": float, "in_stock": bool, ...}
for item in body["items"]:
    assert set(item) == set(expected_types)                          # no field missing, none unexpected
    for field, expected_type in expected_types.items():
        assert isinstance(item[field], expected_type), (field, item[field])
    assert MONEY.fullmatch(item["price"])                            # "14.50": a string, two decimals
```

Two details deserve attention.

**Money is a string**, never a JSON number. `0.1 + 0.2` is `0.30000000000000004` in floating point, and
JSON numbers are usually parsed as floats. A string with two decimals is exact. The test makes this
convention explicit, and every cart test compares money as **strings** (`"72.50"`) for the same reason.
The sorting test converts to `float` only to *order* values, which is safe; it never uses `float`
equality for an amount.

**`set(item) == set(expected_types)`** checks both directions: a *missing* field breaks a client, and an
*unexpected new* field might mean a leak. Compare Section 6, where the registration response must contain
exactly `{"id", "name", "email"}`, so that the password hash can never be added by accident.

`test_cart_lifecycle` shows how to handle a value that changes: the line's `stock` depends on what other
tests buy, so the test **pops it and checks only its type** (`isinstance(line.pop("stock"), int)`), then
compares the rest of the line to an exact dictionary. Remove what you cannot predict, assert the rest
exactly.

## 5. Validation as a table

When a rule has many valid and invalid inputs, put them in a parametrised table and assert both the
status and the code. The quantity rules (`FR-CART-02`, `-03`) look like this:

| Quantity sent | Expected | Why this value |
|---|---|---|
| `1` | 201 | lowest valid (boundary) |
| `10` | 201 | highest valid (boundary) |
| `11` | 422 `quantity_limit` | just over |
| `0`, `-1` | 422 `invalid_quantity` | below the minimum |
| `1.5` | 422 `invalid_quantity` | a fraction |
| `"2"` | 422 `invalid_quantity` | wrong **type**: a string |
| `None` | 422 `invalid_quantity` | JSON `null` |
| `True` | 422 `invalid_quantity` | a boolean, which Python treats as the number 1 |

The last three rows are the ones that only an API test can send, because a form field can never
produce a JSON `null` or a boolean. This is the module's central argument in one sentence from its
docstring: **client-side validation is a courtesy; server-side validation is the rule**, because anybody
can call the API directly. Module 14 tested the same limit through the page; here the same rule
is tested against every kind of bad input at a fraction of the cost.

Note what happens after a refusal: `assert api.cart()["lines"] == []`. A rejected request must **change
nothing**. The same check appears wherever a request is refused: a quantity of 11, a stock conflict
(`item_count` stays 2), a failed order (the cart is intact).

The "boolean is a number" row is not hypothetical. In Python, `isinstance(True, int)` is `True`, so a
server written carelessly accepts `true` as a quantity of one. Knowing how the implementation language
behaves lets you choose inputs that distinguish a correct implementation from a plausible wrong one
(error guessing, Module 02).

## 6. Authentication and privacy at the API

The account tests mirror Module 15 at a lower layer, and add what a form cannot show:

* `test_register_login_me_logout` walks the whole lifecycle and checks two security facts: the user
  object has exactly `{"id", "name", "email"}` (**no password or hash ever leaves the server**), and
  after logout `GET /api/auth/me` is `401`.
* `test_wrong_credentials_are_401_with_one_message` compares the two error bodies **with `==`**:
  `error_of(wrong_password) == error_of(unknown_email)`. "Indistinguishable" is a property you test by
  comparing, not by reading two messages and deciding they look alike. (`FR-AUTH-05`.)
* `test_a_duplicate_email_is_a_conflict` expects `409 email_taken`: a state conflict.

Privacy is where API tests shine, because a second visitor costs one line:

```python
stranger = playwright.request.new_context(base_url=base_url)     # a brand-new cookie jar
try:
    response = stranger.get(f"/api/orders/{order['id']}")
    assert response.status == 404
finally:
    stranger.dispose()                                            # always release the client
```

`test_somebody_elses_order_looks_exactly_like_no_order` asks for the order as a stranger, tries to
**cancel** it, and also asks for an order number that never existed, and expects all three to be an
identical `404 order_not_found`. The docstring gives the reason: **a 403 ("forbidden") would confirm that
the order number exists**. Answering 404 for "not yours" and for "not there" means order numbers cannot be probed.
It then asserts the order is `confirmed` still: a failed attack must not have *worked* in some other
way. (Cancelling is a state change, and testing a forbidden state change means checking the state after.)

`test_a_cart_belongs_to_its_session` and `test_a_token_cannot_be_used_from_another_session` apply the
same two-client idea to carts and to payment tokens.

## 7. State, idempotency and robustness

Some rules are about **what happens over time**, not about one request:

| Rule | Test | What it catches |
|---|---|---|
| A refused request changes nothing | `...cannot_sneak_past_the_limit`, stock conflicts | partial updates |
| `DELETE` is **idempotent**: repeating it is not an error | `test_cart_errors_for_things_that_are_not_there` | a client that retries gets a 404 |
| `PATCH quantity: 0` removes the line | `test_patching_quantity_zero_removes_the_line` | an undocumented edge |
| Two additions cannot **add up** past the limit (`FR-CART-03`) | `test_adding_twice_cannot_sneak_past_the_limit`: 6 in the cart, add 5, expect 422 and still 6 | a check on the *request* instead of the *line total* |
| A payment token works **exactly once** | `test_a_payment_token_works_exactly_once` | double charging, replay |
| Stock is checked **again** when the order is placed | `test_stock_is_checked_again_when_the_order_is_placed` | selling what is no longer there |
| Cancelling returns stock; cancelling twice is a 409 | `test_ordering_takes_stock_and_cancelling_returns_it`, `test_cancelling_twice_is_a_conflict` | lost inventory |
| Newsletter subscription is idempotent | `test_newsletter_subscription_is_idempotent`: `201` first, `200` for the same email in capitals | duplicate subscribers |

The stock test is a **race condition** reproduced without any concurrency. An item was in stock when it
went into the cart and has sold out since. The test simulates "since" with the `set_stock` test hook
(Module 11): add 2 to the cart with stock 5, **then** set the stock to 1, then place the order. It must
fail with `409 insufficient_stock` and leave the cart intact (`item_count == 2`). A test hook that
manipulates state *between two steps* is the cleanest way to test a time-dependent rule, with no
`sleep` in sight.

`test_an_order_can_be_cancelled_only_before_it_ships` is the **state-transition** technique of
Module 02: four states (confirmed, packed, shipped, delivered), one parametrised test, and the expected
`can_cancel` flag *and* the status of the cancel request (200 or 409 `invalid_transition`) for each. The
`/api/test/orders/{id}/events` hook plays the warehouse, so no parcel has to ship.

### A test that records a questionable behaviour

Read `test_a_malformed_body_is_handled_not_a_500` closely:

```python
response = api.request.post("/api/cart/items", data="{not json", headers={"Content-Type": "application/json"})
assert response.status == 404          # treated as an empty body: no product_id
assert error_of(response)["code"] == "product_not_found"
```

The point of the test is "never a 500" (a crash). But the behaviour it *pins* is arguably wrong: malformed
JSON is the textbook case for **400**, and the code `product_not_found` is misleading. This is a
**characterisation test**: it records what the system does now, so that a change is noticed, without
claiming that behaviour is ideal. Honest test suites contain a few of these; they should say so (as
this one does in its comment) and be listed as improvement candidates (Exercise 6).

## 8. Money and payments

Pricing is tested in three places, each for a different reason:

* `test_promo_codes`: five rows (`welcome10` lower-case, an unknown code, an expired code, an empty
  one, `SAVE20` below its minimum) assert status and code, and the success row asserts the exact totals:
  discount `"2.90"`, total `"31.09"`.
* `test_the_cart_can_be_priced_for_a_destination`: the same $29.00 basket is priced for four countries and
  four delivery methods. The arithmetic is in the table, and you can check it by hand:

| Country | Method | Tax | Shipping | Total |
|---|---|---:|---:|---:|
| US | standard | 2.32 (8% of 29.00) | 4.99 | 36.31 |
| GB | standard | 5.80 (20%) | 4.99 | 39.79 |
| DE | express | 5.51 (19%) | 14.99 | 49.50 |
| IN | pickup | 5.22 (18%) | 0.00 | 34.22 |

(8% of 29.00 is 2.32 exactly. 19% of 29.00 is 5.51 exactly. These were chosen so that no rounding is
involved; the half-up rounding rule of `FR-PRICE-08` is tested in Module 02's unit tests and in the
hybrid test below.)

* `test_api_setup_then_ui_verification`, the last test, is the **hybrid** pattern. Three API calls build
  an order (3 × $19.99 tees, `WELCOME10`, express delivery to Germany); the **browser** then opens the
  order page and checks each figure. The comment in the test does the arithmetic:

```text
3 × 19.99                       = 59.97
10% off = 5.997                 -> 6.00      (half-up rounding)
59.97 − 6.00                    = 53.97
express delivery                = 14.99
19% tax on 53.97 = 10.2543      -> 10.25     (delivery is not taxed)
59.97 − 6.00 + 14.99 + 10.25    = 79.21
```

The last line, `assert order["totals"]["total"] == "79.21"`, checks that **the API and the page agree**. That is
a **consistency** check across layers, and it is the most useful thing a hybrid test can do.

Payment tests (`test_a_card_authorisation_returns_a_token_not_the_card`, `test_refused_cards`) check
that the card number is **never echoed** (`"4242 4242" not in response.text()`), that the token has the
documented format (`tok_` plus 24 hexadecimal characters; a `re.fullmatch`), and that each test card
from the reference produces its own status and code (402 for declined and insufficient funds, 422 for an
expired card and an invalid number). The distinction is meaningful: *the bank said no* (402) versus *you
sent a malformed card* (422).

## 9. Does this test have teeth? Real results

This module has no seeded defect, so the experiments edit the store itself. Each was made on a scratch
copy of the repository, one change at a time, running only this module:

| Change made to the store | Tests that fail |
|---|---|
| Do not delete a payment token after an order (`store/state.py`, the `del self.payment_tokens[...]` line) | `test_a_payment_token_works_exactly_once` (1) |
| Accept a payment token from any session (drop the `payment["session_id"] != session_id` condition) | `test_a_token_cannot_be_used_from_another_session` (1) |
| Skip the stock re-check inside order placement | `test_stock_is_checked_again_when_the_order_is_placed` (1) |
| Answer a stranger with a different error from "not found" (`_owned_order` in `store/api.py`) | `test_somebody_elses_order_looks_exactly_like_no_order` (1) |
| Let anyone read any order through the API (`if not owns:` becomes `if False:`) | the same test (1) |

Each rule has **exactly one** test guarding it, and each test catches exactly the rule it names. That is
good diagnosis, but it also means a single weakened test would leave a hole, which is why the names
state the rule in full.

One experiment taught a different lesson. Changing the *similar* check in `store/web.py`, which guards
the order **page**, left all 90 API tests green, because the page has its own copy of the rule. That path is protected
by a *browser* test in Module 17 (`stranger.goto(...)` on the order page and its invoice). Two code paths
need two tests; **an API test does not prove the web page is safe**.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m16_api_testing -v` | `pytest tests\m16_api_testing -v` |
| Run it in parallel | `pytest tests/m16_api_testing -n 4` | `pytest tests\m16_api_testing -n 4` |
| Only the order tests | `pytest tests/m16_api_testing -k order` | the same |
| Restore edits to the store | `git restore store/` | `git restore store/` |

Expect **90 passed**. (Add `--browser-channel chrome` if you did not install Playwright's own browsers.
The tests need no browser *window*, but the pytest-playwright plugin still starts one for the final
hybrid test.)

## 10. Explore the API by hand first

A tester explores before automating. With the store running (`python -m store`):

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Health | `curl -i http://127.0.0.1:5055/api/health` | `curl.exe -i http://127.0.0.1:5055/api/health` |
| Search | `curl "http://127.0.0.1:5055/api/products?q=usb"` | `curl.exe "http://127.0.0.1:5055/api/products?q=usb"` |
| A bad page | `curl -i "http://127.0.0.1:5055/api/products?page=0"` | `curl.exe -i "http://127.0.0.1:5055/api/products?page=0"` |
| One product | `curl http://127.0.0.1:5055/api/products/6` | `curl.exe http://127.0.0.1:5055/api/products/6` |

`-i` prints the status line and headers, which is half of what an API test asserts. On Windows write
`curl.exe`: in Windows PowerShell 5 plain `curl` is an alias for a different command. A GUI client such
as Postman or Bruno does the same job, but `curl` is everywhere and goes straight into a bug report.

## Exercises

1. **Explore first.** Use `curl -i` on five endpoints and write down each status, the `Content-Type`
   and the error shape. Find one response the reference does not describe.
2. **Break it, watch it.** Make two of Section 9's changes yourself and confirm the named test fails.
   Restore with `git restore store/`.
3. **Write a contract test.** Add `test_order_shape`: place an order and assert the exact set of
   keys of `order` and the type of each. Which keys would a mobile app depend on?
4. **Boundary values.** `per_page` accepts 1 to 24. For each row of `test_invalid_pagination_is_a_400`, say
   whether it probes a *boundary* or a *type*. Find where the valid edges (1 and 24) are tested. Then add
   two classes the table lacks, `page=1.5` and `per_page=-5`, predicting the status and code first.
5. **A new quantity row.** Add `10.0` (a JSON number that *is* a whole number) to the quantity table.
   Predict the result, then run it. Is the answer defensible? Is the *message* accurate? Decide whether
   it is a bug, a design choice or worth a note in the requirements.
6. **The characterisation test.** Write the bug report (Module 03) for malformed JSON answering 404
   `product_not_found`. State the expected behaviour and cite the status-code table. Would you change
   the test now, or after the fix?
7. **Idempotency.** `POST /api/cart/items` twice with the same body adds two. `DELETE` twice is fine.
   Which other endpoint here is safe to retry? Which is not? Why does this matter to a mobile app on a bad network?
8. **Pick the layer.** For each rule below, name the cheapest layer that can test it *fully* and say
   what (if anything) must still be checked in the browser: *promo case-insensitivity*, *a token works once*,
   *the badge counts units*.

## Check your understanding

1. Why does Playwright's API client not raise on a 404, and why does that suit testing?
2. When do you use `api` and when `shop_api`?
3. What is the difference between 400 and 422, and between 409 and 422?
4. Why do tests compare money as strings?
5. Why is "not yours" answered with 404 and not 403?
6. What does a *contract test* check, and what does it deliberately leave to other tests?
7. How does `test_stock_is_checked_again_when_the_order_is_placed` create a race without threads or sleeps?
8. Why can the quantity table send inputs the page cannot, and why does that matter?

<details>
<summary>Answers</summary>

1. An error status is a normal, interesting response when you are testing errors. A client that threw on
   every 4xx could not test them. The high-level wrapper methods raise explicitly when a *setup* call fails.
2. `api` for tests with no browser (own cookie jar); `shop_api` to prepare state for a page (shared cookies).
3. 400: the request is malformed. 422: well-formed but breaks a rule. 409: the *current state* conflicts
   (stock, duplicate); 422: wrong whatever the state.
4. JSON numbers are usually floats, which cannot represent most decimal amounts exactly. A string is exact.
5. A 403 would confirm that the order number exists. Answering 404 for both prevents probing.
6. The names, types and presence of the fields a client relies on. The *correct values* are left to feature tests.
7. It changes the stock with a test hook *between* adding to the cart and ordering.
8. A form cannot send `null`, a boolean or a string for a number. A server that trusts the page's validation is
   open to anyone with a command line.
</details>

## Common mistakes

* **Asserting only the status**, not the error code or that nothing changed.
* **Using the UI to set up** what an API call could set up in a millisecond.
* **Comparing money as floats.**
* **Checking the happy path of authorisation** and never trying the second user.
* **Reading two error messages and deciding they are "the same"** instead of comparing them.
* **Hard-coding values that change** (stock) instead of checking their type.
* **Forgetting to `dispose()`** a client you created by hand.
* **Treating a green API suite as proof the page is safe.**

## Key takeaways

* API tests are the cheap, precise, exhaustive layer; use them for rules, not for looks.
* Assert status **and** stable error code **and** the state afterwards.
* Choose status codes deliberately: 400, 401, 402, 404, 409, 422 each promise something different.
* Contracts: exact set of fields, the types, money as strings.
* Two clients are two visitors; use them for privacy, ownership and token tests.
* Use test hooks to create time-dependent situations without sleeping.
* Hybrid tests set up by API, check in the browser, and compare the two.

## Further reading

* Playwright, API testing: <https://playwright.dev/python/docs/api-testing>
* Playwright, `APIRequestContext`: <https://playwright.dev/python/docs/api/class-apirequestcontext>
* MDN, HTTP status codes: <https://developer.mozilla.org/en-US/docs/Web/HTTP/Status>
* MDN, Idempotent: <https://developer.mozilla.org/en-US/docs/Glossary/Idempotent>
* OWASP, API Security Top 10: <https://owasp.org/API-Security/>

## Next

[Module 17: Checkout, payments and orders](17-checkout-payments-orders.md)
