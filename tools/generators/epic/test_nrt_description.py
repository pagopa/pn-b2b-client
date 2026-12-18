from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import yaml

from epic_generator import apply, preview
import nrt_description


def text(node):
    return node.get("text", "") + "".join(text(child) for child in node.get("content", []))


class NrtDescriptionTests(unittest.TestCase):
    def setUp(self):
        folder = Path(self.enterContext(TemporaryDirectory())) / "send"
        folder.mkdir()
        self.path = folder / "test.yaml"
        self.item = dict(id="PN-1", sequence=1, qa_epic=None, priority="Medium",
                         strategies=["NRT TA STANDARD", "NRT TM AD-HOC"])

    def manifest(self, *items):
        self.path.write_text(yaml.safe_dump({"release": {
            "version": "GA27Q1.A", "status": "in-progress", "work-items": list(items),
        }}), encoding="utf-8")
        return preview(self.path)

    def test_preview_substitutes_literal_values_and_builds_adf(self):
        request, = self.manifest(dict(self.item, title="Modifica **API** {{release}}",
                                      resources=[{"name": "Mario Rossi"}, {"name": "Ada Bianchi"}]))
        doc = request["calls"][0]["body"]["fields"]["description"]
        self.assertEqual((doc["type"], doc["version"]), ("doc", 1))
        for value in ("PN-1", "Modifica **API** {{release}}", "GA27Q1.A", "SEND",
                      "Mario Rossi, Ada Bianchi", "Principal Lead"):
            self.assertIn(value, text(doc))
        lists = [block for block in doc["content"] if block["type"] == "bulletList"]
        self.assertEqual([text(row) for row in lists[0]["content"]], self.item["strategies"])
        self.assertEqual(text(lists[-1]).count("☐"), 6)
        self.assertIn({"type": "text", "text": "PN-1", "marks": [{"type": "strong"}]},
                      doc["content"][1]["content"])

    def test_all_four_strategies_qualify_individually(self):
        for strategy in ("NRT TA STANDARD", "NRT TM STANDARD", "NRT TA AD-HOC", "NRT TM AD-HOC"):
            with self.subTest(strategy=strategy):
                request, = self.manifest(dict(self.item, strategies=[strategy]))
                doc = request["calls"][0]["body"]["fields"]["description"]
                self.assertIn(strategy, text(doc))
                self.assertIn("Da assegnare", text(doc))

    def test_template_is_not_needed_for_existing_mixed_or_repository_items(self):
        with patch.object(nrt_description, "TEMPLATE", self.path.parent / "missing.md"):
            requests = self.manifest(
                dict(self.item, qa_epic="QA-10"),
                dict(self.item, sequence=2, strategies=["NRT TA STANDARD", "TM VERTICALE"]),
                dict(self.item, sequence=3, repo="qe_suit", branch=None),
                dict(self.item, sequence=4, repos=["pn-b2b-client", "qe_suit"], branch=None))
            self.assertEqual(len(requests), 3)
            for request in requests:
                self.assertNotIn("description", request["calls"][0]["body"]["fields"])
            with self.assertRaises(FileNotFoundError):
                self.manifest(self.item)

    def test_invalid_template_stops_entire_batch_before_jira(self):
        template = self.path.parent / "nrt-only.md"
        client = Mock()
        for value in ("", "  ", "{{unknown}}", "{{bad-token}}", "{{release}", "{{{release}}}", "**broken"):
            template.write_text(value, encoding="utf-8")
            with (self.subTest(value=value), patch.object(nrt_description, "TEMPLATE", template),
                  self.assertRaisesRegex(ValueError, "nrt-only.md")):
                apply(self.manifest(dict(self.item, sequence=2, repo="qe_suit", branch=None),
                                    self.item), client)
            client.call.assert_not_called()

    def test_apply_binds_jira_title_without_reinterpreting_it_or_reloading_template(self):
        template = self.path.parent / "nrt-only.md"
        template.write_text("### {{work_item}}\n\n**{{work_item_title}}**", encoding="utf-8")
        with patch.object(nrt_description, "TEMPLATE", template):
            requests = self.manifest(self.item)
            template.write_text("{{invalid}}", encoding="utf-8")
            doc = requests[0]["calls"][0]["body"]["fields"]["description"]
            self.assertIn("<JIRA_SUMMARY_OF_PN-1>", text(doc))
            client = Mock()
            title = "Titolo {{product}} **test**"
            client.call.side_effect = [
                {"issueLinkTypes": [{"name": "Test", "outward": "tests", "inward": "is tested by"}]},
                [{"id": "42", "name": "GA27Q1.A"}], {"fields": {"summary": title}},
                {"issues": []}, {"key": "QA-123"}, {}, {},
            ]
            apply(requests, client)
        fields = client.call.call_args_list[4].args[2]["fields"]
        self.assertEqual(text(fields["description"]), "PN-1" + title)
        self.assertIn("<JIRA_SUMMARY_OF_PN-1>", text(doc))

    def test_reconciled_epic_does_not_receive_a_description_update(self):
        requests = self.manifest(dict(self.item, title="Test"))
        client = Mock()
        product = {"customfield_10648": {"value": "SEND"}}
        client.call.side_effect = [
            {"issueLinkTypes": [{"name": "Test", "outward": "tests", "inward": "is tested by"}]},
            [{"id": "42", "name": "GA27Q1.A"}], {"key": "PN-1"},
            {"issues": [{"key": "QA-123", "fields": product}]},
            {"key": "QA-123", "fields": {**product, "project": {"key": "QA"},
                "issuetype": {"id": "17878"}, "labels": ["release-GA27Q1.A-PN-1-1"],
                "issuelinks": [{"type": {"name": "Test"}, "outwardIssue": {"key": "PN-1"}}]}},
            {"comments": []}, {},
        ]
        self.assertEqual(apply(requests, client)[0]["source"], "existing")
        for call in client.call.call_args_list:
            self.assertNotIn(call.args[0], ("PUT", "PATCH"))
            self.assertNotIn("description", str(call.args))
