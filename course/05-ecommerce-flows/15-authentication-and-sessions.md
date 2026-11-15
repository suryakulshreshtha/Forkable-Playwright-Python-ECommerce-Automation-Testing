# Module 15: Authentication and sessions

> **Part 5: E-commerce flows** · about 4 hours
> **Code:** [`tests/m15_accounts_and_sessions/test_accounts.py`](../../tests/m15_accounts_and_sessions/test_accounts.py) and its [`conftest.py`](../../tests/m15_accounts_and_sessions/conftest.py)
> **Requirements:** `FR-AUTH-01` to `FR-AUTH-08` in [`docs/store-requirements.md`](../../docs/store-requirements.md)

Accounts are where a shop keeps promises about *who someone is*. A defect here is rarely a wrong
number; it is a **security or privacy failure**: one shopper reading another's orders, a login form
that reveals who has an account, a link that bounces a victim to a fake site. This module teaches you
to test authentication thoroughly **once**, through the real forms, and then to stop paying for it in
every other test.

## Learning objectives

After this module you can:

1. Test sign-in with a structured set of invalid inputs and assert on *what the page must not say*.
2. Test registration validation, including rules that are reported **together**.
3. Test protected pages, the return address after sign-in, and an **open redirect**.
4. Check security attributes of a cookie (`HttpOnly`, `SameSite`).
5. Reuse a login with `storage_state`, and know when it is the wrong tool.
6. Test that data belongs to its owner, using two browser contexts.
7. Explain why *most tests should not log in through the login page*.

---

## 1. Test the login page once; skip it everywhere else

Look at the docstring of the test file: authentication is tested *thoroughly once, here*. Every
other module that needs a signed-in shopper uses the `signed_in_page` fixture from `conftest.py`:

```python
@pytest.fixture
def signed_in_page(page: Page, shopper: Shopper) -> Page:
    ForkMartApi(page.request).register(shopper)     # an HTTP call, not a form
    return page                                      # the session cookie is now in the browser context
```

`page.request` is an API client that **shares the page's cookies**. Registering through it stores the
session cookie in the browser context, so the very next `page.goto(...)` is already signed in.

| Approach | Cost per test | If the login page breaks |
|---|---|---|
| Fill the login form in every test | seconds | **every** test fails |
| `signed_in_page` (API) | milliseconds | only the tests *in this module* fail |

The login form is a **dependency you do not want in 80 tests**. Test it where it is the subject, and
set the state directly everywhere else. (Module 14 applied the same idea to the cart.)

## 2. Signing in (`FR-AUTH-04`, `FR-AUTH-05`)

The happy path is the smoke test: after signing in the URL ends in `/account`, the greeting names the
shopper, and the header **changes** (sign-out button visible, sign-in link hidden). Asserting the
header change matters: the URL alone would pass if the page redirected but the session were not
really established.

### Six ways to be wrong, one message

```python
@pytest.mark.parametrize(("email", "password"), [
    pytest.param("demo@forkmart.test",  "WrongPassword1", id="wrong-password"),
    pytest.param("nobody@forkmart.test", "Demo1234!",     id="unknown-email"),
    pytest.param("demo@forkmart.test",  "",               id="empty-password"),
    pytest.param("",                    "Demo1234!",      id="empty-email"),
    pytest.param("demo@forkmart.test",  "demo1234!",      id="password-wrong-case"),
    pytest.param("demo@forkmart.test",  " Demo1234!",     id="password-with-leading-space"),
])
```

Each row is a different *class* of invalid input, and the last two are the clever ones: the password is
case-sensitive and is **not trimmed** (a leading space is part of it), while the email is
case-insensitive and *is* trimmed (next test). Two fields, two different rules, which is a classic
source of inconsistent behaviour.

What the test asserts is as important as what it enters:

```python
expect(login.error).to_have_text("Invalid email or password.")     # the SAME text, every time
expect(page).to_have_url(re.compile(r"/login$"))                   # still on the form
expect(login.email_input).to_have_value(email)                     # kept, to save retyping
expect(login.password_input).to_be_empty()                         # never echoed back
expect(login.header.sign_in_link).to_be_visible()                  # still a guest
```

**Why one deliberately vague message?** If the page said "No account with that email", anybody could
type email addresses and learn who shops here. That is **user enumeration**, and it feeds phishing and
credential-stuffing attacks. `FR-AUTH-05` therefore requires the same message for "no such account" and
"wrong password". A test must hold the line on this: it is a security requirement disguised as a copy
decision.

The assertion list also checks a **negative**: the password field is empty. A page that echoed the
password back into the HTML would pass every other assertion.

