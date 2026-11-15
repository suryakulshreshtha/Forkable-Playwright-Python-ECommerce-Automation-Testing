# Module 10: Debugging, codegen and the Trace Viewer

> **Part 3: Playwright core** · about 3 hours
> **Code:** [`tests/m10_debugging/test_debugging_tools.py`](../../tests/m10_debugging/test_debugging_tools.py) · **Practice:** [`exercises/`](../../exercises/README.md)
> **Official documentation:** <https://playwright.dev/python/docs/debug> · <https://playwright.dev/python/docs/codegen> · <https://playwright.dev/python/docs/trace-viewer>

Writing a test takes minutes. Working out why it failed can take hours, unless you have the right
tools and a method. Most of a test engineer's real time goes into the second activity, so this module
is not an extra: it is what makes everything else affordable.

## Learning objectives

After this module you can:

1. Read a Playwright failure message and say what it is telling you.
2. Apply a repeatable method to any failing test, and decide whether the bug is in the test or the product.
3. Watch a test run, slowed down, and step through it in the **Inspector**.
4. Record a first draft of a test with **codegen**, and improve it.
5. Open a **trace** and use it to find out what happened in a test that failed on a machine you cannot see.
6. Collect evidence automatically: console errors, failed requests, screenshots.
7. Fix the six deliberately broken tests in `exercises/`.

---

## 1. A method, before any tool

Tools help only when you know what question to ask them. Use the same six steps every time:

| Step | Do | Avoid |
|---|---|---|
| 1. **Reproduce** | Run the one failing test alone: `pytest path::test_name`. Does it fail again? Always? | Debugging a failure you cannot repeat |
| 2. **Read** | Read the **whole** error message, bottom to top (Module 04) | Reading only the first line |
| 3. **Hypothesise** | Write one sentence: "I think X because Y" | Changing code at random |
| 4. **Observe** | Test the hypothesis with a screenshot, trace, Inspector or log | Guessing |
| 5. **Fix** | Change one thing | Changing three and not knowing which helped |
| 6. **Verify** | Re-run the test, then its neighbours, then the module | Declaring victory after one run |

And before step 5, decide **where the bug is**, because the fix is completely different:

| The failure is... | It means | You |
|---|---|---|
| In the **test** | Wrong locator, missing wait, wrong expectation, shared state | Fix the test |
| In the **product** | The site really misbehaves | **Report a bug** (Module 03). Do not make the test softer |
| In the **environment** | Slow machine, missing browser, stale data | Fix the setup; make the test robust to it |
| **Flaky** | Passes sometimes with no change | Find the missing condition (Module 20). Do not "just rerun" |

The most expensive mistake in test automation is **weakening a test until it passes**. A test that
caught a real bug and was loosened to go green has stopped doing its job, and nobody notices.

## 2. Reading a Playwright failure

Playwright's messages are unusually informative; read them in full. This is a real one, from the first
exercise (long lines shortened):

```text
Locator.click: Error: strict mode violation:
  get_by_role("button", name="to cart") resolved to 4 elements:
    1) <button ... aria-label="Add Aurora Wireless Headphones to cart">Add to cart</button>
       aka get_by_role("button", name="Add Aurora Wireless")
    2) <button ... aria-label="Add Nimbus Bluetooth Speaker to cart">Add to cart</button>
       aka get_by_role("button", name="Add Nimbus Bluetooth Speaker")
    3) <button ... aria-label="Add Ember Ceramic Mug to cart">Add to cart</button>
       aka get_by_role("button", name="Add Ember Ceramic Mug to cart")
    4) ...
Call log:
  - waiting for get_by_role("button", name="to cart")
```

Everything you need is there: the **action** that failed (`Locator.click`), the **locator** that was
wrong, **how many** elements it matched (four here; more if the page had already loaded its "Top rated" list), each candidate's **markup**, and a **suggested,
more specific locator** for each (the `aka` lines). The fix is in the message.

The common messages, and what they mean:

