# Module 18: Network mocking and emulation

> **Part 6: Advanced Playwright** · about 5 hours
> **Code:** [`tests/m18_network_and_emulation/test_network.py`](../../tests/m18_network_and_emulation/test_network.py) and [`test_emulation.py`](../../tests/m18_network_and_emulation/test_emulation.py)
> **Requirements:** `NFR-REL-01`, `NFR-SEC-01`, `NFR-RESP-01`, `NFR-I18N-01`, `NFR-UX-01`, `FR-STORE-01`, `FR-SUP-01`, `FR-SUP-02` in [`docs/store-requirements.md`](../../docs/store-requirements.md)

So far the real store has always answered, the screen has always been a desktop, the clock has always
been now, and the shopper has always been in one place. Real shoppers are on phones, in other
countries, on bad networks, and sometimes the reviews service is down. This module teaches you to
**create those conditions on demand**: control the network between the page and the server, and make the
browser pretend to be somewhere, somebody and some*time* else.

## Learning objectives

After this module you can:

1. Intercept requests with `page.route` and **fulfil**, **abort**, **modify** or **observe** them.
2. Create states the real system cannot easily produce (a failing service, a hostile response).
3. Say when a mock is the right tool, and how to stop a mock from lying to you.
4. Emulate a phone, a locale and time zone, a geolocation, a colour scheme and a **clock**.
5. Test browser storage, file uploads (from disk and from memory) and a file-size boundary.
6. Set context options for one test with a marker.
7. Show that these tests have teeth by breaking the store on purpose.

---

## Part A: Controlling the network

### 1. Why mock when the real store is right there?

The module's docstring answers in one sentence: because some states are **hard, slow or impossible**
to produce on demand. A reviews service that is down. A review containing hostile HTML. A product with
4,000 reviews. A product the warehouse has "only one of" in every category. You can build none of those
by clicking, and some you must not build in a real system.

`page.route(pattern, handler)` puts your test **between the page and the network**. For each matching
request the handler decides what happens, with one of four methods on the `Route` object:

| Method | Effect | Example in this module |
|---|---|---|
| `route.fulfill(...)` | You answer the request yourself (a **mock**) | two invented reviews; a 503 |
| `route.abort()` | The request fails at the network level, with no response at all | recommendations connection dropped |
| `route.continue_()` | Let it through, optionally with changes | (the default if you do nothing) |
| `route.fetch()` | Send it for real, get the real answer, then change it | "make everything scarce" |

