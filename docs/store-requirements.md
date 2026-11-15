# ForkMart requirements specification

ForkMart is the fictional online store this course tests. This document is its **specification**:
the statement of what the store is supposed to do. Every test in the repository checks the store
against a line in this file, and quotes that line's identifier.

Why a course about test automation ships a specification:

- A test compares what the software **does** with what it **should do**. Without a written "should",
  a tester can only compare the software with their own guess.
- Identifiers such as `FR-PRICE-04` let you trace a requirement to the code that implements it and
  to the tests that verify it. That three-way link is called **traceability**
  ([Module 03](../course/01-testing-foundations/03-test-documentation-and-bug-reporting.md)).
- The link is enforced: `tests/m20_reliability/test_suite_health.py` fails if a requirement here has
  no test, or if a test quotes an identifier that does not exist here.

**Reading the identifiers.** `FR` is a functional requirement (something the store does). `NFR` is a
non-functional requirement (a quality the store has, such as accessibility). The middle part is the
feature area; the number is a sequence within it.

Companion document: [store-reference.md](store-reference.md) lists the pages, API endpoints, seed data and test cards.

---

## 1. Catalogue

| ID | Requirement |
|---|---|
| FR-CAT-01 | The catalogue lists every product with its name, category, rating, price and availability. |
| FR-CAT-02 | Search matches the text against product **names and descriptions**, ignores upper/lower case and ignores leading and trailing spaces. A search with no matches shows an explanatory message. |
| FR-CAT-03 | The catalogue can be filtered by one category and by "in stock only". Filters combine with each other and with search. |
| FR-CAT-04 | The catalogue can be sorted by: Featured (default), Price low to high, Price high to low, Name A to Z, Top rated. Sorting applies to the whole result set, not to one page. |
| FR-CAT-05 | Results are shown six to a page with Previous / Next controls. Changing search, filter or sort returns to page 1. |
| FR-CAT-06 | Availability is labelled "In stock" (more than 5 units), "Only *n* left" (1 to 5 units) or "Out of stock" (0 units). An out-of-stock product cannot be added to the cart. |
| FR-CAT-07 | Search, filters, sort and page are reflected in the address bar, so a view can be bookmarked, shared and reloaded. |

## 2. Cart

| ID | Requirement |
|---|---|
| FR-CART-01 | A product can be added to the cart from a product tile (quantity 1) or from its product page (chosen quantity). Adding a product that is already in the cart increases that line's quantity. |
| FR-CART-02 | A line's quantity is a whole number of at least 1. |
| FR-CART-03 | A line's quantity is at most 10. The limit applies to the line total, however many separate additions made it up. |
| FR-CART-04 | A line's quantity never exceeds the units in stock. |
| FR-CART-05 | In the cart a shopper can change a quantity, remove a line, and empty the cart. Emptying the cart asks for confirmation first. A rejected change leaves the cart exactly as it was and says why. |
| FR-CART-06 | The cart survives page reloads and signing in or out. |
| FR-CART-07 | A cart is private to the visitor who created it. |

The cart badge in the header shows the total number of **units** (3 mugs and 1 notebook are 4).

## 3. Promotion codes

| ID | Requirement |
|---|---|
| FR-PROMO-01 | Codes are not case-sensitive, and surrounding spaces are ignored. |
| FR-PROMO-02 | An unknown code, an expired code and an empty code are each refused with a specific message. |
| FR-PROMO-03 | `SAVE20` can only be applied when the subtotal is $100.00 or more. |
| FR-PROMO-04 | If the basket changes so that an applied code no longer qualifies, the code stays attached but gives no benefit, and the shopper is told why. If the basket qualifies again, the benefit returns. |
| FR-PROMO-05 | Only one code applies at a time. Applying a second code replaces the first. |

Codes: `WELCOME10` (10% off), `SAVE20` (20% off, minimum subtotal $100.00), `FREESHIP` (free standard delivery), `EXPIRED5` (expired).

## 4. Pricing

The **order** of these rules is part of the specification: applying them in a different order gives a different total.

| ID | Requirement |
|---|---|
| FR-PRICE-01 | Subtotal = the sum of unit price × quantity over all lines. |
| FR-PRICE-02 | Discount = the percentage of an applied code, calculated on the subtotal. |
| FR-PRICE-03 | Delivery is charged by method: Standard $4.99, Express $14.99, Collect from store $0.00. |
| FR-PRICE-04 | Standard delivery is free when (subtotal − discount) is **$50.00 or more**. |
| FR-PRICE-05 | `FREESHIP` makes standard delivery free at any order value. Express delivery is never free. |
| FR-PRICE-06 | Tax = the destination country's rate × (subtotal − discount). Delivery is not taxed. Rates: US 8%, GB 20%, DE 19%, IN 18%. No tax is shown until a country is chosen. |
| FR-PRICE-07 | Total = subtotal − discount + delivery + tax. |
| FR-PRICE-08 | Every amount is rounded **half-up** to whole cents at the point it is calculated, and is displayed with two decimals and a thousands separator ($1,290.00). |

## 5. Accounts

