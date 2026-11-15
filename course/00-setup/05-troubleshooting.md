# Setup 5: Troubleshooting

> **Part 0: Setup** · reference · come back whenever something that worked stops working

**First, always:**

```text
python scripts/check_environment.py
```

It tests each part of the setup separately and prints the fixing command next to anything that
fails. Most problems below are diagnosed by it in one run.

**Second: read the whole error.** In a Python error (a "traceback"), the *last* line says what went
wrong; the lines above say where. Playwright's errors additionally list what it was waiting for.

---

## Installation problems

| Symptom | Cause | Fix |
|---|---|---|
| `python: command not found` (macOS / Linux) | On these systems the command outside a virtual environment is `python3` | Use `python3 -m venv .venv`. After activating, `python` works |
| `python` opens the Microsoft Store, or "Python was not found" (Windows) | No Python installed, or its app alias is switched off | Install as described in [Setup 2](02-install-the-toolchain.md). Check *Settings → Apps → Advanced app settings → App execution aliases*. Open a **new** PowerShell window |
| `'git' is not recognized` | Git is not installed, or the terminal was opened before it was | Install Git, then open a new terminal |
| `running scripts is disabled on this system` (Windows) | PowerShell's default policy blocks the activation script | `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`, then activate again |
| `pip install` fails with `SSL: CERTIFICATE_VERIFY_FAILED` (macOS) | The certificates step of the Python installer was skipped | Open *Applications → Python 3.13* and double-click **Install Certificates.command** |
| `pip install` fails behind a company network | A proxy or a TLS-inspecting firewall is in the way | Ask IT for the proxy address; then `python -m pip install --proxy http://proxy.example:8080 -r requirements.txt` |
| `ERROR: Could not find a version that satisfies the requirement ...` | Your Python is older than a package supports | `python --version` must print 3.11 or higher. Recreate `.venv` with a newer Python |

## "It worked yesterday"

| Symptom | Cause | Fix |
|---|---|---|
| `pytest: command not found` / `not recognized` | The virtual environment is not active in this terminal | Activate it: `source .venv/bin/activate` or `.venv\Scripts\Activate.ps1`. The prompt must show `(.venv)` |
| `ModuleNotFoundError: No module named 'playwright'` | The same, or packages were installed into another Python | Activate, then `python -m pip install -r requirements.txt` |
| `ModuleNotFoundError: No module named 'framework'` or `'store'` | pytest was started from another folder | `cd` to the project root (the folder containing `pyproject.toml`) |
| `fixture 'page' not found` | `pytest-playwright` is not installed in the active environment | `python -m pip install -r requirements.txt` |

## Browser problems

| Symptom | Cause | Fix |
|---|---|---|
| `Executable doesn't exist at ...ms-playwright...` and "Please run: playwright install" | The browsers were never downloaded, or Playwright was upgraded since | `python -m playwright install` |
| The download is blocked or times out | A firewall blocks Playwright's download server | Use a browser you already have: add `--browser-channel chrome` (or `msedge`) to your `pytest` commands. Or ask IT to allow the download |
| Linux: `Host system is missing dependencies to run browsers` | System libraries are missing | `python -m playwright install --with-deps` (needs `sudo`) |
| WebKit will not start on an old macOS or Linux | WebKit builds need a recent operating system | Run the other engines: `pytest --browser chromium --browser firefox` |
| A browser window flashes and closes | Nothing is wrong: tests are fast | Slow it down: `--headed --slowmo 500` |
| No browser window at all | Tests run *headless* by default | Add `--headed` |

## Store and port problems

| Symptom | Cause | Fix |
|---|---|---|
| `python -m store` says `Address already in use` | Another copy of the store (or another program) is using port 5055 | Stop the other copy (<kbd>Ctrl</kbd>+<kbd>C</kbd> in its terminal), or use `python -m store --port 5056` |
| Tests fail with `ERR_CONNECTION_REFUSED` | You ran with `--base-url` or `FORKMART_BASE_URL` pointing at a store that is not running | Start the store, or remove the setting so that pytest starts its own |
| A test passes alone but fails against a store you started by hand | Your long-running store has accumulated data: lower stock, existing accounts | Restart the store, or let pytest start a fresh one |

Finding what is using a port:

| macOS / Linux | Windows (PowerShell) |
|---|---|
| `lsof -i :5055` | `Get-NetTCPConnection -LocalPort 5055` |

## Test failures that are really setup problems

| Symptom | Cause | Fix |
|---|---|---|
| Many tests fail and the run header shows `forkmart seeded defects: ...` | `FORKMART_BUGS` is set in your terminal or in `.env` | Remove it: `unset FORKMART_BUGS` or `Remove-Item Env:FORKMART_BUGS`, and check `.env` |
| Visual tests are **skipped** with "No baseline ... saved one" | First run on this machine: there was nothing to compare against | Expected. Run them again and they compare. See Module 19 |
| Visual tests **fail** after you changed machine, browser or font settings | Baselines are specific to a browser and operating system | Inspect the `-diff.png` in `test-results/`; if the change is expected, `pytest -m visual --update-snapshots` |
| `'smoek' not found in markers configuration option` | A marker name is misspelt (the project runs with `--strict-markers`) | Correct the name; the registered markers are listed by `pytest --markers` |
| Every test errors with `PytestUnraisableExceptionWarning` or another warning shown as an error | The project turns warnings into errors on purpose | Read the warning: it names the real problem. Do not silence it blindly |

## Windows specifics

| Symptom | Fix |
|---|---|
| `curl` behaves strangely in PowerShell 5 | Type `curl.exe`; plain `curl` is an alias for another command there |
| Paths longer than 260 characters fail | Keep the project in a short path such as `C:\Users\you\projects\`, not deep inside OneDrive or Documents |
| Line endings show every line as changed in Git | The project's `.gitattributes` normalises them; run `git add --renormalize .` once |
| Antivirus makes the first test run very slow | The first launch of each browser is scanned. Later runs are faster |
| `&&` between commands is rejected | Windows PowerShell 5 does not support `&&`. Use `;` or run the commands one per line. (PowerShell 7 supports `&&`) |

## macOS specifics

| Symptom | Fix |
|---|---|
| "`chromium` cannot be opened because the developer cannot be verified" | Should not happen with `playwright install`. If it does, delete the cache folder `~/Library/Caches/ms-playwright` and install again |
| `xcrun: error: invalid active developer path` after a macOS update | Reinstall the command-line tools: `xcode-select --install` |
| `zsh: command not found: code` | In VS Code: Command Palette → **Install 'code' command in PATH** |

## Getting more information out of a failure

| Want | Command |
|---|---|
| Full details of one failing test | `pytest path/to/test_file.py -k test_name -vv` |
| Stop at the first failure | `pytest -x` |
| Rerun only what failed last time | `pytest --lf` |
| Watch the browser | `pytest ... --headed --slowmo 500` |
| Step through in the Playwright Inspector (macOS / Linux) | `PWDEBUG=1 pytest -s ... -k test_name` |
| Step through in the Playwright Inspector (PowerShell) | `$env:PWDEBUG=1; pytest -s ... -k test_name` |
| Open the recorded trace of a failure | `python -m playwright show-trace test-results/<folder>/trace.zip` |

## Still stuck?

Write the problem down as a bug report: what you ran, what you expected, what happened, and the
full error text. ([manual-testing/bug-report-template.md](../../manual-testing/bug-report-template.md)
shows how.) Half the time, writing it out reveals the answer; the other half, you now have exactly
what someone needs in order to help you.

## Next

[Module 01: Software testing fundamentals](../01-testing-foundations/01-software-testing-fundamentals.md)
