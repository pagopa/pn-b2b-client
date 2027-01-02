"""Run all QE automation suites with Python 3.13, locally or in GitHub Actions."""

import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
# Use each suite's normal working directory and isolate imports between generators.
SUITES = (
    ("QE Core", ".", "tools/tests"),
    ("Epic", ".", "tools/generators/epic"),
    ("PST", "tools/generators/pst", "tests"),
    ("Xray", "tools/generators/xray", "tests"),
    ("SDP", ".", "tools/generators/sdp/tests"),
    ("Checklist", ".", "tools/generators/checklist/tests"),
    ("Daily Recap", ".", "tools/release_recap/tests"),
    ("Capacity Data", ".", "tools/generators/management/contract"),
    ("Contribution Report", ".", "tools/generators/contribution"),
)


def main():
    env = os.environ.copy()
    summary = env.pop("GITHUB_STEP_SUMMARY", None)
    env.pop("GITHUB_OUTPUT", None)
    actions = env.get("GITHUB_ACTIONS") == "true"
    rows = ["## QE Automation Regression", "", "| Suite | Result | Duration |", "|---|---|---:|"]
    failed = []
    for name, folder, tests in SUITES:
        print(f"::group::{name}" if actions else f"\n=== {name} ===", flush=True)
        start = time.monotonic()
        try:
            result = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", tests],
                cwd=ROOT / folder, env=env, check=False,
            )
            passed = result.returncode == 0
        except OSError as exc:
            print(exc, file=sys.stderr)
            passed = False
        if actions:
            print("::endgroup::", flush=True)
        if not passed:
            failed.append(name)
        rows.append(f"| {name} | {'PASS' if passed else 'FAIL'} | {time.monotonic() - start:.1f} s |")

    report = "\n".join(rows)
    print(report)
    if actions and summary:
        with open(summary, "a", encoding="utf-8") as stream:
            print(report, file=stream)
    if failed:
        print("Failed suites: " + ", ".join(failed), file=sys.stderr)
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
