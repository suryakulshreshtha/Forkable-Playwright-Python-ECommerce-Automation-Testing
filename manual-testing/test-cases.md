# Manual test cases: ForkMart 1.0

A manual test case is a recipe precise enough that **two different people following it reach the
same verdict**. Each one states where to start (preconditions), exactly what to do (steps), and
exactly what should happen (expected results). Vague cases such as "check the cart works" cannot
fail, so they cannot find anything.

**How to run these.** Start the store (`python -m store`), open <http://127.0.0.1:5055>, and work
through a case. Record Pass or Fail against every *expected result*, not against the case as a
whole. To start again from clean data, stop and restart the store.

**Anatomy of a test case**

| Field | Purpose |
|---|---|
| ID | Stable handle for reports and traceability |
| Title | What is being verified, phrased as an outcome |
| Requirements | Which lines of the specification this case verifies |
| Priority | P1 = run on every release (smoke), P2 = full regression, P3 = when the area changes |
| Preconditions | The state the system must be in before step 1 |
| Test data | The exact values to use |
| Steps / Expected results | Numbered, one action per step, one observable result per action |
| Automated by | The automated test that performs the same check, if there is one |

Seed data (products, prices, promo codes, test cards) is in
[docs/store-reference.md](../docs/store-reference.md#4-seed-data).

---

## Smoke suite (P1)

### TC-SMOKE-01: A guest can buy a product with a card

| | |
|---|---|
| Requirements | FR-CART-01, FR-CHK-06, FR-PAY-01, FR-PAY-07, FR-ORDER-01, FR-ORDER-02, FR-PRICE-07 |
| Priority | P1 |
| Preconditions | Store freshly started. Not signed in. Cart empty |
| Test data | Product: Ember Ceramic Mug ($14.50). Card `4242 4242 4242 4242`, expiry `12/39`, code `123` |
| Automated by | `tests/m12_page_objects/test_page_objects.py::test_a_guest_finds_a_product_and_buys_it` |

| # | Step | Expected result |
|--:|---|---|
| 1 | Open the home page | "Everyday goods for curious testers" is shown. Cart badge reads 0 |
| 2 | Click **Browse all products** | The catalogue shows 6 products and "14 products" |
| 3 | Type `mug` in **Search products** and press Enter | Exactly one product is listed: Ember Ceramic Mug, $14.50 |
| 4 | Click the product name | The product page opens. Stock label reads "In stock" |
| 5 | Set **Quantity** to 2 and click **Add to cart** | A message confirms "Added 2 × Ember Ceramic Mug to your cart." Cart badge reads 2 |
| 6 | Click **Cart** in the header | One line: quantity 2, line total $29.00. Subtotal $29.00, standard delivery $4.99, estimated total $33.99 |
| 7 | Click **Proceed to checkout** | The checkout page opens. Tax reads "Choose a country" |
| 8 | Enter email `guest@example.test`, name `Gina Guest`, address `1 Test Street`, city `Testville`, postcode `94107`, country **United States** | Tax changes to $2.32. Total changes to $36.31 |
| 9 | In the card form enter the test card and name, click **Authorise card** | "Card ending 4242 authorised." appears in the card form and above it |
| 10 | Click **Place order** | An order page opens with a number of the form `FM-` + six digits, status **Confirmed**, total **$36.31**, payment "Card ending 4242" |
| 11 | Look at the header | Cart badge reads 0 |

### TC-SMOKE-02: A registered shopper can sign in and sign out

| | |
|---|---|
| Requirements | FR-AUTH-04, FR-AUTH-06, FR-AUTH-07 |
| Priority | P1 |
| Test data | `demo@forkmart.test` / `Demo1234!` |
| Automated by | `tests/m15_accounts_and_sessions/test_accounts.py::test_sign_in_with_valid_credentials`, `::test_sign_out` |

| # | Step | Expected result |
|--:|---|---|
| 1 | Open `/account` while signed out | The sign-in page opens instead |
| 2 | Enter the email and password, click **Sign in** | The account page opens: "Signed in as Demo Shopper (demo@forkmart.test)" |
| 3 | Look at the header | **Account** and **Sign out** are shown; **Sign in** is not |
| 4 | Click **Sign out** | The home page shows "You have been signed out." |
| 5 | Open `/account` again | The sign-in page opens |

---

## Catalogue

### TC-CAT-01: Search is case-insensitive and covers descriptions

| | |
|---|---|
| Requirements | FR-CAT-01, FR-CAT-02 |
| Priority | P2 |
| Automated by | `tests/m13_catalogue_and_search/test_catalogue.py::test_search_ignores_case`, `::test_search_also_matches_descriptions` |

| # | Step | Expected result |
|--:|---|---|
| 1 | Open `/products`, search for `MUG` | One result: Ember Ceramic Mug |
| 2 | Search for `mUg` | The same single result |
| 3 | Search for `battery` | Two results: Aurora Wireless Headphones and Nimbus Bluetooth Speaker (neither *name* contains "battery") |
| 4 | Search for `   notebook   ` (spaces before and after) | One result: Waypoint Dot-Grid Notebook |
| 5 | Search for `unicorn` | "No products match your search..." and "0 products". No error |

### TC-CAT-02: Filters, sorting and pagination work together

| | |
|---|---|
| Requirements | FR-CAT-03, FR-CAT-04, FR-CAT-05, FR-CAT-07 |
| Priority | P2 |
| Automated by | `tests/m13_catalogue_and_search/test_catalogue.py` (sorting, filter and address-bar tests) |

| # | Step | Expected result |
|--:|---|---|
| 1 | Open `/products` | "Page 1 of 3". **Previous** is disabled |
| 2 | Choose **Sort by: Price: low to high** | The first product is Waypoint Dot-Grid Notebook ($12.00). Prices never decrease down the page |
| 3 | Click **Next** | "Page 2 of 3". The first price is not lower than the last price on page 1 |
| 4 | Choose **Category: Apparel** | "Page 1 of 1", "3 products": Tee $19.99, Beanie $24.00, Jacket $149.00, in that order |
| 5 | Look at the address bar | It contains `category=Apparel` and `sort=price-asc` |
| 6 | Copy the address into a new tab | The same three products, the same order, the same controls selected |
| 7 | Tick **In stock only**, choose **Category: Electronics** | "4 products". Lumen 4K Webcam is not listed |
| 8 | Click **Clear filters** | "14 products", search box empty, category "All categories", sort "Featured" |

### TC-CAT-03: Availability labels

| | |
|---|---|
| Requirements | FR-CAT-06 |
| Priority | P2 |
| Automated by | `tests/m13_catalogue_and_search/test_catalogue.py::test_stock_label_boundaries` |

| # | Step | Expected result |
|--:|---|---|
| 1 | Open Lumen 4K Webcam | Label "Out of stock". The button reads "Out of stock" and is disabled. Quantity is disabled |
| 2 | Open Haven Linen Throw Blanket | Label "Only 3 left". **Add to cart** is enabled |
| 3 | Open Ember Ceramic Mug | Label "In stock" |

---

## Cart and promotions

### TC-CART-01: Quantity limits

| | |
|---|---|
| Requirements | FR-CART-02, FR-CART-03, FR-CART-04, FR-CART-05 |
| Priority | P2 |
| Preconditions | Cart holds 2 × Ember Ceramic Mug |
| Automated by | `tests/m14_cart_and_promotions/test_cart.py::test_quantity_limits_in_the_cart` |

| # | Step | Expected result |
|--:|---|---|
| 1 | In the cart, type quantity `10`, press Tab | Accepted. Line total $145.00 |
| 2 | Type `11`, press Tab | "You can buy at most 10 of this item per order." Quantity returns to 10 |
| 3 | Type `0`, press Tab | "Quantity must be a whole number of at least 1." Quantity returns to 10 |
| 4 | Click **−** nine times | Quantity 1. The **−** button is now disabled |
| 5 | Add Haven Linen Throw Blanket (3 in stock) and raise its quantity to 4 | "Only 3 left in stock." Quantity stays 3 |
| 6 | Click **Empty cart**, then **Cancel** in the dialog | Nothing changes |
| 7 | Click **Empty cart**, then **OK** | "Your cart is empty." Badge reads 0 |

### TC-CART-02: The cart is persistent and private

| | |
|---|---|
| Requirements | FR-CART-06, FR-CART-07 |
| Priority | P2 |
| Automated by | `tests/m14_cart_and_promotions/test_cart.py` (persistence and isolation tests) |

| # | Step | Expected result |
|--:|---|---|
| 1 | As a guest, add 2 mugs. Reload the page | Badge still reads 2 |
| 2 | Sign in as the demo shopper. Open the cart | The 2 mugs are still there |
| 3 | Open the store in a private (incognito) window | Badge reads 0: a different visitor has a different cart |

### TC-PROMO-01: Promotion codes

| | |
|---|---|
| Requirements | FR-PROMO-01, FR-PROMO-02, FR-PROMO-03, FR-PROMO-04, FR-PROMO-05, FR-PRICE-02 |
| Priority | P2 |
| Preconditions | Cart holds 2 × Ember Ceramic Mug ($29.00) |
| Automated by | `tests/m14_cart_and_promotions/test_cart.py` (promotion tests) |

| # | Step | Expected result |
|--:|---|---|
| 1 | Apply `welcome10` (lower case) | "WELCOME10 applied: 10% off your order." Discount −$2.90. Total $31.09 |
| 2 | Apply `NOSUCHCODE` | "Promo code not recognised." The WELCOME10 discount is unchanged |
| 3 | Apply `EXPIRED5` | "This promo code has expired." |
| 4 | Apply `SAVE20` | "SAVE20 needs a subtotal of $100.00 or more." |
| 5 | Apply `FREESHIP` | Discount row disappears (one code at a time). Standard delivery "Free". Total $29.00 |
| 6 | Click **Remove promo code** | Delivery $4.99. Total $33.99 |
| 7 | Raise the quantity to 7 ($101.50), apply `SAVE20` | Discount −$20.30 |
| 8 | Lower the quantity to 6 ($87.00) | No discount. Message: "SAVE20 needs a subtotal of $100.00 or more." |
| 9 | Raise the quantity to 7 again | The discount −$20.30 returns without re-entering the code |

---

## Pricing

### TC-PRICE-01: Subtotal, delivery and the free-delivery threshold

| | |
|---|---|
| Requirements | FR-PRICE-01, FR-PRICE-03, FR-PRICE-04, FR-PRICE-05 |
| Priority | P1 |
| Automated by | `tests/m02_test_design/test_equivalence_and_boundaries.py::test_free_delivery_threshold`, `tests/m14_cart_and_promotions/test_cart.py::test_cart_totals` |

| # | Step | Expected result |
|--:|---|---|
| 1 | Cart: 1 × Nimbus Bluetooth Speaker ($49.99) | Delivery $4.99. "Spend $0.01 more for free standard delivery." |
| 2 | Add 1 × Waypoint Dot-Grid Notebook ($12.00) | Subtotal $61.99. Delivery "Free". No "Spend..." note |
| 3 | Go to checkout, choose **Express delivery** | Delivery $14.99 (express is never free) |
| 4 | Choose **Collect from store** | Delivery "Free" |

### TC-PRICE-02: Tax and rounding

| | |
|---|---|
| Requirements | FR-PRICE-06, FR-PRICE-07, FR-PRICE-08, FR-CHK-05 |
| Priority | P1 |
| Preconditions | Cart holds 1 × Everyday Cotton Tee ($19.99). At checkout, delivery method **Collect from store** |
| Automated by | `tests/m02_test_design/test_pricing_combinations.py::test_tax_is_rounded_half_up`, `tests/m17_checkout_payments_orders/test_checkout.py::test_tax_by_country` |

| # | Step | Expected result |
|--:|---|---|
| 1 | Before choosing a country | Tax reads "Choose a country" |
| 2 | Choose **United States** (8%) | Tax **$1.60** (1.5992 rounds up, not down to $1.59). Total $21.59 |
| 3 | Choose **United Kingdom** (20%) | Tax $4.00 (3.998 rounds up). Total $23.99 |
| 4 | Choose **Germany** (19%) | Tax $3.80 (3.7981). Total $23.79 |
| 5 | Choose **India** (18%) | Tax $3.60 (3.5982). Total $23.59 |
| 6 | Switch delivery to **Express** | Tax is unchanged: delivery is not taxed. Total rises by exactly $14.99 |

---

## Accounts

### TC-AUTH-01: Registration rules

| | |
|---|---|
| Requirements | FR-AUTH-01, FR-AUTH-02, FR-AUTH-03 |
| Priority | P2 |
| Automated by | `tests/m15_accounts_and_sessions/test_accounts.py` (registration tests) |

| # | Step | Expected result |
|--:|---|---|
| 1 | Register with password `abc12` | "Password must be at least 8 characters." |
| 2 | Register with password `abcdefgh` | "Password must contain a digit." |
| 3 | Register with matching valid password but different confirmation | "Passwords do not match." |
| 4 | After any error | Name and email are still filled in; both password fields are empty |
| 5 | Register with email `DEMO@forkmart.test` | "An account with this email already exists." |
| 6 | Register with a new email and password `Sup3r-Secret!` | The account page opens with "Welcome to ForkMart, *name*!" |

### TC-AUTH-02: Sign-in failures reveal nothing

| | |
|---|---|
| Requirements | FR-AUTH-05, FR-AUTH-08 |
| Priority | P2 |
| Automated by | `tests/m15_accounts_and_sessions/test_accounts.py::test_sign_in_is_refused_with_one_deliberately_vague_message` |

| # | Step | Expected result |
|--:|---|---|
| 1 | Sign in with `demo@forkmart.test` and a wrong password | "Invalid email or password." |
| 2 | Sign in with `nobody@forkmart.test` and any password | Exactly the same message |
| 3 | After each failure | The email is still in its field; the password field is empty |
| 4 | Open `/login?next=https://example.com`, sign in correctly | You land on ForkMart's account page, not on example.com |

---

## Checkout, payments and orders

### TC-CHK-01: Checkout validation

| | |
|---|---|
| Requirements | FR-CHK-01, FR-CHK-02, FR-CHK-03, FR-CHK-04 |
| Priority | P2 |
| Automated by | `tests/m17_checkout_payments_orders/test_checkout.py` (validation tests) |

| # | Step | Expected result |
|--:|---|---|
| 1 | With an empty cart, open `/checkout` | The cart page opens with "Your cart is empty. Add something before checking out." |
| 2 | Add a mug, open checkout, authorise the test card, click **Place order** with every field empty | "Please correct the highlighted fields." A message under each of: email, full name, street address, town or city, postcode, country |
| 3 | Fill every field correctly except postcode `!!` | Only the postcode shows an error |
| 4 | Correct the postcode, click **Place order** | The order is placed **without** authorising the card again |
| 5 | Sign in as the demo shopper, add a mug, open checkout | Email and full name are already filled in |

### TC-PAY-01: Card and wallet payments

| | |
|---|---|
| Requirements | FR-PAY-01, FR-PAY-02, FR-PAY-03, FR-PAY-04, FR-PAY-05, FR-PAY-06, FR-PAY-07 |
| Priority | P1 |
| Preconditions | A mug in the cart; checkout open with a valid address |
| Automated by | `tests/m17_checkout_payments_orders/test_checkout.py` (payment tests), `tests/m02_test_design/test_decision_tables.py::test_card_authorisation_decision_table` |

| # | Step | Expected result |
|--:|---|---|
| 1 | Click **Place order** without paying | "Authorise a payment method to continue." |
| 2 | Card `4242 4242 4242 4241`, `12/39`, `123` | "Card number is invalid." |
| 3 | Card `4242 4242 4242 4242`, `01/20`, `123` | "Your card has expired." |
| 4 | Card `4242 4242 4242 4242`, `12/39`, `12` | "Security code must be 3 or 4 digits." |
| 5 | Card `4242 4242 4242 4241`, `01/20`, `12` (three faults) | Only "Card number is invalid." (the first check wins) |
| 6 | Card `4000 0000 0000 0002`, `12/39`, `123` | "Your card was declined." Payment status still "No payment method authorised yet." |
| 7 | Card `4000 0000 0000 9995`, `12/39`, `123` | "Your card has insufficient funds." |
| 8 | Click **Pay with ForkPay** | A new window opens showing the order total |
| 9 | Click **Cancel** in that window | The window closes. Still no payment authorised |
| 10 | Click **Pay with ForkPay**, then **Approve payment** | The window closes. "ForkPay wallet authorised." |
| 11 | Click **Place order** | Order confirmed. Payment reads "ForkPay wallet" |

### TC-ORDER-01: After the order

| | |
|---|---|
| Requirements | FR-ORDER-03, FR-ORDER-04, FR-ORDER-05, FR-ORDER-06, FR-ORDER-07 |
| Priority | P2 |
| Preconditions | An order placed in this browser. Note its number |
| Automated by | `tests/m17_checkout_payments_orders/test_checkout.py` (order tests), `tests/m02_test_design/test_state_transitions.py` |

| # | Step | Expected result |
|--:|---|---|
| 1 | Click **Download invoice** | A file `invoice-FM-xxxxxx.txt` downloads. It lists the items and the same total as the page |
| 2 | Open the order's address in a private window | "Page not found" |
| 3 | Click **Cancel order**, then **Cancel** in the dialog | Status still Confirmed |
| 4 | Click **Cancel order**, then **OK** | Status **Cancelled**. The cancel button is gone |
| 5 | Open the product that was ordered | Its stock is back to what it was before the order |

Checking that a *shipped* order cannot be cancelled needs the warehouse to ship it. With no
warehouse, use the test hook (see [docs/store-reference.md](../docs/store-reference.md#6-test-hooks)),
or rely on the automated test, which does exactly that.

---

## Other features and qualities

### TC-MISC-01: Support form, pickup points, newsletter

| | |
|---|---|
| Requirements | FR-SUP-01, FR-SUP-02, FR-STORE-01, FR-NEWS-01 |
| Priority | P3 |
| Automated by | `tests/m18_network_and_emulation/test_emulation.py`, `tests/m16_api_testing/test_api.py` |

| # | Step | Expected result |
|--:|---|---|
| 1 | Submit the support form empty | Errors for name, email, topic and message |
| 2 | Fill it in correctly and attach a `.txt` file | "Attach a PNG, JPG or PDF file." Your message is still there |
| 3 | Attach a PDF smaller than 1 MB and send | "Message sent" with a ticket number `SUP-` + four digits and the file name |
| 4 | On **Pickup points**, click **Find my nearest pickup point** and allow location access | The nearest of the four points is named with a distance in km |
| 5 | Repeat, but refuse location access | "We could not get your location. Choose a pickup point from the list." |
| 6 | In the footer, subscribe with `not-an-email` | "Enter a valid email address." |
| 7 | Subscribe with a valid address, then with the same address again | "Thanks for subscribing!" then "You are already subscribed." |

### TC-NFR-01: Accessibility, layout and resilience (manual pass)

| | |
|---|---|
| Requirements | NFR-A11Y-01, NFR-A11Y-02, NFR-RESP-01, NFR-I18N-01, NFR-SEC-01, NFR-REL-01, NFR-UX-01 |
| Priority | P2 |
| Automated by | `tests/m19_visual_and_accessibility/test_accessibility.py`, `tests/m18_network_and_emulation/` |

| # | Step | Expected result |
|--:|---|---|
| 1 | Unplug the mouse. Using Tab, Shift+Tab, Enter and Space only, buy a product | Possible from start to finish. The focused element always has a visible outline |
| 2 | With a screen reader on, add a product with quantity 99 | The error is read out when it appears, without moving focus |
| 3 | Narrow the browser window to phone width | No horizontal scroll bar. Navigation collapses behind **Menu** |
| 4 | Switch the operating system to dark mode | The store switches to a dark theme; all text remains readable |
| 5 | Change the computer's time zone, reload an order page | The order time is shown in the new zone |
| 6 | Search for `<b>bold</b>` | "No products match". Nothing on the page turns bold |
| 7 | In browser developer tools, block the URL pattern `*/reviews`, reload a product page | "Reviews are unavailable right now." with **Try again**. Add to cart still works |
