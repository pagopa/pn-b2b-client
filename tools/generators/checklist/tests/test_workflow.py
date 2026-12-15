import os
import unittest
from unittest.mock import Mock, patch

from lxml import etree as ET

from tools.generators.checklist.checklist_generator import build_gates
from tools.generators.checklist.storage import parse, reconcile, markers
from tools.generators.checklist.run_workflow import publish, paths


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.items = [
            {"id": "PIN-1", "title": "A < B", "strategies": ["TA VERTICALE", "NRT TA STANDARD"]},
            {"id": "PIN-2", "title": "Titolo B", "strategies": ["NRT TA STANDARD"]},
        ]
        self.release = {"version": "2.26.0", "product": "INTEROP", "status": "in-progress",
                        "delivery": {"dev": None, "qa": "2026-12-11", "prod": None},
                        "work-items": self.items}
        self.body, _ = self.sync(None)
        self.client = Mock()
        self.client.pages.return_value = []
        self.parent = {"spaceId": "11", "id": "1595572264"}
        self.client.call.return_value = self.parent

    def sync(self, body):
        return reconcile(body, build_gates(self.release), {i["id"]: i["title"] for i in self.items})

    def test_strategy_is_literal_text_in_cell_and_anchor(self):
        strategy = "R&D <B>CHECK</B>"
        self.items[0]["strategies"] = [strategy]
        body, _ = self.sync(None)
        cell = parse(body).find("table/tbody")[2][1]
        self.assertEqual(cell.find("p/strong").text, strategy)
        self.assertEqual(markers(cell), ["qa-pin-1-r&d-<b>check</b>"])
        self.assertEqual(self.sync(body), (body, []))

    def test_roundtrip(self):
        self.assertIn("11/12/2026", self.body)
        self.assertEqual(self.body.count("⏳"), 2)
        self.assertEqual(self.sync(self.body), (self.body, []))

    def test_manual_data_preserved_after_removal_and_return(self):
        root = parse(self.body)
        row = root.find("table/tbody")[2]
        row[0][0].text = "✅"
        row[2][0].text = "Mario"
        row[3][0].text = "Suite aggiuntiva"
        row[4][0].text = "FLAG = TRUE"
        ET.SubElement(row[5][0], "a", href="https://example.org").text = "Evidenza"
        root[-1][0][1][1].text = "Approvazione manuale"
        body = ET.tostring(root, encoding="unicode").split(">", 1)[1][:-7]

        def manual(node):
            return [ET.tostring(c) for i, c in enumerate(node) if i != 1]

        self.items[0]["strategies"].remove("TA VERTICALE")
        removed, _ = self.sync(body)
        self.assertIn("REMOVED", removed)
        self.assertIn("background-color", removed)
        self.assertEqual(self.sync(removed), (removed, []))
        self.items[0]["strategies"].append("TA VERTICALE")
        self.items[0]["title"] = "Titolo aggiornato"
        restored, changes = self.sync(removed)
        self.assertTrue(any("rivalutare" in c for c in changes))
        self.assertIn("Titolo aggiornato", restored)
        self.assertNotIn("REMOVED</ac:parameter>", restored)
        self.assertNotIn("background-color", restored)
        for state in (removed, restored):
            self.assertEqual(manual(row), manual(parse(state).find("table/tbody")[2]))
            self.assertIn("Approvazione manuale", state)

    def test_shared_change_and_new_gate(self):
        self.items[1]["strategies"] = ["NRT TM STANDARD"]
        self.release["delivery"] = {"dev": None, "qa": None, "uat": None, "prod": None}
        body, changes = self.sync(self.body)
        self.assertEqual(body.count("⏳"), 6)
        self.assertTrue(any("rivalutare" in c for c in changes))
        self.assertEqual(len(markers(parse(body))), 9)
        self.assertEqual(self.sync(body), (body, []))

    def test_unmanaged_or_ambiguous(self):
        for body in ("<p>Manuale</p>", self.body.replace("qac-qa-pin-1-ta-verticale", "qac-qa-nrt-ta-standard"),
                     self.body.replace("Autore del check", "Altro")):
            with self.assertRaises(ValueError):
                self.sync(body)

    def test_creation_and_preview(self):
        for product, folder in (("INTEROP", "1595572264"), ("SEND", "1391984859")):
            self.release["product"] = product
            self.parent["id"] = folder
            self.client.call.side_effect = [self.parent, self.parent, {"id": "42"}]
            self.assertIn("Dry run", publish(self.release, self.client))
            self.client.call.assert_called_once_with("GET", "/folders/" + folder)
            publish(self.release, self.client, False)
            method, path, payload = self.client.call.call_args.args
            self.assertEqual((method, path, payload["parentId"]), ("POST", "/pages", folder))
            self.assertEqual(payload["title"], f"2.26.0 {product} - QA Checklist")
            self.client.reset_mock()

    def test_conflict_never_retries(self):
        page = {"id": "42", "status": "current", "spaceId": "11", "parentId": self.parent["id"],
                "title": "2.26.0 INTEROP - QA Checklist", "version": {"number": 7},
                "body": {"storage": {"value": self.body}}}
        self.client.pages.return_value = [page]
        self.items[0]["title"] = "Nuovo"
        self.client.call.side_effect = [self.parent, page, ValueError("409")]
        with self.assertRaisesRegex(ValueError, "409"):
            publish(self.release, self.client, False)
        self.assertEqual(self.client.call.call_count, 3)
        method, path, payload = self.client.call.call_args.args
        self.assertEqual((method, path, payload["version"]["number"]), ("PUT", "/pages/42", 8))

    def test_frozen(self):
        for status in ("draft", "planned", "execution", "closed"):
            self.release["status"] = status
            publish(self.release, self.client, False)
        self.client.call.assert_not_called()

    @patch.dict(os.environ, {"CHECKLIST_SCOPE": "single", "CHECKLIST_PRODUCT": "interop",
                             "CHECKLIST_RELEASE": "../other"})
    def test_invalid_path(self):
        with self.assertRaises(ValueError):
            paths()
