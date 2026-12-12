from hashlib import sha256
import unittest
from unittest.mock import Mock

from sync import OWNER_LABEL, synchronize


class SynchronizationTests(unittest.TestCase):
    def test_merge_removes_draft_from_existing_issues_without_rewriting_steps(self):
        identity = "qe-xray-scenario-" + sha256(b"MANUAL_1").hexdigest()
        test_set = {"id": "1", "key": "QA-101", "fields": {
            "summary": "[DRAFT] Test manuali QA-123", "labels": ["QA-123"],
            "customfield_10648": {"value": "SEND"},
        }}
        test = {"id": "2", "key": "QA-102", "fields": {
            "summary": "[DRAFT] [MANUAL_1] Manual test",
            "labels": ["QA-123", OWNER_LABEL, identity],
            "customfield_10648": {"value": "SEND"},
        }}
        group = {"qa_epic": "QA-123", "summary": "Test manuali QA-123", "tests": [{
            "scenario_id": "MANUAL_1", "summary": "[MANUAL_1] Manual test",
            "steps": [{"action": "Act", "data": [], "expected_result": "Result"}],
        }]}
        jira = Mock()
        jira.call.side_effect = [{"issues": [test_set]}, {"issues": [test]}, {}, {}]
        xray = Mock(side_effect=[
            {"getTestSet": {"tests": {"total": 1, "results": [{"issueId": "2"}]}}},
            {"getTest": {"testType": {"name": "Manual"}, "steps": [
                {"id": "step", "action": "Act", "data": None, "result": "Result"},
            ]}},
        ])

        synchronize(jira, xray, group, "SEND", draft=False)

        self.assertEqual(xray.call_count, 2)
        self.assertEqual([call.args for call in jira.call.call_args_list[2:]], [
            ("PUT", "/rest/api/3/issue/QA-102", {"fields": {"summary": "[MANUAL_1] Manual test"}}),
            ("PUT", "/rest/api/3/issue/QA-101", {"fields": {"summary": "Test manuali QA-123"}}),
        ])
