"""Module 20, part 3: tests about the test suite.

Lesson: course/06-advanced-playwright/20-flaky-tests-and-test-effectiveness.md

A course repository rots in specific ways: a lesson is renamed and test files
point at nothing; a requirement is added and nobody tests it; someone slips
in a time.sleep(). These checks keep the repository honest. They read files
only, so they run in milliseconds.
"""

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
TEST_FILES = sorted((ROOT / "tests").rglob("test_*.py"))
REQUIREMENT_ID = re.compile(r"\b(?:FR|NFR)-[A-Z0-9]+-\d{2}\b")
ID_RANGE = re.compile(r"\b((?:FR|NFR)-[A-Z0-9]+)-(\d{2}) to (?:FR|NFR)-[A-Z0-9]+-(\d{2})\b")


def requirement_ids_in(text: str) -> set[str]:
    """Every requirement id mentioned in the text, with "X-01 to X-03" ranges expanded."""
    found = set(REQUIREMENT_ID.findall(text))
    for prefix, first, last in ID_RANGE.findall(text):
        found |= {f"{prefix}-{number:02d}" for number in range(int(first), int(last) + 1)}
    return found


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "test_file", TEST_FILES, ids=lambda path: path.relative_to(ROOT).as_posix()
)
def test_every_test_file_points_at_a_lesson_that_exists(test_file: Path):
    match = re.search(r"^Lesson: (course/\S+\.md)$", read(test_file), flags=re.MULTILINE)
    assert match, "the module docstring needs a line 'Lesson: course/....md'"
    assert (ROOT / match.group(1)).is_file(), f"{match.group(1)} does not exist"


def calls_that_pause(source: str) -> list[int]:
    """Line numbers of real calls to ``sleep(...)`` or ``.wait_for_timeout(...)``.

    Walking the syntax tree (rather than searching the text) means a docstring or
    comment that *shows* the bad habit, as Module 20 does on purpose, is not flagged:
    only code that would actually run is.
    """
    lines = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call):
            function = node.func
            name = (
                function.attr
                if isinstance(function, ast.Attribute)
                else getattr(function, "id", "")
            )
            if name in {"sleep", "wait_for_timeout"}:
                lines.append(node.lineno)
    return lines


def test_no_test_or_framework_code_sleeps():
    """The store may sleep (it simulates latency). Tests and framework may not."""
    offenders = [
        f"{path.relative_to(ROOT).as_posix()}:{line}"
        for folder in ("tests", "framework")
        for path in (ROOT / folder).rglob("*.py")
        for line in calls_that_pause(read(path))
    ]
    assert offenders == []


def test_the_sleep_detector_ignores_docstrings_but_catches_real_calls():
    """A test of the test: the detector must have teeth, and must not cry wolf."""
    shown_in_a_docstring = 'def f():\n    """FLAKY:\n        time.sleep(1)\n    """\n'
    real_calls = "import time\ndef f(page):\n    time.sleep(1)\n    page.wait_for_timeout(500)\n"
    assert calls_that_pause(shown_in_a_docstring) == []
    assert calls_that_pause(real_calls) == [3, 4]


def test_requirements_are_traceable_in_both_directions():
    """A requirements traceability matrix, enforced by a test.

    Forwards:  every requirement in the specification is referenced by at
               least one automated test or manual test case.
    Backwards: every id quoted in tests, code or manual test cases exists in
               the specification (no references to requirements that were
               renamed or deleted).
    """
    specified = requirement_ids_in(read(ROOT / "docs" / "store-requirements.md"))
    assert len(specified) > 40, "the specification seems to have lost its requirement ids"

    verified_by: set[str] = set()
    for path in [*TEST_FILES, *(ROOT / "manual-testing").glob("*.md")]:
        verified_by |= requirement_ids_in(read(path))
    quoted_in_code: set[str] = set()
    for folder in ("store", "framework"):
        for path in (ROOT / folder).rglob("*.*"):
            if path.suffix in {".py", ".html", ".js", ".css"}:
                quoted_in_code |= requirement_ids_in(read(path))

    assert sorted(specified - verified_by) == [], "requirements nothing verifies"
    assert sorted((verified_by | quoted_in_code) - specified) == [], "ids that are not specified"


def test_every_module_folder_has_a_lesson_and_every_lesson_is_linked_from_the_readme():
    lessons = sorted((ROOT / "course").rglob("*.md"))
    assert len(lessons) >= 25
    readme = read(ROOT / "README.md")
    missing = [
        lesson.relative_to(ROOT).as_posix()
        for lesson in lessons
        if lesson.relative_to(ROOT).as_posix() not in readme
    ]
    assert missing == [], "lessons not linked from README.md"


def test_relative_links_in_markdown_files_resolve():
    """A broken link in course material sends a learner nowhere."""
    link = re.compile(r"\[[^\]]*\]\(([^)\s#]+)(?:#[^)]*)?\)")
    broken = []
    for document in ROOT.rglob("*.md"):
        inside = document.relative_to(ROOT).parts
        if any(part.startswith(".") or part in {"venv", "test-results"} for part in inside):
            continue  # virtual environments, caches and test output are not course material
        text = re.sub(r"```.*?```", "", read(document), flags=re.DOTALL)  # ignore code blocks
        for target in link.findall(text):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target):  # http:, https:, mailto: ...
                continue
            if not (document.parent / target).resolve().exists():
                broken.append(f"{document.relative_to(ROOT).as_posix()} -> {target}")
    assert broken == []
