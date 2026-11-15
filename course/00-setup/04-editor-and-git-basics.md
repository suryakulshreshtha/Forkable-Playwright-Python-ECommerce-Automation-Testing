# Setup 4: Editor and Git basics

> **Part 0: Setup** · about 25 minutes · optional but strongly recommended

## Part A: Visual Studio Code for this project

### Open the project

| macOS / Linux | Windows (PowerShell) |
|---|---|
| `code .` (from inside the project folder) | `code .` |

Or use *File → Open Folder...* and choose the project folder. Always open the **folder**, not a
single file: the editor needs to see the whole project to find your tests and the environment.

### Select the project's Python

1. Press <kbd>⌘</kbd>+<kbd>Shift</kbd>+<kbd>P</kbd> (macOS) or <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>P</kbd> (Windows) to open the Command Palette.
2. Type `Python: Select Interpreter` and press <kbd>Enter</kbd>.
3. Choose the entry whose path contains `.venv`.

The editor now uses the same Python and packages as your terminal. New terminals opened *inside*
VS Code (<kbd>Ctrl</kbd>+<kbd>`</kbd>) activate the environment for you.

### Project settings

Create a folder `.vscode` in the project and a file `settings.json` inside it with this content.
(The folder is in `.gitignore`: editor preferences are personal.)

```json
{
  "python.testing.pytestEnabled": true,
  "python.testing.unittestEnabled": false,
  "python.testing.pytestArgs": ["tests"],
  "[python]": {
    "editor.defaultFormatter": "charliermarsh.ruff",
    "editor.formatOnSave": true,
    "editor.rulers": [100]
  },
  "files.eol": "\n"
}
```

| Setting | Effect |
|---|---|
| `python.testing.pytestEnabled` | The *Testing* panel (flask icon) lists every test; run or debug one with a click |
| `editor.formatOnSave` with Ruff | Code is laid out consistently every time you save |
| `editor.rulers` | A faint line at column 100, this project's maximum line length |
| `files.eol` | New files use the same line endings on Windows and macOS |

### Running and debugging a test from the editor

- **Run:** open a test file and click the green triangle beside a test function.
- **Debug:** click in the margin left of a line number to set a red **breakpoint**, then right-click
  the triangle and choose *Debug Test*. Execution stops at your breakpoint; hover over any variable
  to see its value, and step line by line with <kbd>F10</kbd>.

  When a test is started under the VS Code debugger, the pytest-playwright plugin shows the browser
  window automatically, so you can watch the page while you step through the code.

[Module 10](../03-playwright-core/10-debugging-codegen-trace-viewer.md) covers debugging properly.

---

## Part B: Git in fifteen minutes

Git is a **version control system**: it keeps the full history of a folder so that you can see what
changed, go back, and work with other people without overwriting each other. For a test suite it
is also what triggers automated runs: push a change, and CI tests it.

### The model in one picture

```text
 working folder ──git add──▶ staging area ──git commit──▶ local history ──git push──▶ GitHub
   (your files)               (what goes into             (on your machine)          (shared)
                               the next snapshot)
        ◀──────────────────────────── git pull ─────────────────────────────────────────┘
```

- A **commit** is a snapshot of the project with a message explaining why it was made.
- A **branch** is a line of work. `main` is the one everybody trusts. You do new work on a branch
  of your own and merge it into `main` when it is ready and its tests pass.
- A **remote** is a copy of the repository somewhere else; `origin` is the conventional name for
  the one on GitHub.

### The commands you need

These are identical on macOS, Linux and Windows.

| Goal | Command |
|---|---|
| What has changed? | `git status` |
| Show the changes line by line | `git diff` |
| Start a branch for a piece of work | `git switch -c add-wishlist-tests` |
| Choose what goes into the next commit | `git add tests/m18_network_and_emulation/test_emulation.py` |
| Record the snapshot | `git commit -m "Add wishlist persistence test"` |
| See the history | `git log --oneline` |
| Send your branch to GitHub | `git push -u origin add-wishlist-tests` |
| Bring in other people's changes | `git pull` |
| Go back to the main branch | `git switch main` |
| Throw away uncommitted changes to one file | `git restore path/to/file.py` |

### A daily routine

```text
git switch main            # start from the trusted branch
git pull                   # make sure it is up to date
git switch -c my-change    # a branch for today's work
... edit files, run pytest until it passes ...
git status                 # review what changed
git add <the files you meant to change>
git commit -m "Explain WHY this change exists"
git push -u origin my-change
```

Then open a **pull request** on GitHub: a proposal to merge your branch into `main`. The CI
pipeline (Module 22) runs the whole suite against it, and a colleague reviews it.

### Writing a commit message

```text
Add boundary tests for the free-delivery threshold

The threshold check used ">" in an earlier draft; these three cases
(49.99, 50.00, 50.01) pin the behaviour to FR-PRICE-04.
```

First line: what the commit does, in the imperative, under about 70 characters. Then a blank line.
Then, if it helps, *why*. Future you will read this while hunting a bug at an inconvenient hour.

### What never goes into Git

| Never commit | Why | How this project prevents it |
|---|---|---|
| `.env`, saved login state (`playwright/.auth/`) | Contains secrets and session cookies | Listed in `.gitignore` |
| `.venv/` | Huge, machine-specific, rebuildable from `requirements.txt` | Listed in `.gitignore` |
| `test-results/`, reports | Generated output, different on every run | Listed in `.gitignore` |

`.gitignore` is a plain text file of patterns Git should pretend not to see. Read this project's:
every entry is there for one of the three reasons above.

> **If you ever commit a secret:** removing it in a later commit is **not** enough, because it
> remains in the history. Treat the secret as leaked: revoke or change it at once.

## Next

[Setup 5: Troubleshooting](05-troubleshooting.md), then [Module 01](../01-testing-foundations/01-software-testing-fundamentals.md).
