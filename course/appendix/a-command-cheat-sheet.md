# Appendix A: Command cheat sheet

Every command here is used in a lesson. Run them from the repository folder with the virtual environment active ([Setup 3](../00-setup/03-project-and-environment-setup.md)).
Where macOS/Linux and Windows differ, both are shown; where they are identical, the Windows cell says "the same".

## Environment

| Task | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Create a virtual environment | `python3 -m venv .venv` | `python -m venv .venv` |
| Activate it | `source .venv/bin/activate` | `.venv\Scripts\Activate.ps1` |
| Leave it | `deactivate` | `deactivate` |
| Which Python? | `which python` | `Get-Command python` |
| Install the packages | `python -m pip install -r requirements.txt` | the same |
| Download all browsers | `python -m playwright install` | the same |
| One browser only | `python -m playwright install chromium` | the same |
| Linux: browsers and system libraries | `python -m playwright install --with-deps` | not needed |
| Create your settings file | `cp .env.example .env` | `Copy-Item .env.example .env` |
| Check the environment | `python scripts/check_environment.py` | `python scripts\check_environment.py` |
| Playwright version | `python -m playwright --version` | the same |

## Running tests

| Task | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Everything | `pytest` | `pytest` |
| One folder | `pytest tests/m13_catalogue_and_search` | `pytest tests\m13_catalogue_and_search` |
| One file | `pytest tests/m14_cart_and_promotions/test_cart.py` | `pytest tests\m14_cart_and_promotions\test_cart.py` |
| One test | `pytest path/to/test_file.py::test_name` | the same |
| By name | `pytest -k "promo and not expired"` | the same |
| By marker | `pytest -m smoke` · `pytest -m "unit or api"` · `pytest -m ui` | the same |
| Stop at the first failure | `pytest -x` | the same |
| Re-run only what failed | `pytest --lf` | the same |
| Verbose / quiet | `pytest -v` · `pytest -q` | the same |
| Show `print` output | `pytest -s` | the same |
| Debugger on failure | `pytest --pdb` | the same |
| List the tests without running | `pytest --collect-only -q` | the same |
| Slowest five | `pytest --durations=5` | the same |
| List the markers | `pytest --markers` | the same |

## Playwright options (from pytest-playwright)

| Task | Command |
|---|---|
| Watch the browser | `pytest --headed` (add `--slowmo 300` to slow it down) |
| Another browser | `pytest --browser firefox` · `--browser webkit` |
| Several browsers | `pytest --browser chromium --browser firefox` |
| Installed Chrome | `pytest --browser-channel chrome` |
| Emulate a device | `pytest --device "iPhone 13"` |
| Keep traces, screenshots, video | `--tracing on` · `--screenshot on` · `--video on` (this project already uses `retain-on-failure` and `only-on-failure`) |
| Artefact folder | `--output test-results` |
| Test a running store | `pytest --base-url http://127.0.0.1:5055` |

## Debugging and exploring

| Task | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Start the store | `python -m store` | the same |
| Start it with a defect | `FORKMART_BUGS=tax-rounding python -m store` | `$env:FORKMART_BUGS = "tax-rounding"; python -m store` |
| Playwright Inspector | `PWDEBUG=1 pytest -s path/to/test.py -k name` | `$env:PWDEBUG=1; pytest -s path\to\test.py -k name` |
| Record a draft test | `python -m playwright codegen --target python-pytest -o recorded_test.py http://127.0.0.1:5055` | the same |
| Open a trace | `python -m playwright show-trace test-results/<folder>/trace.zip` | `python -m playwright show-trace test-results\<folder>\trace.zip` |

## Speed, retries, reports (Module 21)

| Task | Command |
|---|---|
| Parallel, one worker per core | `pytest -n auto` |
| Parallel, four workers | `pytest -n 4` |
| Keep a file's tests together | `pytest -n 4 --dist loadfile` |
| Retry failures once | `pytest --reruns 1` |
| Retry only timeouts | `pytest --reruns 1 --only-rerun TimeoutError` |
| List the retried tests | `pytest --reruns 1 -rR` |
| Fail if a retry was needed | `pytest --reruns 1 --fail-on-flaky` (exit code 7) |
| HTML report (one file) | `pytest --html=report.html --self-contained-html` |
| JUnit XML | `pytest --junitxml=report.xml` |

## Effectiveness (Module 20)

| Task | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Run with one defect on | `FORKMART_BUGS=search-case pytest` | `$env:FORKMART_BUGS = "search-case"; pytest` |
| Switch it off again | (it applied to that command only) | `Remove-Item Env:FORKMART_BUGS` |
| Defect matrix, fast | `python scripts/defect_matrix.py` | `python scripts\defect_matrix.py` |
| Defect matrix, everything | `python scripts/defect_matrix.py --full` | `python scripts\defect_matrix.py --full` |
| One defect only | `python scripts/defect_matrix.py tax-rounding` | `python scripts\defect_matrix.py tax-rounding` |

## Code quality

| Task | Command |
|---|---|
| Lint | `ruff check .` |
| Lint and fix what is safe | `ruff check . --fix` |
| Check formatting | `ruff format --check .` |
| Format | `ruff format .` |
| Validate a workflow | `actionlint .github/workflows/ci.yml` (Windows: `actionlint .github\workflows\ci.yml`) |

## Git (Setup 4 and the publishing guide)

| Task | Command |
|---|---|
| What changed? | `git status` · `git diff` |
| Stage and commit | `git add <files>` then `git commit -m "message"` |
| Branch | `git switch -c my-branch` |
| History | `git log --oneline` |
| Add a remote and push | see [`docs/publishing-to-github.md`](../../docs/publishing-to-github.md) |

## Docker (optional, Module 23: not run in the course's environment)

| Task | Command |
|---|---|
| Build | `docker build -t forkmart-tests .` |
| Run the suite | `docker run --rm --init --ipc=host forkmart-tests` |
