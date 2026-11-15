# Module 17: Checkout, payments and orders

> **Part 5: E-commerce flows** · about 6 hours
> **Code:** [`tests/m17_checkout_payments_orders/test_checkout.py`](../../tests/m17_checkout_payments_orders/test_checkout.py)
> **Page objects:** [`checkout_page.py`](../../framework/pages/checkout_page.py), [`order_page.py`](../../framework/pages/order_page.py)
> **Requirements:** `FR-CHK-01` to `FR-CHK-06`, `FR-PAY-01` to `FR-PAY-07`, `FR-PRICE-06` to `FR-PRICE-08`, `FR-ORDER-01` to `FR-ORDER-07` in [`docs/store-requirements.md`](../../docs/store-requirements.md)

Checkout is where the shop is paid, so it is where a defect costs the most and where testing should be
deepest. It is also the first page in this course that needs three **awkward browser features** at
once: an **iframe** (the card form), a **pop-up window** (the wallet) and a **file download** (the
invoice). By the end of this module you will have tested every step from "Place order" to a cancelled
order, and you will know where the safety nets are and where they have holes.

## Learning objectives

After this module you can:

1. Test a form with many rules: all-empty, one-invalid-at-a-time, and valid formats.
2. Work **inside an iframe** with `frame_locator`.
3. Handle a **pop-up window** with `expect_popup`, and a **download** with `expect_download`.
4. Check that **what was promised is what is charged**, across two pages.
5. Test a **failed payment** and recovery, and a **race** (an item sells out mid-checkout).
6. Test an order's **life cycle**, cancellation and **privacy**.
7. Read a defect map and say honestly which risks have one test, many tests, or none.

---

## 1. The map of checkout

Plan before you write. Draw the journey and list what can fail at each step:

| Step | What the shopper does | What can go wrong | Section |
|---|---|---|---|
| 1. Enter | Opens `/checkout` | Empty cart still lets you in (`FR-CHK-01`) | 6 |
| 2. Details | Email, name, address, country | Missing or invalid field; data lost after an error (`FR-CHK-02`, `-03`) | 5 |
| 3. Delivery | Chooses a method | Wrong charge; total not re-priced (`FR-CHK-05`) | 3 |
| 4. Tax | Chooses a country | Wrong rate or rounding (`FR-PRICE-06`, `-08`) | 3 |
| 5. Pay | Card (iframe) or wallet (pop-up) | Refusals, double use, card data leaking (`FR-PAY-01` to `-07`) | 4 |
| 6. Place | Presses *Place order* | Charged a different amount; stock oversold (`FR-ORDER-03`) | 2, 6 |
| 7. After | Confirmation, invoice, cancel | Wrong status; someone else sees it (`FR-ORDER-04` to `-07`) | 7 |

Every test in the file is tagged with the requirements it covers (see the headings). The fixture at the
top sets the common start: a cart with **2 × Ember Ceramic Mug ($29.00)**, filled by API (Module 14).

```python
@pytest.fixture
def checkout(page: Page, shop_api: ForkMartApi) -> CheckoutPage:
    shop_api.add_to_cart(MUG.id, 2)
    return CheckoutPage(page).open()
```

## 2. The happy path, asserted to the cent

`test_guest_checkout_with_a_card` is the smoke test, and it follows the shape of every good end-to-end
test: **drive** the journey through the page object (fill contact, fill address, pay, place), then
assert on **what the shopper sees at the end**, not on the steps:

```python
checkout.fill_contact(shopper.email)
checkout.fill_address(address)
checkout.pay_by_card(CARD_VALID)
expect(checkout.card_status).to_have_text("Card ending 4242 authorised.")      # inside the iframe
expect(checkout.payment_status).to_have_text("Card ending 4242 authorised.")   # on the page
order = checkout.place_order()
```

The two `expect` lines check the *same sentence in two places*: inside the card form, and on the main page.
That is the **hand-off**: the iframe told the page that payment is authorised. A test that checked only
the iframe would pass even if the page never heard about it.