| Message says | Meaning | Where to look |
|---|---|---|
| `strict mode violation ... resolved to N elements` | Locator is ambiguous | Make it more specific (Module 08) |
| `Timeout 30000ms exceeded ... waiting for locator(...)` | Nothing matched in time | Is the locator right? Is it in an iframe? Is the page where you think it is? |
| `element is not visible` / `not enabled` / `not stable` | Actionability check failed (Module 09) | Why is it hidden or disabled? |
| `<div> intercepts pointer events` | Something covers the element | Overlay, spinner, cookie banner |
| `Locator expected to have text 'X'` + `Actual value: Y` | An `expect` never became true | Is X right, or is it a real bug? |
| `Target page, context or browser has been closed` | Used a page after it was closed | A fixture ended early; an `expect_popup` mix-up |

## 3. Seeing it: headed, slow, with evidence

The cheapest observation is to watch.

| Goal | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run one test | `pytest exercises/broken -k exercise_1` | `pytest exercises\broken -k exercise_1` |
| Watch it | `pytest exercises/broken -k exercise_1 --headed --slowmo 600` | `pytest exercises\broken -k exercise_1 --headed --slowmo 600` |
| Record a video of every test | `pytest ... --video on` | `pytest ... --video on` |
| Video, keep only failures | `pytest ... --video retain-on-failure` | `pytest ... --video retain-on-failure` |
| Full output for one test | `pytest path::test_name -vv` | `pytest path::test_name -vv` |

This project already saves a **screenshot and a trace for every failed test**
(`--screenshot=only-on-failure` and `--tracing=retain-on-failure` in `pyproject.toml`). After a
failure you find them under `test-results/`:

```text
test-results/
└── exercises-broken-test-fix-me-py-test-exercise-1-add-the-mug-from-the-home-page-chromium/
    ├── test-failed-1.png      the page at the moment of failure
    └── trace.zip              a recording of the whole test
```

Looking at `test-failed-1.png` first is a good habit: half of all failures are explained by a
picture (an error banner, a cookie wall, a page you did not expect).

## 4. The Inspector: stepping through a test

The **Playwright Inspector** is a window that runs the test one action at a time. You can pause, step,
see exactly what each locator matches, and try new locators live.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Start a test in the Inspector | `PWDEBUG=1 pytest -s exercises/broken -k exercise_1` | `$env:PWDEBUG=1; pytest -s exercises\broken -k exercise_1` |
| When finished (Windows keeps the variable) | (nothing to do) | `Remove-Item Env:PWDEBUG` |

`PWDEBUG=1` runs headed and pauses at the first action; `-s` turns off pytest's output capturing
(`pytest -s`), as the official documentation specifies. In the Inspector:

* **Step over** runs one action; **Resume** runs to the next pause or the end.
* The **Actions** list shows each call; the highlighted element on the page is what its locator matched.
* **Pick locator** lets you click any element on the page and shows the locator Playwright would use.

Rather than pausing at the start, you can **pause exactly where you want** by writing a line in the
test:

```python
page.pause()          # opens the Inspector here; resume when ready
```

This is a hands-on tool, not something to leave in code: `pause()` blocks forever in CI. Delete it
before you commit (a code review should catch one).

### Verbose logs

Playwright can log every API call it makes, with the waits it performs:

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Log every call | `DEBUG=pw:api pytest -s path::test_name` | `$env:DEBUG="pw:api"; pytest -s path::test_name` |
| Clean up | (nothing to do) | `Remove-Item Env:DEBUG` |

Use it when the test hangs and you want to see *what Playwright is waiting for*.

### The editor's debugger

You can also set a breakpoint in VS Code or PyCharm and run the test under the debugger (see
[Setup 4](../00-setup/04-editor-and-git-basics.md)). Use it to inspect Python variables. Use the
Inspector and the trace to inspect the *browser*.

## 5. Codegen: recording a first draft