| ID | Requirement |
|---|---|
| FR-AUTH-01 | A visitor can register with a name (2+ characters), an email address and a password, and is signed in afterwards. |
| FR-AUTH-02 | An email address can be registered once only, regardless of upper/lower case. |
| FR-AUTH-03 | A password has at least 8 characters, at least one letter and at least one digit. Every broken rule is reported together. The password must be typed twice and both must match. |
| FR-AUTH-04 | A registered shopper signs in with email and password. The email is not case-sensitive; the password is. |
| FR-AUTH-05 | A failed sign-in always shows the same message, "Invalid email or password.", so the form cannot be used to discover which emails have accounts. The email typed is kept; the password is not. |
| FR-AUTH-06 | The account page requires signing in. A guest is sent to the sign-in page and, after signing in, back to the page they asked for. |
| FR-AUTH-07 | A shopper can sign out, after which account pages are closed to them again. |
| FR-AUTH-08 | The session cookie is `HttpOnly` and `SameSite=Lax`. The return address after sign-in is only followed when it is a path on this site. |

## 6. Checkout

| ID | Requirement |
|---|---|
| FR-CHK-01 | Checkout requires a cart with at least one item. Opening it with an empty cart returns the shopper to the cart with a message. |
| FR-CHK-02 | Required: email, full name (2+ characters), street address (3+), town or city (2+), postcode (3 to 10 letters, digits, spaces or hyphens), country (US, GB, DE or IN) and delivery method. |
| FR-CHK-03 | Every invalid field is reported at once, each next to its field. What the shopper typed is kept. A validation error does not consume the payment authorisation. |
| FR-CHK-04 | For a signed-in shopper, email and full name are filled in already. |
| FR-CHK-05 | The order summary is re-priced whenever the country or delivery method changes. |
| FR-CHK-06 | Checkout does not require an account (guest checkout). |

## 7. Payments

| ID | Requirement |
|---|---|
| FR-PAY-01 | A card number must pass the Luhn check and be 13 to 19 digits long. Spaces and hyphens are ignored. |
| FR-PAY-02 | The expiry date is written MM/YY (or MM/YYYY). A card is valid until the last day of its expiry month. |
| FR-PAY-03 | The security code is 3 or 4 digits. The name on the card is required. |
| FR-PAY-04 | The payment provider may decline a valid card ("declined", "insufficient funds"). The shopper is told and can try another card. |
| FR-PAY-05 | Card checks run in the order: number, expiry format, expiry date, security code, provider decision. The first failure is the one reported. |
| FR-PAY-06 | A shopper can pay with the ForkPay wallet instead, which is approved in a separate window showing the amount to be paid. |
| FR-PAY-07 | A successful authorisation produces a single-use payment token bound to the shopper's session. The card form is hosted in an iframe; the card number never passes through the store's own pages and is never returned by the API. An order cannot be placed without a valid token. |

## 8. Orders

| ID | Requirement |
|---|---|
| FR-ORDER-01 | Placing an order creates an order numbered `FM-` followed by six digits, with status Confirmed, and shows a confirmation with items, totals, address, delivery method and payment method. |
| FR-ORDER-02 | Placing an order reduces stock by the quantities ordered and empties the cart. |
| FR-ORDER-03 | Stock is checked again at the moment the order is placed. If an item is no longer available the order is refused and the cart is left intact. |
| FR-ORDER-04 | An order moves through: Confirmed → Packed → Shipped → Delivered → Returned. It can be Cancelled from Confirmed or Packed only. No other transition is possible. |
| FR-ORDER-05 | Cancelling an order returns its items to stock. Cancellation asks for confirmation first. |
| FR-ORDER-06 | An invoice can be downloaded as a text file named `invoice-<order number>.txt`. |
| FR-ORDER-07 | An order, its invoice and its actions are available only to the shopper who placed it. For anybody else the order behaves exactly as if it did not exist (404). A signed-in shopper's account page lists their own orders, newest first. |

## 9. Other features

| ID | Requirement |
|---|---|
| FR-STORE-01 | The pickup-points page can name the nearest pickup point using the browser's location. If the location is unavailable or refused, the shopper is told to choose from the list. |
| FR-SUP-01 | The support form requires a name, a valid email, a topic and a message of at least 10 characters, and confirms with a ticket number `SUP-` followed by four digits. |
| FR-SUP-02 | An optional attachment must be a PNG, JPG or PDF of at most 1 MB (1,048,576 bytes). |
| FR-NEWS-01 | A visitor can subscribe to the newsletter with a valid email address. Subscribing twice is harmless and says so. |

## 10. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-A11Y-01 | Every page, in the light and the dark theme, passes an automated accessibility scan (axe-core) with no violations. |
| NFR-A11Y-02 | Every function is operable with a keyboard alone, with a visible focus indicator. Errors are announced to assistive technology, and form fields are programmatically linked to their labels and error messages. |
| NFR-RESP-01 | The store is usable on a screen 390 pixels wide: no horizontal scrolling, and the navigation collapses behind a "Menu" button. |
| NFR-I18N-01 | Dates and times are shown in the visitor's own locale and time zone. |
| NFR-SEC-01 | Text supplied by users or by other services is always displayed as text and never interpreted as HTML or script. |
| NFR-REL-01 | A failure of a secondary service (reviews, recommendations) is reported in place and never prevents browsing or buying. |
| NFR-UX-01 | The store follows the system's light or dark colour-scheme preference. |
