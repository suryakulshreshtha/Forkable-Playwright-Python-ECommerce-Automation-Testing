# Module 19: Visual and accessibility testing

> **Part 6: Advanced Playwright** · about 5 hours
> **Code:** [`tests/m19_visual_and_accessibility/test_visual.py`](../../tests/m19_visual_and_accessibility/test_visual.py), [`test_accessibility.py`](../../tests/m19_visual_and_accessibility/test_accessibility.py) and [`framework/utils/visual.py`](../../framework/utils/visual.py)
> **Requirements:** `NFR-A11Y-01`, `NFR-A11Y-02` in [`docs/store-requirements.md`](../../docs/store-requirements.md)

Two kinds of defect slip past every functional assertion in the course so far. In the first, the page
**works but looks wrong**: the price is still in the document but it is white on white, or a button has
slid under the footer. In the second, the page **works for you but not for everyone**: a form field with
no label that a screen reader cannot name, a link nobody can reach with the Tab key. This module tests
both.

## Learning objectives

After this module you can:

1. Explain how a **screenshot comparison** works, and build one from first principles.
2. Write stable visual tests (element screenshots, deterministic content) and manage **baselines**.
3. Explain why baselines are **platform-specific** and what a team does about it.
4. Run an automated **accessibility scan** with axe-core and read its report.
5. Test **names, roles, landmarks and announcements**, and use an ARIA snapshot.
6. Test **keyboard operation** and a visible focus indicator.
7. Say what automation can and cannot find, and what still needs a person.

---

## Part A: Visual testing

### 1. The idea

A **visual test** takes a screenshot, compares it with an approved earlier screenshot (the **baseline**), and
fails when too many pixels differ. It is the only automated check that sees what a human sees.

> **Honest note about Python.** Playwright's Node.js test runner has a built-in screenshot
> assertion (`toHaveScreenshot`). Playwright for **Python does not**: the assertion list of the pinned
> version, 1.65.2, contains `to_match_aria_snapshot` but no screenshot matcher. Python can *take* screenshots
> (`locator.screenshot()`) and you must supply the comparison. This course does, in about 130 lines of
> readable Pillow code (`framework/utils/visual.py`). That is a feature for a learner: you will see how
> the technique works instead of trusting a black box. (Libraries and cloud services exist that do this
> for you; the end of Section 5 says when to prefer one.)

### 2. How the comparison works

The module's first half tests the algorithm itself with tiny generated images, with no browser:

1. Open both images; if their **sizes differ**, they never match.
2. Compare **pixel by pixel**. A pixel *differs* when any colour channel (red, green or blue; each 0 to
   255) is further apart than `channel_tolerance` (default 16). Anti-aliasing and font smoothing shift
   colours by a few units, and that is not a visual change.
3. **Pass** when the share of differing pixels is at most `max_diff_ratio` (default 0.1%).
4. **On failure**, save the actual image and a **diff image** (the differing pixels in red on a faded copy
   of the baseline) so a person can see what moved.

The tests make each rule a fact you can read:

| Test | What it pins down |
|---|---|
| `test_identical_images_have_no_differing_pixels` | The control case: 0 differing, ratio 0.0 |
| `test_one_changed_pixel_is_counted` | One red dot on a 20×10 image: 1 of 200 pixels, ratio 0.005, and the diff image shows that exact pixel red |
| `test_tiny_colour_differences_are_tolerated` | `(250,250,250)` vs white: 0 differences at the default tolerance, **all 200** at tolerance 2 |
| `test_images_of_different_sizes_never_match` | A one-pixel-taller image: `same_size is False`, ratio 1.0 |
| `test_the_baseline_workflow` | The whole life cycle, below |
| `test_a_small_difference_can_be_allowed` | The same single pixel passes at a 1% budget and fails at 0.1% |

The baseline **life cycle** is the heart of visual testing, and one test walks it:

1. **No baseline yet:** the first screenshot *becomes* the baseline (`"created"`).
2. **Same picture again:** `"matched"`.
3. **The page changed:** the comparison fails, with the message `200 of 200 pixels differ`, and leaves
   `button-actual.png` and `button-diff.png` as evidence.
4. **The change was intended:** approve it with `update=True` (`"updated"`), and the new picture now matches.

Step 4 is a **human decision**: a visual test cannot tell a bug from a redesign. Somebody must look at the
diff and say "yes, that is what we wanted". If your team approves updates without looking, you have a
test that only measures how often people press the button.

### 3. Visual tests of the store

