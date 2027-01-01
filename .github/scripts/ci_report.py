#!/usr/bin/env python3
"""Print lint issues and test results found in Gradle build outputs to the CI log."""
import glob
import sys
import xml.etree.ElementTree as ET
from collections import Counter


def report_lint() -> int:
    seen = {}
    for path in sorted(glob.glob("**/build/reports/lint-results-*.xml", recursive=True)):
        for issue in ET.parse(path).getroot().iter("issue"):
            location = issue.find("location")
            file = location.get("file", "?") if location is not None else "?"
            line = location.get("line", "-") if location is not None else "-"
            file = file.split("/keyboard/keyboard/")[-1]
            key = (issue.get("severity"), issue.get("id"), file, line)
            seen[key] = issue.get("message", "").replace("\n", " ")[:220]
    print("::group::Lint issues")
    for (severity, issue_id, file, line), message in sorted(seen.items()):
        print(f"LINT {severity} [{issue_id}] {file}:{line} {message}")
    print("::endgroup::")
    counts = Counter((severity, issue_id) for severity, issue_id, _, _ in seen)
    for (severity, issue_id), count in counts.most_common():
        print(f"LINT-COUNT {count:4d} {severity} {issue_id}")
    print(f"LINT-TOTAL {len(seen)}")
    return len(seen)


def report_tests(pattern: str, verbose: bool) -> None:
    totals = Counter()
    for path in sorted(glob.glob(pattern, recursive=True)):
        for case in ET.parse(path).getroot().iter("testcase"):
            problem = next((c for c in case if c.tag in ("failure", "error")), None)
            skipped = case.find("skipped") is not None
            status = "FAIL" if problem is not None else "SKIP" if skipped else "PASS"
            totals[status] += 1
            if verbose or status != "PASS":
                print(f"{status} {case.get('classname')}#{case.get('name')} ({case.get('time')}s)")
            if problem is not None:
                print((problem.text or problem.get("message") or "")[:3000])
    print(f"TEST-TOTAL passed={totals['PASS']} failed={totals['FAIL']} skipped={totals['SKIP']}")


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    if mode == "e2e":
        report_tests("**/build/outputs/androidTest-results/**/*.xml", verbose=True)
    else:
        report_lint()
        report_tests("**/build/test-results/**/*.xml", verbose=False)
