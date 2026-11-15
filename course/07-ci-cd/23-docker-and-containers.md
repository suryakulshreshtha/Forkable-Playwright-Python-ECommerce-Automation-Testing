# Module 23 (optional): Containers with Docker

> **Part 7: CI/CD** · about 2 hours · **Optional**: nothing later depends on it
> **Code:** [`Dockerfile`](../../Dockerfile), [`.dockerignore`](../../.dockerignore)

> **Honest status.** The environment this course was built in has the Docker command-line client but **no running Docker daemon**, so the `Dockerfile` was
> written from Playwright's documentation and **never built or run**. Everything below about *what Docker is* is standard; everything about *this* `Dockerfile` is
> a design you should treat as untested until your first `docker build` passes. Section 6 lists the likeliest failures.

## Learning objectives

After this module you can:

1. Explain an image, a container, a layer and a registry.
2. Read the project's `Dockerfile` and say what each instruction does and why it is in that order.
3. Build the image and run the suite in it, and get the reports out.
4. Explain why the image tag must match the Playwright version.
5. Decide when a container is worth it, and when it is not.

---

## 1. Why a container?

Module 22's runner starts blank every time and you rebuild the environment (Python, packages, browser, system libraries) on each run. A **container** packages that environment once:
the same operating-system libraries, the same Python, the same browser build, on your laptop and in CI. The "works on my machine" gap shrinks to *"works in this image"*.

For browser tests this matters more than usual, because **rendering depends on the machine**: fonts, graphics libraries and browser builds all change a screenshot.
That is exactly the problem Module 19 ran into with visual baselines, and a container is the standard way to make a baseline reproducible.

| Word | Meaning |
|---|---|
| **Image** | a read-only template: files plus the instructions to start something. Built from a `Dockerfile` |
| **Container** | a running (or stopped) instance of an image: one isolated process tree with its own filesystem |
| **Layer** | each `Dockerfile` instruction adds one; layers are cached and reused if nothing above them changed |
| **Registry** | a server that stores images (Docker Hub, GitHub Container Registry, Microsoft's registry for Playwright's images) |
| **Tag** | a label on an image version, such as `v1.65.2-noble` |

A container is **not** a virtual machine: it shares the host's kernel instead of booting its own operating system. On macOS and Windows, Docker Desktop runs a small Linux virtual machine for the containers,
so a container there is *Linux*, whatever the host is. That is useful (CI is Linux) and worth remembering (a Windows-only bug will not show up in it).

## 2. The Playwright image

Playwright publishes ready-made images for Python. Per the Playwright documentation, the name has the form
`mcr.microsoft.com/playwright/python:vX.Y.Z-<ubuntu release>`, with Ubuntu variants named `noble` (24.04), `jammy` (22.04) and `resolute` (26.04).
Each contains Python, the three browsers and their system libraries, so you do not run `playwright install --with-deps`.

**The tag must match the library.** The documentation warns that if the Playwright version inside the image differs from your project's,
Playwright cannot find the browser executables. This project pins `playwright==1.65.2` in `requirements.txt`, so the `Dockerfile` uses `v1.65.2-noble`.
**Whenever you bump Playwright, bump the tag in the same pull request.** A test in `tests/` cannot check a Docker tag, so a pull request that changes
only one of the two is a mistake only a reviewer will catch. (The tag format comes from the documentation, whose examples use the previous release; I could not pull the image to confirm that this exact tag exists.)

## 3. The `Dockerfile`, line by line

```dockerfile
FROM mcr.microsoft.com/playwright/python:v1.65.2-noble
```

Start from the official image. Everything else is added on top of it.

```dockerfile
WORKDIR /work
```

Every later instruction, and the final command, runs in `/work` (created if missing).

```dockerfile
RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
```

A virtual environment ([Setup 03](../00-setup/03-project-and-environment-setup.md)) keeps this project's packages separate from the image's own Python, and avoids the operating system refusing to let `pip`
modify system packages (a protection on recent Ubuntu releases). Putting `/opt/venv/bin` first on `PATH` makes `python` and `pytest` mean the venv's.

```dockerfile
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY . .
```

**The order is the lesson.** Docker caches each layer and reuses it if the instruction *and everything it copies* are unchanged. Copying only `requirements.txt` first means the slow install
layer is reused on every build where the dependencies did not change, even though the test files did. Copying all the code *last* means an edit to a test invalidates only the last layer.
Had `COPY . .` come first, every edit would reinstall every package. `--no-cache-dir` keeps pip's download cache out of the image, making it smaller.

```dockerfile
CMD ["pytest", "-n", "auto"]
```

The default command. Anything you type after the image name in `docker run` replaces it.

**`.dockerignore`** lists what must *not* be copied: `.git`, virtual environments, generated reports and `test-results/`, and `.env` or saved logins. It speeds the build and keeps
secrets out of the image, because an image's layers are readable by anyone who can pull it.

## 4. Build and run