`test_the_email_is_not_case_sensitive` types `DEMO@FORKMART.TEST`, `"  demo@forkmart.test  "` and
`Demo@ForkMart.Test` and expects the same account each time (`FR-AUTH-04`). The last test of the
section checks that the password input has `type="password"` (so the browser hides it) and
`autocomplete="current-password"` (so password managers cooperate): both are accessibility and security
behaviours that cost one line each to protect.

## 3. Protected pages, return addresses and open redirects (`FR-AUTH-06`, `FR-AUTH-07`, `FR-AUTH-08`)

Three tests, three different risks:

**Signing out really ends the session.** After clicking *Sign out* the test shows the flash message and
the sign-in link, **then visits `/account` again** and expects to be sent to `/login?next=`. Checking
only the button would pass a defect where the page *looks* signed out but the session cookie still
works. Always verify the **server-side effect**, not only the visual change.

**A guest is sent to sign in, then back where they were going.** Visit `/account` as a guest, expect
`/login?next=/account`, sign in, expect to land on `/account`. The regular expression accepts `/` or
`%2F` (a URL-encoded slash) because both are valid spellings of the same address.

**The `next` parameter cannot send shoppers to another site.** This is an **open redirect**: an
attacker emails `https://forkmart.test/login?next=https://evil.example/steal`. The link is on the
*real* shop's domain, so the victim trusts it, signs in, and is bounced to the attacker's site.
`FR-AUTH-08` says the return address is followed only if it is a path on this site. The test tries three
shapes of attack, each of which a naive check lets through:

| `next=` value | What a naive check misses |
|---|---|
| `https://evil.example/steal` | An absolute URL |
| `//evil.example/steal` | A "protocol-relative" URL: starts with `/` yet leaves the site |
| `javascript:alert(1)` | A script URL |

The assertion `^http://[^/]+/account$` says: after signing in, you are on **this host** at `/account`,
the safe fallback. Note the `^`: it anchors the match so that `http://evil.example/account` cannot
satisfy it.

### Cookies: assert the security attributes

```python
cookies = {cookie["name"]: cookie for cookie in signed_in_page.context.cookies()}
session = cookies["forkmart_session"]
assert session["httpOnly"] is True         # page scripts cannot read it
assert session["sameSite"] == "Lax"        # not sent on cross-site POSTs
assert "Demo1234" not in json.dumps(cookies)     # no credentials in any cookie
```

`context.cookies()` is plain Python data, so ordinary `assert` is the right tool: there is nothing to
wait for. `HttpOnly` stops injected script from stealing the session; `SameSite=Lax` limits cross-site
request forgery. The last line is a guard on a different mistake: storing the password in a cookie.
(`FR-AUTH-08` does not mention the `Secure` attribute, which tells the browser to send the cookie only
over HTTPS. A real shop on the internet must set it; Exercise 6 asks you to think through testing it.)

## 4. Registration (`FR-AUTH-01` to `FR-AUTH-03`)

Registration is a form with **several rules**, so it is a showcase for equivalence classes and for
asserting error messages exactly.

| Rule | Test row | Message asserted |
|---|---|---|
| 8 or more characters | `abc12` | `Password must be at least 8 characters.` |
| At least one digit | `abcdefgh` | `Password must contain a digit.` |
| At least one letter | `12345678` | `Password must contain a letter.` |
| **Every** broken rule reported together | `""` (empty) | all three messages, in one error |

The empty-password row is the important one. `FR-AUTH-03` says "every broken rule is reported
together", so the shopper fixes everything in one go instead of discovering rules one at a time. A test
that only entered `abc12` would never notice that the page stops at the *first* rule.

Other validation is covered by a second parametrised test: a malformed email, an empty email, and a
one-letter name, each with its own exact message. A separate test checks that the two password fields
must match, and another that an email can be registered **once only, whatever its case**: it registers
the shopper, then tries the same email in capitals. Case-insensitive uniqueness is a very common gap,
and it matters because `Bob@x.com` and `bob@x.com` would otherwise be two accounts for one person.

Two behaviours of the **form after an error** are asserted in `test_after_an_error_the_form_keeps_what_was_typed_except_passwords`:
name and email are kept (no retyping), both password fields are empty. Typed data surviving a failed
submit is one of the most-felt usability behaviours there is.

The happy path asserts three things: the URL is `/account`, the welcome message names the shopper, the
account page shows the email and a "no orders yet" state. And one more test closes the loop: **register,
sign out, sign in again** with the same credentials. A registration that creates an account which can
never sign in is a bug that no single-screen test can see.

### Test data: unique, realistic, reproducible

The `shopper` fixture and `new_shopper()` (Module 11) generate a **new** person for each test with
`Faker`, using a recorded seed. This matters twice: unique emails mean tests cannot collide on
"this email already exists", and the seed means that a failing run can be **replayed** with the same
data (`TEST_DATA_SEED`, Module 11). Hard-coding `test@example.com` in forty tests would make the second
one fail forever.

