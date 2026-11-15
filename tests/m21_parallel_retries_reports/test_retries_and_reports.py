"""Module 21: how retries, parallel workers and reports really behave.

Lesson: course/06-advanced-playwright/21-parallel-retries-reports-cross-browser.md

Each test writes a tiny test file into a temporary folder and runs a SECOND
pytest on it, in a separate process. That is the safest way to study how
pytest options behave: the experiment cannot disturb the real suite, and the
claims in the lesson become checks that fail if a plugin changes its mind.

None of these tests needs a browser or the store.
"""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

# A test that fails on its first attempt and passes on its second. The counter
# lives in the module, so it survives a rerun inside the same process.
FLAKY_ONCE = """
attempts = {"n": 0}

def test_passes_on_the_second_try():
    attempts["n"] += 1
    assert attempts["n"] >= 2
"""

ALWAYS_FAILS = """
def test_always_fails():
    assert 1 == 2
"""


def run_pytest(
    folder: Path, source: str, *options: str, extra_env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Write ``source`` to ``folder/test_experiment.py`` and run pytest on it.

    Everything pytest or xdist put into the environment is removed first, so the
    experiment does not mistake itself for a worker of the real run.
    """
    (folder / "test_experiment.py").write_text(textwrap.dedent(source), encoding="utf-8")
    environment = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_")}
    environment.update(extra_env or {})
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--no-header", *options],
        cwd=folder,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )


# --------------------------------------------------------------------------
# Retries (pytest-rerunfailures)
# --------------------------------------------------------------------------


def test_a_failure_is_not_retried_unless_you_ask(tmp_path):
    result = run_pytest(tmp_path, FLAKY_ONCE)
    assert result.returncode == 1
    assert "1 failed" in result.stdout
    assert "rerun" not in result.stdout


def test_reruns_turn_a_flaky_failure_into_a_pass_and_say_so(tmp_path):
    """The run is green, but the word "rerun" in the summary is the evidence."""
    result = run_pytest(tmp_path, FLAKY_ONCE, "--reruns", "1")
    assert result.returncode == 0
    assert "1 passed, 1 rerun" in result.stdout


def test_a_test_that_always_fails_still_fails_after_its_reruns(tmp_path):
    result = run_pytest(tmp_path, ALWAYS_FAILS, "--reruns", "2")
    assert result.returncode == 1
    assert "1 failed, 2 rerun" in result.stdout


def test_the_flaky_marker_retries_one_test_without_any_command_line_option(tmp_path):
    source = """
        import pytest

        attempts = {"marked": 0, "unmarked": 0}

        @pytest.mark.flaky(reruns=2)
        def test_marked():
            attempts["marked"] += 1
            assert attempts["marked"] >= 3

        def test_unmarked():
            attempts["unmarked"] += 1
            assert attempts["unmarked"] >= 2
    """
    result = run_pytest(tmp_path, source)
    assert "1 failed, 1 passed, 2 rerun" in result.stdout
    assert "FAILED test_experiment.py::test_unmarked" in result.stdout


def test_fail_on_flaky_makes_a_retried_pass_visible_to_the_pipeline(tmp_path):
    """Exit code 7: "everything passed, but something needed a retry"."""
    result = run_pytest(tmp_path, FLAKY_ONCE, "--reruns", "1", "--fail-on-flaky")
    assert result.returncode == 7
    assert "1 passed, 1 rerun" in result.stdout


def test_only_rerun_limits_retries_to_the_errors_you_name(tmp_path):
    source = """
        def test_times_out():
            raise TimeoutError("slow")

        def test_wrong_answer():
            assert 1 == 2
    """
    result = run_pytest(tmp_path, source, "--reruns", "2", "--only-rerun", "TimeoutError", "-rR")
    rerun_lines = [line for line in result.stdout.splitlines() if line.startswith("RERUN ")]
    assert rerun_lines, "expected at least one RERUN line in the summary"
    assert all("test_times_out" in line for line in rerun_lines)
    assert "2 failed, 2 rerun" in result.stdout


def test_rerun_except_is_the_mirror_image(tmp_path):
    source = """
        def test_times_out():
            raise TimeoutError("slow")

        def test_wrong_answer():
            assert 1 == 2
    """
    result = run_pytest(tmp_path, source, "--reruns", "2", "--rerun-except", "TimeoutError", "-rR")
    rerun_lines = [line for line in result.stdout.splitlines() if line.startswith("RERUN ")]
    assert rerun_lines
    assert all("test_wrong_answer" in line for line in rerun_lines)


# --------------------------------------------------------------------------
# Parallel runs (pytest-xdist)
# --------------------------------------------------------------------------

WORKER_REPORT = """
import os
import pathlib

LOG = pathlib.Path(os.environ["EXPERIMENT_LOG"])

def record(name):
    with LOG.open("a") as handle:
        handle.write(f"{name} {os.environ.get('PYTEST_XDIST_WORKER', 'main')} "
                     f"{os.environ.get('PYTEST_XDIST_WORKER_COUNT', '-')} {os.getpid()}\\n")

def test_one():
    record("one")

def test_two():
    record("two")

def test_three():
    record("three")

def test_four():
    record("four")
"""


def run_with_log(folder: Path, source: str, *options: str) -> list[list[str]]:
    """Run an experiment whose tests append one line each to a log; return the split lines.

    Each line is: test name, worker name, worker count, process id.
    """
    log = folder / "log.txt"
    result = run_pytest(folder, source, "-q", *options, extra_env={"EXPERIMENT_LOG": str(log)})
    assert result.returncode == 0, result.stdout
    return [line.split() for line in log.read_text().splitlines()]


def test_without_n_everything_runs_in_one_process(tmp_path):
    rows = run_with_log(tmp_path, WORKER_REPORT)
    assert {row[1] for row in rows} == {"main"}
    assert len({row[3] for row in rows}) == 1


def test_with_n_tests_run_in_separate_worker_processes(tmp_path):
    """Workers are named gw0, gw1, ... and are processes of their own."""
    rows = run_with_log(tmp_path, WORKER_REPORT, "-n", "2")
    assert {row[1] for row in rows} <= {"gw0", "gw1"}
    assert {row[2] for row in rows} == {"2"}
    assert str(os.getpid()) not in {row[3] for row in rows}


def test_loadfile_keeps_every_test_of_a_file_on_the_same_worker(tmp_path):
    """Two files of four tests: with loadfile, each file's tests share a worker."""
    second_file = WORKER_REPORT.replace('record("', 'record("b_')
    (tmp_path / "test_second_file.py").write_text(textwrap.dedent(second_file), encoding="utf-8")

    rows = run_with_log(tmp_path, WORKER_REPORT, "-n", "2", "--dist", "loadfile")

    assert len(rows) == 8
    first_file = {row[1] for row in rows if not row[0].startswith("b_")}
    second_file_workers = {row[1] for row in rows if row[0].startswith("b_")}
    assert len(first_file) == 1
    assert len(second_file_workers) == 1


# --------------------------------------------------------------------------
# Reports (pytest-html)
# --------------------------------------------------------------------------


def test_the_html_report_is_a_single_self_contained_file(tmp_path):
    result = run_pytest(
        tmp_path, FLAKY_ONCE + ALWAYS_FAILS, "--html=report.html", "--self-contained-html"
    )
    report = tmp_path / "report.html"
    assert result.returncode == 1
    assert report.is_file()
    text = report.read_text(encoding="utf-8")
    assert "test_always_fails" in text
    assert "test_passes_on_the_second_try" in text
    # Self-contained: the styles and script are inside the file, not linked from outside.
    assert 'rel="stylesheet"' not in text


@pytest.mark.parametrize("option", ["--browser", "--browser-channel", "--headed", "--device"])
def test_pytest_playwright_adds_these_options(option, tmp_path):
    """Module 21 teaches these flags; if the plugin renames one, this test says so."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--help"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert option in result.stdout
