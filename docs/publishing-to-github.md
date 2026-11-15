# Publishing this repository to GitHub

This guide takes the folder on your computer to a public (or private) repository on GitHub, with an About box, topics and badges.

> **Nothing here runs by itself.** Every step is a command or a click that you perform. Publishing is the one step in this project that is visible to other people, so read what each command will do first.
> Throughout, the account name is `suryakulshreshtha` (the profile <https://github.com/suryakulshreshtha>). Anyone else following this guide for their own copy replaces it with theirs.
>
> **Status of this guide.** `git init`, `git add`, `git status`, `git check-ignore` and `git commit` were run against a scratch copy of the course folder (local only; 154 files were staged and none of the generated or secret files were among them). The GitHub steps (create, push, topics, badges) were **not** run, because no GitHub account was connected while the course was written. The `gh` options and the topic rules were checked against GitHub's own documentation (links at the end); the badge addresses were not loaded in a browser.

## 0. Before you publish: a checklist

| Check | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Tests are green | `pytest -n 4` | `pytest -n 4` |
| Lint is clean | `ruff check . && ruff format --check .` | `ruff check .; ruff format --check .` |
| No secrets: `.env` is ignored, only `.env.example` is tracked | `git check-ignore -v .env` (after step 2) | `git check-ignore -v .env` |
| No generated files: reports, traces, caches | `git status --short` after step 2 shows none of them | the same |
| Your name, not a placeholder, in `LICENSE` | `grep -n Copyright LICENSE` | `Select-String Copyright LICENSE` |

## 1. Install git, and tell it who you are

You need git ([Setup 4](../course/00-setup/04-editor-and-git-basics.md)). Commits carry the name and email stored in your git configuration, so check them before the first commit:

```text
git config --global user.name
git config --global user.email
```

If either prints nothing, set them. The name below is the callsign this project is credited to. For the email, choose one yourself: every commit publishes it, and GitHub offers a private "noreply" address (Settings → Emails) if you do not want your real one shown. This guide does not pick an email for you:

```text
git config --global user.name  "Anti Errorist"
git config --global user.email "YOUR-CHOSEN-EMAIL"
```

Commits are recorded under whatever is configured here. This course never asks you to change it for any other identity.

## 2. Turn the folder into a repository and make the first commit

Run these from the repository folder (the same on both systems):

```text
git init -b main
git add .
git status
```

Read the `git status` list. You should see source, course and config files. You should **not** see `.env`, `.venv/`, `test-results/`, `__pycache__/`, `report*.html` or `__snapshots__/`; `.gitignore` excludes them. If you do, stop and fix `.gitignore` first.

Then commit:

```text
git commit -m "Add Forkable Playwright Python e-commerce automation course"
```

A commit message is plain text that describes the change. Keep it to what changed and why.

## 3. Create the repository on GitHub

Choose one route.

**A. In the browser.** Sign in, choose **New repository**, name it `Forkable-Playwright-Python-ECommerce-Automation-Testing`, choose Public or Private, and **do not** tick "Add a README", ".gitignore" or "license" (your folder already has them; adding them again makes the first push fail). Create it.

**B. With the GitHub command line** ([`gh`](https://cli.github.com/), after `gh auth login`):

```text
gh repo create Forkable-Playwright-Python-ECommerce-Automation-Testing --public --source=. --remote=origin --description "PASTE THE ABOUT TEXT FROM SECTION 5"
```

Use `--private` instead of `--public` to keep it to yourself. This creates the repository and adds the remote, but does not push unless you add `--push`.

## 4. Connect and push

After route A, connect the folder to the new empty repository, then push:

```text
git remote add origin https://github.com/suryakulshreshtha/Forkable-Playwright-Python-ECommerce-Automation-Testing.git
git push -u origin main
```

After route B the remote already exists, so only `git push -u origin main` is needed.

**This is the moment your work becomes visible** (if the repository is public). GitHub asks you to sign in on the first push; follow its prompt (browser sign-in or a personal access token). Never put a token in a file in this repository.

Confirm with `git remote -v` and by opening the repository page.

## 5. The About box

On the repository page, click the gear next to **About** and fill in:

**Description**

```text
A hands-on course that teaches QA and test automation for an e-commerce site with Python, Playwright and pytest: runnable demo store with seeded bugs, 24 lessons, CI and a capstone.
```

**Website** (optional): leave empty, or put your GitHub Pages or profile link.

Tick nothing under "Releases", "Packages" or "Deployments" unless you use them.

Command-line equivalent:

```text
gh repo edit --description "A hands-on course that teaches QA and test automation for an e-commerce site with Python, Playwright and pytest: runnable demo store with seeded bugs, 24 lessons, CI and a capstone."
```

> Check the lesson count (`ls course/0*/*.md`) and edit the sentence if you add or remove lessons. A description that is wrong is worse than a short one.

## 6. Topics (hashtags)

GitHub's "hashtags" are **topics**. Rules from GitHub's documentation: lowercase letters, numbers and hyphens only; up to 50 characters each; up to 20 per repository. Suggested set (16):

```text
playwright
playwright-python
python
pytest
test-automation
qa
quality-assurance
sdet
e2e-testing
end-to-end-testing
ecommerce
web-testing
github-actions
accessibility-testing
visual-regression-testing
learning-resources
```

In the browser: **About → gear → Topics**, type each one, press Enter, **Save changes**.

With `gh`, add them one at a time:

```text
gh repo edit --add-topic playwright --add-topic playwright-python --add-topic python --add-topic pytest --add-topic test-automation --add-topic qa --add-topic quality-assurance --add-topic sdet --add-topic e2e-testing --add-topic end-to-end-testing --add-topic ecommerce --add-topic web-testing --add-topic github-actions --add-topic accessibility-testing --add-topic visual-regression-testing --add-topic learning-resources
```

If you also want hashtags for a social post (these have no rules, they are just text):

```text
#Playwright #Python #pytest #QA #TestAutomation #SDET #ecommerce #CICD #GitHubActions #SoftwareTesting
```

## 7. Short bio text

For your GitHub profile README or a social post. Edit it so that it is true of you:

```text
Test automation: Python, Playwright, pytest, CI/CD. I wrote a free, forkable course that teaches QA and automation on an e-commerce site: fork it, break it, fix it. Credit: Anti Errorist.
```

## 8. Badges

Badges are small images at the top of the README. The README already contains these lines for `suryakulshreshtha`. They are shown here so you can reuse them for a fork (replace the account name):

```text
[![CI](https://github.com/suryakulshreshtha/Forkable-Playwright-Python-ECommerce-Automation-Testing/actions/workflows/ci.yml/badge.svg)](https://github.com/suryakulshreshtha/Forkable-Playwright-Python-ECommerce-Automation-Testing/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/github/license/suryakulshreshtha/Forkable-Playwright-Python-ECommerce-Automation-Testing)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![Playwright](https://img.shields.io/badge/tested%20with-Playwright-45ba4b)
```

* The **CI** badge shows the result of the latest run of `.github/workflows/ci.yml` and stays grey until that workflow has run once ([Module 22](../course/07-ci-cd/22-github-actions-pipeline.md)).
* The **license** badge reads the license that GitHub detects from `LICENSE`.
* The last two are static labels from [shields.io](https://shields.io/): they claim nothing that GitHub checks, so keep them true (the course was run on Python 3.13 only).

Commit the edit and push it:

```text
git add README.md
git commit -m "Point the badges at my repository"
git push
```

## 9. After publishing

1. Open the **Actions** tab and confirm the first run starts. The nightly job runs on a schedule. This guide did not verify how GitHub treats scheduled runs in a quiet repository, so check the "schedule" section of GitHub's workflow-syntax documentation if the nightly run does not appear.
2. **Settings → Branches**: require the `lint`, `fast` and `ui` jobs before merging ([Module 22](../course/07-ci-cd/22-github-actions-pipeline.md)).
3. Enable **Issues** if you want learners to report mistakes (`gh repo edit --enable-issues`).
4. Tell people how to contribute: [`CONTRIBUTING.md`](../CONTRIBUTING.md).

## 10. If you pushed something you should not have

Removing a file in a later commit does **not** remove it from history. If a secret (a password, token or key) was pushed, treat it as public: revoke or rotate it at the provider first, then clean the history (GitHub documents this under "Removing sensitive data from a repository"). Rotation is the step that actually protects you.

## Credit

Created by **Anti Errorist**. The MIT licence in [`LICENSE`](../LICENSE) lets others use and adapt the course provided the copyright notice stays.

## References

* Topics: <https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics>
* `gh repo create`: <https://cli.github.com/manual/gh_repo_create>
* `gh repo edit`: <https://cli.github.com/manual/gh_repo_edit>
* Git: <https://git-scm.com/doc>