**Codegen** opens a browser and the Inspector side by side and writes Python as you click.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| 1. Start the store (terminal 1) | `python -m store` | `python -m store` |
| 2. Record against it (terminal 2) | `python -m playwright codegen --target python-pytest -o recorded_test.py http://127.0.0.1:5055` | `python -m playwright codegen --target python-pytest -o recorded_test.py http://127.0.0.1:5055` |
| Use the Chrome you already have | add `--channel chrome` | add `--channel chrome` |
| Record as a phone | add `--device "iPhone 13"` | add `--device "iPhone 13"` |
| Stay signed in between sessions | `--save-storage=auth.json`, then `--load-storage=auth.json` | the same |

Run codegen from a terminal whose virtual environment is active (Setup 3). Click around the store:
add a mug, open the cart. The code appears as you go. The toolbar's **assert** buttons record
`expect(...)` checks for visibility, text and value, and **Pick locator** shows the locator for any element.

Codegen is a very good **learning aid** and a good way to get a locator for something awkward. It is
a poor way to *write a test suite*, for reasons you now understand:

| Codegen gives you | You must add |
|---|---|
| A run of actions | **Assertions** that say what should be true (it records few) |
| A locator that works today | A locator that *survives*: review each against Module 08 |
| One long function | Structure: page objects (Module 12), fixtures (Module 06) |
| Hard-coded data | Data from factories; no stale accounts |
| No explanation | A name that states the behaviour, and the requirement it covers |

Treat codegen output as a rough draft and **review every line**. Delete `recorded_test.py` when you
are done; do not leave it in `tests/`, where it would run (and, with a hard-coded address, fail).

## 6. The Trace Viewer: a recording of the failure

A **trace** is a recording of an entire test: every action, a snapshot of the page before and after
each one, the network traffic, the console, and the source line that made each call. It is the most
valuable debugging tool Playwright has, because it lets you look at a failure that happened on a
machine you will never touch, such as a CI runner.

### Getting a trace

| | Command |
|---|---|
| Keep traces of **failures** only (the course default) | `pytest` (already configured in `pyproject.toml`) |
| Record **every** test | `pytest --tracing on` |
| Record nothing | `pytest --tracing off` |

The trace is written to `trace.zip` in the test's own folder under `test-results/`. In CI you
**upload that folder as an artefact** so the trace survives the build (Module 22).

### Opening it

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Open a trace | `python -m playwright show-trace test-results/<folder>/trace.zip` | `python -m playwright show-trace test-results\<folder>\trace.zip` |
| Find the folder names | `ls test-results` | `dir test-results` |

You can also drag a `trace.zip` onto <https://trace.playwright.dev>, a hosted viewer; its page says
the trace is loaded entirely in your browser and not sent anywhere. Because a trace can contain page
content, form values and network bodies, treat traces as you would any test data: do not share one
that came from a system holding real customer information.

### What you see

| Panel | Use it to |
|---|---|
| **Actions** (left) | See each step, its locator and its duration; click one to jump to that moment |
| **Before / After** snapshots | See the page *before* and *after* the action. They are live DOM, not pictures: hover, inspect, pick a locator |
| **Call** and **Log** | See what Playwright did, including every wait ("waiting for element to be visible, enabled and stable") |
| **Errors** | Read the failure and see where on the timeline it happened |
| **Console** | Read the browser's console, including JavaScript errors |
| **Network** | Read every request and response, with status codes, headers and bodies |
| **Source** | See the line of *your test* that made the selected call |

### A tour, step by step

1. Run `pytest exercises/broken -k exercise_2` so that you have a failure and a trace.
2. Open the trace with the command above.
3. Click the **last action** in the Actions list; the red error is on it. Read the **Errors** tab.
4. Open the **Before** and **After** snapshots of the action before it. Did the page show what the
   test assumed?
5. Open **Network** and look for a request that failed, or one that returned later than the test expected.
6. Write your hypothesis as a one-line comment, change the test, and re-run.

A failure in a trace is usually obvious within a minute: a spinner still on screen, a banner
covering the button, a response that arrived after the assertion ran.

