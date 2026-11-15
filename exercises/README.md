# Exercises: fix the broken tests

Reading about debugging is no substitute for doing it. The six tests in
[`broken/test_fix_me.py`](broken/test_fix_me.py) all fail, each for a different, very common reason.
Your job is to make them pass **without weakening what they check**.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run all six | `pytest exercises/broken` | `pytest exercises\broken` |
| Run one | `pytest exercises/broken -k exercise_3` | `pytest exercises\broken -k exercise_3` |
| Watch it in a browser | `pytest exercises/broken -k exercise_3 --headed --slowmo 500` | `pytest exercises\broken -k exercise_3 --headed --slowmo 500` |
| Open the trace of a failure | `python -m playwright show-trace test-results/<folder>/trace.zip` | `python -m playwright show-trace test-results\<folder>\trace.zip` |

How to work:

1. Run one exercise and **read the failure message to the end**. Playwright's messages say what it
   was waiting for and what it found instead.
2. Form a hypothesis before you change anything. Write it down in a comment.
3. Open the trace (Module 10) and check the hypothesis against what the browser actually did.
4. Fix the test. The store is not broken in any of these; the tests are.
5. Compare with [`solutions/test_fix_me_solution.py`](solutions/test_fix_me_solution.py), which also explains each cause.

These files are not part of the normal test run (`pytest` on its own only collects `tests/`), so
they never turn your build red.

| Exercise | The lesson it reinforces |
|---|---|
| 1 | [Module 08: Locators](../course/03-playwright-core/08-locators.md) (strictness) |
| 2 | [Module 09: Auto-waiting and assertions](../course/03-playwright-core/09-actions-auto-waiting-assertions.md) |
| 3 | [Module 09](../course/03-playwright-core/09-actions-auto-waiting-assertions.md) (native dialogs) |
| 4 | [Module 17: Checkout](../course/05-ecommerce-flows/17-checkout-payments-orders.md) (iframes) |
| 5 | [Module 04: Python essentials](../course/02-python-and-pytest/04-python-essentials-for-testers.md) (money) |
| 6 | [Module 17: Checkout](../course/05-ecommerce-flows/17-checkout-payments-orders.md) (pop-up windows) |
