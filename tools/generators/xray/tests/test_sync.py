from hashlib import sha256
import os
from pathlib import Path
import unittest
from unittest.mock import ANY, Mock, patch

from sync import OWNER_LABEL, main, synchronize


class SynchronizationTests(unittest.TestCase):
    def test_empty_epic_without_test_set_skips_test_search_and_xray(self):
        jira, xray = Mock(), Mock()
        jira.call.return_value = {"issues": []}
        synchronize(jira, xray, {"qa_epic": "QA-123", "tests": []}, "SEND", False)
        jira.call.assert_called_once()
        self.assertIn('issuetype = "Test Set"', jira.call.call_args.args[2]["jql"])
        xray.assert_not_called()

    def test_empty_epic_detaches_only_generated_members_of_existing_set(self):
        jira, xray = Mock(), Mock()
        group = {"qa_epic": "QA-123", "summary": "Test manuali QA-123", "tests": []}
        test_set = {"id": "1", "fields": {"summary": group["summary"], "customfield_10648": {"value": "SEND"}}}
        jira.call.side_effect = [{"issues": [test_set]}, {"issues": [{"id": "2", "fields": {"labels": [OWNER_LABEL]}}]}]
        xray.side_effect = [{"getTestSet": {"tests": {"total": 2, "results": [{"issueId": "2"}, {"issueId": "3"}]}}}, {}]
        synchronize(jira, xray, group, "SEND", False)
        self.assertIn("removeTestsFromTestSet", xray.call_args.args[0])
        self.assertEqual(xray.call_args.args[1], {"id": "1", "ids": ["2"]})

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

    def test_shared_open_pr_marks_draft_only_when_it_contributes_a_manual_test(self):
        repo = Path.cwd().resolve()
        manifest = Path("releases/interop/legacy.yaml")
        release = {"status": "in-progress"}
        items = {"QA-123": [
            (manifest, release, {"repo": "pn-b2b-client", "branch": "feature/one"}),
            (manifest, release, {"repo": "qe_suit", "branch": "feature/two"}),
        ]}
        integrated = {"repository": repo.name, "branch": "develop", "commit": "one"}
        open_pr = {"repository": "qe_suit", "branch": "feature/other-epic", "commit": "three"}
        group = {"tests": [{"source": integrated, "sources": [integrated, open_pr]}]}
        integrated_only = {"tests": [{"source": integrated, "sources": [integrated]}]}
        source_versions = [("develop", "one", False), ("develop", "two", False),
                           ("feature/other-epic", "three", True)]
        with (
            patch("sys.argv", ["sync", "--qa-epic", "QA-123"]),
            patch.dict(os.environ, {key: "mock" for key in
                                    ("JIRA_CLOUD_ID", "JIRA_API_TOKEN", "XRAY_CLIENT_ID", "XRAY_CLIENT_SECRET")}),
            patch("sync.active_items", return_value=items),
            patch("sync.active_source_specs", return_value={
                "QA-123": [("", "feature/one"), ("qe_suit", "feature/two"), ("qe_suit", "feature/other-epic")],
            }),
            patch("sync.JiraClient") as jira,
            patch("sync.post", return_value="token"),
            patch("sync.pr_source", side_effect=source_versions * 2),
            patch("sync.collect_release", side_effect=[{"test_sets": [group]},
                                                       {"test_sets": [integrated_only]}]) as collect,
            patch("sync.synchronize") as publish,
        ):
            self.assertEqual(main(), 0)
            self.assertEqual(main(), 0)
        self.assertEqual(collect.call_count, 2)
        collect.assert_called_with(repo, "QA-123", source_specs={
            "QA-123": [("", "develop"), ("qe_suit", "develop"), ("qe_suit", "feature/other-epic")],
        }, commits={("", "develop"): "one", ("qe_suit", "develop"): "two",
                    ("qe_suit", "feature/other-epic"): "three"})
        self.assertEqual([call.args for call in publish.call_args_list], [
            (jira.return_value, ANY, group, "INTEROP", True),
            (jira.return_value, ANY, integrated_only, "INTEROP", False),
        ])

    def test_changed_snapshot_stops_before_authentication_or_writes(self):
        items = {"QA-123": [(Path("releases/send/1.yaml"), {"status": "in-progress"}, {})]}
        with (
            patch("sys.argv", ["sync", "--validated-snapshot", "preview"]),
            patch("sync.active_items", return_value=items),
            patch("sync.active_source_specs", return_value={"QA-123": [("", "feature/QA-123")]}),
            patch("sync.resolve_pr_revisions", return_value={("", "feature/QA-123"): ("develop", "new", False)}),
            patch("sync.revision_fingerprint", return_value="changed"),
            patch("sync.JiraClient") as jira,
            patch("sync.post") as post,
        ):
            with self.assertRaisesRegex(ValueError, "Source revisions changed"):
                main()
        jira.assert_not_called()
        post.assert_not_called()
