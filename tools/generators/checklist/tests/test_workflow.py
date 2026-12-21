from datetime import datetime
import os
import unittest
from unittest.mock import Mock, patch

from lxml import etree as ET

from tools.generators.checklist.checklist_generator import build_gates
from tools.generators.checklist.storage import AC, LEGACY_INTRO, parse, reconcile, markers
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

    def test_branchless_standard_and_ad_hoc_keep_their_checks(self):
        from tools.generators.sdp.sdp_generator import validate
        self.release.update(description='Release', quarter='2027-Q1')
        for i, item in enumerate(self.items, 1):
            item.update(sequence=i, qa_epic=f'QA-{i}', priority='Medium')
        self.items[0]['strategies'] = ['NRT TA STANDARD', 'NRT TM AD-HOC']
        validate(self.release)
        gate, = build_gates(self.release)
        self.assertEqual([(c.strategy, c.items) for c in gate.checks], [
            ('NRT TA STANDARD', ('PIN-1', 'PIN-2')), ('NRT TM AD-HOC', ('PIN-1',))])

    def test_strategy_is_literal_text_in_cell_and_anchor(self):
        strategy = "R&D <B>CHECK</B>"
        self.items[0]["strategies"] = [strategy]
        body, _ = self.sync(None)
        cell = parse(body).find("table/tbody")[3][1]
        self.assertEqual(cell.find("h6/span").text, strategy)
        self.assertEqual(markers(cell), ["qa-pin-1-r&d-<b>check</b>"])
        self.assertEqual(self.sync(body), (body, []))

    def test_work_item_links_and_titles_upgrade_to_h6(self):
        root = parse(self.body)
        for link in root.findall("table/tbody/tr/td/h6/a"):
            link.getparent().tag = "p"
        previous = ET.tostring(root, encoding="unicode").split(">", 1)[1][:-7]
        updated, changes = self.sync(previous)
        self.assertTrue(changes)
        self.assertFalse(any("rivalutare" in change for change in changes))
        cell = parse(updated).find("table/tbody")[2][1]
        links = cell.findall("h6/a")
        self.assertEqual([(a.text, a.tail.strip()) for a in links],
                         [("PIN-1", "A < B"), ("PIN-2", "Titolo B")])
        self.assertEqual(links[0].get("href"), "https://pagopa.atlassian.net/browse/PIN-1")
        self.assertEqual(self.sync(updated), (updated, []))

    def test_layout_and_single_gate(self):
        root = parse(self.body)
        self.assertIn("da parte di uno dei lead di QA", self.body)
        self.assertEqual(root.find("p/strong/code").text, "Ready To Prod")
        self.assertEqual([m.get(AC + "name") for m in root.findall(AC + "structured-macro")],
                         ["info", "tip"])
        table = root.find("table")
        columns = table.findall("colgroup/col")
        self.assertEqual(len(columns), 6)
        self.assertEqual(columns[0].get("style"), "width: 76px;")
        rows = table.find("tbody")
        self.assertEqual(rows[1][0].get("colspan"), "6")
        self.assertEqual(rows[1].find("th/p/strong").text, "QA session su QA")
        self.assertIn("background-color", rows[2].find("td[2]/h6/span").get("style"))

    @patch("tools.generators.checklist.storage.datetime")
    def test_timestamp_only_changes_on_new_version(self, clock):
        clock.now.return_value = datetime(2026, 12, 16, 8, 30)
        body, _ = self.sync(None)
        self.assertIn("16/12/2026 08:30:00", body)
        self.assertEqual(clock.now.call_args.args[0].key, "Europe/Rome")
        clock.now.return_value = datetime(2026, 12, 17, 9, 45)
        self.assertEqual(self.sync(body), (body, []))
        self.items[0]["title"] = "Modifica"
        updated, _ = self.sync(body)
        self.assertIn("17/12/2026 09:45:00", updated)
        self.assertNotIn("16/12/2026", updated)

    def test_legacy_layout_keeps_manual_data(self):
        root = parse(self.body)
        root[:4] = [ET.fromstring(f"<p>{LEGACY_INTRO}</p>")]
        table = root.find("table")
        table.remove(table.find("colgroup"))
        rows = table.find("tbody")
        del rows[1]
        rows[1][0][0].text = "✅"
        rows[1][5][0].text = "Evidenza manuale"
        for row in rows[1:]:
            row[1][0].tag = "p"
            row[1][0][1].tag = "strong"
            row[1][0][1].attrib.clear()
        legacy = ET.tostring(root, encoding="unicode").split(">", 1)[1][:-7]
        updated, _ = self.sync(legacy)
        self.assertEqual(updated.count("QA session su QA"), 1)
        self.assertEqual(updated.count("Ready To Prod"), 1)
        row = parse(updated).find("table/tbody")[2]
        self.assertEqual(row[0][0].text, "✅")
        self.assertEqual(row[5][0].text, "Evidenza manuale")
        self.assertIsNotNone(row[1].find("h6/span"))
        self.assertEqual(self.sync(updated), (updated, []))

    def test_removed_cells_upgrade_without_current_work_item(self):
        self.items.pop(0)
        removed, _ = self.sync(self.body)
        for source, migrate in [(self.body, True), (removed, True), (removed, False)]:
            with self.subTest(migrate=migrate, already_removed=source == removed):
                root = parse(source)
                table = root.find("table")
                rows = table.find("tbody")
                row = rows[3]
                row[5][0].text = "Evidenza originale"
                for heading in row[1].findall("h6"):
                    heading.tag = "p"
                    span = heading.find("span")
                    if span is not None:
                        span.tag = "strong"
                        span.attrib.clear()
                if migrate:
                    root[:4] = [ET.fromstring(f"<p>{LEGACY_INTRO}</p>")]
                    table.remove(table.find("colgroup"))
                    del rows[1]
                old = ET.tostring(root, encoding="unicode").split(">", 1)[1][:-7]
                updated, _ = self.sync(old)
                result = parse(updated).find("table/tbody")[3]
                self.assertEqual(result[1].findtext("h6/span"), "TA VERTICALE")
                link = result[1].find("h6/a")
                self.assertEqual(link.get("href"), "https://pagopa.atlassian.net/browse/PIN-1")
                self.assertEqual(link.tail.strip(), "A < B")
                self.assertEqual(markers(result[1]), ["qa-pin-1-ta-verticale"])
                self.assertEqual(updated.count("REMOVED</ac:parameter>"), 1)
                self.assertIn("background-color", result.get("style"))
                self.assertEqual(result[5][0].text, "Evidenza originale")
                self.assertEqual(self.sync(updated), (updated, []))

    def test_confluence_entities_preserve_manual_content(self):
        note = ("<p>A&nbsp;B &amp; C &ndash; &amp;nbsp;</p>"
                "<!-- &nbsp; --><ac:plain-text-body><![CDATA[&nbsp;]]></ac:plain-text-body>")
        body = self.body.replace("<td/>", f"<td>{note}</td>", 1)
        self.assertIn(note, body)
        self.assertEqual(self.sync(body), (body, []))
        self.items[0]["title"] = "Modifica"
        updated, _ = self.sync(body)
        self.assertIn("A\u00a0B &amp; C – &amp;nbsp;", updated)
        self.assertIn("<!-- &nbsp; -->", updated)
        self.assertIn("<![CDATA[&nbsp;]]>", updated)
        self.assertEqual(self.sync(updated), (updated, []))

    def test_invalid_storage_reports_location_without_content(self):
        for bad in ("<p>&unknown;</p>", "<p>private & data</p>", "<p></div>"):
            with self.assertRaisesRegex(ValueError, "Storage Confluence.*riga 1, colonna") as ctx:
                self.sync(self.body + bad)
            self.assertNotIn("private", str(ctx.exception))

    def test_roundtrip(self):
        self.assertIn("11/12/2026", self.body)
        self.assertEqual(self.body.count("<p>⏳</p>"), 2)
        self.assertEqual(self.sync(self.body), (self.body, []))

    def test_manual_data_preserved_after_removal_and_return(self):
        root = parse(self.body)
        row = root.find("table/tbody")[3]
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
        self.assertIn("background-color", parse(removed).find("table/tbody")[3].get("style"))
        self.assertEqual(self.sync(removed), (removed, []))
        self.items[0]["strategies"].append("TA VERTICALE")
        self.items[0]["title"] = "Titolo aggiornato"
        restored, changes = self.sync(removed)
        self.assertTrue(any("rivalutare" in c for c in changes))
        self.assertIn("Titolo aggiornato", restored)
        self.assertNotIn("REMOVED</ac:parameter>", restored)
        self.assertIsNone(parse(restored).find("table/tbody")[3].get("style"))
        for state in (removed, restored):
            self.assertEqual(manual(row), manual(parse(state).find("table/tbody")[3]))
            self.assertIn("Approvazione manuale", state)

    def test_shared_change_and_new_gate(self):
        self.items[1]["strategies"] = ["NRT TM STANDARD"]
        self.release["delivery"] = {"dev": None, "qa": None, "uat": None, "prod": None}
        body, changes = self.sync(self.body)
        self.assertEqual(body.count("<p>⏳</p>"), 6)
        self.assertTrue(any("rivalutare" in c for c in changes))
        self.assertEqual(len(markers(parse(body))), 10)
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
