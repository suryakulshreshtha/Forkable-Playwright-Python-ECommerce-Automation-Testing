"""Run the test suite once per seeded defect and report which defects it catches.

    python scripts/defect_matrix.py                      every defect, fast tests only
    python scripts/defect_matrix.py --full               every defect, whole suite
    python scripts/defect_matrix.py tax-rounding         just the named defect(s)
    python scripts/defect_matrix.py -- --browser firefox extra arguments for pytest

For each defect the store is started with FORKMART_BUGS=<defect> and pytest is
run. A defect is CAUGHT when at least one test fails, and MISSED when the
whole suite still passes: a gap in the tests. This is mutation testing done
by hand (Module 20).

By default only the unit and API layers run, which takes seconds. ``--full``
adds the browser tests and shows which layer notices each defect.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from store.bugs import SEEDED_DEFECTS  # noqa: E402

# The detector tests in m20 switch defects on and off themselves, so they are
# left out: this script measures what the REST of the suite notices.
BASE_ARGS = ["-q", "--no-header", "-p", "no:cacheprovider", "--tracing=off", "--screenshot=off",
             "--deselect", "tests/m20_reliability/test_seeded_defects.py"]  # fmt: skip


def run_suite(defect: str | None, pytest_args: list[str]) -> tuple[int, list[str], float]:
    """Run pytest with one defect on (or none). Returns (exit code, failed ids, seconds)."""
    env = {**os.environ, "FORKMART_BUGS": defect or ""}
    started = time.perf_counter()
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", *BASE_ARGS, "-rf", *pytest_args],
        cwd=ROOT, env=env, capture_output=True, text=True, check=False,
    )  # fmt: skip
    failed = re.findall(r"^FAILED (\S+)", completed.stdout, flags=re.MULTILINE)
    return completed.returncode, failed, time.perf_counter() - started


def main() -> int:
    args = sys.argv[1:]
    extra: list[str] = []
    if "--" in args:
        split = args.index("--")
        args, extra = args[:split], args[split + 1 :]
    full = "--full" in args
    names = [arg for arg in args if not arg.startswith("--")] or sorted(SEEDED_DEFECTS)
    unknown = sorted(set(names) - set(SEEDED_DEFECTS))
    if unknown:
        print(
            f"Unknown defect(s): {', '.join(unknown)}. Known: {', '.join(sorted(SEEDED_DEFECTS))}"
        )
        return 2
    pytest_args = extra if full else ["-m", "unit or api", *extra]

    scope = "the whole suite" if full else "unit and API tests"

    # A baseline first. "At least one test failed" only means "the defect was noticed" if
    # nothing fails WITHOUT the defect. Otherwise every defect would look caught.
    print(f"Baseline: {scope} with no defect switched on...")
    code, failed, seconds = run_suite(None, pytest_args)
    if code not in (0, 1):
        print(f"  ERROR   the baseline run exited with pytest code {code}")
        return code
    if failed:
        print(f"  The suite already fails with no defect ({len(failed)} failing test(s)), so a")
        print("  defect run proves nothing. Fix these first:")
        for test_id in failed[:10]:
            print(f"          - {test_id}")
        return 2
    print(f"  green in {seconds:.1f}s\n")

    print(f"Running {scope} once per defect...\n")
    missed = []
    for name in names:
        code, failed, seconds = run_suite(name, pytest_args)
        if code not in (0, 1):  # 0 = all passed, 1 = some failed; anything else is a broken run
            print(f"  ERROR   {name}: pytest exited with code {code}")
            return code
        verdict = "CAUGHT" if failed else "MISSED"
        if not failed:
            missed.append(name)
        print(f"  {verdict}  {name:<24} {len(failed):>3} failing test(s) in {seconds:5.1f}s")
        print(f"          {SEEDED_DEFECTS[name]}")
        for test_id in failed[:3]:
            print(f"          - {test_id}")
        if len(failed) > 3:
            print(f"          - ... and {len(failed) - 3} more")
    print()
    if missed:
        layer = "suite" if full else "unit and API layers (try --full to include browser tests)"
        print(f"{len(missed)} defect(s) not caught by the {layer}: {', '.join(missed)}")
        return 1
    print(f"All {len(names)} defect(s) caught.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
