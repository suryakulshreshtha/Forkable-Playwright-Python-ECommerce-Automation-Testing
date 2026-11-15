# Setup 1: Prerequisites and how the course works

> **Part 0: Setup** · about 20 minutes · no installation yet

## What you will have at the end of the setup part

A working copy of this repository on your computer, a private Python environment with every tool
installed, three browsers that Playwright can drive, and a green test run. From then on every
lesson is "read, run, change, run again".

## What you need to know already

| You need | You do **not** need |
|---|---|
| To be comfortable using a computer: installing software, finding files and folders | Any programming experience ([Module 04](../02-python-and-pytest/04-python-essentials-for-testers.md) teaches the Python you need) |
| Curiosity about how things break | Any testing experience ([Part 1](../01-testing-foundations/01-software-testing-fundamentals.md) starts from zero) |
| Patience to read an error message to the end | Any knowledge of HTML, though it helps; what you need is explained where it comes up |

If you already program, or already test, skim the parts you know. Each lesson starts with its
learning objectives so you can decide quickly.

## What your computer needs

| | Requirement |
|---|---|
| Operating system | Windows 11 or later, macOS 14 (Sonoma) or later, or a current Ubuntu or Debian Linux. These are the systems Playwright's own documentation lists as supported |
| Disk space | About 2 GB free: the three browser engines Playwright downloads are large |
| Memory | 8 GB is comfortable |
| Internet | Needed once, to download Python packages and browsers. After that everything runs offline |
| Permissions | You must be allowed to install software. On a locked-down work laptop, ask IT for Python and Git |

You do **not** need a GitHub account until [Module 22](../07-ci-cd/22-github-actions-pipeline.md), and you do not need Docker until Module 23 (and even then it is optional).

## The terminal: the one tool you cannot avoid

Test automation is driven from a **terminal** (also called a command line or shell): a window where
you type a command and press <kbd>Enter</kbd>. Every command in this course is given for both
systems, side by side, like this:

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Open a terminal | Press <kbd>⌘</kbd>+<kbd>Space</kbd>, type `Terminal`, press <kbd>Enter</kbd> | Press <kbd>⊞ Win</kbd>, type `PowerShell`, press <kbd>Enter</kbd> (or install "Windows Terminal" from the Microsoft Store) |
| Which shell is it? | `zsh` on macOS, usually `bash` on Linux | PowerShell |
| What the prompt looks like | `you@machine folder %` or `$` | `PS C:\Users\you>` |

Type only the command, never the prompt. When a lesson shows

```text
pytest -m smoke
```

you type `pytest -m smoke` and press <kbd>Enter</kbd>.

### Ten commands that cover 95% of the course

| What you want | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Show the folder you are in | `pwd` | `pwd` |
| List what is in it | `ls` | `ls` (or `dir`) |
| List including hidden files | `ls -a` | `ls -Force` |
| Go into a folder | `cd course` | `cd course` |
| Go up one level | `cd ..` | `cd ..` |
| Go to your home folder | `cd ~` | `cd ~` |
| Make a folder | `mkdir projects` | `mkdir projects` |
| Show a file's contents | `cat requirements.txt` | `cat requirements.txt` (alias of `Get-Content`) |
| Clear the screen | `clear` | `cls` (or `clear`) |
| Stop a running command | <kbd>Ctrl</kbd>+<kbd>C</kbd> | <kbd>Ctrl</kbd>+<kbd>C</kbd> |

Three habits save hours:

1. **<kbd>Tab</kbd> completes names.** Type `cd cou` and press <kbd>Tab</kbd>.
2. **<kbd>↑</kbd> recalls the previous command.** Do not retype.
3. **Paths differ.** macOS and Linux separate folders with `/`; Windows traditionally uses `\`.
   PowerShell accepts both, so `tests/m07_first_browser_tests` works everywhere, and that is how
   paths are written in this course unless Windows needs something different.

> **Windows users: PowerShell, not Command Prompt.** Windows has two shells. This course uses
> PowerShell (blue icon, prompt starting `PS`). In the old Command Prompt (`cmd.exe`, black icon)
> several commands in the tables are different. Where it matters, the difference is noted.

## How the course is organised

| Part | Modules | You learn to |
|---|---|---|
| 0. Setup | 5 short guides | Install everything and prove it works |
| 1. Testing foundations | 01 to 03 | Think like a tester: what to test, how to design tests, how to report |
| 2. Python and pytest | 04 to 06 | Read and write the Python that tests are made of |
| 3. Playwright core | 07 to 10 | Drive a browser reliably and debug what you see |
| 4. Framework design | 11 to 12 | Structure a suite so that it stays maintainable |
| 5. E-commerce flows | 13 to 17 | Test a shop end to end: catalogue, cart, accounts, API, checkout |
| 6. Advanced Playwright | 18 to 20 | Mock the network, emulate devices, test visuals and accessibility, defeat flakiness |
| 7. CI/CD | 21 to 23 | Run it all automatically, in parallel, on every change |
| 8. Capstone | 24 | Prove it: extend the store's test suite on your own |

The full outline with learning outcomes and time estimates is in the [syllabus](../SYLLABUS.md).

### Every lesson has the same shape

1. **Learning objectives**: what you will be able to do afterwards.
2. **Concepts**: explained in full, with the reasoning, not only the syntax.
3. **Worked examples**: taken from real, passing test files in this repository.
4. **Try it**: commands to run, for macOS and Windows.
5. **Exercises**: you change or write code.
6. **Check your understanding**: questions with hidden answers.
7. **Common mistakes** and **key takeaways**.

### The repository is the textbook *and* the lab

```text
course/            the lessons (you are here)
docs/              the store's specification and reference
manual-testing/    test plan, manual test cases, charters, bug reports
store/             ForkMart: the demo e-commerce site under test
framework/         the automation framework the course builds
tests/             one folder of runnable tests per module (m02 ... m20)
exercises/         broken tests for you to fix, with solutions
scripts/           helper programs (environment check, defect matrix, ...)
.github/workflows/ the CI pipeline (Module 22)
```

Nothing in the course depends on an external website staying online or keeping its layout. The
shop you test, **ForkMart**, lives in the `store/` folder and runs on your own machine.

## How to study

- **Type, do not paste**, at least for the first modules. Your fingers learn what your eyes skip.
- **Break things on purpose.** Change an expected value and read the failure. A test you have never
  seen fail is a test you do not yet understand.
- **Run one test at a time** while learning: `pytest path/to/file.py -k name_of_test --headed`.
- **Keep a log** of what confused you and how you resolved it. That log is your future interview answers.

## Next

[Setup 2: Install the toolchain](02-install-the-toolchain.md)
