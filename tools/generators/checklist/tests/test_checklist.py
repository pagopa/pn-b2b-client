import unittest
from unittest.mock import patch

from tools.generators.checklist.checklist_generator import build_gates, resolve_titles
from tools.integrations.jira import jira_ssl_context


class ChecklistTest(unittest.TestCase):
    def setUp(self):
        self.release = {
            "delivery": {"dev": None, "test": None, "uat": "2027-01-03", "prod": None},
            "work-items": [
                {"id": "PN-1", "strategies": ["NRT TA STANDARD", "TA VERTICALE"]},
                {"id": "PN-2", "strategies": ["NRT TA STANDARD", "NRT TM STANDARD", "TA VERTICALE"]},
                {"id": "PN-3", "strategies": ["NRT TM STANDARD", "NRT TA AD-HOC"]},
            ],
        }

    def test_scope_by_environment(self):
        gates = build_gates(self.release)
        self.assertEqual([g.environment for g in gates], ["test", "uat"])
        for gate in gates:
            self.assertEqual([(c.strategy, c.items) for c in gate.checks], [
                ("NRT TA STANDARD", ("PN-1", "PN-2")),
                ("NRT TM STANDARD", ("PN-2", "PN-3")),
                ("TA VERTICALE", ("PN-1",)),
                ("TA VERTICALE", ("PN-2",)),
                ("NRT TA AD-HOC", ("PN-3",)),
            ])
        self.assertEqual(len({c.key for g in gates for c in g.checks}), 10)

    def test_keys_survive_rescheduling_and_shared_scope_change(self):
        before = build_gates(self.release)[0]
        self.release["delivery"]["test"] = "2026-12-10"
        self.release["work-items"].append({"id": "PN-4", "strategies": ["NRT TA STANDARD"]})
        after = build_gates(self.release)[0]
        self.assertEqual([c.key for c in before.checks], [c.key for c in after.checks])

    def test_distinct_pairs_only(self):
        item = self.release["work-items"][0]
        self.release["work-items"] = [item, item]
        self.assertEqual([c.key for c in build_gates(self.release)[0].checks],
                         ["test::NRT_TA_STANDARD", "test::PN-1::TA_VERTICALE"])

    def test_no_gate(self):
        self.release["delivery"] = {"dev": None, "prod": None}
        with self.assertRaisesRegex(ValueError, "Quality Gate"):
            build_gates(self.release)

    def test_missing_strategy(self):
        self.release["work-items"][0]["strategies"] = []
        with self.assertRaisesRegex(ValueError, "PN-1"):
            build_gates(self.release)

    @patch.dict("os.environ", {}, clear=True)
    def test_manifest_titles_need_no_jira_credentials(self):
        items = [{"id": "PN-1"}, {"id": "PN-1", "title": " A "}]
        self.assertEqual(resolve_titles(items), {"PN-1": "A"})

    @patch.dict("os.environ", JIRA_API_TOKEN="test", JIRA_CLOUD_ID="00000000-0000-0000-0000-000000000000")
    @patch("tools.integrations.jira.HTTPSConnection")
    def test_only_one_jira_read_for_each_missing_title(self, connection):
        client = connection.return_value
        response = client.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"fields":{"summary":"B"}}'
        items = [{"id": "PN-1", "title": "A"}, {"id": "PN-2"}, {"id": "PN-2"}]
        self.assertEqual(resolve_titles(items), {"PN-1": "A", "PN-2": "B"})
        client.request.assert_called_once()
        self.assertTrue(client.request.call_args.args[1].endswith("/PN-2?fields=summary"))
        response.status = 403
        with self.assertRaisesRegex(ValueError, "PN-2: Jira HTTP 403"):
            resolve_titles(items)

    @patch.dict("os.environ", JIRA_API_TOKEN="test", JIRA_CLOUD_ID="0" * 32)
    @patch("tools.integrations.jira.HTTPSConnection")
    def test_multiple_summaries_share_one_connection(self, connect):
        conn = connect.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.read.side_effect = [b'{"fields":{"summary":" A "}}', b'{"fields":{"summary":"B"}}']
        self.assertEqual(resolve_titles([{"id": "PN-1"}, {"id": "PN-2"}]), {"PN-1": "A", "PN-2": "B"})
        connect.assert_called_once()
        self.assertEqual(connect.call_args.kwargs["timeout"], 30)
        self.assertEqual(conn.request.call_count, 2)
        for call in conn.request.call_args_list:
            self.assertEqual(call.args[0], "GET")
            self.assertTrue(call.args[1].endswith("?fields=summary"))
            self.assertEqual(call.kwargs["headers"]["Authorization"], "Bearer test")
        conn.close.assert_called_once()

    @patch.dict("os.environ", {"SSL_CERT_FILE": "", "SSL_CERT_DIR": ""})
    @patch("ssl.get_default_verify_paths")
    @patch("ssl.create_default_context")
    def test_empty_trust_store_fallback(self, create, paths):
        paths.return_value.capath = None
        context = create.return_value
        context.cert_store_stats.return_value = {"x509_ca": 0}
        self.assertIs(jira_ssl_context(), context)
        context.load_verify_locations.assert_called_once()

    @patch.dict("os.environ", {"SSL_CERT_FILE": "/custom/ca.pem"})
    @patch("ssl.create_default_context")
    def test_keep_explicit_trust_store(self, create):
        context = create.return_value
        context.cert_store_stats.return_value = {"x509_ca": 0}
        jira_ssl_context()
        context.load_verify_locations.assert_not_called()