After placing the order the test asserts, in turn: the order number matches `FM-` and six digits, the status
is *Confirmed*, the confirmation names the shopper and the email, **one** line contains the mug, the
address and delivery method and payment method are shown, the total is **$36.31** (29.00 + 4.99 delivery
+ 2.32 US tax), and the **cart badge is 0**. Each is a separate promise from the requirements
(`FR-ORDER-01`, `-02`). The last one is easy to forget: placing an order must *empty the cart*.

Two companion tests use the same journey with a twist:

* `test_a_signed_in_shopper_finds_their_details_filled_in` (`FR-CHK-04`): email and name are already
  filled in for a signed-in shopper, and the new order then appears in the account's order list.
* The `placed_order` fixture used by the tests of Section 7 creates its order through the **API**,
  because those tests are about what happens *after* the order, not about placing it. This is
  Module 14's rule again.

## 3. The summary re-prices itself (`FR-CHK-05`, `FR-PRICE-03`, `-06`, `-08`)

The order summary changes whenever the country or delivery method does. The page object makes sure a
test never reads a stale number:

```python
def choose_country(self, country_code: str) -> None:
    self.country_select.select_option(country_code)
    self.summary.wait_until_priced()            # waits for aria-busy to clear, then the total to appear
```

`wait_until_priced` is a **synchronisation point** (Module 09): the page marks the summary busy
(`aria-busy`) while it recalculates, and the page object waits for that to end. `expect(total)` would
retry on its own, but a test's *next action*, such as paying or pressing *Place order*, must not run
against a price that is still changing. `summary.read()` waits for the same signal before parsing
numbers. Put the wait in the page object once, and no test has to remember it.

Three parametrised tables cover the arithmetic. Check any row by hand:

| Country | Tax (on $29.00) | Total (29.00 + 4.99 + tax) |
|---|---:|---:|
| US 8% | $2.32 | $36.31 |
| GB 20% | $5.80 | $39.79 |
| DE 19% | $5.51 | $39.50 |
| IN 18% | $5.22 | $39.21 |

| Delivery | Charge | Total (no tax yet) |
|---|---:|---:|
| Standard | $4.99 | $33.99 |
| Express | $14.99 | $43.99 |
| Collect from store | Free | $29.00 |

`test_tax_waits_for_a_country` checks a **negative**: with no country chosen the tax row says
"Choose a country" and the total has no tax in it (`$33.99`). A shop that guessed a country would be
charging tax that was never agreed.

`test_express_delivery_is_charged_even_on_a_large_order` is an **interaction** test (Module 14 style):
a $129.00 basket with `FREESHIP` ships free *standard*, but **choosing express** must charge $14.99
(`FR-PRICE-05`: express is never free). The two rules meet at one control.

### Rounding: the test that earns its keep

`test_a_promo_code_from_the_cart_carries_into_checkout` does two things at once. A code applied in the
cart (Module 14) survives into checkout, and the arithmetic is awkward on purpose:

```text
29.00 − 2.90 (WELCOME10)       = 26.10
US tax: 8% of 26.10 = 2.088   -> 2.09     (round half up to whole cents, FR-PRICE-08)
26.10 + 4.99 delivery + 2.09   = 33.18
```

2.088 is *not* a clean number, so this is the one test in the browser where **how the tax is rounded**
matters. Tax on $29.00 (2.32, 5.80, 5.51, 5.22) never needs rounding, which is why the tables above could
not tell you whether the rule is right. Section 8 shows what happens when the store rounds *down*:
this test is the only browser test that notices.

## 4. Paying: an iframe, a pop-up and a promise

### The card form lives in an iframe

A payment provider hosts the card fields in another document embedded in your page, so that the card
number never touches the shop's own pages (`FR-PAY-07`). Playwright reaches into it with a
**`FrameLocator`**, defined once in the page object:

```python
self.card_frame = page.frame_locator("iframe[title='Secure card payment']")
self.card_number_input = self.card_frame.get_by_label("Card number")
self.authorise_card_button = self.card_frame.get_by_role("button", name="Authorise card")
```

Locators made from the frame behave like any other (they retry and auto-wait; Module 08/09) and also
wait for the frame itself to load. Always **locate the iframe by a stable attribute**, here its
`title`, which is also what a screen reader announces. A frame you find by position (`nth(1)`)
breaks when the page gains a second one.