Patterns are **globs**: `**/api/products/*/reviews` means any host, then that path with one segment in
the middle. (In a glob `*` matches any characters except `/`, `**` matches anything including `/`,
and `?` matches one character; a regular expression also works, see Section 7.) When several routes match one
request, the **most recently registered** one runs first. (A quick experiment confirms it: with two routes
registered for the reviews address, the second one's answer reached the page.) That is how a single test overrides
an earlier route set up by a fixture. Register routes **before** the action that triggers the request,
or the request will already have gone to the real server.

Official guide: <https://playwright.dev/python/docs/network>.

### 2. Mock a response to create a state

The tee has no reviews. This test gives it two **without touching the store**:

```python
fake = {"items": [{"author": "Mocked Mia", "rating": 5, "text": "Fits perfectly."},
                  {"author": "Stubbed Stan", "rating": 2, "text": "Shrank in the wash."}],
        "count": 2, "average": 3.5}
page.route(REVIEWS, lambda route: route.fulfill(json=fake))
product = ProductPage(page).open_product(PRODUCTS.TEE)
expect(product.reviews_summary).to_have_text("2 reviews, average 3.5 out of 5")
```

`fulfill(json=...)` sets the body, the `Content-Type` and a 200 status for you. Note what this test
checks: the **page's reaction to a response**, in particular how it renders a count and an average.
It does *not* check that the real service computes 3.5.

### 3. Hostile content: a test that needs a mock

`NFR-SEC-01` says text from other services is displayed as text, never run as HTML. How do you test that
the reviews widget is safe if the store would never *let* a hostile review in? Mock the **service**:

```python
hostile = '<img src=x onerror="window.hacked = true"><b>bold</b>'
page.route(REVIEWS, lambda route: route.fulfill(json={"items": [{"author": "Eve", "rating": 1, "text": hostile}], ...}))
product = ProductPage(page).open_product(PRODUCTS.TEE)
expect(product.reviews.get_by_test_id("review-text")).to_have_text(hostile)   # shown literally
assert page.evaluate("window.hacked") is None                                  # and never executed
```

If the page wrote the text into the document as HTML, the broken image would fire `onerror` and set
`window.hacked`. The test asserts the literal text appears (so `<b>` is not turned into bold) **and** that
the script flag was never set. The mock reproduces a compromised or careless upstream service, which is
a real attack route. `page.evaluate` runs JavaScript in the page (Module 10) and returns its result to
Python; an unset property is `None`.

### 4. Failure: the 503, the dropped connection, the 500

A secondary service failing must never block a purchase (`NFR-REL-01`). Three tests simulate three
different failures, and they are **not interchangeable**:

| Test | Failure | What it looks like to the page |
|---|---|---|
| `test_a_failing_service_shows_an_error_and_a_way_to_retry` | `fulfill(status=503, ...)` | A response arrived, with an error status |
| `test_a_dropped_connection` | `route.abort()` | **No response**: the request failed (like a lost connection) |
| `test_the_catalogue_reports_when_products_cannot_be_loaded` | `fulfill(status=500, body="boom")` | A 500 whose body is not even JSON |

Code that handles `503` may still crash on a network error or a body that cannot be parsed, so
each is its own test. Each also asserts what must **keep working**:

```python
expect(product.reviews_error).to_be_visible()
expect(product.reviews_loading).to_be_hidden()              # the spinner must not spin forever
expect(product.add_to_cart_button).to_be_enabled()          # "a broken widget must not break the sale"
```

The first test then makes the service **recover**: `page.unroute(REVIEWS)` removes the mock, the
shopper presses *Retry*, and three real reviews appear. A failure test that never tests the way *back* only
proves half the behaviour. The dropped-connection test also checks that content rendered by the server
(four featured products) is unaffected.

### 5. Modify the real response with `route.fetch()`

Mocking a whole body is brittle: every field you copy is one more thing that breaks when the API
changes. When you need only one thing different, fetch the real response and edit it:

```python
def make_everything_scarce(route: Route) -> None:
    response = route.fetch()                     # the real request, really sent
    body = response.json()
    for item in body["items"]:
        item["stock"], item["stock_label"] = 1, "Only 1 left"
    route.fulfill(response=response, json=body)  # real status and headers, edited body

page.route("**/api/products?*", make_everything_scarce)
```

The page shows "Only 1 left" on every Apparel tile, though the store holds more. `fulfill(response=...)`
keeps the original status and headers and replaces only the body. Prefer this style to
whole-body mocks whenever the **rest** of the response should stay real.

### 6. Observe requests and responses

Sometimes the request *is* the thing under test. Wrap the action in `expect_request`:

```python
with page.expect_request("**/api/cart/items") as request_info:
    product.add_to_cart_button.click()
request = request_info.value
assert request.method == "POST"
assert request.post_data_json == {"product_id": PRODUCTS.MUG.id, "quantity": 4}
assert request.headers["content-type"] == "application/json"
```

This checks that the **UI sent what the user chose** (4 mugs, product 6), which a test of the
final screen cannot prove (a page could send the wrong quantity and the server could correct it).

The same idea tests a **debounce**: the search box waits 300 ms after the last keypress before
searching. The test types `jacket` with a 20 ms delay between letters while counting requests:

```python
page.on("request", lambda request: searches.append(request.url) if "/api/products?" in request.url else None)
catalogue.search_box.press_sequentially("jacket", delay=20)
expect(catalogue.cards).to_have_count(1)
assert len(searches) == 1, searches            # ONE request, not six
```

`page.on("request", ...)` is an **event listener**: it observes every request without changing it. Note the order:
the count assertion waits for the results *first* (the web-first wait), and only then is the list
checked, because asserting `len(searches)` straight after typing would race the debounce timer.

### 7. Block what you do not need

Pictures, fonts and third-party trackers slow a test and tie it to servers you do not control.
`test_block_requests_you_do_not_need` aborts every `.svg` image with a regular expression, **records** what was blocked,
and then checks the page still works: recommendations load, an add-to-cart succeeds. It asserts
`len(blocked) >= 4` so that the test cannot pass vacuously (a pattern that matches nothing would
"work" without blocking anything). **A mock or a block that never fired is a test that proved nothing**:
always assert the route was used.

### 8. Offline

`page.context.set_offline(True)` takes the whole browser context off the network. The test clicks *Add to
cart*, expects the toast "We could not reach ForkMart." with the badge still at 0, goes **back online**, and
clicks again: the same action now succeeds. It tests the failure *and* the recovery, once again.

### 9. The danger of mocks, and the guard

A mock is a **claim about what the real service says**. If the real service changes, the mock keeps
passing, and your test keeps passing, and the product is broken. The last test of the file is the guard:

```python
real = api.get(f"/api/products/{PRODUCTS.MUG.id}/reviews").json()      # no mock: the real thing
assert set(real) == {"items", "count", "average"}
assert set(real["items"][0]) == {"author", "rating", "text"}
```

A **contract test** against the real API (Module 16) keeps the mock honest: if the real shape drifts,
this fails and tells you to update the mock. The rule: **every mock needs a real-API check somewhere that
verifies the shape it imitates.** Used well, mocks create states; used badly, they replace the system you
meant to test.

---

## Part B: Emulating devices, places, times and preferences

A browser context can pretend. Options are set when the context is created. This project's `conftest.py`
pins every context to `en-US` and `UTC`, and one test can override the defaults with a marker:

```python
@pytest.mark.browser_context_args(viewport={"width": 390, "height": 844})
def test_on_a_narrow_screen_the_navigation_collapses_behind_a_menu_button(page): ...
```

For options that change *during* a test there are methods (`page.emulate_media`,
`context.set_geolocation`, `context.set_offline`), and for a different context altogether the
`new_context(**options)` fixture (Module 11).

### 10. Screen size and devices (`NFR-RESP-01`)

```python
@pytest.mark.browser_context_args(viewport={"width": 390, "height": 844})
```

Three tests: on a desktop the menu button is **hidden** and the links are visible (the control
experiment); at 390 pixels wide the links collapse behind a menu button whose `aria-expanded` is `"false"`,
and **pressing it** flips it to `"true"` and shows the links; and a purchase can start on the narrow screen.
That last test ends with one of the most useful responsive checks there is:

```python
overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
assert overflow <= 0, f"the page is {overflow}px wider than the screen"
```

If anything is wider than the screen, the page scrolls sideways on a phone, which is a defect. One line
finds it on every page you point it at.

`playwright.devices["Pixel 7"]` is a **ready-made profile** of viewport, pixel density, touch support and
user agent. The full-device test asserts the viewport, `navigator.maxTouchPoints > 0` and an "Android" user
agent, then uses **`tap()`** rather than `click()` because a finger is not a mouse. It is marked
`@pytest.mark.skip_browser("firefox")`, because the `isMobile` option is not supported by Firefox. The marker
comes from pytest-playwright, and so does the reason: **know what each browser can do** before you
parametrise over them (Module 21).

Emulation is **not** a real phone. It sets the screen size, touch and user agent, but it is still Chromium,
Firefox or WebKit on your computer, so it cannot show you a phone's real performance, keyboard or
browser quirks. It is an excellent, cheap first layer; a handful of tests on real devices (a cloud
device service, or a phone on your desk) is the second.

### 11. Locale and time zone (`NFR-I18N-01`)

Dates are the classic place where a suite is green on your laptop and red in CI, because both are in
different countries. The suite **pins** `en-US` and `UTC` so that it is the same everywhere, and three tests show
the emulation:

| Context | Test | The page shows |
|---|---|---|
| the default | `test_dates_follow_the_default_locale_of_the_suite` | "November 15, 2026 at 5:03 PM" shape (month name first, 12-hour clock) |
| `de-DE`, `Europe/Berlin` | `test_a_german_visitor_sees_a_german_date` | "15. November 2026 um 18:03" shape (day first, full stop, 24-hour clock) |
| `en-GB`, `Asia/Kolkata` | `test_the_order_time_is_shown_in_the_visitors_time_zone` | the time converted to India |

The last one is the clever test. The page stores the **exact UTC instant** in a machine-readable
`datetime` attribute. The test reads it, converts it in Python to India's fixed offset (UTC+05:30, with no
daylight saving), and asserts the page's text contains that hour and minute **and** the year. The *oracle* (Module 02)
is therefore independent of the page: Python's date arithmetic, not a hard-coded time that would be wrong tomorrow.

