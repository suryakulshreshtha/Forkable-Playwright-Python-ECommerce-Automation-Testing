# Manual testing workspace

Automation does not replace testing by a thinking person. It replaces the *repetitive* part of
testing so that people have time for the part that needs judgement. This folder holds the working
documents of that human side, written for ForkMart exactly as a professional team would write them.

Every document here is taught in
[Module 03: Test documentation and bug reporting](../course/01-testing-foundations/03-test-documentation-and-bug-reporting.md).

| Document | What it is | When you would write one |
|---|---|---|
| [test-plan.md](test-plan.md) | What will be tested, how, by whom, and when testing is "done" | Once per release or project |
| [test-cases.md](test-cases.md) | Step-by-step manual test cases with expected results, traced to requirements | When a check must be repeatable by anyone |
| [exploratory-charters.md](exploratory-charters.md) | Time-boxed missions for exploratory testing, with session notes | Every sprint: this is where new bugs are found |
| [checklists.md](checklists.md) | Short reminders: smoke test, release sign-off, "is this worth automating?" | Whenever a full test case would be overkill |
| [bug-report-template.md](bug-report-template.md) | The template, plus three worked examples at different quality levels | Every time you find a defect |

## How these documents connect to the automated tests

```text
docs/store-requirements.md      FR-PRICE-04: standard delivery is free from $50.00
        │
        ├── manual-testing/test-cases.md        TC-PRICE-02  (a person checks it by hand)
        │
        └── tests/m02_test_design/...           test_free_delivery_threshold  (a machine checks it on every commit)
```

The requirement identifiers are the thread. `tests/m20_reliability/test_suite_health.py` reads this
folder too: a requirement counts as covered when either an automated test or a manual test case
quotes its identifier.

## Practice

Start the store with a defect you have not looked up, and find it:

| macOS / Linux | Windows (PowerShell) |
|---|---|
| `FORKMART_BUGS=all python -m store` | `$env:FORKMART_BUGS="all"; python -m store` |

Eight defects are active. Use the charters in [exploratory-charters.md](exploratory-charters.md),
write each one up with [bug-report-template.md](bug-report-template.md), and only then compare with
the list in [docs/store-reference.md](../docs/store-reference.md#7-seeded-defects).
