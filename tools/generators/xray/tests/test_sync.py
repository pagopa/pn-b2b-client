from hashlib import sha256
import os
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import ANY, Mock, patch

from sync import integrated_at, OWNER_LABEL, SNAPSHOT, main, scenario_label, source_digest, synchronize, live_status, is_todo


EPIC_LINKS = [{"type": {"name": "Relates"}, "inwardIssue": {"key": "QA-123"}}]


def jira_status(name):
    ids = {"To Do": "11742", "In Progress": "11743", "Done": "11744",
           "Rejected": "11842", "Template": "11808"}
    return {"id": ids[name], "name": name}


class SynchronizationTests(unittest.TestCase):
    def setUp(self):
        self.status = self.enterContext(patch("sync.live_status", side_effect=lambda jira, issue:
            jira_status(issue["fields"]["status"]["name"])))
        directory = self.enterContext(TemporaryDirectory())
        self.summary = Path(directory) / "summary.md"
        self.enterContext(patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(self.summary)}))

    def test_duplicate_epic_rejected_before_authentication_or_writes(self):
        from pst_generator.collection import CollectionError
        root = Path(self.enterContext(TemporaryDirectory()))
        folder = root / "releases/send"
        folder.mkdir(parents=True)
        (folder / "test.yaml").write_text(
            "release:\n  status: in-progress\n  work-items:\n"
            "    - qa_epic: QA-1\n      qa_epic: QA-2\n")
        with (patch("sys.argv", ["sync", "--repo", str(root)]),
              patch("sync.JiraClient") as jira, patch("sync.post") as post,
              patch("sync.synchronize") as publish):
            with self.assertRaisesRegex(CollectionError, "test.yaml: Chiave YAML duplicata: qa_epic"):
                main()
            jira.assert_not_called()
            post.assert_not_called()
            publish.assert_not_called()

    def test_branchless_release_skips_authentication_and_writes_even_when_targeted(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        folder = root / "releases/send"
        folder.mkdir(parents=True)
        (folder / "test.yaml").write_text(
            "release:\n  status: in-progress\n  work-items:\n    - id: PN-1\n      sequence: 1\n"
            "      qa_epic: QA-123\n      strategies: [NRT TM AD-HOC]\n      priority: Medium\n")
        for args in ([], ["--qa-epic", "QA-123"]):
            with (patch("sys.argv", ["sync", "--repo", str(root), *args]),
                  patch("sync.JiraClient") as jira, patch("sync.post") as post,
                  patch("sync.synchronize") as publish):
                self.assertEqual(main(), 0)
                jira.assert_not_called()
                post.assert_not_called()
                publish.assert_not_called()

    def test_merge_must_be_present_in_pinned_develop(self):
        with patch("sync.find_pull") as pull, patch("sync.subprocess.run") as git:
            pull.return_value = None
            self.assertFalse(integrated_at(Path.cwd(), "", "feature/QA-123", "b" * 40))
            git.assert_not_called()
            pull.return_value = {"merge_commit_sha": "a" * 40}
            for code in (1, 0):
                git.return_value.returncode = code
                self.assertEqual(integrated_at(Path.cwd(), "", "feature/QA-123", "b" * 40), code == 0)
                self.assertEqual(git.call_args.args[0][-2:], ["a" * 40, "b" * 40])

    def test_multi_repo_requires_both_merges_before_promoting_set(self):
        branch = "feature/QA-123"
        items = {"QA-123": [(Path("releases/send/1.yaml"), {"status": "in-progress"},
                             {"repos": ["pn-b2b-client", "qe_suit"], "branch": branch})]}
        with (
            patch("sys.argv", ["sync"]),
            patch.dict(os.environ, {k: "mock" for k in
                       ("JIRA_CLOUD_ID", "JIRA_API_TOKEN", "XRAY_CLIENT_ID", "XRAY_CLIENT_SECRET")}),
            patch("sync.active_items", return_value=items),
            patch("sync.active_source_specs", return_value={"QA-123": [("", branch), ("qe_suit", branch)]}),
            patch("sync.JiraClient"), patch("sync.post", return_value="token"),
            patch("sync.pr_source") as source, patch("sync.integrated_at") as merged,
            patch("sync.collect_release", return_value={"test_sets": [{"tests": []}]}),
            patch("sync.synchronize") as publish,
        ):
            for second_open, second_merged, draft in [(True, False, True), (False, False, True),
                                                       (False, True, False)]:
                source.side_effect = [("develop", "one", False),
                                      (branch if second_open else "develop", "two", second_open)]
                merged.side_effect = [True, second_merged]
                self.assertEqual(main(), 0)
                self.assertIs(publish.call_args.args[-1], draft)

    def test_live_status_requires_explicit_todo(self):
        jira = Mock()
        jira.call.return_value = {"fields": {}}
        self.assertFalse(is_todo(live_status(jira, {"key": "QA-9"})))
        jira.call.assert_called_once_with("GET", "/rest/api/3/issue/QA-9?fields=status")
        for name in ("To Do", "ToDo", " TODO ", "Da completare"):
            jira.call.return_value = {"fields": {"status": {"id": "11742", "name": name}}}
            self.assertTrue(is_todo(live_status(jira, {"key": "QA-9"})))
        for status in ({"name": "To Do"}, {"name": "To Do", "id": "11808"},
                       {"id": "99999"}, None, "To Do"):
            jira.call.return_value = {"fields": {"status": status}}
            self.assertFalse(is_todo(live_status(jira, {"key": "QA-9"})))

    def test_empty_epic_without_test_set_skips_test_search_and_xray(self):
        jira, xray = Mock(), Mock()
        jira.call.return_value = {"issues": []}
        synchronize(jira, xray, {"qa_epic": "QA-123", "tests": []}, "SEND", False)
        jira.call.assert_called_once()
        self.assertIn('issuetype = "Test Set"', jira.call.call_args.args[2]["jql"])
        xray.assert_not_called()

    def removal(self, status="To Do", transitions=(), retained=()):
        group = {"qa_epic": "QA-123", "summary": "Test manuali QA-123",
                 "tests": [], "non_manual_ids": retained}
        test_set = {"id": "1", "key": "QA-101", "fields": {
            "issuelinks": EPIC_LINKS, "status": {"name": "To Do"}, "summary": group["summary"], "customfield_10648": {"value": "SEND"}}}
        test = {"id": "2", "key": "QA-102", "fields": {
            "summary": "[OLD] Original", "issuelinks": EPIC_LINKS, "status": {"name": status}, "labels": [OWNER_LABEL, scenario_label("OLD")]}}
        jira = Mock()
        jira.call.side_effect = [{"issues": [test_set]}, {"issues": [test]},
                                 {"transitions": transitions}, {}]
        xray = Mock(side_effect=[{"getTestSet": {"tests": {"total": 2, "results": [
            {"issueId": "2"}, {"issueId": "3"}]}}}, {}])
        return jira, xray, group

    def test_existing_set_snapshot_uses_live_id_even_with_localized_name(self):
        self.status.side_effect = live_status
        for status_id in ("11742", "11808"):
            with self.subTest(status_id=status_id):
                jira, xray, group = self.removal()
                test = {"scenario_id": "OLD", "summary": "[OLD] Original", "steps": []}
                group["tests"] = [test]
                sets, tests, *_ = jira.call.side_effect
                tests["issues"][0]["fields"]["customfield_10648"] = {"value": "SEND"}
                live = {"fields": {"status": {"id": status_id, "name": "Da completare"}}}
                jira.call.side_effect = [sets, tests, live, {}]
                xray.side_effect = [next(xray.side_effect),
                                    {"getTest": {"testType": {"name": "Manual"}, "steps": []}}]
                if status_id == "11742":
                    synchronize(jira, xray, group, "SEND", False)
                    method, path, body = jira.call.call_args.args
                    self.assertEqual((method, path), ("PUT", f"/rest/api/3/issue/1/properties/{SNAPSHOT}"))
                    self.assertEqual(body["tests"], {"2": source_digest(test, "SEND")})
                else:
                    with self.assertRaisesRegex(ValueError, "blocked"):
                        synchronize(jira, xray, group, "SEND", False)
                    self.assertEqual(jira.call.call_count, 3)
                    self.assertIn("SAVE SNAPSHOT | Jira: Test Set Da completare (ID: 11808)",
                                  self.summary.read_text())
                self.assertEqual(jira.call.call_args_list[2].args, ("GET", "/rest/api/3/issue/QA-101?fields=status"))
                self.assertFalse(any("mutation" in c.args[0] for c in xray.call_args_list))

    def test_backfill_locked_unchanged_issues_and_retry(self):
        jira, xray, group = self.removal("Done")
        test = {"scenario_id": "OLD", "summary": "[OLD] Original", "steps": []}
        group["tests"] = [test]
        sets, tests, *_ = jira.call.side_effect
        test_set = sets["issues"][0]
        test_set["properties"] = {SNAPSHOT: {"tests": {"2": source_digest(test, "SEND")}}}
        test_set["fields"]["status"]["name"] = "Done"
        test_set["fields"]["issuelinks"] = []
        links = [{"type": {"name": "Tests"}, "outwardIssue": {"key": "PN-1"}},
                 {"type": {"name": "Relates"}, "inwardIssue": {"key": "QA-99"}}]
        tests["issues"][0]["fields"]["issuelinks"] = links
        members = next(xray.side_effect)
        xray.side_effect = [members, members]
        jira.call.side_effect = [sets, tests, {}, {}, sets, tests]
        synchronize(jira, xray, group, "SEND", False)
        for request in jira.call.call_args_list[:2]:
            self.assertIn("issuelinks", request.args[2]["fields"])
        self.assertEqual([c.args for c in jira.call.call_args_list[2:]], [
            ("POST", "/rest/api/3/issueLink", {"type": {"name": "Relates"},
             "inwardIssue": {"id": issue_id}, "outwardIssue": {"key": "QA-123"}})
            for issue_id in ("1", "2")])
        test_set["fields"]["issuelinks"] = EPIC_LINKS
        links.append({"type": {"name": "Relates"}, "outwardIssue": {"key": "QA-123"}})
        synchronize(jira, xray, group, "SEND", False)
        self.assertEqual(jira.call.call_count, 6)
        self.assertTrue(all("getTestSet" in c.args[0] for c in xray.call_args_list))
        self.status.assert_not_called()

    def test_new_test_and_set_link_by_jira_id(self):
        jira = Mock()
        jira.call.side_effect = [{"issues": []}, {"issues": []}, {}, {}, {}]
        xray = Mock(side_effect=[{"createTest": {"test": {"issueId": "2"}, "warnings": []}},
                                {"createTestSet": {"testSet": {"issueId": "1"}, "warnings": []}}])
        self.status.side_effect = None
        self.status.return_value = {"id": "11742", "name": "Da completare"}
        group = {"qa_epic": "QA-123", "summary": "Manual", "tests": [
            {"scenario_id": "NEW", "summary": "New", "steps": []}]}
        synchronize(jira, xray, group, "SEND", False)
        self.assertEqual([c.args[2]["inwardIssue"]["id"] for c in jira.call.call_args_list
                          if c.args[1] == "/rest/api/3/issueLink"], ["2", "1"])

    def test_deletion_rejects_by_destination_and_detaches_only_generated_members(self):
        jira, xray, group = self.removal(transitions=[
            {"id": "4", "name": "Rejected", "to": {"id": "11744", "name": "Rejected"}},
            {"id": "7", "name": "Discard", "to": {"id": "11842", "name": "Rifiutato"}}])
        synchronize(jira, xray, group, "SEND", False)
        path = "/rest/api/3/issue/QA-102/transitions"
        self.assertEqual([c.args for c in jira.call.call_args_list[2:]],
                         [("GET", path), ("POST", path, {"transition": {"id": "7"}})])
        self.assertIn("removeTestsFromTestSet", xray.call_args.args[0])
        self.assertEqual(xray.call_args.args[1], {"id": "1", "ids": ["2"]})

    def test_ambiguous_missing_tag_prevents_writes_before_deletion(self):
        jira, xray, group = self.removal()
        group["unassigned"] = ["[OLD] No owner"]
        with self.assertRaisesRegex(ValueError, "Rimozione sospesa"):
            synchronize(jira, xray, group, "SEND", False)
        self.assertEqual(jira.call.call_count, 2)
        self.assertEqual(xray.call_count, 1)
        self.assertIn("getTestSet", xray.call_args.args[0])

    def test_tag_removal_detaches_without_transition(self):
        jira, xray, group = self.removal(retained=["OLD"])
        synchronize(jira, xray, group, "SEND", False)
        self.assertEqual(jira.call.call_count, 2)
        self.assertIn("removeTestsFromTestSet", xray.call_args.args[0])

    def test_protected_test_cannot_be_rejected_or_detached(self):
        for status in ("Rejected", "In Progress", "Done", "Template"):
            for retained in ([], ["OLD"]):
                jira, xray, group = self.removal(status, retained=retained)
                with self.assertRaisesRegex(ValueError, "blocked"):
                    synchronize(jira, xray, group, "SEND", False)
                self.assertEqual(jira.call.call_count, 2)
                xray.assert_called_once()
                self.assertIn(f"Test {status}", self.summary.read_text())
                self.assertIn("Scenario OLD", self.summary.read_text())

    def test_failed_live_status_lookup_blocks_removal(self):
        jira, xray, group = self.removal()
        self.status.side_effect = [jira_status("To Do"), RuntimeError("unavailable")]
        with self.assertRaisesRegex(ValueError, "blocked"):
            synchronize(jira, xray, group, "SEND", False)
        self.assertIn("UNKNOWN", self.summary.read_text())
        xray.assert_called_once()
        self.assertEqual(jira.call.call_count, 2)

    def test_locked_set_blocks_creation_removal_and_title_changes(self):
        jira, xray, group = self.removal()
        self.status.side_effect = lambda jira, issue: jira_status("Done" if issue["id"] == "1" else "To Do")
        group["tests"] = [{"scenario_id": "NEW", "summary": "New", "steps": []}]
        with self.assertRaisesRegex(ValueError, "3 Xray operation"):
            synchronize(jira, xray, group, "SEND", True)
        self.assertEqual(jira.call.call_count, 2)
        xray.assert_called_once()
        for message in ("CREATE", "UPDATE SET", "REJECT AND DETACH", "Test Set Done"):
            self.assertIn(message, self.summary.read_text())

    def test_combined_update_checks_fields_before_mutating_steps(self):
        for status in (jira_status("In Progress"), RuntimeError("Jira unavailable")):
            with self.subTest(status=status):
                jira, xray, group = self.removal()
                group["tests"] = [{"scenario_id": "OLD", "summary": "[OLD] Revised",
                                   "steps": [{"action": "New", "data": [], "expected_result": "OK"}]}]
                responses = list(jira.call.side_effect)
                responses[0]["issues"][0]["properties"] = {SNAPSHOT: {"tests": {"2": "previous"}}}
                jira.call.side_effect = responses
                xray.side_effect = [next(xray.side_effect),
                                    {"getTest": {"testType": {"name": "Manual"}, "steps": [
                                        {"id": "step-2", "action": "Old", "data": "", "result": "OK"}]}},
                                    {"updateTestStep": {"warnings": []}}]
                self.status.side_effect = [jira_status("To Do")] * 3 + [status]
                with self.assertRaisesRegex(ValueError, "1 Xray operation"):
                    synchronize(jira, xray, group, "SEND", False)
                self.assertEqual(jira.call.call_count, 2)  # Only the two JQL searches.
                self.assertFalse(any("mutation" in c.args[0] for c in xray.call_args_list))
                self.assertIn("UPDATE FIELDS", self.summary.read_text())

    def test_blocked_member_keeps_fingerprint_and_next_member_updates(self):
        group = {"qa_epic": "QA-123", "summary": "Manual", "tests": [
            {"scenario_id": sid, "summary": f"[{sid}] New", "steps": []} for sid in ("A", "B")]}
        base = {"issuelinks": EPIC_LINKS, "status": {"name": "To Do"}, "customfield_10648": {"value": "SEND"}}
        test_set = {"id": "10", "key": "QA-10", "fields": {**base, "summary": "Manual"},
                    "properties": {SNAPSHOT: {"tests": {"A": "oldA", "B": "oldB"}}}}
        issues = [{"id": sid, "key": f"QA-{idx}", "fields": {**base, "summary": f"[DRAFT] [{sid}] Old",
                   "labels": [OWNER_LABEL, scenario_label(sid)]}} for idx, sid in enumerate("AB", 1)]
        self.status.side_effect = lambda jira, issue: jira_status("In Progress" if issue["id"] == "A" else "To Do")
        jira = Mock()
        jira.call.side_effect = [{"issues": [test_set]}, {"issues": issues}, {}, {}]
        read = {"getTest": {"testType": {"name": "Manual"}, "steps": []}}
        xray = Mock(side_effect=[{"getTestSet": {"tests": {"total": 2, "results": [
            {"issueId": "A"}, {"issueId": "B"}]}}}, read, read])
        with self.assertRaisesRegex(ValueError, "1 Xray operation"):
            synchronize(jira, xray, group, "SEND", False)
        writes = [c.args for c in jira.call.call_args_list[2:]]
        self.assertEqual([w[1] for w in writes], ["/rest/api/3/issue/QA-2",
                                                  f"/rest/api/3/issue/10/properties/{SNAPSHOT}"])
        self.assertEqual(writes[-1][2]["tests"], {"A": "oldA", "B": source_digest(group["tests"][1], "SEND")})
        self.assertTrue(all("mutation" not in c.args[0] for c in xray.call_args_list))
        self.assertIn("Test QA-1 | Scenario A | UPDATE", self.summary.read_text())

    def test_unavailable_or_ambiguous_transition_keeps_membership(self):
        for count in (0, 2):
            jira, xray, group = self.removal(transitions=[{"to": jira_status("Rejected")}] * count)
            with self.assertRaisesRegex(ValueError, "QA-102.*Rejected"):
                synchronize(jira, xray, group, "SEND", False)
            self.assertEqual(jira.call.call_count, 3)
            xray.assert_called_once()

    def test_rejected_name_without_destination_id_does_not_authorize_transition(self):
        jira, xray, group = self.removal(transitions=[{"id": "7", "to": {"name": "Rejected"}}])
        with self.assertRaisesRegex(ValueError, "Rejected, found 0"):
            synchronize(jira, xray, group, "SEND", False)
        self.assertEqual(jira.call.call_count, 3)
        xray.assert_called_once()

    def test_failed_jira_transition_keeps_membership_and_snapshot(self):
        jira, xray, group = self.removal(transitions=[{"id": "7", "to": jira_status("Rejected")}])
        jira.call.side_effect = [*list(jira.call.side_effect)[:3], RuntimeError("Jira unavailable")]
        with self.assertRaisesRegex(RuntimeError, "Jira unavailable"):
            synchronize(jira, xray, group, "SEND", False)
        xray.assert_called_once()
        self.assertEqual(jira.call.call_count, 4)

    def test_restored_scenario_requires_reopening_rejected_test(self):
        jira, xray, group = self.removal("Rejected")
        group["tests"] = [{"scenario_id": "OLD", "summary": "Restored", "steps": []}]
        xray.side_effect = [next(xray.side_effect), {"getTest": {"testType": {"name": "Manual"}, "steps": []}}]
        with self.assertRaisesRegex(ValueError, "blocked"):
            synchronize(jira, xray, group, "SEND", False)
        self.assertIn("Rejected", self.summary.read_text())

    def test_merge_removes_draft_from_existing_issues_without_rewriting_steps(self):
        identity = "qe-xray-scenario-" + sha256(b"MANUAL_1").hexdigest()
        test_set = {"id": "1", "key": "QA-101", "fields": {
            "issuelinks": EPIC_LINKS, "status": {"name": "To Do"}, "summary": "[DRAFT] Test manuali QA-123", "labels": ["QA-123"],
            "customfield_10648": {"value": "SEND"},
        }}
        test = {"id": "2", "key": "QA-102", "fields": {
            "summary": "[DRAFT] [MANUAL_1] Manual test", "issuelinks": EPIC_LINKS, "status": {"name": "To Do"},
            "labels": ["QA-123", OWNER_LABEL, identity],
            "customfield_10648": {"value": "SEND"},
        }}
        group = {"qa_epic": "QA-123", "summary": "Test manuali QA-123", "tests": [{
            "scenario_id": "MANUAL_1", "summary": "[MANUAL_1] Manual test",
            "steps": [{"action": "Act", "data": [], "expected_result": "Result"}],
        }]}
        jira = Mock()
        jira.call.side_effect = [{"issues": [test_set]}, {"issues": [test]}, {}, {}, {}]
        xray = Mock(side_effect=[
            {"getTestSet": {"tests": {"total": 1, "results": [{"issueId": "2"}]}}},
            {"getTest": {"testType": {"name": "Manual"}, "steps": [
                {"id": "step", "action": "Act", "data": None, "result": "Result"},
            ]}},
        ])

        synchronize(jira, xray, group, "SEND", draft=False)

        self.assertEqual(xray.call_count, 2)
        self.assertEqual([call.args for call in jira.call.call_args_list[2:4]], [
            ("PUT", "/rest/api/3/issue/QA-102", {"fields": {"summary": "[MANUAL_1] Manual test"}}),
            ("PUT", "/rest/api/3/issue/QA-101", {"fields": {"summary": "Test manuali QA-123"}}),
        ])

    def test_only_changed_test_is_written_on_pr_retry_and_merge(self):
        for bootstrap in (False, True):
            with self.subTest(bootstrap=bootstrap):
                tests = [{"scenario_id": sid, "summary": f"[{sid}] Title", "draft": False,
                          "steps": [{"action": "Act", "data": [], "expected_result": "Old"}]}
                         for sid in ("A", "B", "C")]
                group = {"qa_epic": "QA-123", "summary": "Manual", "tests": tests}
                issues = [{"id": t["scenario_id"], "key": f"QA-{idx}", "fields": {
                    "summary": t["summary"], "issuelinks": EPIC_LINKS, "status": {"name": "To Do"},
                    "labels": [OWNER_LABEL, scenario_label(t["scenario_id"])],
                    "customfield_10648": {"value": "SEND"}}} for idx, t in enumerate(tests, 1)]
                test_set = {"id": "10", "key": "QA-10", "fields": {
                    "issuelinks": EPIC_LINKS, "status": {"name": "To Do"}, "summary": "Manual", "customfield_10648": {"value": "SEND"}}, "properties": {}}
                if not bootstrap:
                    test_set["properties"][SNAPSHOT] = {"tests": {
                        t["scenario_id"]: source_digest(t, "SEND") for t in tests}}
                # A local edit to A must survive B's change.
                issues[0]["fields"]["summary"] = "Custom title"
                tests[1]["steps"][0]["expected_result"] = "New"
                step = {"id": "step-B", "action": "Act", "data": "", "result": "Old"}
                for phase in ("open", "retry", "merge"):
                    tests[1]["draft"] = phase != "merge"
                    jira = Mock()
                    jira.call.side_effect = [{"issues": [test_set]}, {"issues": issues}, {}, {}, {}]
                    responses = [{"getTestSet": {"tests": {"total": 3, "results": [
                        {"issueId": i["id"]} for i in issues]}}}]
                    if phase != "retry":
                        responses.append({"getTest": {"testType": {"name": "Manual"}, "steps": [deepcopy(step)]}})
                    if phase == "open":
                        responses.append({"updateTestStep": {"warnings": []}})
                    xray = Mock(side_effect=responses)
                    synchronize(jira, xray, group, "SEND", phase != "merge")
                    writes = [c.args for c in jira.call.call_args_list[2:]]
                    if phase == "retry":
                        self.assertEqual(writes, [])
                        xray.assert_called_once()
                        continue
                    self.assertEqual([path for _, path, _ in writes], [
                        "/rest/api/3/issue/QA-2", "/rest/api/3/issue/QA-10",
                        f"/rest/api/3/issue/10/properties/{SNAPSHOT}"])
                    self.assertEqual(xray.call_args_list[1].args[1], {"id": "B"})
                    self.assertEqual(xray.call_count, 3 if phase == "open" else 2)
                    if phase == "open":
                        self.assertIn("updateTestStep", xray.call_args.args[0])
                        self.assertEqual(xray.call_args.args[1]["id"], "step-B")
                        step["result"] = "New"
                    issues[1]["fields"].update(writes[0][2]["fields"])
                    test_set["fields"].update(writes[1][2]["fields"])
                    test_set["properties"][SNAPSHOT] = writes[2][2]

    def test_ambiguous_test_identity_blocks_all_writes(self):
        jira, xray, group = self.removal()
        jira.call.side_effect = [{"issues": [{"id": "1"}]}, {"issues": [
            {"key": "QA-102", "fields": {"labels": [scenario_label("A"), scenario_label("B")]}}]}]
        with self.assertRaisesRegex(ValueError, "expected one scenario label"):
            synchronize(jira, xray, group, "SEND", False)
        xray.assert_not_called()
        self.assertEqual(jira.call.call_count, 2)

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

    def test_automatic_sync_uses_allowlist_and_continues_after_known_block(self):
        from sync import SyncBlocked
        output = self.summary.parent / "outputs"
        items = {epic: [(Path("releases/send/1.yaml"), {"status": "in-progress"},
                         {"repo": "pn-b2b-client", "branch": "feature/test"})]
                 for epic in ("QA-1", "QA-2", "QA-3")}
        env = dict.fromkeys(("JIRA_CLOUD_ID", "JIRA_API_TOKEN", "XRAY_CLIENT_ID", "XRAY_CLIENT_SECRET"), "mock")
        with (
            patch("sys.argv", ["sync", "--validated-snapshot", "pinned"]),
            patch.dict(os.environ, env, VALIDATED_EPICS="QA-1,QA-3", GITHUB_OUTPUT=str(output)),
            patch("sync.active_items", return_value=items),
            patch("sync.active_source_specs", return_value=dict.fromkeys(items, [("", "feature/test")])),
            patch("sync.resolve_pr_revisions", return_value={("", "feature/test"): ("develop", "one", False)}),
            patch("sync.revision_fingerprint", return_value="pinned"),
            patch("sync.JiraClient"), patch("sync.post", return_value="token"),
            patch("sync.collect_release", return_value={"test_sets": [{"tests": []}]}) as collect,
            patch("issues.warn") as warning,
            patch("sync.synchronize", side_effect=[SyncBlocked("Test Done"), None]),
        ):
            self.assertEqual(main(), 0)
            warning.assert_called_once_with("QA-1 · Xray · Test Done")
            self.assertEqual([call.args[1] for call in collect.call_args_list], ["QA-1", "QA-3"])
            self.assertEqual(output.read_text(), 'blocked={"QA-1": "Test Done"}\n')
            for invalid in ("", "QA-999"):
                with patch.dict(os.environ, VALIDATED_EPICS=invalid):
                    with self.assertRaisesRegex(ValueError, "validated Epics"):
                        main()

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