## 5. Reusing a login: `storage_state`

Sometimes you do want the real login once, and then reuse it. Playwright can save everything a context
knows (cookies and local storage) to a JSON file and start any later context from it. The fixture in
this module's `conftest.py` does exactly that, once per test session:

```python
@pytest.fixture(scope="session")
def demo_storage_state(browser, base_url, tmp_path_factory) -> Path:
    path = tmp_path_factory.mktemp("auth") / "demo-shopper.json"
    context = browser.new_context(base_url=base_url)
    ForkMartApi(context.request).login(settings.demo_email, settings.demo_password)
    context.storage_state(path=path)       # write cookies + local storage to a file
    context.close()
    return path
```

A test then asks for a context that starts signed in:

```python
page = new_context(storage_state=demo_storage_state).new_page()
AccountPage(page).open()            # no form, no API call: already signed in
```

Three tests make the idea concrete: a context created *with* the state is signed in; a context created
*without* it is a guest (the control experiment, which proves the first test was not passing for some
other reason); and the file itself is plain JSON with `cookies` and `origins`, containing exactly one
cookie, `forkmart_session`.

> **A saved state is as good as a password.** Anybody with the file can act as that shopper. That is
> why `playwright/.auth/` is in `.gitignore`: **never commit auth files** (Module 22 revisits secrets in CI).

### When *not* to use it

A shared state is shared **data**. If 100 tests use the demo shopper's saved login and one of them
places an order, all the others see an order they did not make. The fixture's docstring states the rule:
use `storage_state` for **read-only** tests, and create a fresh shopper (as `signed_in_page` does) for
tests that change the account. The same caution applies when tests run in parallel (Module 21).

The official guide on this topic is <https://playwright.dev/python/docs/auth>.

## 6. Data belongs to its owner

The final test combines two ideas from earlier modules. A signed-in shopper places an order; a
**second, separate** shopper (their own browser context) registers and orders too. The test then opens
the first shopper's account page and asserts:

```python
expect(account.order_rows).to_have_count(1)
expect(account.order_rows).to_contain_text(mine["id"])
expect(account.order_rows).not_to_contain_text(theirs["id"])      # the privacy assertion
```

`not_to_contain_text` is the assertion with teeth: a count of 1 would pass if the page showed the
*wrong* single order. This is the test for the whole class of defect called **broken access control**
(it tops the OWASP list), where a shopper can see data that is not theirs. Module 16 repeats the idea
at API level, where it is cheaper and more exhaustive (a shopper requesting another shopper's order by
id).

## 7. Does this test have teeth? Break the store and watch

Unlike Modules 13 and 14, Module 15 has no switch for a seeded defect, because the defects that matter here are
security-shaped and you should learn to **make the store wrong yourself**. This was done on a scratch
copy of the repository, one change at a time, running only this module (33 tests). These are the real
results:

| Change made to the store | Where | Tests that fail |
|---|---|---|
| Say "No account with that email." when the email is unknown | `store/state.py`, `authenticate()` | `test_sign_in_is_refused_with_one_deliberately_vague_message[unknown-email]` and `[empty-email]` (2) |
| Follow any `next` value | `store/web.py`, `_safe_next()` (replace the condition with `if True:`) | all 3 rows of `test_the_next_parameter_cannot_send_shoppers_to_another_site` (3) |
| Session cookie without `HttpOnly` and `SameSite` | `store/app.py` (`SESSION_COOKIE_HTTPONLY=False`, `SESSION_COOKIE_SAMESITE=None`) | `test_the_session_cookie_is_protected` (1) |

Notice that the *empty-email* row also fails in the first experiment, since an empty email is "unknown",
which is the kind of thing you learn only by running it. Notice also that each mutation is caught by
the test written for that rule and by nothing else: the tests are narrow, so a failure tells you what
broke. Do the experiments yourself (Exercise 2) in your own clone, and restore each change afterwards.
Because the store files are in git, `git restore store/` undoes all of them.

## 8. Try it

| Step | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the module | `pytest tests/m15_accounts_and_sessions -v` | `pytest tests\m15_accounts_and_sessions -v` |
| In parallel | `pytest tests/m15_accounts_and_sessions -n 4` | `pytest tests\m15_accounts_and_sessions -n 4` |
| Only the security tests | `pytest tests/m15_accounts_and_sessions -k "cookie or next or vague"` | the same |
| Restore edits to the store | `git restore store/` | `git restore store/` |

Expect **33 passed**. Add `--browser-channel chrome` if you did not install Playwright's own browsers.

