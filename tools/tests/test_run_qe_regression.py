"""Check the regression runner without recursively launching its suites."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import run_qe_regression as runner


class RegressionRunnerTest(unittest.TestCase):
    def setUp(self):
        self.summary = Path(self.enterContext(TemporaryDirectory())) / "summary.md"
        self.summary.write_text("Previous step\n", encoding="utf-8")
        self.enterContext(patch.dict(runner.os.environ, {
            "GITHUB_ACTIONS": "true",
            "GITHUB_STEP_SUMMARY": str(self.summary),
            "GITHUB_OUTPUT": "output",
        }))
        self.enterContext(redirect_stdout(StringIO()))
        self.errors = self.enterContext(redirect_stderr(StringIO()))
        self.run_suite = self.enterContext(patch.object(runner.subprocess, "run"))

    def test_success_appends_all_suites_and_isolates_github_outputs(self):
        self.run_suite.return_value = subprocess.CompletedProcess([], 0)
        self.assertEqual(runner.main(), 0)
        self.assertEqual(self.run_suite.call_count, len(runner.SUITES))
        report = self.summary.read_text(encoding="utf-8")
        self.assertTrue(report.startswith("Previous step\n## QE Automation Regression"))
        for (name, folder, tests), call in zip(runner.SUITES, self.run_suite.call_args_list):
            self.assertIn(f"| {name} | PASS |", report)
            self.assertEqual(call.kwargs["cwd"], runner.ROOT / folder)
            self.assertEqual(call.args[0][-2:], ["-s", tests])
            self.assertNotIn("GITHUB_STEP_SUMMARY", call.kwargs["env"])
            self.assertNotIn("GITHUB_OUTPUT", call.kwargs["env"])

    def test_failures_do_not_stop_later_suites_or_get_hidden_by_success(self):
        for failure in (subprocess.CompletedProcess([], 1), OSError("Cannot start Python")):
            with self.subTest(failure=failure):
                self.errors.truncate(0)
                self.errors.seek(0)
                self.run_suite.reset_mock()
                self.summary.write_text("", encoding="utf-8")
                self.run_suite.side_effect = [failure, subprocess.CompletedProcess([], 0)]
                with patch.object(runner, "SUITES", runner.SUITES[:2]):
                    self.assertEqual(runner.main(), 1)
                self.assertEqual(self.run_suite.call_count, 2)
                report = self.summary.read_text(encoding="utf-8")
                self.assertIn("| QE Core | FAIL |", report)
                self.assertIn("| Epic | PASS |", report)
                self.assertIn("Failed suites: QE Core", self.errors.getvalue())
