# Setup 3: Project and environment setup

> **Part 0: Setup** · about 30 minutes · needs an internet connection for steps 3 and 4

By the end of this guide you will have run the course's tests and seen them pass.

## The six steps at a glance

| # | Step | macOS / Linux | Windows (PowerShell) |
|--:|---|---|---|
| 1 | Get the code | `git clone <url>` then `cd Forkable-Playwright-Python-ECommerce-Automation-Testing` | the same |
| 2 | Create a virtual environment | `python3 -m venv .venv` | `python -m venv .venv` |
| 2 | Activate it | `source .venv/bin/activate` | `.venv\Scripts\Activate.ps1` |
| 3 | Install the Python packages | `python -m pip install -r requirements.txt` | `python -m pip install -r requirements.txt` |
| 4 | Download the browsers | `python -m playwright install` | `python -m playwright install` |
| 5 | Create your settings file | `cp .env.example .env` | `Copy-Item .env.example .env` |
| 6 | Verify | `python scripts/check_environment.py` then `pytest -m smoke` | the same |

The rest of this guide explains each step: what it does, why it is needed, and what to do when it
does not work.

---

## Step 1: Get the code

Choose a place for your projects, then download ("clone") the repository into it.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Make a projects folder | `mkdir -p ~/projects` | `mkdir ~\projects -Force` |
| Go into it | `cd ~/projects` | `cd ~\projects` |
| Clone | `git clone https://github.com/suryakulshreshtha/Forkable-Playwright-Python-ECommerce-Automation-Testing.git` | the same |
| Go into the project | `cd Forkable-Playwright-Python-ECommerce-Automation-Testing` | the same |

The command clones the course repository. To work on your own fork, replace `suryakulshreshtha` with your account name. If you were given the
project as a zip file instead, unzip it and `cd` into the folder: everything else is identical.

> **Fork or clone?** *Cloning* copies a repository to your computer. *Forking* first makes your own
> copy of it on GitHub, which you then clone. Fork if you want to publish your own solutions and
> have the CI pipeline run under your account: click **Fork** on the repository's GitHub page, then
> clone **your** fork.

**Every command from here on is run from inside the project folder.** If a command says a file
cannot be found, run `pwd` and check where you are.

---

## Step 2: Create and activate a virtual environment

### Why

A Python *package* is a library somebody else wrote (Playwright, pytest, Flask ...). This course
needs about a dozen, at specific versions. If you installed them into your computer's one global
Python, they would collide with the versions other projects need, sooner or later.

A **virtual environment** is a private Python for one project: a folder (here `.venv`) containing
its own copy of the `python` command and its own packages. Deleting the folder removes everything,
and nothing outside it is touched.

```text
your computer
├── global Python 3.13            <- leave this clean
└── projects/
    ├── this-course/.venv/        <- playwright 1.65, pytest 9.2 ... (this project only)
    └── some-other-project/.venv/ <- different versions, no conflict
```

### Create it (once)

| macOS / Linux | Windows (PowerShell) |
|---|---|
| `python3 -m venv .venv` | `python -m venv .venv` |

`-m venv` runs Python's built-in *venv* module; `.venv` is the name of the folder to create. The
leading dot hides it from normal file listings, and `.gitignore` keeps it out of Git.

### Activate it (every time you open a new terminal)

| Shell | Command |
|---|---|
| macOS / Linux (zsh, bash) | `source .venv/bin/activate` |
| Windows PowerShell | `.venv\Scripts\Activate.ps1` |
| Windows Command Prompt | `.venv\Scripts\activate.bat` |
| Git Bash on Windows | `source .venv/Scripts/activate` |

Your prompt now starts with `(.venv)`. That prefix is how you know the environment is active.
"Activating" only changes this one terminal window so that `python` and `pytest` mean the copies
inside `.venv`.

