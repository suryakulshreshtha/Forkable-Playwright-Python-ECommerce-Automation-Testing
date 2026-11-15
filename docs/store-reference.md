# ForkMart reference

Everything a tester needs to know about the system under test, in one place: how to run it, what
is in it, and how to talk to it. The rules it must obey are in
[store-requirements.md](store-requirements.md).

## Contents

1. [Running the store](#1-running-the-store)
2. [Architecture](#2-architecture)
3. [Pages](#3-pages)
4. [Seed data](#4-seed-data)
5. [REST API](#5-rest-api)
6. [Test hooks](#6-test-hooks)
7. [Seeded defects](#7-seeded-defects)
8. [Configuration](#8-configuration)

---

## 1. Running the store

You do not need to start the store to run the tests: pytest starts a private copy for itself. Start
it by hand when you want to explore it in your own browser.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Start | `python -m store` | `python -m store` |
| Start on another port | `python -m store --port 8000` | `python -m store --port 8000` |
| Start with a defect switched on | `FORKMART_BUGS=tax-rounding python -m store` | `$env:FORKMART_BUGS="tax-rounding"; python -m store` |
| Stop | <kbd>Ctrl</kbd>+<kbd>C</kbd> | <kbd>Ctrl</kbd>+<kbd>C</kbd> |
| Run the tests against it | `pytest --base-url http://127.0.0.1:5055` | `pytest --base-url http://127.0.0.1:5055` |

Then open <http://127.0.0.1:5055>. All data is held in memory: stopping the store erases every
account, cart and order, and the next start is factory-fresh.

## 2. Architecture

```text
 Browser                                   ForkMart (one Python process)
┌──────────────────────────┐              ┌───────────────────────────────────────────┐
│ HTML pages               │── GET ──────▶│ store/web.py    HTML pages (Jinja templates)│
│ static/js/*.js           │              │                                             │
│   fetch("/api/...") ─────┼── JSON ─────▶│ store/api.py    REST API under /api         │
│ <iframe> card form ──────┼── JSON ─────▶│                                             │
│ pop-up: ForkPay wallet ──┼── JSON ─────▶│        both call ▼                          │
└──────────────────────────┘              │ store/state.py  Shop: catalogue, carts,     │
                                          │                 users, orders (in memory)   │
                                          │        which calls ▼                        │
                                          │ store/domain.py pure business rules:        │
                                          │                 pricing, promos, cards, ... │
                                          │ store/bugs.py   switchable seeded defects   │
                                          └───────────────────────────────────────────┘
```

Three properties make ForkMart a useful practice target:

| Property | What it lets you practise |
|---|---|
| Business rules live in pure functions (`store/domain.py`) | Unit-level test design: hundreds of cases in milliseconds (Module 02) |
| A complete REST API | API testing, and fast test setup for UI tests (Modules 11 and 16) |
| A mix of server-rendered and client-rendered pages, an iframe, a pop-up, dialogs, downloads, uploads | Every Playwright technique in Modules 07 to 19 |

**Server-rendered pages** arrive complete: home (apart from recommendations), product detail (apart
from reviews), sign in, register, account, order, support, pickup points.
**Client-rendered pages** arrive as a shell that JavaScript fills in from the API: catalogue, cart,
checkout summary. These are where a test must wait correctly.

## 3. Pages

| Path | Page | Things worth knowing |
|---|---|---|
| `/` | Home | Featured products; recommendations load afterwards; ten-minute flash-offer countdown; `/?promo=1` shows a pop-up after 0.6 s |
| `/products` | Catalogue | Search (300 ms debounce, or press Enter), category, sort, in-stock filter, pagination. State is mirrored in the query string. The grid has `aria-busy="true"` while loading |
| `/products/<slug>` | Product detail | Quantity field (1 to 10), wishlist toggle (stored in `localStorage`), reviews load afterwards |
| `/cart` | Cart | Quantity steppers, remove, empty (native confirm dialog), promo code. The cart has `aria-busy="true"` while updating |
| `/checkout` | Checkout | Redirects to `/cart` when the cart is empty. Card form in an iframe. Wallet in a pop-up |
| `/payment/card-frame` | Card form | The document inside the checkout iframe |
| `/payment/wallet` | ForkPay | The document inside the pop-up window |
| `/orders/<id>` | Order | Confirmation, invoice download, cancel (native confirm dialog). 404 for anyone but the owner |
| `/orders/<id>/invoice` | Invoice | Plain-text download |
| `/login`, `/register` | Sign in, register | Ordinary HTML forms (full page reload on submit) |
| `/account` | Account | Requires signing in; lists the shopper's orders |
| `/support` | Support form | File upload, server-side validation |
| `/stores` | Pickup points | Uses the Geolocation API |

Every page has the same header (navigation, cart badge), a cookie notice until dismissed, and a
newsletter form in the footer.

### Test ids

Elements that have no better handle carry a `data-testid` attribute. The most used:

| Test id | Where | What |
|---|---|---|
| `cart-count`, `cart-link` | header | the badge number; the link around it |
| `product-card`, `product-name`, `product-price`, `product-category`, `stock-label` | tiles | one product tile and its parts |
| `product-grid`, `result-count`, `page-status`, `no-results` | catalogue | the grid and its status texts |
| `cart-line`, `unit-price`, `line-quantity`, `line-total` | cart | one row of the cart and its parts |
| `order-summary`, `subtotal`, `discount`, `shipping`, `tax`, `total` | cart, checkout, order | the summary box and its amounts |
| `promo-message`, `free-shipping-note` | cart | feedback on the promo code; "Spend $x more..." |
| `payment-status`, `checkout-error`, `<field>-error` | checkout | payment state; form-level and field-level errors |
| `card-error`, `card-status` | card iframe | result of authorising a card |
| `order-id`, `order-status`, `order-date`, `order-line` | order | parts of the confirmation |
| `toast`, `flash` | any | corner notifications; one-off messages after a redirect |

## 4. Seed data

### Shopper

| Name | Email | Password |
|---|---|---|
| Demo Shopper | `demo@forkmart.test` | `Demo1234!` |

### Products

| Id | Name | Category | Price | Rating | Stock | Featured |
|---:|---|---|---:|---:|---:|:--:|
| 1 | Aurora Wireless Headphones | Electronics | $129.00 | 4.6 | 250 | yes |
| 2 | Pulse Fitness Tracker | Electronics | $79.50 | 4.2 | 250 | |
| 3 | Nimbus Bluetooth Speaker | Electronics | $49.99 | 4.4 | 250 | yes |
| 4 | Volt USB-C Charger 65W | Electronics | $34.00 | 4.7 | 250 | |
| 5 | Lumen 4K Webcam | Electronics | $99.00 | 3.9 | **0** | |
| 6 | Ember Ceramic Mug | Home & Kitchen | $14.50 | 4.8 | 250 | yes |
| 7 | Drift Pour-Over Coffee Set | Home & Kitchen | $59.00 | 4.5 | 250 | |
| 8 | Haven Linen Throw Blanket | Home & Kitchen | $68.00 | 4.3 | **3** | |
| 9 | Sprout Herb Planter Trio | Home & Kitchen | $27.25 | 4.1 | 250 | |
| 10 | Trailhead Rain Jacket | Apparel | $149.00 | 4.4 | 250 | yes |
| 11 | Everyday Cotton Tee | Apparel | $19.99 | 4.0 | 250 | |
| 12 | Summit Merino Beanie | Apparel | $24.00 | 4.6 | 250 | |
| 13 | Waypoint Dot-Grid Notebook | Books & Stationery | $12.00 | 4.7 | 250 | |
| 14 | The Testing Mindset (Paperback) | Books & Stationery | $32.00 | 4.9 | 250 | |

The data was chosen to make interesting tests possible: $49.99 sits one cent under the
free-delivery threshold; $19.99 exposes rounding and floating-point mistakes; one product is sold
out and one is nearly sold out; products 1, 6 and 14 have written reviews (2, 3 and 1).

### Promotion codes

| Code | Effect | Condition |
|---|---|---|
| `WELCOME10` | 10% off | none |
| `SAVE20` | 20% off | subtotal of $100.00 or more |
| `FREESHIP` | free standard delivery | none |
| `EXPIRED5` | none | always refused as expired |

### Delivery methods and tax

| Method | Code | Price | | Country | Code | Tax rate |
|---|---|---:|---|---|---|---:|
| Standard (3-5 working days) | `standard` | $4.99, free from $50.00 | | United States | `US` | 8% |
| Express (next working day) | `express` | $14.99 | | United Kingdom | `GB` | 20% |
| Collect from store | `pickup` | $0.00 | | Germany | `DE` | 19% |
| | | | | India | `IN` | 18% |

### Test cards

None of these is a real card. Use any future expiry date (the suite uses `12/39`) and any 3-digit security code.

| Card number | Outcome |
|---|---|
| `4242 4242 4242 4242` | Approved |
| `4000 0000 0000 0002` | Declined: "Your card was declined." |
| `4000 0000 0000 9995` | Declined: "Your card has insufficient funds." |
| `4242 4242 4242 4241` | Rejected before the provider is asked: fails the Luhn check |

### Pickup points

London (51.5072, −0.1276), Berlin (52.5200, 13.4050), New York (40.7128, −74.0060), Bengaluru (12.9716, 77.5946).

## 5. REST API

Base path `/api`. Requests and responses are JSON. The session (and therefore the cart) is carried
by the `forkmart_session` cookie.

**Conventions**

- Money is a **string** with two decimals (`"14.50"`), never a JSON number.
- Every error has the same shape. `code` is stable and meant for programs; `message` is for people;
  `fields` appears on validation errors only.

  ```json
  {"error": {"code": "invalid_checkout",
             "message": "Please correct the highlighted fields.",
             "fields": {"postcode": "Enter a valid postcode (3 to 10 letters or digits)."}}}
  ```

| Status | Meaning here |
|---:|---|
| 200 | OK |
| 201 | Created (cart line added, account registered, payment authorised, order placed) |
| 204 | Done, nothing to return (logout, test reset) |
| 400 | The query string is malformed (`invalid_sort`, `invalid_pagination`) |
| 401 | Not signed in, or wrong credentials (`auth_required`, `invalid_credentials`) |
| 402 | Payment refused or missing (`card_declined`, `insufficient_funds`, `payment_required`) |
| 404 | No such resource, including other people's orders |
| 405 | That HTTP method is not available on this path |
| 409 | Conflicts with current state: stock, duplicate email, illegal order transition |
| 422 | Well-formed but breaks a business rule (quantity, promo, validation, card format) |

### Endpoints

| Method and path | Purpose | Success | Notable errors |
|---|---|---|---|
| `GET /api/health` | Liveness probe | 200 | |
| `GET /api/products` | List. Query: `q`, `category`, `sort`, `in_stock=1`, `page`, `per_page` (1 to 24, default 6) | 200 `{items, page, per_page, total, pages}` | 400 |
| `GET /api/products/{id}` | One product | 200 | 404 `product_not_found` |
| `GET /api/products/{id}/reviews` | Reviews (slow service) | 200 `{items, count, average}` | 404 |
| `GET /api/recommendations` | Three top-rated purchasable products (slow service) | 200 `{items}` | |
| `POST /api/auth/register` | Body `{name, email, password}`. Signs in | 201 `{user}` | 409 `email_taken`, 422 |
| `POST /api/auth/login` | Body `{email, password}` | 200 `{user}` | 401 `invalid_credentials` |
| `POST /api/auth/logout` | | 204 | |
| `GET /api/auth/me` | The signed-in shopper | 200 `{user}` | 401 `auth_required` |
| `GET /api/cart` | The cart. Query `shipping_method`, `country` price it for checkout | 200 `{lines, item_count, line_count, totals}` | 422 `invalid_country`, `invalid_shipping_method` |
| `POST /api/cart/items` | Body `{product_id, quantity}` (quantity defaults to 1) | 201 cart | 404, 409 `out_of_stock` / `insufficient_stock`, 422 `invalid_quantity` / `quantity_limit` |
| `PATCH /api/cart/items/{id}` | Body `{quantity}`; 0 removes the line | 200 cart | 404 `not_in_cart`, 409, 422 |
| `DELETE /api/cart/items/{id}` | Remove a line (idempotent) | 200 cart | |
| `DELETE /api/cart` | Empty the cart | 200 cart | |
| `POST /api/cart/promo` | Body `{code}` | 200 cart | 422 `promo_missing` / `promo_unknown` / `promo_expired` / `promo_min_subtotal` |
| `DELETE /api/cart/promo` | Remove the code | 200 cart | |
| `POST /api/payments/card` | Body `{number, expiry, cvc, name}` | 201 `{token, label}` | 402, 422 |
| `POST /api/payments/wallet` | Approve a wallet payment | 201 `{token, label}` | |
| `POST /api/orders` | Body: `email, full_name, address_line1, city, postcode, country, shipping_method, payment_token` | 201 `{order}` | 402 `payment_required`, 409 stock, 422 `empty_cart` / `invalid_checkout` |
| `GET /api/orders` | My orders, newest first | 200 `{items}` | 401 |
| `GET /api/orders/{id}` | One of my orders | 200 `{order}` | 404 `order_not_found` |
| `POST /api/orders/{id}/cancel` | Cancel | 200 `{order}` | 404, 409 `invalid_transition` |
| `POST /api/newsletter` | Body `{email}` | 201 first time, 200 afterwards | 422 `invalid_email` |

The `totals` object: `subtotal, discount, shipping, tax, total, shipping_method, country, promo_code, promo_applied, promo_message, free_shipping_gap`.

Try it from a terminal (start the store first):

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Health | `curl http://127.0.0.1:5055/api/health` | `curl.exe http://127.0.0.1:5055/api/health` |
| Search | `curl "http://127.0.0.1:5055/api/products?q=mug"` | `curl.exe "http://127.0.0.1:5055/api/products?q=mug"` |

On Windows write `curl.exe`: in Windows PowerShell 5, plain `curl` is an alias for a different command.

## 6. Test hooks

Real teams build endpoints like these into their **test environments** so that tests can put the
system into a known state without clicking through the UI or waiting for the real world. They must
never be reachable in production; ForkMart removes them when started with `FORKMART_TEST_HOOKS=0`.

| Method and path | Purpose |
|---|---|
| `POST /api/test/reset` | Return the whole store to its seed data. Signs everybody out |
| `PUT /api/test/products/{id}/stock` | Body `{stock}`. Set a product's stock |
| `POST /api/test/orders/{id}/events` | Body `{event}`: `pack`, `ship`, `deliver`, `cancel` or `return`. Plays the warehouse |

## 7. Seeded defects

Deliberate, realistic bugs that are **off by default**. Switch them on with the environment
variable `FORKMART_BUGS` (one name, several separated by commas, or `all`).
[Module 20](../course/06-advanced-playwright/20-flaky-tests-and-test-effectiveness.md) uses them to
measure whether a test suite can actually detect defects, and for bug-hunting practice.

| Name | Symptom | Requirement broken |
|---|---|---|
| `free-shipping-boundary` | Free standard delivery starts just above $50.00 instead of at exactly $50.00 | FR-PRICE-04 |
| `tax-rounding` | Tax is rounded down instead of half-up | FR-PRICE-08 |
| `promo-min-spend` | `SAVE20` is accepted below its $100.00 minimum | FR-PROMO-03 |
| `qty-limit` | The server accepts more than 10 of one product | FR-CART-03 |
| `sort-price-desc` | "Price: high to low" sorts low to high | FR-CAT-04 |
| `search-case` | Search becomes case-sensitive | FR-CAT-02 |
| `cart-badge` | The header badge counts lines instead of units (after a page load) | cart badge rule |
| `a11y-label` | The newsletter email field loses its label | NFR-A11Y-01 |

In the source code, every place a defect is wired in is marked with the comment `SEEDED DEFECT`.

## 8. Configuration

| Variable | Default | Effect |
|---|---|---|
| `FORKMART_HOST`, `FORKMART_PORT` | `127.0.0.1`, `5055` | Where `python -m store` listens |
| `FORKMART_LATENCY_MS` | `250` | Artificial delay of the slow endpoints (reviews, recommendations, payments) |
| `FORKMART_TEST_HOOKS` | `1` | `0` removes the `/api/test/...` endpoints |
| `FORKMART_BUGS` | empty | Seeded defects to switch on |
| `FORKMART_BASE_URL` | empty | Tests only: use an already running store instead of starting one |
| `EXPECT_TIMEOUT_MS` | `5000` | Tests only: how long `expect(...)` retries |
| `TEST_DATA_SEED` | random | Tests only: replay the generated test data of an earlier run |