The first two use a *regular expression* because a test cannot know the minute an order was placed. Use
a pattern for the **shape** of a value you cannot know, and an exact match for one you can.

### 12. Geolocation and permissions (`FR-STORE-01`)

Location is a browser **permission**, and a test must grant it:

```python
context = new_context(geolocation={"latitude": latitude, "longitude": longitude}, permissions=["geolocation"])
stores = StoresPage(context.new_page()).open()
stores.find_nearest_button.click()
expect(stores.nearest).to_have_text(re.compile(rf"^Your nearest pickup point is {nearest} \(\d+ km away\)\.$"))
```

A parametrised table puts the "visitor" in Paris (nearest: London), Prague (Berlin), Boston (New York)
and Chennai (Bengaluru). Each row is an *equivalence class* with a **non-obvious** answer: Paris is not
in the UK, but London is the nearest of the four ForkMart stores. The distance is matched with `\d+`
because the exact kilometres are not what is being tested.

`context.set_geolocation(...)` moves the visitor **mid-test**: London first, then "fly to New York" and
press the button again. And the third test checks the *refusal path*: without the permission the browser
refuses, and the page must say "We could not get your location. Choose a pickup point from the list." and
still list the four stores. **Always test what happens when the user says no.** The test also passes
`timeout=10_000` because a refused permission can take longer to report than the default five seconds.