> **Windows: "running scripts is disabled on this system".** PowerShell blocks scripts by default.
> Allow scripts you created yourself, for your user account only, with this command from Python's
> own documentation, then activate again:
>
> ```text
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

### Check it

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Which Python is in use? | `which python` | `Get-Command python` |
| Expected | a path ending in `.venv/bin/python` | a path ending in `.venv\Scripts\python.exe` |
| Leave the environment | `deactivate` | `deactivate` |

**The most common setup mistake in this whole course is forgetting to activate.** The symptom is
`pytest: command not found` or `No module named playwright` in a terminal you opened later. The
cure is the activate command above.

---

## Step 3: Install the Python packages

With the environment active:

```text
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

`pip` is Python's package installer. `-r requirements.txt` tells it to install everything listed in
that file. Open the file: every line is a package pinned to an exact version (`playwright==1.65.2`)
with a comment saying what it is for.

> **Why pin exact versions?** So that the code you run is the code that was tested. An unpinned
> `playwright` would install whatever is newest on the day you run the command; your run could then
> differ from your colleague's and from CI's, and "it works on my machine" begins.
>
> **Why `python -m pip` and not just `pip`?** It guarantees the `pip` that runs belongs to the
> `python` that is active. On a machine with several Pythons, a bare `pip` can install into the
> wrong one.

What you just installed:

| Package | Role |
|---|---|
| `playwright` | Drives browsers |
| `pytest` | Finds and runs tests, reports results |
| `pytest-playwright` | Connects the two: provides the `page` fixture and options such as `--headed` |
| `pytest-xdist`, `pytest-rerunfailures`, `pytest-html` | Parallel runs, retries, HTML reports (Module 21) |
| `Faker`, `python-dotenv` | Generated test data; settings from a `.env` file (Module 11) |
| `pillow`, `axe-playwright-python` | Screenshot comparison; accessibility scans (Module 19) |
| `Flask` | Runs ForkMart, the demo store |
| `ruff` | Checks and formats the code |

---

## Step 4: Download the browsers

```text
python -m playwright install
```

Playwright does not use the Chrome or Safari already on your computer. It downloads its own builds
of three browser **engines**, matched exactly to the Playwright version you installed:

| Engine | Powers | What it tells you |
|---|---|---|
| Chromium | Google Chrome, Microsoft Edge, Opera, Brave | How most desktop and Android users see your site |
| Firefox | Mozilla Firefox | A genuinely independent engine |
| WebKit | Apple Safari on macOS and iOS | How iPhone users see your site, testable even from Windows or Linux |

The download is several hundred megabytes and goes into a cache folder in your user profile
(`~/Library/Caches/ms-playwright` on macOS, `%USERPROFILE%\AppData\Local\ms-playwright` on Windows,
`~/.cache/ms-playwright` on Linux), shared by all your projects.

| Variation | Command |
|---|---|
| Only Chromium (fastest way to get started) | `python -m playwright install chromium` |
| Linux: also install the system libraries the browsers need | `python -m playwright install --with-deps` |
| Use the Chrome already installed on your machine instead | add `--browser-channel chrome` to any `pytest` command |

> **Re-run this step whenever the `playwright` version in `requirements.txt` changes.** Each
> Playwright release works with one specific build of each browser. After an upgrade, the error
> "Executable doesn't exist ... Please run: playwright install" means exactly this.

---

## Step 5: Create your settings file

| macOS / Linux | Windows (PowerShell) |
|---|---|
| `cp .env.example .env` | `Copy-Item .env.example .env` |

The suite reads its settings from **environment variables**: named values that the operating system
hands to every program it starts. `.env` is a convenience: a text file of `NAME=value` lines that
the suite loads at start-up (see `framework/settings.py`).

- `.env.example` is committed to Git. It documents every setting and contains no secrets.
- `.env` is **yours**. It is listed in `.gitignore`, so anything you put in it stays on your machine.
  In a real project this is where passwords and API keys go, which is precisely why it must never be committed.

You do not need to change anything in `.env` now. The defaults work.

### Setting an environment variable by hand

You will occasionally set one for a single command or a single terminal session. The syntax is the
biggest difference between the two systems:

