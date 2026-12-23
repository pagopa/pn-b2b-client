import io
import os
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from pst_generator.quality_report import main, render


class QualityReportTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name)
        (self.repo / "releases").mkdir()
        (self.repo / "releases/test.yaml").write_text("""
release:
  status: in-progress
  work-items:
    - id: PN-1
      qa_epic: QA-1
      repo: qe_suit
      branch: feature/shared
      resources: [{name: Ada Rossi}]
    - id: PN-2
      qa_epic: QA-2
      repo: qe_suit
      branch: feature/shared
""")
        self.item = dict(repository="qe_suit", branch="feature/shared", path="test.feature",
                         manual=False, reason="missing", scenario="[A] login")

    def test_conflict_and_trace_for_shared_branch(self):
        location = "  - feature/shared · abc · test.feature"
        message = "\n\n".join(f"QA-1 · {key}: divergent scenario versions\n{location}\n{location}"
                              for key in ["LOGIN", "LOGOUT"])
        report = {"QA-1": dict(stage="PST", message="short", trace=[self.item]),
                  "QA-2": dict(trace=[self.item])}
        text = render(self.repo, report, {"QA-1": message}, {"QA-2", "QA-3"})
        self.assertIn("Epic esaminate: 3 · Con segnalazioni: 2 · Validate per Xray: 2 · Escluse: 1", text)
        self.assertIn("mancanti: 1 · Malformati: 0 · ID discordanti: 2", text)
        self.assertIn("`QA-1` · `PN-1` — `Ada Rossi`", text)
        self.assertIn("PST non aggiornato", text)
        self.assertIn("`LOGIN`, `LOGOUT`", text)
        self.assertEqual(text.count("abc · test.feature"), 1)
        self.assertIn("Avviso · `QA-2`", text)
        self.assertIn("@work-item:QA-2", text)
        self.assertEqual(text.count("[A] login"), 2)

    def test_manual_exclusion_and_malformed_automatic(self):
        malformed = dict(self.item, reason="malformed", scenario="a`\n::error::x ##[error] [go](https://x)")
        report = {"QA-2": dict(stage="Validazione Xray", message="tag", trace=[dict(self.item, manual=True)]),
                  "QA-1": dict(trace=[malformed])}
        text = render(self.repo, report, {}, {"QA-1"})
        self.assertIn("Validazione Xray fallita", text)
        self.assertIn("Scenari manuali (1)", text)
        self.assertIn("Errore · `QA-1`", text)
        self.assertIn("Validazione Xray superata", text)
        self.assertIn("Malformati: 1", text)
        self.assertNotIn("\n::", text)
        self.assertNotIn("##[", text)
        self.assertIn("aʼ ::error::x", text)

    def test_clean_run_console_and_summary(self):
        summary = self.repo / "summary"
        validation = self.repo / "validation.json"
        validation.write_text('{"issues": {}}')
        (self.repo / "generation-issues.json").write_text("{}")
        with patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(summary), GITHUB_WORKSPACE=str(self.repo),
                        PST_OUTPUT_DIR=str(self.repo), PST_VALIDATION_FILE=str(validation),
                        VALIDATED_EPICS="QA-1,QA-2"), redirect_stdout(io.StringIO()) as output:
            main()
        self.assertIn(summary.read_text(), output.getvalue())
        self.assertIn("Nessuna anomalia", summary.read_text())
        self.assertIn("Epic esaminate: 2", summary.read_text())