`submit_card` clicks the button inside a `with page.expect_response("**/api/payments/card"):` block, so
the test waits for **the provider's answer**, not for a fixed time.

### Seven ways to be refused

`test_a_refused_card_explains_why` is one parametrised test with seven cards:

| Card | Expected message | Rule |
|---|---|---|
| `CARD_DECLINED` | Your card was declined. | the bank said no (`FR-PAY-04`) |
| `CARD_INSUFFICIENT_FUNDS` | Your card has insufficient funds. | the bank said no (`FR-PAY-04`) |
| `CARD_EXPIRED` | Your card has expired. | expiry date in the past (`FR-PAY-02`) |
| `CARD_INVALID_NUMBER` | Card number is invalid. | fails the **Luhn check** (`FR-PAY-01`) |
| CVC `12` | Security code must be 3 or 4 digits. | `FR-PAY-03` |
| Expiry `1239` | Expiry date must be MM/YY. | format (`FR-PAY-02`) |
| Name empty | Enter the name on the card. | `FR-PAY-03` |

The **Luhn check** is a checksum that real card numbers satisfy, which lets a form catch a typo
instantly: `4242 4242 4242 4241` differs from the valid test card by one digit and fails it. Every test
card in `framework/data/cards.py` is a documented **test number**, never a real one.

After *every* row the test checks the aftermath, as in Module 14: the error is shown, the success status
is **hidden**, and the page still says "No payment method authorised yet." A refusal that left the page
believing payment had succeeded would be a free-goods defect. The next test, `test_after_a_decline_...`,
proves **recovery**: decline, then pay with a good card, then the error disappears and the order goes through.

`test_an_order_cannot_be_placed_without_payment` presses *Place order* with a valid form and **no**
authorisation, and expects "Authorise a payment method to continue.", the URL still `/checkout`, and the
button *enabled again* so the shopper can try once more. (The matching API rule is `402 payment_required`
in Module 16.)

### The wallet opens a second window

ForkPay opens in a **pop-up**. A pop-up is a new `Page`, and you must start listening *before* the
click that opens it, or you can miss it:

```python
with self.page.expect_popup() as popup_info:       # start listening
    self.wallet_button.click()                      # ...then do the thing that opens it
popup = popup_info.value                            # a normal Page object
with popup.expect_event("close"):                   # the pop-up closes itself after we click
    popup.get_by_role("button", name="Approve payment").click()
```