### 13. Controlling time with `page.clock`

A ten-minute flash-sale countdown is a nightmare to test: nobody wants a ten-minute test. `page.clock`
replaces the browser's clock and timers:

```python
page.clock.install()                          # BEFORE the page starts its timers
home = HomePage(page).open()
expect(home.flash_countdown).to_have_text("10:00")
page.clock.fast_forward("09:30")              # nine and a half minutes pass, instantly
expect(home.flash_countdown).to_have_text("00:30")
page.clock.fast_forward(30_000)               # milliseconds also work
expect(home.flash_status).to_have_text("This offer has ended.")
```

Two rules matter. Install the clock **before** loading the page, or its timers already run on the real clock.
And test the **boundary**, here both "30 seconds left" and "ended". The same tool tests session timeouts,
"offer ends at midnight" and "your cart expires in 15 minutes" without waiting for any of them.
See <https://playwright.dev/python/docs/clock>.

### 14. Colour scheme

`page.emulate_media(color_scheme="dark")` flips the visitor's system preference, even **while the page
is open**. The test asserts the computed background (`rgb(15, 23, 42)`) and text colour
(`rgb(241, 245, 249)`) and that the heading stays visible, with a light-mode control assertion
before the change so the test cannot pass for a page that was already dark.

### 15. Browser storage

