# Setup 2: Install the toolchain

> **Part 0: Setup** · about 30 minutes · needs an internet connection

You will install three things: **Python** (the language), **Git** (version control) and an
**editor**. Browsers and Python packages come in the next guide, because they are installed *per
project*, not per computer.

Check first: you may already have what you need.

| Check | macOS / Linux | Windows (PowerShell) | You are fine if it prints |
|---|---|---|---|
| Python | `python3 --version` | `python --version` | `Python 3.11` or higher |
| Git | `git --version` | `git --version` | any `git version 2.x` |

> **Version used to verify this course:** Python 3.13. The code needs **3.11 or newer**
> (it uses language features added in 3.11, and the pinned Playwright package itself requires
> Python 3.10 or newer). If you have 3.11, 3.12, 3.13 or later, do not reinstall.

---

## 1. Python

### macOS

**Option A: the official installer (recommended by the Python documentation)**

1. Go to <https://www.python.org/downloads/> and download the macOS installer (a `.pkg`
   file) for the latest Python 3.13 release.
2. Double-click the file and click through the steps. You need an administrator account.
3. When the installer finishes, a Finder window opens on the new `Python 3.13` folder in
   *Applications*. **Double-click `Install Certificates.command`.** This installs the security
   certificates Python needs for downloads. Wait for "update complete", then close that window.
4. Open a **new** terminal window and check:

   ```text
   python3 --version
   ```

**Option B: Homebrew**, if you already use it:

```text
brew install python@3.13
python3 --version
```

> **`python3`, not `python`, on macOS.** macOS ships its own, older Python for Apple's developer
> tools at `/usr/bin/python3`. Leave it alone: never try to modify or delete it. The installer puts
> your new Python ahead of it. Inside the project's virtual environment (next guide) the command
> becomes plain `python` on every system, which is why the rest of the course writes `python`.

### Windows

Python's documentation now recommends the **Python install manager**, a small tool that installs
and manages Python versions for you.

1. Install the manager. Either open the Microsoft Store, search for "Python Install Manager" and
   click **Install**, or run this in PowerShell:

   ```text
   winget install 9NQ7512CXL7T -e --accept-package-agreements --disable-interactivity
   ```

2. Close PowerShell and open it again, then install a Python runtime and check it:

   ```text
   py install 3.13
   python --version
   ```

   The first time, you may be asked whether to add a folder to your `PATH`. Say yes.

| Useful afterwards | Command |
|---|---|
| List installed Python versions | `py list` |
| List versions that can be installed | `py list --online` |
| Run a specific version | `py -V:3.13` |

> **If `python` opens the Microsoft Store or is "not recognized":** open *Settings → Apps →
> Advanced app settings → App execution aliases* and make sure the Python aliases are switched on,
> then open a new PowerShell window. More fixes are in [Troubleshooting](05-troubleshooting.md).
>
> **The older installer.** You may know the classic `python-3.x.exe` installer from python.org with
> its "Add python.exe to PATH" tick-box. It still works for 3.13, but Python's documentation marks
> it as deprecated from 3.14 onwards in favour of the install manager.

### Linux (Ubuntu / Debian)

```text
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
python3 --version
```

If your distribution's Python is older than 3.11, install a newer one with your distribution's
recommended method before continuing.

---

## 2. Git

Git records every change you make to the project and is how you will publish it to GitHub.

| | macOS | Windows (PowerShell) |
|---|---|---|
| Install | `xcode-select --install` (installs Apple's command-line tools, which include Git), or `brew install git` | `winget install --id Git.Git -e --source winget`, or download the installer from <https://git-scm.com/downloads> and accept the defaults |
| Check | `git --version` | Close and reopen PowerShell, then `git --version` |

Tell Git who you are. This name and email are stamped on every change you record, and they will be
public if you publish the repository:

| macOS / Linux | Windows (PowerShell) |
|---|---|
| `git config --global user.name "Your Name"` | `git config --global user.name "Your Name"` |
| `git config --global user.email "you@example.com"` | `git config --global user.email "you@example.com"` |
| `git config --global init.defaultBranch main` | `git config --global init.defaultBranch main` |

> **Privacy tip.** If you do not want your real email address in public history, GitHub gives every
> account a private "noreply" address (*GitHub → Settings → Emails*). Use that in the command above.

---

## 3. An editor

Any editor that highlights Python will do. The course's screenshots and tips assume
**Visual Studio Code**, which is free: <https://code.visualstudio.com/>.

After installing it, open the Extensions panel (<kbd>⌘</kbd>+<kbd>Shift</kbd>+<kbd>X</kbd> on
macOS, <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>X</kbd> on Windows) and install:

| Extension | Publisher | Why |
|---|---|---|
| Python | Microsoft | Syntax help, running and debugging tests from the editor |
| Ruff | Astral Software | Shows style problems as you type and formats on save |

[Setup 4](04-editor-and-git-basics.md) configures them for this project.

---

## Checkpoint

All three lines should print a version number.

| macOS / Linux | Windows (PowerShell) |
|---|---|
| `python3 --version` | `python --version` |
| `git --version` | `git --version` |
| `code --version` | `code --version` |

If `code` is not found on macOS, open VS Code, press <kbd>⌘</kbd>+<kbd>Shift</kbd>+<kbd>P</kbd>,
type `shell command` and choose **Install 'code' command in PATH**. It is a convenience only; you
can always open the folder from VS Code's *File* menu instead.

## Next

[Setup 3: Project and environment setup](03-project-and-environment-setup.md)