To *see* what a saved state contains, run the store (`python -m store`), sign in at
<http://127.0.0.1:5055/login> with `demo@forkmart.test` / `Demo1234!`, and look at the cookie in your
browser's developer tools (Application tab, Cookies): you will see `HttpOnly` and `SameSite` ticked.

## Exercises

1. **Explore first.** Charter (Module 03): *"Explore sign-in and registration with unusual input to
   discover validation gaps and inconsistent messages."* Try 300-character names, emoji, an email with
   a plus sign (`a+b@x.com`), and pressing Back after signing out. Note anything you cannot trace to
   a requirement.
2. **Break it, watch it.** Make the three changes of Section 7 yourself, one at a time, run the module,
   and list the failing tests. Restore with `git restore store/`. Then invent a fourth: make the email
   comparison case-sensitive in `authenticate()`. Which tests fail? Is anything missing?
3. **Weaken it on purpose.** Remove `expect(login.password_input).to_be_empty()` from the vague-message
   test. Describe a defect that would now go unnoticed.
4. **Write the missing test.** There is no test for *Sign out while the cart has items*. Using
   `signed_in_page` and `shop_api`, decide what the requirement says (read `FR-CART-06`) and write it.
5. **Account enumeration at registration.** `test_an_email_can_only_be_registered_once` shows
   "An account with this email already exists." Does that message reveal who has an account? Argue both
   sides, and say how you would raise it in a bug report (Module 03).
6. **Cookie flags.** `FR-AUTH-08` says nothing about `Secure`. Write the requirement sentence you
   would add, say why a production shop needs it, and sketch the assertion (`session["secure"] is True`).
   Then find out, by experiment or in the MDN page linked below, whether a `Secure` cookie would work
   for the demo store over plain `http://127.0.0.1`, and note which browsers differ.
7. **Shared state hazard.** Write a test that places an order using `demo_storage_state`, and another
   that asserts the demo shopper has no orders. Run them in both orders, then with `-n 2`. Explain the results (hint: each xdist worker gets its own private store, Module 11).

## Check your understanding

1. Why does the suite log in through the form in this module only?
2. What does `page.request` share with the page, and why does that matter for `signed_in_page`?
3. What is user enumeration and which requirement prevents it?
4. Why is `//evil.example` in the open-redirect test and not just `https://evil.example`?
5. Why does the sign-out test visit `/account` afterwards?
6. What does `storage_state` contain, and why must it never be committed?
7. When is `storage_state` the wrong tool?
8. Why does the empty-password registration row exist?

<details>
<summary>Answers</summary>

1. Logging in through the UI makes every test depend on the login page. Only the tests about
   authentication should.
2. The browser context's cookies, so a session created by an API call is the session the page uses.
3. Discovering which emails have accounts from differing error messages. `FR-AUTH-05` (one message).
4. A protocol-relative URL begins with `/`, so a "starts with a slash" check accepts it, yet it leaves
   the site. A good test tries each shape of attack.
5. To prove the *server* ended the session, not only that the page looks signed out.
6. Cookies and local storage (a snapshot of a context). It is as good as a password.
7. For tests that change the account's data, or when tests share one account in parallel.
8. `FR-AUTH-03` says all broken rules are reported together; only an input that breaks all three can show it.
</details>

## Common mistakes

* **Logging in through the form in every test.**
* **Different messages for "no account" and "wrong password".** (And not testing for it.)
* **Asserting a redirect happened but not where it went**, or testing one hostile URL when there are three shapes.
* **Checking that the button disappeared but not that the session ended.**
* **Hard-coded test users** that collide on the second run.
* **Committing `playwright/.auth/`** or any file that holds a live session.
* **Sharing one saved login between tests that change data.**
* **Asserting only `httpOnly` and forgetting `sameSite`**, or the reverse.

## Key takeaways

* Authenticate through the UI once; elsewhere create the session through the API.
* Security requirements are testable: the vague message, the cookie flags, the redirect check.
* Assert negatives (password not echoed, other shopper's order absent).
* Verify the server-side effect of an action, not only the screen.
* `storage_state` is a speed tool for read-only tests and a secret to protect.
* Two contexts are two people: use them to test ownership.

## Further reading

* Playwright, authentication: <https://playwright.dev/python/docs/auth>
* Playwright, `BrowserContext.storage_state`: <https://playwright.dev/python/docs/api/class-browsercontext#browser-context-storage-state>
* OWASP, Authentication Cheat Sheet: <https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html>
* OWASP, Unvalidated Redirects: <https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html>
* MDN, Set-Cookie (`HttpOnly`, `SameSite`, `Secure`): <https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie>

## Next

[Module 16: API testing](16-api-testing.md)