| | macOS / Linux | Windows (PowerShell) |
|---|---|---|
| Install | Docker Desktop (macOS) or Docker Engine (Linux): <https://docs.docker.com/get-started/> | Docker Desktop: <https://docs.docker.com/get-started/> |
| Check it works | `docker version` | `docker version` |
| Build | `docker build -t forkmart-tests .` | `docker build -t forkmart-tests .` |
| Run the suite | `docker run --rm --init --ipc=host forkmart-tests` | `docker run --rm --init --ipc=host forkmart-tests` |
| Run something else | `docker run --rm --init --ipc=host forkmart-tests pytest -m "unit or api"` | the same |
| Get the reports out | `docker run --rm --init --ipc=host -v "$PWD/out:/work/out" forkmart-tests pytest --html=out/report.html --self-contained-html` | `docker run --rm --init --ipc=host -v "${PWD}\out:/work/out" forkmart-tests pytest --html=out/report.html --self-contained-html` |
| Open a shell inside | `docker run --rm -it forkmart-tests bash` | `docker run --rm -it forkmart-tests bash` |

The flags, from Playwright's Docker documentation:

* `--ipc=host`: recommended with Chromium; without it Chromium can run out of shared memory and crash.
* `--init`: avoids zombie processes, because the first process in a container has special duties.
* `--rm`: delete the container when it ends (the *image* stays).
* `-v host:container`: a **volume**: a folder shared with the host. It is how files leave the container, since everything else in it is thrown away at the end.

The image runs as `root` by default, which the documentation says is fine for trusted end-to-end tests (it disables the Chromium sandbox). Do not point a root container at untrusted websites.

## 5. Containers in the pipeline

You have two ways to use the image in GitHub Actions: run the job *inside* it (`container:` on a job), or keep the runner as it is and install the browser each time, as Module 22 does.
The container route makes CI and your laptop identical; the install route needs no image to maintain and always uses the runner's latest tooling. This repository chose the second for the
pull-request path because it needs no registry and no tag to keep in step; the container is there for people who want a reproducible local or visual-baseline environment.

## 6. If it does not work (the likeliest failures)

| Symptom | Likely cause | What to try |
|---|---|---|
| `manifest unknown` or `not found` when pulling the base image | that exact tag does not exist | look up the real tags on the Playwright Docker documentation page and edit the `FROM` line |
| *"Executable doesn't exist at ..."* from Playwright | the image's Playwright version differs from `requirements.txt` | make the two versions match (Section 2) |
| `python3 -m venv` fails | the image has no `venv` module | `apt-get update && apt-get install -y python3-venv`, in one `RUN` line, before it |
| Chromium crashes with no message | shared memory | add `--ipc=host` |
| Everything is slow or the build re-installs every time | `COPY . .` before the install, or a big `.dockerignore`-less context | keep the order of Section 3 |
| Tests pass locally, fail in the container | the environment differs: fonts, time zone, CPU | that is the container working: find out *what* differs |

## Exercises

1. **Read before you build.** Without running anything, predict which layers Docker reuses when you (a) edit one test, (b) change one version in `requirements.txt`, (c) change `CMD`.
2. **Build and run.** Build the image, run the suite in it, and record the time. Compare with running outside the container. If a step in Section 6 applied, write down the symptom and the fix.
3. **Visual baselines.** Run the visual tests (`-m visual`) twice in the container with a volume for `__snapshots__`: the first run creates baselines, the second compares. Explain why baselines made this way
   are more portable than ones made on your laptop, and what they still do not cover (hint: another browser).
4. **Version drift.** Change `playwright==` in `requirements.txt` and rebuild without changing the tag. What happens? (If your build behaves differently from the table in Section 6, trust your result and note the difference.)
5. **Smaller and safer.** Add `.dockerignore` entries for anything else that should not be in an image. How would you check what is in the image? (Hint: `docker run --rm -it forkmart-tests ls -la /work`.)

## Check your understanding

1. What is the difference between an image and a container?
2. Why is `requirements.txt` copied before the rest of the code?
3. Why must the image tag match the Playwright version?
4. What does a volume do, and why is it needed to keep a report?
5. Why is a container not the same as testing on Windows or macOS?
6. Why is `.env` in `.dockerignore`?

<details>
<summary>Answers</summary>

1. An image is the read-only template; a container is a running instance of it.
2. So Docker can reuse the cached dependency-install layer when only the tests changed.
3. The browsers in the image are the build that version of the library expects; a mismatched library cannot find them.
4. It shares a folder between host and container. Without one, files written in the container vanish when it is removed.
5. Containers are Linux (on macOS and Windows, inside a Linux virtual machine), so platform-specific behaviour of those systems is not exercised.
6. Image layers can be read by anyone who can pull the image, so secrets must never be copied into one.
</details>

## Common mistakes

* **Mismatching the image tag and the library version.**
* **`COPY . .` before installing dependencies**, so every edit reinstalls everything.
* **Secrets or `.env` inside an image.**
* **Forgetting a volume** and losing the reports.
* **Treating "passes in the container" as "passes everywhere".**
* **Never building the Dockerfile**: an untested one is a guess (this one included, until you build it).

## Key takeaways

* A container packages the environment, which is why it helps most with rendering-dependent tests.
* The base image's tag must match the Playwright version.
* Order the `Dockerfile` from least to most frequently changed.
* Volumes carry files out; `.dockerignore` keeps secrets and clutter out.
* This module's `Dockerfile` is unbuilt: your first build is its first test.

## Further reading

* Playwright for Python, Docker: <https://playwright.dev/python/docs/docker>
* Playwright for Python, continuous integration: <https://playwright.dev/python/docs/ci>
* Docker, getting started (install Docker Desktop or Docker Engine): <https://docs.docker.com/get-started/>
* Dockerfile reference: <https://docs.docker.com/reference/dockerfile/>

## Next

[Module 24: Capstone](../08-capstone/24-capstone-project.md)