```python
@pytest.mark.visual
def test_the_cart_summary_looks_as_approved(page, shop_api, assert_snapshot):
    shop_api.add_to_cart(PRODUCTS.MUG.id, 2)
    shop_api.apply_promo("WELCOME10")
    cart = CartPage(page).open()
    cart.summary.wait_until_priced()
    expect(cart.summary.total).to_have_text("$31.09")     # content is as expected...
    assert_snapshot(cart.summary.root, "cart-summary")     # ...now check how it LOOKS
```

Look at the **order**: functional assertion first, picture second. If the total is wrong the test should say so in words,
not in a pixel count. Four rules from the test file keep visual tests stable:

| Rule | Why |
|---|---|
| **Screenshot an element, not the page** | Less area, fewer reasons to change. A footer edit must not fail a cart test |
| **Make the content deterministic first** | A fixed cart and promo; no dates, no random data, no "3 minutes ago" |
| **Wait until the page has settled** | `wait_until_priced()`; never a screenshot of a half-drawn page |
| **Stop motion and the caret** | `screenshot(animations="disabled", caret="hide")`, done for you by `assert_snapshot` |

Run them with the `visual` marker, and approve what the page looks like now with a flag:

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run the visual tests | `pytest -m visual` | `pytest -m visual` |
| Approve the current look | `pytest -m visual --update-snapshots` | `pytest -m visual --update-snapshots` |

### 4. A test that proves the comparison has teeth

How do you know a visual test could ever fail? Break the styling on purpose and see:

```python
page.add_style_tag(content="[data-testid='total'] { color: transparent !important; }")
expect(cart.summary.total).to_have_text("$31.09")       # the functional assertion STILL PASSES
with pytest.raises(SnapshotMismatch):
    assert_matches_baseline(screenshot(), baseline, ...)  # the visual one does not
```

The text is still in the document, so `to_have_text` passes; but the shopper sees no total. That is
the case a functional test cannot see and a visual test exists for.

> **A bug found while writing this module (and fixed).** The first version of this test reused the
> shared `assert_snapshot` fixture and the shared `cart-summary` baseline. Running
> `pytest --update-snapshots` then (a) made the test *fail* with "DID NOT RAISE", because an update never
> raises, and worse (b) **overwrote the approved baseline** (the file on disk changed) with a picture taken after the deliberate breakage.
> It was found by actually running that command, not by reading the code. The fix keeps the test's own
> baseline in pytest's temporary folder (`tmp_path`), so it needs no committed image and an update
> flag cannot reach it. Two lessons: *a test that deliberately breaks something must not share state
> with the tests that protect it*, and *run every flag your documentation mentions*.

### 5. Baselines are platform-specific: what to do about it

A screenshot depends on the operating system, the browser build, the fonts that are installed and the
screen's pixel density. A baseline made on your Mac will fail on a Linux CI server, not because anything
is wrong but because text is drawn slightly differently. `assert_snapshot` therefore stores baselines in a
folder named for **browser and operating system**:

```text
tests/m19_visual_and_accessibility/__snapshots__/chromium-linux/cart-summary.png
tests/m19_visual_and_accessibility/__snapshots__/chromium-darwin/cart-summary.png
tests/m19_visual_and_accessibility/__snapshots__/chromium-windows/cart-summary.png
```

When there is **no baseline for this platform**, the fixture saves one and **skips** the test, reporting
it honestly as *skipped* rather than as a pass that compared nothing. Real output from a fresh checkout:

```text
SKIPPED [1] conftest.py:259: No baseline for 'login-form' on this platform yet: saved one. Run again.
SKIPPED [1] conftest.py:259: No baseline for 'cart-summary' on this platform yet: saved one. Run again.
31 passed, 2 skipped in 14.28s
```

and the second run:

```text
33 passed in 13.79s
```

(These are the totals for this module alone, run on four workers.)

**This repository does not commit baselines**: `__snapshots__/` is in `.gitignore`. The reason is honest
and practical: a baseline generated on the machine that wrote this course would fail on yours, and a failing
test you cannot explain teaches nothing. Each learner generates their own on the first run.

**A real project does the opposite**, and you should know how:

1. Pick **one environment** to be the source of truth, normally the CI runner (or the Docker image from
   Module 23, which fixes the browser build and fonts).
2. Generate baselines **there**, with `--update-snapshots`, and download them as a build artifact.
3. A person **reviews the images** and commits them (remove `__snapshots__/` from `.gitignore`).
4. Run visual tests in CI only; run them locally only inside the same Docker image.