Waiting for the pop-up's `close` event ensures the approval has been handed back before the test
continues. Three tests cover the wallet: **approve** it, **cancel** it (the status stays "No payment method
authorised yet."), and **check the pop-up itself**: its `title` is
"ForkPay | Approve payment" and it shows the amount being approved, **$39.79** for a UK order (29.00 + 4.99 +
5.80), by waiting on the pop-up's own `wallet-amount` element. A wallet that asks you to approve a
*different* amount from the one you were quoted is a serious defect, and this test is the only one
that would see it.

### What was promised is what is charged

`test_the_confirmation_shows_what_the_checkout_promised` reads the whole summary **before** paying and
compares it with the summary on the confirmation page:

```python
promised = checkout.summary.read()          # a Totals object of Decimals
...
order = checkout.place_order()
assert order.summary.read() == promised     # the same numbers, whole
expect(order.summary.total).to_have_text("$86.36")   # and an exact figure, worked out by hand
```

The first assertion catches *any* difference without needing a hand calculation (an invariant,
Module 14); the second pins one known-correct value so that "both pages agree on the wrong number" cannot
pass. (3 × $19.99 + $12.00 = $71.97; UK tax 20% = $14.394, rounded to $14.39; collect from store is
free; total $86.36.)

## 5. Forms with many rules (`FR-CHK-02`, `FR-CHK-03`)

The checkout form has six required fields. The module applies three techniques, one after the other:

1. **All empty** (`test_an_empty_form_marks_every_required_field`). Pay by card first (so the order is
   otherwise ready and the form is the only thing under test), press *Place order*, then expect the summary message *and* a message
   next to **each** of the six fields. Also assert `aria-invalid="true"` on a couple of fields: errors must
   reach assistive technology, not just show in red (Module 19).
2. **One at a time** (`test_one_invalid_field_is_reported_on_its_own`). Start from a **fully valid** form
   and break exactly **one** field, then assert that field's message **and that every other field's message
   is empty**. This is the clean way to test that validation messages belong to the right field, and
   it works because the test begins from a known-good state.
3. **Boundaries and valid formats.** Postcodes are 3 to 10 letters, digits, spaces or hyphens:

| Value | Result | Why |
|---|---|---|
| `AB` | error | 2 characters: just under |
| `123` | accepted | 3: the lowest valid |
| `1234567890` | accepted | 10: the highest valid |
| `12345678901` | error | 11: just over |
| `!!` | error | wrong characters |
| `SW1A 1AA`, `560001` | accepted | real formats (UK with a space; Indian) |

The valid rows end with `expect(order.delivery_address).to_contain_text(postcode.upper())`: the
postcode is **stored in capitals** (`SW1A 1AA`), a normalisation worth one assertion.

Finally, `test_fixing_the_form_after_an_error_does_not_need_a_second_payment` verifies a subtle
requirement (`FR-CHK-03`): an invalid email makes the order fail **without consuming the
payment authorisation**. The test pays, submits with a bad email, sees the field error, **fixes only the email**,
and places the order with no second payment. If the authorisation had been burned by the failed
attempt, the shopper would have to type their card again for a typo in an email address, which is a
real conversion killer.

## 6. Stock, empty carts and races (`FR-CHK-01`, `FR-ORDER-03`)

* `test_checkout_with_an_empty_cart_goes_back_to_the_cart`: visiting `/checkout` with nothing in the cart
  redirects to `/cart` with the message "Your cart is empty. Add something before checking out."
  (a guard on direct URL access, which is also how a test or an attacker arrives).
* `test_an_item_that_sells_out_during_checkout` reproduces a **race condition** deterministically: a shopper
  fills the whole form and authorises payment, then, "while they are typing", the `set_stock` hook sets
  the stock to 0 (the *other shopper* bought the last one). Pressing *Place order* must show
  "Sorry, this item is out of stock." and keep the shopper on `/checkout`. Module 16 tests the same rule
  at API level (`409 insufficient_stock`); here you check the **message and the page state**.

The pattern (do step A, **change the world**, do step B) is the most reliable way to test anything
time-dependent, and it uses no `sleep`.

## 7. After the order (`FR-ORDER-04` to `-07`)

**The invoice download.** Clicking a download link starts a file transfer. Playwright models it as a
`Download` object that you get by wrapping the click:

```python
with self.page.expect_download() as download_info:
    self.invoice_link.click()
download = download_info.value
assert download.suggested_filename == f"invoice-{order_id}.txt"      # FR-ORDER-06
download.save_as(tmp_path / download.suggested_filename)             # save it, then read it as text
```

Then the test **opens the file** and checks its content: the order number, the line
`2 x Ember Ceramic Mug @ $14.50 = $29.00`, the billing name and email, and `Total: $39.79`. Checking
only the *filename* would pass for an empty or wrong file. `tmp_path` is a pytest fixture that gives each
test a private temporary folder (Module 05), so downloads never collide or litter the repo.

**Cancelling.** `test_cancelling_an_order` handles the confirmation dialog exactly like Module 14's
"empty cart": *Cancel* at the dialog leaves the status *Confirmed*; *OK* changes it to *Cancelled* and
hides the cancel button.

**The life cycle.** An order moves Confirmed → Packed → Shipped → Delivered → Returned (`FR-ORDER-04`),
and can be cancelled only from the first two. The UI test is **parametrised over the states**:

```python
(["pack"],                          "Packed",    True),
(["pack", "ship"],                  "Shipped",   False),
(["pack", "ship", "deliver"],       "Delivered", False),
(["pack", "ship", "deliver", "return"], "Returned", False),
```

The `events` are sent through the `api.order_event` **test hook** (the warehouse, played by the test), and
then the page is opened to check two things: the **status text** and whether the *Cancel order* button is
visible. The *exact* transition rules (every legal and illegal move) are tested at the cheaper API layer
in Module 16 and at unit level in Module 02; the browser test checks only that **the page shows the
current state faithfully**. That is the layering rule of Module 13 again.

Look at `expect(order.cancel_button).to_be_visible(visible=cancellable)`. The `visible=` argument lets one
assertion express both "shown" and "hidden", which keeps a parametrised test to a single assertion
line.

**Privacy.** The last test opens `/orders/<id>` in a second browser context, as a stranger. It expects a
real **404**, a "Page not found" heading (so the 404 is *rendered*, not a blank page), and a 404 for the
**invoice** URL too. Both matter: the page and the file are two doors, and an attacker will try the
side door.

## 8. Does this test have teeth? Real results

This module is where the two pricing defects live. Each was switched on in turn and run against this
module (46 tests) and also against Module 02, 14 and 16 (together 436 tests) to see *every* net:

| Defect | Module 17 (browser) | Modules 02, 14, 16 |
|---|---|---|
| `tax-rounding` (tax rounded **down**) | `test_a_promo_code_from_the_cart_carries_into_checkout` (1) | 5 unit tests in Module 02: the two `worked_example` tests and three `test_tax_is_rounded_half_up` rows |
| `free-shipping-boundary` (free only *above* $50.00) | **none** | 1 unit test in Module 02: `test_free_delivery_threshold[exactly-on-the-threshold]` |

Read the table the way a test lead reads it:

* `tax-rounding` has **one** browser safety net and no API net at all. The API tests price baskets whose tax
  needs no rounding (Module 16, Section 8), and the hybrid test's `10.2543` rounds to the same
  answer down as up. Only the unit tests (cheap, exact) and the one promo test (a happy accident of the
  chosen numbers) would notice. If someone "simplified" that test's basket, the browser layer would stop
  protecting you and nothing would say so.
* `free-shipping-boundary` has **no browser net by design**: ForkMart has no basket that totals exactly
  $50.00 (Module 14, Section 4). The unit test is the only protection. This is acceptable, but only if
  you *know* it, which is the point of this section.

Counting nets is a habit worth building. A requirement with one net is a risk, even when it is green.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m17_checkout_payments_orders -v` | `pytest tests\m17_checkout_payments_orders -v` |
| In parallel | `pytest tests/m17_checkout_payments_orders -n 4` | `pytest tests\m17_checkout_payments_orders -n 4` |
| Watch the wallet pop-up | `pytest tests/m17_checkout_payments_orders -k wallet --headed --slowmo 700` | the same |
| Switch on a defect | `FORKMART_BUGS=tax-rounding pytest tests/m17_checkout_payments_orders` | `$env:FORKMART_BUGS = "tax-rounding"; pytest tests\m17_checkout_payments_orders` |
| Switch it off | (applied to that command only) | `Remove-Item Env:FORKMART_BUGS` |

Expect **46 passed**. (Add `--browser-channel chrome` if you did not install Playwright's browsers.)
To see the pop-up and the iframe yourself, run the store with `python -m store`, add a product to the
cart and walk through <http://127.0.0.1:5055/checkout>.

## Exercises

1. **Explore first.** Charter (Module 03): *"Explore checkout with unusual addresses, interrupted
   payments and browser navigation to discover lost data or double charges."* Try the Back button after
   placing an order, double-clicking *Place order*, and opening checkout in two tabs. Write down what you
   see and which requirement, if any, speaks to it.
2. **Break it, watch it.** Run Module 17 with `tax-rounding` and with `free-shipping-boundary`. Confirm
   the table in Section 8. Then run Modules 02, 14 and 16 with each. Which layer protects which defect?
3. **Close a hole.** Add a browser test that catches `tax-rounding` **without** a promo code: choose a
   basket and country whose tax is not a whole number of cents. Three Everyday Cotton Tees to the US is
   59.97 × 8% = 4.7976, which rounds half-up to **$4.80** (rounding down gives $4.79). Beware: the same basket
   to Germany gives 11.3943, which is $11.39 *either way*, so it would catch nothing. Switch the defect
   on and confirm that your test fails with "$4.79" on the page. Work out the expected value with
   arithmetic, never by copying what the page shows.
4. **Another boundary.** Add rows to the postcode test for 9 and for 10 characters with a hyphen
   (`1234-56789`). Predict, then run. Do the tests still tell you *which* rule was broken if one fails?
5. **A double click.** Write a test that double-clicks *Place order* (`dblclick()`) for a signed-in
   shopper and asserts that exactly **one** order is listed on the account page afterwards. Predict the
   result, then run it. If it fails, write the bug report (Module 03). If it passes, explain *why*
   (hint: what does the first order consume, Module 16, Section 7?). Does the pass prove the page is safe
   against double submission, or only that the server is?
6. **Test the iframe's isolation.** A requirement says the card number never passes through the store's
   pages. Using `page.content()` or a request listener (Module 18), write a test that the card number
   appears in no request the *main page* makes except the one from the iframe. State what this does and does
   not prove.
7. **Invoice.** Add a test that the invoice of a UK order and a US order show different tax lines. Where
   does the *shared* part of the setup belong, in the test or in a fixture?
8. **Layering.** List every assertion in the file that could instead be a unit or API test. For each, say
   what would be lost by moving it.

## Check your understanding

1. Why does the happy-path test assert the card status *twice*, in two places?
2. How do you interact with elements inside an iframe, and what should you use to find the iframe?
3. Why must `expect_popup` wrap the click and not follow it?
4. Why is `test_one_invalid_field_is_reported_on_its_own` stronger than only testing the empty form?
5. What does "A validation error does not consume the payment authorisation" mean for a shopper, and how
   does the test check it?
6. Why compare `order.summary.read()` with `promised` *and* assert an exact total?
7. Why does one test change the stock *after* the shopper has filled in the form?
8. Why does the privacy test fetch both the order page and the invoice?

<details>
<summary>Answers</summary>

1. The first is inside the iframe (the provider's view), the second on the page (the shop's view). The
   hand-off between them is what could break.
2. A `FrameLocator` from `page.frame_locator(...)`. Find the iframe by a stable attribute such as its
   `title`, never by position.
3. `expect_popup` must already be listening when the click happens, or the new window can open before
   Playwright is watching.
4. It proves each message belongs to its own field and that no *other* field is flagged, starting from a
   known-valid form. The empty-form test cannot show that.
5. A typo in the email must not force the shopper to authorise their card again. The test pays, fails
   validation, fixes only the email, and places the order without paying twice.
6. The comparison catches any disagreement without hand calculation; the exact total catches the case
   where both pages agree on a wrong number.
7. To reproduce a race: the stock changes between the shopper's last action and the final click.
8. Both are separate routes to the same data; protecting only one leaves a side door open.
</details>

## Common mistakes

* **Not waiting for the price to settle** before reading a total.
* **Locating an iframe by position**, or forgetting that elements inside it need the frame locator.
* **Starting `expect_popup` after the click.**
* **Asserting only a download's filename**, not its content.
* **Hand-picking test baskets that never need rounding.**
* **Testing the error message but not that payment status stayed unauthorised.**
* **Starting every checkout test by driving the whole UI** when only two are about the journey.
* **Trusting a green run without counting how many tests would catch each defect.**

## Key takeaways

* A journey test drives with page objects and asserts on what the shopper ends up seeing.
* Iframe: `frame_locator`. Pop-up: `expect_popup`. Download: `expect_download`. Each wraps the action that causes it.
* Promised equals charged: compare the summary across pages, and also pin one exact value.
* Break exactly one field from a valid form to test field-level validation.
* Reproduce races by changing the world between two steps, not by sleeping.
* Choose test data whose arithmetic exercises the rule (a tax of 2.088, not 2.32).
* Count the safety nets under each risk; one net, or none, is a finding.

## Further reading

* Playwright, frames: <https://playwright.dev/python/docs/frames>
* Playwright, pages and pop-ups: <https://playwright.dev/python/docs/pages>
* Playwright, downloads: <https://playwright.dev/python/docs/downloads>
* Playwright, `FrameLocator`: <https://playwright.dev/python/docs/api/class-framelocator>
* Luhn algorithm: <https://en.wikipedia.org/wiki/Luhn_algorithm>
* PCI Security Standards Council (why card forms are hosted by the provider): <https://www.pcisecuritystandards.org/>

## Next

[Module 18: Network mocking and emulation](../06-advanced-playwright/18-network-mocking-and-emulation.md)
