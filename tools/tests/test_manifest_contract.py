"""Characterize release readers before changing them. Divergences are not policy."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import yaml

from tools.generators.checklist import run_workflow as checklist
from tools.generators.checklist.checklist_generator import build_gates
from tools.generators.epic.epic_generator import preview, validated_release
from tools.generators.sdp.sdp_generator import load_manifest
from tools.release_repositories import repositories, without_branch


class ManifestContractTest(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory())) / "releases" / "send"
        folder.mkdir(parents=True)
        self.path = folder / "test-1.yaml"
        self.item = dict(id="PN-1", sequence=1, qa_epic="QA-1", repo="qe_suit",
                         branch="feature/QA-1", strategies=["TA VERTICALE"],
                         priority="Medium", size=3, title="Synthetic work item")
        self.release = {
            "version": self.path.stem, "product": "SEND", "status": "in-progress",
            "description": "Synthetic release", "quarter": "2027-Q1",
            "delivery": {"dev": None, "qa": None, "prod": None},
            "work-items": [self.item],
        }
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Network access")))

    def check_readers(self, *, epic_error=None, plan_error=None, duplicate_status=False):
        raw = yaml.safe_dump({"release": self.release}, sort_keys=False)
        if duplicate_status:
            raw = raw.replace("  status: in-progress", "  status: draft\n  status: in-progress", 1)
            self.assertEqual(raw.count("  status:"), 2)
        self.path.write_text(raw, encoding="utf-8")

        with self.subTest(reader="Epic"):
            if epic_error:
                with self.assertRaisesRegex(ValueError, epic_error):
                    validated_release(self.path)
            else:
                self.assertEqual(validated_release(self.path)[1], self.release)

        with self.subTest(reader="SDP"):
            if plan_error:
                with self.assertRaisesRegex(ValueError, plan_error):
                    load_manifest(self.path)
            else:
                self.assertEqual(load_manifest(self.path), self.release)

        # Exercise the actual workflow filters and validation up to the publication boundary.
        errors = StringIO()
        with (self.subTest(reader="Checklist"), patch.object(checklist, "paths", return_value=[self.path]),
              patch.object(checklist, "ConfluenceClient") as client, patch.object(checklist, "publish") as publish,
              redirect_stdout(StringIO()), redirect_stderr(errors)):
            result = checklist.run()
            if plan_error:
                self.assertEqual(result, 1)
                self.assertRegex(errors.getvalue(), plan_error)
                client.assert_not_called()
                publish.assert_not_called()
            else:
                self.assertEqual(result, 0, errors.getvalue())
                publish.assert_called_once()
                self.assertEqual(publish.call_args.args[0], self.release)

    def test_valid_single_repository(self):
        self.check_readers()
        self.assertEqual(preview(self.path), [])

    def test_duplicate_status_rejected_by_all_readers(self):
        error = "Chiave YAML duplicata: status"
        self.check_readers(duplicate_status=True, epic_error=error, plan_error=error)

    def test_invalid_strategy_rejected_by_all_readers(self):
        for value in (["INVALID"], ["TA VERTICALE", {}], [], None, "TA VERTICALE"):
            with self.subTest(value=value):
                self.item["strategies"] = value
                error = "strategia non valida" if isinstance(value, list) and value else "lista non vuota"
                self.check_readers(epic_error="invalid strategies", plan_error=error)

    def test_invalid_priority_rejected_by_all_readers(self):
        for value in ("INVALID", "", None, []):
            with self.subTest(value=value):
                self.item["priority"] = value
                self.check_readers(epic_error="invalid priority", plan_error="priority non valida")

    def test_multi_repository_pending_epic_rejects_invalid_planning(self):
        del self.item["repo"]
        self.item.update(repos=["pn-b2b-client", "qe_suit"], qa_epic=None, branch=None)
        for field, value in (("strategies", ["INVALID"]), ("priority", "INVALID")):
            with self.subTest(field=field):
                original = self.item[field]
                self.item[field] = value
                self.check_readers(epic_error=f"invalid {field}", plan_error=f"PN-1.*{field}")
                with self.assertRaisesRegex(ValueError, f"invalid {field}"):
                    preview(self.path)
                self.item[field] = original

    def test_legacy_git_entry_may_omit_planning_fields_in_epic(self):
        del self.item["strategies"], self.item["priority"]
        self.check_readers(plan_error="lista non vuota")

    def test_branch_requires_epic(self):
        for epic in (None, ""):
            with self.subTest(epic=epic):
                self.item["qa_epic"] = epic
                self.check_readers(epic_error="leave branch empty", plan_error="valorizzare qa_epic")

    def test_epic_does_not_require_a_branch(self):
        for value in (None, ""):
            with self.subTest(branch=value):
                self.item["branch"] = value
                self.check_readers()
        del self.item["repo"], self.item["branch"]
        self.check_readers()

    def test_numeric_suffixes_are_preserved(self):
        for issue, epic in (("PN-0", "QA-0"), ("PIN-001", "QA-0002"), ("QA-01", "QA-12")):
            with self.subTest(issue=issue):
                self.item.update(id=issue, qa_epic=epic, branch=f"feature/{epic}")
                self.check_readers()

    def test_malformed_issue_keys_are_rejected(self):
        for issue in ("PN_ABC-1", "PN2-1", "PIN-", "PN-ABC", "PN-1-2"):
            with self.subTest(issue=issue):
                self.item["id"] = issue
                self.check_readers(epic_error="Jira issue key", plan_error="chiave Jira non valida")

    def test_branch_requires_a_qa_key(self):
        self.item["qa_epic"] = "PN-1"
        self.check_readers(epic_error="invalid qa_epic", plan_error="qa_epic non valida")

    def test_pending_epic_with_empty_branch(self):
        self.item.update(qa_epic=None, branch=None)
        self.check_readers()
        request, = preview(self.path)
        self.assertEqual(request["label"], "release-test-1-PN-1-1")
        self.assertEqual(request["repo"], "qe_suit")

    def test_multi_repository_preserves_order(self):
        del self.item["repo"]
        self.item["repos"] = ["qe_suit", "pn-b2b-client"]
        self.check_readers()
        self.assertEqual(repositories(self.item), ("qe_suit", "pn-b2b-client"))

    def test_complete_branchless_item_never_uses_legacy_default(self):
        del self.item["repo"], self.item["branch"]
        self.item.update(qa_epic=None, strategies=["TM VERTICALE"])
        self.check_readers()
        self.assertTrue(without_branch(self.item))
        self.assertEqual(repositories(self.item, legacy_default=True), ())
        request, = preview(self.path)
        self.assertFalse({"repo", "repos"} & request.keys())

    def test_sparse_legacy_record_only_defaults_for_opted_in_readers(self):
        self.item.clear()
        self.item["qa_epic"] = "QA-1"
        self.check_readers(epic_error="Jira issue key", plan_error="id: chiave Jira non valida")
        self.assertFalse(without_branch(self.item))
        self.assertEqual(repositories(self.item, legacy_default=True), ("pn-b2b-client",))
        with self.assertRaisesRegex(ValueError, "repo must be"):
            repositories(self.item)

    def test_duplicate_identity_is_rejected_even_with_different_epics(self):
        self.release["work-items"].append(dict(self.item, qa_epic="QA-2", branch="feature/QA-2"))
        self.check_readers(epic_error=r"Duplicate \(id, sequence\)", plan_error=r"\(id, sequence\) duplicata")

    def test_two_sequences_can_share_one_dedicated_check(self):
        self.release["work-items"].append(dict(self.item, sequence=2, qa_epic="QA-2", branch="feature/QA-2"))
        self.check_readers()
        gate, = build_gates(self.release)
        self.assertEqual([check.key for check in gate.checks], ["qa::PN-1::TA_VERTICALE"])

    def test_distinct_product_items_can_share_an_epic(self):
        self.release["work-items"].append(dict(self.item, id="PN-2"))
        self.check_readers()
        gate, = build_gates(self.release)
        self.assertEqual({check.items for check in gate.checks}, {("PN-1",), ("PN-2",)})