| | macOS / Linux | Windows (PowerShell) | Windows (Command Prompt) |
|---|---|---|---|
| For one command only | `FORKMART_BUGS=all pytest -m unit` | *(no one-line form: set, run, then remove)* | *(same)* |
| For this terminal session | `export FORKMART_BUGS=all` | `$env:FORKMART_BUGS = "all"` | `set FORKMART_BUGS=all` |
| Show it | `echo $FORKMART_BUGS` | `echo $env:FORKMART_BUGS` | `echo %FORKMART_BUGS%` |
| Remove it | `unset FORKMART_BUGS` | `Remove-Item Env:FORKMART_BUGS` | `set FORKMART_BUGS=` |

A real environment variable always wins over the same name in `.env`. That is deliberate: CI
systems configure a run with real variables, and your local file must not override them.

---

## Step 6: Verify

### 6a. The environment check

```text
python scripts/check_environment.py
```

It checks your Python version, that the environment is active, every package version, that each
browser starts, and that the demo store runs. Every `FAIL` line is followed by the command that
fixes it. Firefox and WebKit are reported as warnings rather than failures if they are missing,
because nothing before Module 21 requires them.

### 6b. The smoke tests

```text
pytest -m smoke
```

`-m smoke` selects the handful of tests marked as the most important. Expect output like this:

```text
forkmart: own store per test worker
forkmart seeded defects: none
test data seed: 862783  (replay with TEST_DATA_SEED=862783)
collected 896 items / 887 deselected / 9 selected

tests/m06_fixtures_and_parametrize/test_fixtures.py ..                   [ 22%]
tests/m12_page_objects/test_page_objects.py .                            [ 33%]
tests/m13_catalogue_and_search/test_catalogue.py .                       [ 44%]
tests/m14_cart_and_promotions/test_cart.py .                             [ 55%]
tests/m15_accounts_and_sessions/test_accounts.py .                       [ 66%]
tests/m17_checkout_payments_orders/test_checkout.py .                    [ 77%]
tests/m16_api_testing/test_api.py ..                                     [100%]

====================== 9 passed, 887 deselected in 6.16s =======================
```

Your seed, the item count (it grows if you add tests) and the timing will differ; what matters is
`9 passed` and no failures. Each dot is a passed test. You did not start the store: pytest started a private copy for the run
and stopped it afterwards.

### 6c. See it with your own eyes

```text
pytest tests/m12_page_objects -k guest --headed --slowmo 500
```

A browser window opens and a "guest" finds a mug, adds it to the cart, and pays. `--headed` shows
the browser (the default is *headless*: no window); `--slowmo 500` pauses half a second between
actions so that a human can follow.

### 6d. Visit the store yourself

```text
python -m store
```

Open <http://127.0.0.1:5055> in your own browser and look around: you will spend the whole course
testing this site. Sign in with `demo@forkmart.test` / `Demo1234!`. Stop the server with
<kbd>Ctrl</kbd>+<kbd>C</kbd>.

---

## Everyday commands from now on

| When | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Starting work (new terminal) | `cd ~/projects/Forkable-Playwright-Python-ECommerce-Automation-Testing` then `source .venv/bin/activate` | `cd ~\projects\Forkable-Playwright-Python-ECommerce-Automation-Testing` then `.venv\Scripts\Activate.ps1` |
| Run everything | `pytest` | `pytest` |
| Run one module's tests | `pytest tests/m08_locators` | `pytest tests\m08_locators` |
| Run one test, visibly | `pytest tests/m08_locators -k strict --headed` | `pytest tests\m08_locators -k strict --headed` |
| Finishing work | `deactivate` | `deactivate` |

A complete command reference is in [Appendix A](../appendix/a-command-cheat-sheet.md).

## Starting over

If the environment ever gets into a state you cannot explain, rebuild it. It takes two minutes and
loses nothing, because the environment contains no work of yours.

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Leave and delete it | `deactivate; rm -rf .venv` | `deactivate; Remove-Item -Recurse -Force .venv` |
| Then | repeat steps 2 and 3 | repeat steps 2 and 3 |

## Next

[Setup 4: Editor and Git basics](04-editor-and-git-basics.md), or, if anything above failed, [Setup 5: Troubleshooting](05-troubleshooting.md).