* **localStorage:** the wishlist test clicks *Save to wishlist*, checks the button text and
  `aria-pressed="true"`, asserts that `localStorage` holds exactly `[6]` (read with `page.evaluate`), then
  **reloads** and checks the state survived. Verify the storage *and* the reload: one proves what was
  stored, the other proves it is read back.
* **The cookie notice** stays dismissed across pages.
* **`add_init_script`** runs a snippet *before any of the page's own scripts, on every navigation*. The test
  uses it to pre-dismiss the cookie notice by seeding `localStorage`. This is the standard way to get a
  banner out of the way of an unrelated test, **and a reminder to still test the banner itself** (the
  previous test does).

Playwright's `storage_state` (Module 15) is the same idea for whole sessions.

### 16. File uploads (`FR-SUP-01`, `FR-SUP-02`)

Playwright sets files on a file input without any operating-system dialog. The support form takes an
attachment, and the tests show three ways to supply one:

1. **From disk**, using pytest's `tmp_path`: write bytes to a file named `receipt.pdf`, send it, and
   check the ticket id (`SUP-` and four digits) and "Attachment: receipt.pdf (26 bytes)".
2. **From memory**: a dictionary with a `name`, a `mimeType` and a `buffer`. No file system at all;
   the ticket reports `damage.png (2,048 bytes)`.
3. **Generated to size**, for the boundary test.

The attachment-rules test is **boundary-value analysis** on file size, in the exact bytes:

| File | Size | Expected |
|---|---:|---|
| `exactly-1mb.pdf` | 1,048,576 | accepted (the limit itself) |
| `too-big.pdf` | 1,048,577 | "The attachment must be 1 MB or smaller." |
| `script.exe` | 10 | "Attach a PNG, JPG or PDF file." (a *type* rule, independent of size) |

After a refusal the test asserts the confirmation is **hidden** and that what the shopper typed ("Please see
attached.") is still in the box. The last test validates the form's text fields (name, email, topic, message of at
least 10 characters) with every message asserted, exactly as in Module 17.

## 17. Does this test have teeth? Real results

This module has no seeded defect, so the experiments edit the store's JavaScript. Each change was made
on a scratch copy of the repository, one at a time, running this module's 35 tests:

| Change to the store | Tests that fail |
|---|---|
| `SEARCH_DEBOUNCE_MS = 0` in `store/static/js/catalogue.js` | `test_the_search_box_does_not_send_a_request_per_keystroke` (1) |
| `escapeHtml(review.text)` replaced by `review.text` in `store/static/js/product.js` | `test_review_text_is_shown_as_text_never_run_as_html` (1) |