## 7. Collecting evidence automatically

Some problems are invisible on screen: a JavaScript error on a page that otherwise looks fine, a
failed image, a 500 from a background call. A test can listen for them, and `test_debugging_tools.py`
shows how.

```python
console_errors, uncaught_errors = [], []
page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
page.on("pageerror", lambda error: uncaught_errors.append(str(error)))

for path in ("/", "/products", PRODUCTS.MUG.url, "/cart", "/support", "/stores"):
    page.goto(path)
    wait_until_settled(page)       # let the page finish loading its own data

assert console_errors == []
assert uncaught_errors == []
```

Two details matter. Register the listeners **before** navigating, or you miss early errors. And let
each page finish loading its data before moving on (Module 09's `wait_until_settled`), otherwise an
error raised by a late response is missed. This one test visits six pages and would catch a broken
script on any of them. It is a cheap, wide net.

The same idea applies to the network:

```python
page.on("requestfailed", lambda request: failed_requests.append(request.url))
page.on("response", lambda r: error_responses.append((r.status, r.url)) if r.status >= 400 else None)
```

A page that silently loads a broken image or a failing API is a defect a human tester might not
notice.

### Looking through Playwright's eyes

When a role locator "should" match and does not, ask Playwright what the element *is*:

```python
snapshot = page.get_by_test_id("login-form").aria_snapshot()
assert '- textbox "Email address"' in snapshot
assert '- button "Sign in"' in snapshot
```

`aria_snapshot()` returns the accessibility tree as YAML: exactly the roles and names `get_by_role`
matches against. It makes a missing label or an unexpected name visible at once, and it is also a
test technique (Module 19).

### A trace by hand, and screenshots

The test `test_recording_a_trace_by_hand` calls `context.tracing.start(...)` and `.stop(path=...)`
itself, so that you can see there is no magic: a trace is a zip file. And
`page.screenshot(path=..., full_page=True)` or `locator.screenshot(path=...)` captures the page or a
single element, which is useful for attaching to a bug report.

## 8. Practice: six broken tests

[`exercises/broken/test_fix_me.py`](../../exercises/broken/test_fix_me.py) contains six tests that
**all fail**, each for a different, very common reason. The store is correct; the tests are wrong.
Fix each one **without weakening what it checks**. Use the method in Section 1, and the tools in
Sections 3 to 6.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run all six | `pytest exercises/broken` | `pytest exercises\broken` |
| Run one | `pytest exercises/broken -k exercise_3` | `pytest exercises\broken -k exercise_3` |
| Compare with the answers afterwards | open `exercises/solutions/test_fix_me_solution.py` | the same |

The exercises' [README](../../exercises/README.md) lists which module each one reinforces. Do the
first three now, and return to the last three after Modules 12 and 17.

## 9. Try it

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module's tests | `pytest tests/m10_debugging -v` | `pytest tests\m10_debugging -v` |
| Record traces for all of them | `pytest tests/m10_debugging --tracing on` | `pytest tests\m10_debugging --tracing on` |
| Open one | `python -m playwright show-trace test-results/<folder>/trace.zip` | `python -m playwright show-trace test-results\<folder>\trace.zip` |

Expect all five tests to pass. After `--tracing on`, the `test-results` folder holds one trace per test.

## Exercises

1. **Method.** Take exercises 1, 2 and 3 in turn. For each, write your hypothesis as a comment
   *before* changing code, and note whether it was right.
2. **Trace tour.** For exercise 2, follow the tour in Section 6 to the end. Which request was still
   in flight when the assertion ran? Which action took longest? What did the **Log** tab say
   Playwright was waiting for?
3. **Inspector.** Run exercise 1 in the Inspector. Step through to the failing click and use **Pick
   locator** to find a better locator for the mug's button.
4. **Record, then improve.** With codegen, record "add a mug and open the cart". Then rewrite the
   result: a descriptive name, `expect` on the cart contents, a page-level locator by role, the
   `base_url` instead of the full address, and no hard-coded data. Delete the recording afterwards.
5. **Catch an error.** Inside the loop of `test_collecting_console_messages_and_page_errors`, add
   `page.evaluate("console.error('logged')")` and then
   `page.evaluate("setTimeout(() => { throw new Error('boom') }, 0)")`. Which list does each one
   fill, and why are they different? Then try `page.evaluate("window.nothingHere()")` instead and
   note what happens: the error comes back to *your Python* as an exception, not as a page error.
   Remove your changes afterwards.
6. **Where is the bug?** Run `FORKMART_BUGS=cart-badge pytest tests/m14_cart_and_promotions` (on
   Windows: `$env:FORKMART_BUGS = "cart-badge"; pytest tests\m14_cart_and_promotions`). A test
   fails. Using only the failure message and the trace, say what is wrong and whether the test or
   the product is at fault. (This switches on a defect planted in the store; Module 20 explains it.
   Clear the variable afterwards with `Remove-Item Env:FORKMART_BUGS` on Windows.)

## Check your understanding

1. What are the six steps of the method, and which one do people skip most?
2. A test fails because the cart badge shows `0`. It passes after you loosen the assertion. Why is
   that a bad outcome, and what should you have asked first?
3. What does `PWDEBUG=1` do, and why `-s`?
4. Name three things a trace shows that a screenshot does not.
5. Why is codegen output a draft, not a test?
6. Why register `page.on("console", ...)` before `goto()`?
7. Why must `page.pause()` never be committed?

<details>
<summary>Answers</summary>

1. Reproduce, read, hypothesise, observe, fix, verify. Most people skip *hypothesise*, and change
   things at random.
2. A loosened test may now miss the very defect it found. First ask whether the badge is *right*:
   if the product is wrong, report a bug and keep the test strict.
3. It runs headed and opens the Inspector, pausing at the first action. `-s` stops pytest capturing
   output, which the Inspector's workflow needs (it is what the official documentation specifies).
4. Every action in sequence, the DOM before and after each, the network traffic with bodies, the
   console, the waits Playwright performed, and the source line for each call.
5. It records actions but few assertions, uses whatever locators were convenient, and has hard-coded
   data and no structure or name.
6. Events fired before the listener exists are lost; early JavaScript errors would be missed.
7. It blocks waiting for a person to resume, so it would hang a CI run indefinitely.
</details>

## Common mistakes

* **Rerunning until green.** A pass after three failures is a flaky test, not a fixed one.
* **Weakening the assertion** to make a red test green.
* **Debugging without reproducing** the failure on its own first.
* **Reading only the first line** of the error. The call log has the answer.
* **Committing codegen output** or a `page.pause()`.
* **Ignoring the screenshot.** Look at it first: it is free.
* **Sharing a trace** from a system containing real customer data.
* **Leaving `PWDEBUG` or `DEBUG` set** in a PowerShell session, then wondering why every test opens an Inspector.

## Key takeaways

* Debug with a method: reproduce, read, hypothesise, observe, fix, verify.
* Decide whether the bug is in the test, the product or the environment before changing anything.
* Playwright's failure messages and call logs are detailed. Read them in full.
* The Inspector steps through a test; codegen drafts one; the trace explains a failure after the fact.
* Collect evidence automatically (console, requests, screenshots) so problems you cannot see still fail a test.
* Never make a test softer to make it pass.

## Further reading

* Debugging: <https://playwright.dev/python/docs/debug>
* Test generator (codegen): <https://playwright.dev/python/docs/codegen>
* Trace Viewer: <https://playwright.dev/python/docs/trace-viewer>
* Videos and screenshots: <https://playwright.dev/python/docs/videos> · <https://playwright.dev/python/docs/screenshots>

## Next

Part 3 is complete: you can find elements, act on them, wait correctly, and diagnose failures. Part 4
turns this into a framework that scales:
[Module 11: Framework architecture](../04-framework-design/11-framework-architecture.md)
