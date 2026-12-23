"""Turn the failures in a JUnit XML report into GitHub Actions annotations.

    python scripts/junit_annotations.py report.xml

pytest writes the report with --junitxml. A job log needs a GitHub sign-in to
read, even on a public repository, but annotations show on the run's page for
everyone. This prints one ::error line per failed or errored test, with the file,
the line and the first lines of the failure, so the reason a run went red is
visible without opening the log.

Outside GitHub Actions the same lines are simply printed, which is harmless.
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET  # parses our own pytest report, not untrusted input
from pathlib import Path

MAX_LINES = 12  # GitHub shows a short message best; the full text is in the log


def escape(value: str, *, prop: bool = False) -> str:
    """Escape a value the way GitHub's workflow commands require."""
    value = value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    if prop:
        value = value.replace(":", "%3A").replace(",", "%2C")
    return value


def location(case: ET.Element, detail: str) -> tuple[str, str]:
    """Best guess at the test's file and line, from the report and the traceback."""
    file = (case.get("file") or "").replace("\\", "/")
    if not file:
        file = (case.get("classname") or "").replace(".", "/") + ".py"
    match = re.search(rf"{re.escape(Path(file).name)}:(\d+)", detail)
    line = match.group(1) if match else (case.get("line") or "1")
    return file, line


def annotations(report: Path) -> list[str]:
    lines = []
    for case in ET.parse(report).getroot().iter("testcase"):
        for problem in list(case.findall("failure")) + list(case.findall("error")):
            detail = (problem.text or problem.get("message") or "").strip()
            file, line = location(case, detail)
            title = f"{case.get('classname', '')}::{case.get('name', '')}"
            summary = "\n".join(detail.splitlines()[-MAX_LINES:]) or problem.get("message", "")
            lines.append(
                f"::error file={escape(file, prop=True)},line={escape(line, prop=True)},"
                f"title={escape(title, prop=True)}::{escape(summary)}"
            )
    return lines


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    report = Path(argv[0])
    if not report.is_file():
        print(f"::warning::no JUnit report at {report}: the tests may not have started")
        return 0
    found = annotations(report)
    for entry in found:
        print(entry)
    print(f"{len(found)} failing test(s) in {report}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