Each is caught by exactly the test that is about it. Try your own: remove the `aria-expanded` update from
the menu button, or compute the overflow wrongly, and find which test notices.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m18_network_and_emulation -v` | `pytest tests\m18_network_and_emulation -v` |
| Only the network tests | `pytest tests/m18_network_and_emulation/test_network.py` | `pytest tests\m18_network_and_emulation\test_network.py` |
| Watch a phone | `pytest tests/m18_network_and_emulation -k "device or narrow" --headed --slowmo 700` | the same |
| Restore edits | `git restore store/` | `git restore store/` |

Expect **35 passed**. (Add `--browser-channel chrome` if you did not install Playwright's browsers.)

## Exercises

1. **Explore first.** In your own browser's developer tools, open the **Network** tab on a product page.
   Which requests does the page make? Use the *throttling* menu ("Offline", "Slow 3G") and note what
   the shopper sees. Which of your observations has no test yet?
2. **Break it, watch it.** Make the two changes of Section 17 and confirm the named tests fail. Then change
   `escapeHtml(review.author)` the same way. Which test (if any) fails? What does this tell you about the coverage of the
   hostile-content check?
3. **Fail once, then recover.** Write a test where the *first* reviews request is answered with a 503 and
   every later request goes to the real service. Use a list or a counter in the route handler
   (`route.fulfill(...)` the first time, `route.continue_()` afterwards), check that the error appears,
   press *Retry*, and check that three reviews appear and that exactly two requests were made. Why is a
   counter in the handler better than `page.unroute` for this scenario?
4. **A mock that could never exist.** Change the first mock so `count` is 5 while it still lists two
   reviews. What does the page show? Is that a product defect, a test-data error, or both? How does the
   contract test of Section 9 help you decide whether the real service could ever send that body?
5. **A second country.** Add a row to the geolocation table for Sydney (-33.87, 151.21). Predict the nearest
   store before you run it. What did you learn about the distance rule?
6. **Time zones.** Add a test that in `America/New_York` the order time is the UTC time shifted by the New York offset.
   Why is a fixed offset like the one used for India **unsafe** for New York, and what would you do instead
   (hint: look up Python's standard-library `zoneinfo` module)?
7. **Block the right thing.** Write a test that aborts `**/*.css` and then asserts that the page is still
   *usable* (add to cart works). What does it tell you about the product, and what would a failure mean?
8. **Review the layering.** Which tests in this module could be unit or API tests? Which cannot be anything but browser tests? Say why.

## Check your understanding

1. What does `route.fulfill` do, and how is it different from `route.abort`?
2. When several routes match a request, which one wins?
3. Why test a 503, a dropped connection and a malformed 500 separately?
4. Why prefer `route.fetch()` and an edit to a whole-body mock?
5. How do you stop a mock from lying to you over time?
6. What does `page.clock.install()` have to come before, and why?
7. Why does the time-zone test convert the UTC instant in Python instead of hard-coding the expected hour?
8. Why test the case where the shopper **denies** the location permission?

<details>
<summary>Answers</summary>

1. `fulfill` answers the request itself with a status and body you choose. `abort` fails it at the
   network level, so the page gets no response at all.
2. The most recently registered route runs first.
3. Page code that handles one failure style often mishandles another: an error status, no response, or a body that is
   not JSON.
4. Fewer copied fields to maintain; the rest of the response stays real.
5. A contract test against the real API that asserts the shape the mock imitates.
6. Before the page starts its timers, otherwise they already run on the real clock.
7. A hard-coded hour depends on when the test ran; a computed one is an independent oracle.
8. Because real users say no, and the page must then offer a working alternative.
</details>

## Common mistakes

* **Registering a route after the request has gone.**
* **A mock that never fired** (a pattern that matches nothing) and the test passes anyway.
* **Mocking so much that no real system is tested.**
* **A mock with no contract check**, which drifts silently.
* **Testing the failure but not the recovery.**
* **Installing `page.clock` after the page loaded.**
* **Hard-coding times and dates** that depend on the machine's zone.
* **Believing emulation equals a real device.**
* **`time.sleep` in a route handler or test.**

## Key takeaways

* `page.route` lets you create conditions the real system cannot: failures, hostile content, odd data.
* Choose the verb: fulfil to mock, abort to fail, fetch-and-edit to tweak, `expect_request` to observe.
* Test the failure **and** the way back; test what must keep working.
* Every mock needs a real-API contract check.
* Emulate screen, locale, time zone, location, colour scheme, offline and **time**; set options per test with a marker.
* Choose oracles that do not depend on the machine (computed offsets, patterns for unknowable values).
* Assert that a mock or block actually fired.

## Further reading

* Playwright, network: <https://playwright.dev/python/docs/network>
* Playwright, mock APIs: <https://playwright.dev/python/docs/mock>
* Playwright, emulation: <https://playwright.dev/python/docs/emulation>
* Playwright, clock: <https://playwright.dev/python/docs/clock>
* Playwright, input and file uploads: <https://playwright.dev/python/docs/input#upload-files>
* MDN, `Intl.DateTimeFormat`: <https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Intl/DateTimeFormat>

## Next

[Module 19: Visual and accessibility testing](19-visual-and-accessibility-testing.md)