Some teams skip all this and use a hosted visual-testing service, which renders in a controlled
environment and gives a review screen for approvals. That is a reasonable trade of money for time.

### 6. Real results: what a visual test notices

Each change was made on a scratch copy of the repository with baselines present, running the nine tests
of `test_visual.py`:

| Change to the store's CSS | Result |
|---|---|
| The summary's total row border changed to red (`#d00`), the same size | `test_the_cart_summary_looks_as_approved` fails: **626 of 129750 pixels differ (0.48%, allowed 0.10%)**, with a diff image |
| The total's font made slightly larger (1.1rem to 1.15rem) | The same test fails: **"the image sizes differ"**, with no diff image |
| The summary's padding changed from 1rem to 1.1rem | The same: "the image sizes differ" |

The second and third rows teach something that a diagram would not. When a change makes the element a
*different size*, the pixel comparison cannot run, so the report says only that the sizes differ and shows
no highlighted diff. The *actual* image is saved, and comparing it with the baseline by eye finds the change in
seconds, but the tool is less helpful exactly when the layout moved. A mature visual tool reports "the
element is 4 px taller" and shows both images side by side; the exercises ask you to add that message.

## Part B: Accessibility testing

### 7. What accessibility is, and what automation can find

**Accessibility** (written **a11y**: *a*, eleven letters, *y*) means that people with disabilities can use the site: with a
screen reader, with only a keyboard, with low vision, with colour-blindness. For a shop it is also revenue,
and in many countries a legal duty. The reference standard is the
[Web Content Accessibility Guidelines (WCAG)](https://www.w3.org/WAI/standards-guidelines/wcag/).

**Automation finds the mechanical part**: a field with no label, an image with no alt text, text with too little
contrast, duplicate ids. Even with a good tool this is *a portion* of the possible problems. No percentage
is quoted here: published figures vary by method and none was verified for this course. The rest needs a
person: is the alt text *meaningful*? does the focus order *make sense*? is the page usable with a screen
reader at 200% zoom? Automate the mechanical part so it can never regress, and schedule the manual part.

### 8. Scans with axe-core

[axe-core](https://github.com/dequelabs/axe-core) is the engine behind most accessibility checkers. The
course uses it through the `axe-playwright-python` package, wrapped in one helper:

```python
def scan(page) -> list[str]:
    results = Axe().run(page)
    return [f"{v['id']} ({v['impact']}): {v['help']} -> {[n['html'][:90] for n in v['nodes']]}"
            for v in results.response["violations"]]
```

Returning **readable lines** matters: the assertion `assert scan(page) == []` then fails with the rule, its
impact and the offending HTML in the pytest report, not with "list is not empty".

The module scans in four situations, because each is a different page as far as markup goes:

| Test | What it scans |
|---|---|
| `test_page_has_no_detectable_accessibility_violations` | Eight pages (home, catalogue, a product, cart, login, register, support, stores). `wait_until_settled(page)` runs first: **scan the finished page, not the loading state** |
| `test_pages_that_need_a_cart_are_scanned_in_a_realistic_state` | The cart and the checkout **with items and a promo**, including the payment iframe |
| `test_error_states_are_accessible_too` | The login page *after a failed sign-in*: error messages are markup too |
| `test_the_dark_theme_keeps_enough_contrast` | Three pages with `color_scheme="dark"`: a second theme is a second set of colour combinations to get wrong |

### 9. Trust, but verify: does the scanner ever fail?

A scan that can never fail proves nothing. `test_the_scanner_really_does_find_problems` removes a label on
purpose and checks that the tool reports it:

```python
page.evaluate("document.querySelector('label[for=password]').remove()")
violations = scan(page)
assert len(violations) == 1
assert violations[0].startswith("label (critical)")
```

The same question for the whole store: the seeded defect `a11y-label` removes the newsletter email field's
label from the page footer. This is the real result with the defect on:

```text
13 failed, 20 passed
```

All eight page scans fail (the footer is on every page), and so do the cart-and-checkout scan, the login error
scan and all three dark-theme scans. One defect, thirteen reds: you will recognise **one root cause with many symptoms**. Look at the *first*
failing message, fix that, and re-run before reading the rest.

### 10. Names, roles and structure

A screen reader announces an element's **role** (what it is) and **accessible name** (what it is called). You
met them as locators in Module 08; here they are the *thing under test*.

* **ARIA snapshot.** `expect(locator).to_match_aria_snapshot(yaml)` compares the element's accessibility tree,
  written as YAML, which is "what a screen reader would announce". For the login form:

```yaml
- text: Email address
- textbox "Email address"
- text: Password
- textbox "Password"
- button "Sign in"
```

and for the main navigation a `navigation "Main"` containing a list of six items, the last being
`link "Cart, 0 items"`. It is compact, readable, and fails when a label, role or order changes. Keep ARIA
snapshots small and focused on **structure that matters**; one for a whole page is a test that fails on every edit.

* **Landmarks and headings.** `test_every_page_has_exactly_one_main_heading_and_landmark` loops over five pages and
  asserts exactly one `h1`, one `main`, one `navigation "Main"` and `lang="en"` on `<html>`. These are the
  signposts a screen-reader user jumps between.
* **The badge's meaning.** The cart link's name is **"Cart, 0 items"**, and after adding one product **"Cart, 1 item"**:
  the plural changes. A sighted shopper sees "(1)"; a screen-reader user must hear more than "link, one".
* **Errors are announced.** `role="alert"` makes a screen reader read a message the moment it appears. The
  test enters a bad quantity and asserts the alert's text, `aria-invalid="true"` on the field, **and**
  `to_have_accessible_description("Enter a quantity between 1 and 10.")`, which proves the error is *tied* to the field
  (`aria-describedby`) and not just placed near it.
* **Text alternatives.** The product image has the product's name as its accessible name, and the star rating
  is announced as "Rated 4.8 out of 5", not as a "black star" character.

### 11. Keyboard only

Many people never use a mouse. Four tests operate the site with the keyboard alone:

1. **Add to cart without a mouse.** Focus the quantity field, select all (`ControlOrMeta+A`, which means
   Ctrl on Windows and Linux and Cmd on macOS), type `3`, press Enter, and expect the badge to read 3. There is
   **no click anywhere in the test**.
2. **Focus order.** On the login form, focus the email field, press Tab, expect the password field to be
   focused; Tab again, expect the *Sign in* button. A sensible order is a requirement, not an accident.
3. **A visible focus indicator.** Press Tab twice (the first stop is the *skip link*, "Skip to main content"), and assert
   the focused element has `outline-style: solid` and an outline at least 2 px wide. Removing the outline
   because it "looks ugly" is one of the most common accessibility defects.
4. **A dialog operable from the keyboard.** The promo pop-up must take focus when it opens, so pressing Enter
   activates *No thanks* and closes it. (A dialog that traps a keyboard user, or leaves focus behind it, is the
   classic failure.)

### 12. What still needs a person

Do these by hand, regularly, with a charter (Module 03):

| Check | How |
|---|---|
| Is the **alt text meaningful**? | Read it aloud; would it make sense without the picture? |
| Does a **screen reader** make sense of the checkout? | VoiceOver on macOS (`Cmd+F5`) or NVDA on Windows (free) |
| Is everything usable at **200% zoom** and in a narrow window? | Browser zoom, then the reflow of the page |
| Does it work with **no mouse at all**, start to finish? | Unplug it or ignore it; complete a purchase |
| Is information carried by **colour alone**? | Look at the page in greyscale |
| Is the **language** natural, short and consistent? | Read the error messages as a stranger would |

## 13. Run it

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Whole module | `pytest tests/m19_visual_and_accessibility -v` | `pytest tests\m19_visual_and_accessibility -v` |
| Only accessibility | `pytest -m a11y` | `pytest -m a11y` |
| Only visual | `pytest -m visual` | `pytest -m visual` |
| Approve current look | `pytest -m visual --update-snapshots` | `pytest -m visual --update-snapshots` |
| Switch on the label defect | `FORKMART_BUGS=a11y-label pytest -m a11y` | `$env:FORKMART_BUGS = "a11y-label"; pytest -m a11y` |
| Switch it off | (applied to that command only) | `Remove-Item Env:FORKMART_BUGS` |

On the first run on a machine the two baseline-dependent tests are **skipped** and a baseline is saved;
run again to see them compare. Expect **33 passed** (31 passed and 2 skipped the very first time). Add
`--browser-channel chrome` if you did not install Playwright's own browsers.

## Exercises

1. **Explore first.** Without any tool, use only the keyboard to buy a mug from the home page to the
   confirmation. Write down every place you lost your way, could not see the focus, or could not operate a control.
2. **Break it, watch it.** Switch on `a11y-label` and run `pytest -m a11y`. Read the **first** failure and say
   what the shopper with a screen reader would experience. Then find the line in `store/templates/` that
   the defect changes (search for `SEEDED DEFECT`).
3. **A change that is not a bug.** Change the total row's border colour (as in Section 6), run the visual test,
   open the `-diff.png` image from `test-results/`, and approve it with `--update-snapshots`. What did you
   look at before approving? Restore the CSS and the baseline.
4. **Sizes differ.** Make the larger-font change of Section 6, read the failure, and then improve
   `assert_matches_baseline` so that when sizes differ it reports both sizes (for example "baseline 359×361, actual 359×365")
   and still saves the actual image. Add a unit test for it in the first half of `test_visual.py`.
5. **Tolerance.** Using `png()` from the test file, find the *smallest* `channel_tolerance` that treats
   `(250, 250, 250)` as different from white, and the smallest `max_diff_ratio` that still lets a single
   pixel through on a 20×10 image. What are the risks of a very high tolerance?
6. **Write one.** Add a keyboard test for the cart: Tab to *Remove* on the first line and press Enter; assert
   the line goes. Add an ARIA snapshot for the cart summary. Which of the two is the more brittle, and why?
7. **Contrast by hand.** Pick the grey text of the footer and compute its contrast ratio against its background using the WCAG formula
   (look it up; it uses relative luminance). Is it above 4.5:1? Then check: axe reports a `color-contrast` violation only when the ratio is too low.
8. **Policy.** Your team has 40 visual tests, three developers on macOS and one on Windows, and CI on Linux.
   Write the policy: where baselines are generated, who approves them, and what runs where.

## Check your understanding

1. Why does the visual test assert the total's *text* before the screenshot?
2. What is a baseline, and who decides it should change?
3. Why is the channel tolerance not zero?
4. Why are baselines stored per browser and operating system?
5. What does it mean that `assert_snapshot` *skips* when there is no baseline?
6. What can axe-core not find?
7. What does `to_have_accessible_description` prove that "the error is visible" does not?
8. Why does the focus-visible test press Tab twice?

<details>
<summary>Answers</summary>

1. A wrong total should fail with words; the picture check is for what words cannot say (it is *visible*).
2. The approved image the next screenshot is compared with. A person who has looked at the diff.
3. Anti-aliasing and font smoothing shift colours by a few units; those are not visual changes.
4. Fonts, text smoothing and browser builds differ between platforms, so one platform's picture fails on another.
5. A comparison with nothing would "pass" without checking anything; skipping says so honestly.
6. Judgement: meaningful text alternatives, a sensible reading order, usability with a real screen reader.
7. That the message is programmatically *tied* to the field, so assistive technology announces it with the field.
8. The first Tab stop is the skip link; the second reaches the first form control.
</details>

## Common mistakes

* **Screenshotting a whole page** and failing on every footer edit.
* **Unstable content** in the picture: dates, random data, animation, a blinking caret.
* **Approving diffs without looking** at them.
* **Committing baselines made on one platform** and running them on another.
* **A test that breaks something on purpose and shares a baseline with a real test.**
* **Trusting a scan that has never been seen to fail.**
* **Scanning only the empty cart** and only the light theme.
* **Believing "axe passes" means "accessible".**
* **Removing the focus outline** because it looks untidy.

## Key takeaways

* Visual tests catch what functional assertions cannot see; accessibility tests catch what only some users see.
* A visual comparison is size check, tolerance, a diff budget and evidence on failure. A human approves changes.
* Baselines are platform-specific: generate them in the environment that runs them, and review before committing.
* Python Playwright has no screenshot assertion; this course shows how simple it is to write one.
* Scan real states (full cart, error, dark theme), and prove the scanner can fail.
* Test names, roles, landmarks, announcements, focus order and keyboard operation, not only axe rules.
* Automation finds the mechanical part; keep a manual accessibility routine.

## Further reading

* Playwright, screenshots: <https://playwright.dev/python/docs/screenshots>
* Playwright, ARIA snapshots: <https://playwright.dev/python/docs/aria-snapshots>
* Playwright, accessibility testing: <https://playwright.dev/python/docs/accessibility-testing>
* WCAG overview: <https://www.w3.org/WAI/standards-guidelines/wcag/>
* WCAG quick reference: <https://www.w3.org/WAI/WCAG22/quickref/>
* axe-core rules: <https://dequeuniversity.com/rules/axe/>
* WAI-ARIA Authoring Practices (keyboard patterns): <https://www.w3.org/WAI/ARIA/apg/>
* Pillow `ImageChops`: <https://pillow.readthedocs.io/en/stable/reference/ImageChops.html>

## Next

[Module 20: Flaky tests and test effectiveness](20-flaky-tests-and-test-effectiveness.md)
