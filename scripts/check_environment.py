"""Check that this machine is ready for the course.

    python scripts/check_environment.py

Each line is one check. Anything marked FAIL comes with the command that
fixes it. Run it after the setup lessons, and again whenever something that
used to work stops working.
"""

from __future__ import annotations

import importlib.metadata
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

REQUIRED_PYTHON = (3, 11)
BROWSERS = ("chromium", "firefox", "webkit")

results: list[tuple[str, str, str]] = []


def record(status: str, what: str, detail: str = "") -> None:
    results.append((status, what, detail))
    print(f"[{status:^4}] {what}" + (f"\n         {detail}" if detail else ""))


def check_python() -> None:
    version = platform.python_version()
    if sys.version_info >= REQUIRED_PYTHON:
        record("OK", f"Python {version} on {platform.system()} {platform.machine()}")
    else:
        record(
            "FAIL",
            f"Python {version} is too old",
            "Install Python 3.11 or newer: course/00-setup/02-install-the-toolchain.md",
        )


def check_virtual_environment() -> None:
    if sys.prefix != sys.base_prefix:
        record("OK", f"Virtual environment active: {sys.prefix}")
    else:
        record(
            "WARN",
            "No virtual environment is active",
            "Activate it first: course/00-setup/03-project-and-environment-setup.md",
        )


def check_packages() -> bool:
    """Compare installed versions with the pins in requirements.txt."""
    all_present = True
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        requirement = line.split("#")[0].strip()
        if "==" not in requirement:
            continue
        name, wanted = requirement.split("==")
        try:
            installed = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            record("FAIL", f"{name} is not installed", "python -m pip install -r requirements.txt")
            all_present = False
            continue
        if installed == wanted:
            record("OK", f"{name} {installed}")
        else:
            record(
                "WARN",
                f"{name} {installed} is installed; the course was verified with {wanted}",
                "python -m pip install -r requirements.txt",
            )
    return all_present


def check_browsers() -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        for name in BROWSERS:
            try:
                browser = getattr(playwright, name).launch()
                version = browser.version
                browser.close()
                record("OK", f"{name} {version} starts")
            except Exception as error:  # noqa: BLE001 - report whatever went wrong
                first_line = str(error).strip().splitlines()[0]
                status = "FAIL" if name == "chromium" else "WARN"
                record(
                    status,
                    f"{name} does not start: {first_line}",
                    f"python -m playwright install {name}",
                )


def check_store() -> None:
    from playwright.sync_api import sync_playwright

    from framework.live_server import LiveServer

    try:
        with LiveServer(latency_ms=0) as server, sync_playwright() as playwright:
            request = playwright.request.new_context(base_url=server.url)
            health = request.get("/api/health").json()
            request.dispose()
        record("OK", f"The demo store starts and answers (ForkMart {health['version']})")
    except Exception as error:  # noqa: BLE001
        record("FAIL", f"The demo store did not start: {error}")


def main() -> int:
    print("Checking your environment for the Playwright + Python course\n")
    check_python()
    check_virtual_environment()
    if check_packages():
        check_browsers()
        check_store()
    failed = sum(status == "FAIL" for status, _, _ in results)
    warned = sum(status == "WARN" for status, _, _ in results)
    print()
    if failed:
        print(f"{failed} problem(s) to fix. Help: course/00-setup/05-troubleshooting.md")
        return 1
    if warned:
        print(f"Ready, with {warned} warning(s). Firefox and WebKit are optional until Module 21.")
        return 0
    print("Everything is ready. Next: pytest -m smoke")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
