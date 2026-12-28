import tempfile
from pathlib import Path
import unittest

from epic_generator import apply, branch_target, preview, update_manifest
from create_branches import create_branches
from unittest.mock import Mock, patch


class PreviewTest(unittest.TestCase):
    def manifest_path(self, directory, product="interop"):
        folder = Path(directory) / product
        folder.mkdir()
        return folder / "release.yaml"

    def test_duplicate_field_stops_apply_before_jira_or_manifest_writes(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "releases").mkdir()
        manifest = self.manifest_path(root / "releases")
        original = ("release:\n  version: test\n  status: in-progress\n  work-items:\n"
                    "    - id: PIN-1\n      sequence: 1\n      sequence: 2\n"
                    "      repo: qe_suit\n      qa_epic:\n      branch:\n")
        manifest.write_text(original)
        from epic_generator import main
        script = root / "tools/generators/epic/epic_generator.py"
        with (patch("epic_generator.__file__", str(script)),
              patch("sys.argv", ["epic_generator", str(manifest), "--apply", "--branch-for-epic", ""]),
              patch("epic_generator.JiraClient") as jira,
              patch("argparse.ArgumentParser.error", side_effect=SystemExit) as error,
              self.assertRaises(SystemExit)):
            main()
        error.assert_called_once_with("Chiave YAML duplicata: sequence")
        jira.assert_not_called()
        with self.assertRaisesRegex(ValueError, "Chiave YAML duplicata: sequence"):
            update_manifest(manifest, [dict(work_item="PIN-1", sequence=2, qa_epic="QA-1")])
        self.assertEqual(manifest.read_text(), original)

    def test_duplicate_branch_stops_before_github_calls(self):
        manifest = self.manifest_path(self.enterContext(tempfile.TemporaryDirectory()))
        original = ("release:\n  version: test\n  status: in-progress\n  work-items:\n"
                    "    - id: PIN-1\n      sequence: 1\n      repo: qe_suit\n"
                    "      qa_epic: QA-1\n      branch: existing\n      branch:\n")
        manifest.write_text(original)
        github = Mock()
        result = dict(work_item="PIN-1", sequence=1, qa_epic="QA-1")
        with self.assertRaisesRegex(ValueError, "Chiave YAML duplicata: branch"):
            create_branches(manifest, [result], {"qe_suit": "token"}, github)
        github.assert_not_called()
        self.assertEqual(manifest.read_text(), original)

    def test_branchless_epic_preserves_traceability_and_never_touches_git(self):
        manifest = self.manifest_path(self.enterContext(tempfile.TemporaryDirectory()))
        text = ("release:\n  version: test\n  status: in-progress\n  work-items:\n"
                "    - id: PIN-1\n      sequence: 1\n      qa_epic: # pending\n"
                "      strategies: [NRT TA STANDARD, NRT TM AD-HOC]\n      priority: Medium\n")
        manifest.write_text(text)
        requests = preview(manifest)
        request, = requests
        self.assertNotIn("repo", request)
        self.assertNotIn("repos", request)
        self.assertEqual(request["label"], "release-test-PIN-1-1")
        client = Mock()
        client.call.side_effect = [
            {"issueLinkTypes": [{"name": "Test", "outward": "tests", "inward": "is tested by"}]},
            [{"id": "42", "name": "test"}], {"fields": {"summary": "Change"}},
            {"issues": []}, {"key": "QA-123"}, {}, {},
        ]
        results = apply(requests, client)
        link = client.call.call_args_list[5].args[2]
        self.assertEqual(link["outwardIssue"]["key"], "PIN-1")
        self.assertEqual(link["inwardIssue"]["key"], "QA-123")
        update_manifest(manifest, results)
        github = Mock()
        self.assertEqual(create_branches(manifest, results, {}, github), [])
        github.assert_not_called()
        self.assertEqual(manifest.read_text(), text.replace("qa_epic:", "qa_epic: QA-123"))
        self.assertEqual(preview(manifest), [])
        with self.assertRaisesRegex(ValueError, "add repo"):
            branch_target(manifest, "QA-123")

    def test_provision_only_selected_existing_epic_after_scope_change(self):
        manifest = self.manifest_path(self.enterContext(tempfile.TemporaryDirectory()))
        text = ("release:\n  version: test\n  status: in-progress\n  work-items:\n"
                "    - id: PIN-1\n      sequence: 1\n      qa_epic: QA-123\n"
                "      strategies: [NRT TA AD-HOC]\n      priority: Medium\n"
                "      repos: [pn-b2b-client, qe_suit]\n      branch:\n"
                "    - id: PIN-2\n      sequence: 1\n      qa_epic: QA-124\n      repo: qe_suit\n      branch:\n")
        manifest.write_text(text)
        self.assertEqual(preview(manifest), [])
        with self.assertRaisesRegex(ValueError, "exactly one"):
            branch_target(manifest, "QA-999")
        github = Mock(return_value={"object": {"sha": "abc"}})
        plan = branch_target(manifest, "QA-123")
        created = create_branches(manifest, plan, {"pn-b2b-client": "a", "qe_suit": "b"}, github)
        self.assertEqual([row["repo"] for row in created], ["pn-b2b-client", "qe_suit"])
        self.assertEqual(manifest.read_text(), text.replace("branch:", "branch: feature/QA-123", 1))
        self.assertEqual(branch_target(manifest, "QA-123"), [])
        self.assertEqual(preview(manifest), [])

    def test_mixed_release_provisions_only_requested_repositories(self):
        manifest = self.manifest_path(self.enterContext(tempfile.TemporaryDirectory()))
        manifest.write_text("release:\n  version: test\n  status: in-progress\n  work-items:\n" +
            "".join(f"    - id: PIN-{i}\n      sequence: 1\n      qa_epic:\n"
                    "      strategies: [NRT TA STANDARD]\n      priority: Medium\n" + config
                    for i, config in enumerate(("", "      repo: qe_suit\n      branch:\n",
                                                "      repos: [pn-b2b-client, qe_suit]\n      branch:\n"), 1)))
        results = [{"work_item": row["work_item"], "sequence": 1, "qa_epic": f"QA-{n}"}
                   for n, row in enumerate(preview(manifest), 1)]
        self.assertEqual(len(results), 3)
        update_manifest(manifest, results)
        github = Mock(return_value={"object": {"sha": "abc"}})
        branches = create_branches(manifest, results, {"pn-b2b-client": "a", "qe_suit": "b"}, github)
        self.assertEqual([(r["qa_epic"], r["repo"]) for r in branches],
                         [("QA-2", "qe_suit"), ("QA-3", "pn-b2b-client"), ("QA-3", "qe_suit")])
        self.assertEqual(manifest.read_text().count("branch: feature/"), 2)
        self.assertEqual(preview(manifest), [])

    def test_reject_incomplete_branchless_items_before_writes(self):
        manifest = self.manifest_path(self.enterContext(tempfile.TemporaryDirectory()))
        base = ("release:\n  version: test\n  status: in-progress\n  work-items:\n"
                "    - id: PIN-1\n      sequence: 1\n      qa_epic:\n"
                "      strategies: [NRT TA STANDARD]\n      priority: Medium\n")
        for extra in ("repo: null", "repo: qe_suit", "branch:", "branch: feature/foo", "repos: []"):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                manifest.write_text(base + "      " + extra + "\n")
                preview(manifest)
        for old, new in (("      qa_epic:\n", ""), ("Medium", "unknown"), ("NRT TA STANDARD", "bogus")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                manifest.write_text(base.replace(old, new))
                preview(manifest)

    def test_one_epic_for_two_repositories(self):
        manifest = self.manifest_path(self.enterContext(tempfile.TemporaryDirectory()))
        template = ("release:\n  version: 2.26.0\n  status: in-progress\n  work-items:\n"
                    "    - id: PIN-1\n      sequence: 1\n      qa_epic:\n      branch:\n      {}\n")
        manifest.write_text(template.format("repos: [pn-b2b-client, qe_suit]"))
        request, = preview(manifest)
        self.assertEqual(request["repos"], ["pn-b2b-client", "qe_suit"])
        self.assertEqual(request["label"], "release-2.26.0-PIN-1-1")
        for invalid in ("repos: []", "repos: qe_suit", "repos: [qe_suit]",
                        "repos: [qe_suit, qe_suit]", "repos: [qe_suit, other]",
                        "repo: pn-b2b-client\n      repos: [pn-b2b-client, qe_suit]"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                manifest.write_text(template.format(invalid))
                preview(manifest)

    def test_preview_skips_existing_epics_and_links_new_ones(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text(
                "release:\n  version: 2.26.0\n  status: in-progress\n  work-items:\n"
                "    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n      title: Service update\n      size: 2.5\n      qa_epic:\n      branch:\n"
                "    - id: PIN-2\n      repo: pn-b2b-client\n      sequence: 2\n      qa_epic: QA-123\n      branch:\n", encoding="utf-8")
            requests = preview(manifest)
        self.assertEqual(len(requests), 1)
        create, link, comment = requests[0]["calls"]
        self.assertEqual(create["body"]["fields"]["issuetype"]["id"], "17878")
        self.assertEqual(create["body"]["fields"]["summary"],
                         "QA validation for PIN-1 - Service update")
        self.assertEqual(create["body"]["fields"]["labels"],
                         ["release-2.26.0-PIN-1-1", "2.26.0"])
        self.assertEqual(create["body"]["fields"]["fixVersions"],
                         [{"id": "<QA_PROJECT_VERSION_ID>"}])
        self.assertEqual(create["body"]["fields"]["customfield_10648"], {"value": "INTEROP"})
        self.assertEqual(create["body"]["fields"]["timetracking"],
                         {"originalEstimate": "2.5d"})
        self.assertEqual(link["body"]["outwardIssue"]["key"], "PIN-1")
        self.assertEqual(link["body"]["type"]["name"], "tests")
        self.assertIn("2.26.0", comment["body"]["body"]["content"][0]["content"][0]["text"])

    def test_send_product_and_unknown_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory, "send")
            manifest.write_text("release:\n  version: test\n  status: in-progress\n"
                                "  work-items:\n    - id: PN-1\n      repo: pn-b2b-client\n      sequence: 1\n      qa_epic:\n      branch:\n", encoding="utf-8")
            self.assertEqual(preview(manifest)[0]["calls"][0]["body"]["fields"]
                             ["customfield_10648"], {"value": "SEND"})
            self.assertEqual(preview(manifest)[0]["calls"][0]["body"]["fields"]
                             ["labels"], ["release-test-PN-1-1", "test"])
            other = self.manifest_path(directory, "unknown")
            with self.assertRaisesRegex(ValueError, "releases/interop or releases/send"):
                preview(other)

    def test_invalid_item_prevents_all_requests(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text(
                "release:\n  version: 2.26.0\n  status: in-progress\n  work-items:\n"
                "    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n      qa_epic:\n      branch:\n"
                "    - sequence: 2\n      qa_epic:\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Work item 2"):
                preview(manifest)

    def test_blank_title_is_invalid(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text("release:\n  version: test\n  status: in-progress\n"
                                "  work-items:\n    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n"
                                "      title: '  '\n      qa_epic:\n      branch:\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "title must be a non-empty string"):
                preview(manifest)

    def test_repo_is_required(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text("release:\n  version: test\n  status: in-progress\n"
                                "  work-items:\n    - id: PN-1\n      sequence: 1\n",
                                encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "repo must be qe_suit or pn-b2b-client"):
                preview(manifest)

    def test_qa_epic_and_branch_lines_are_required_even_when_empty(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            base = ("release:\n  version: test\n  status: in-progress\n"
                    "  work-items:\n    - id: PIN-1\n      repo: qe_suit\n"
                    "      sequence: 1\n")
            for fields, missing in (("", "qa_epic"), ("      qa_epic:\n", "branch")):
                with self.subTest(missing=missing):
                    manifest.write_text(base + fields, encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, f"must include {missing}"):
                        preview(manifest)
            manifest.write_text(base + "      qa_epic:\n      branch:\n", encoding="utf-8")
            self.assertEqual(len(preview(manifest)), 1)

    def test_size_must_be_non_negative_days(self):
        for value in ("S", "-1", "true"):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as directory:
                manifest = self.manifest_path(directory)
                manifest.write_text("release:\n  version: test\n  status: in-progress\n"
                                    "  work-items:\n    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n"
                                    f"      size: {value}\n      qa_epic:\n      branch:\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "non-negative number of days"):
                    preview(manifest)

    def test_zero_size_is_accepted_without_jira_estimate(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text("release:\n  version: test\n  status: in-progress\n"
                                "  work-items:\n    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n"
                                "      size: 0\n      qa_epic:\n      branch:\n", encoding="utf-8")
            item = preview(manifest)[0]
            self.assertEqual(item['size'], 0)
            self.assertNotIn('timetracking', item['calls'][0]['body']['fields'])

    def test_sequence_required_and_pair_unique_before_preview(self):
        for items, message in [
            ("    - id: PIN-1\n      repo: pn-b2b-client\n      qa_epic:\n", "positive integer sequence"),
            ("    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: true\n      qa_epic:\n      branch:\n", "positive integer sequence"),
            ("    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n      qa_epic:\n      branch:\n"
             "    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n      qa_epic:\n      branch:\n", "Duplicate \\(id, sequence\\)"),
        ]:
            with self.subTest(items=items), tempfile.TemporaryDirectory() as directory:
                manifest = self.manifest_path(directory)
                manifest.write_text(
                    "release:\n  version: 2.26.0\n  status: in-progress\n  work-items:\n"
                    + items, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, message):
                    preview(manifest)

    def test_apply_uses_created_key_for_link_and_comment(self):
        class FakeClient:
            def __init__(self):
                self.calls = []

            def call(self, method, path, body=None):
                self.calls.append((method, path, body))
                if path.endswith("issueLinkType"):
                    return {"issueLinkTypes": [
                        {"name": "Test", "outward": "tests", "inward": "is tested by"}]}
                if path.endswith("/project/QA/versions"):
                    return [{"id": "20001", "name": "2.26.0"}]
                if method == "GET" and "?fields=summary" in path:
                    return {"fields": {"summary": "Service update"}}
                if method == "POST" and path.endswith("/issue"):
                    return {"key": "QA-123"}
                return {}

        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text(
                "release:\n  version: 2.26.0\n  status: in-progress\n  work-items:\n"
                "    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n      qa_epic:\n      branch:\n", encoding="utf-8")
            requests = preview(manifest)
        client = FakeClient()
        self.assertEqual(apply(requests, client),
                         [{"work_item": "PIN-1", "sequence": 1, "qa_epic": "QA-123",
                           "source": "created"}])
        self.assertEqual(client.calls[2][:2],
                         ("GET", "/rest/api/3/issue/PIN-1?fields=summary"))
        self.assertEqual(client.calls[3][2]["jql"],
                         'project = QA AND labels = "release-2.26.0-PIN-1-1"')
        self.assertEqual(client.calls[4][2]["fields"]["summary"],
                         "QA validation for PIN-1 - Service update")
        self.assertEqual(client.calls[4][2]["fields"]["fixVersions"], [{"id": "20001"}])
        self.assertEqual(client.calls[5][2]["outwardIssue"], {"key": "PIN-1"})
        self.assertEqual(client.calls[5][2]["inwardIssue"], {"key": "QA-123"})
        self.assertEqual(client.calls[5][2]["type"], {"name": "Test"})
        self.assertEqual(client.calls[6][1], "/rest/api/3/issue/QA-123/comment")

    def test_apply_prefers_manifest_title_without_reading_jira_summary(self):
        class FakeClient:
            def __init__(self):
                self.calls = []

            def call(self, method, path, body=None):
                self.calls.append((method, path, body))
                if path.endswith("issueLinkType"):
                    return {"issueLinkTypes": [
                        {"name": "Test", "outward": "tests", "inward": "is tested by"}]}
                if path.endswith("/project/QA/versions"):
                    return [{"id": "20001", "name": "test"}]
                if method == "POST" and path.endswith("/issue"):
                    return {"key": "QA-123"}
                return {}

        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text("release:\n  version: test\n  status: in-progress\n"
                                "  work-items:\n    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n"
                                "      title: Specific QA scope\n      qa_epic:\n      branch:\n", encoding="utf-8")
            requests = preview(manifest)
        client = FakeClient()
        apply(requests, client)
        self.assertEqual(client.calls[2][:2],
                         ("GET", "/rest/api/3/issue/PIN-1?fields=key"))
        self.assertEqual(client.calls[4][2]["fields"]["summary"],
                         "QA validation for PIN-1 - Specific QA scope")
        self.assertEqual(client.calls[4][2]["fields"]["fixVersions"], [{"id": "20001"}])

    def test_existing_label_reconciles_without_creation(self):
        class FakeClient:
            def __init__(self, issue_type_id):
                self.issue_type_id = issue_type_id
                self.calls = []

            def call(self, method, path, body=None):
                self.calls.append((method, path, body))
                if path.endswith("issueLinkType"):
                    return {"issueLinkTypes": [
                        {"name": "Test", "outward": "tests", "inward": "is tested by"}]}
                if path.endswith("/project/QA/versions"):
                    return [{"id": "20001", "name": "2.26.0"}]
                if method == "GET" and "?fields=summary" in path:
                    return {"fields": {"summary": "Service update"}}
                if path.endswith("search/jql"):
                    return {"issues": [{"key": "QA-123", "fields": {
                        "customfield_10648": {"value": "INTEROP"}}}]}
                if "?fields=project,issuetype,labels,issuelinks" in path:
                    return {"key": "QA-123", "fields": {
                        "project": {"key": "QA"}, "issuetype": {"id": self.issue_type_id},
                        "customfield_10648": {"value": "INTEROP"},
                        "labels": ["release-2.26.0-PIN-1-1"],
                        "issuelinks": [{"type": {"name": "Test"},
                                        "outwardIssue": {"key": "PIN-1"}}]}}
                if path.endswith("/comment?maxResults=100"):
                    return {"comments": []}
                return {}

        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text(
                "release:\n  version: 2.26.0\n  status: in-progress\n  work-items:\n"
                "    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n      qa_epic:\n      branch:\n", encoding="utf-8")
            requests = preview(manifest)
        for issue_type_id in ("17878", "11446"):
            with self.subTest(issue_type_id=issue_type_id):
                client = FakeClient(issue_type_id)
                self.assertEqual(apply(requests, client),
                                 [{"work_item": "PIN-1", "sequence": 1, "qa_epic": "QA-123",
                                   "source": "existing"}])
                self.assertFalse(any(path.endswith("/issue") and method == "POST"
                                     for method, path, _ in client.calls))
                self.assertTrue(any(path.endswith("/QA-123/comment") and method == "POST"
                                    for method, path, _ in client.calls))

    def test_same_label_from_another_product_is_not_reused(self):
        class FakeClient:
            def __init__(self):
                self.calls = []

            def call(self, method, path, body=None):
                self.calls.append((method, path, body))
                if path.endswith("issueLinkType"):
                    return {"issueLinkTypes": [{"name": "Test", "outward": "tests",
                                                "inward": "is tested by"}]}
                if path.endswith("/project/QA/versions"):
                    return [{"id": "1", "name": "2.26.0"}]
                if path.endswith("search/jql"):
                    return {"issues": [{"key": "QA-100", "fields": {
                        "customfield_10648": {"value": "INTEROP"}}}]}
                if method == "POST" and path.endswith("/issue"):
                    return {"key": "QA-200"}
                return {}

        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory, "send")
            manifest.write_text("release:\n  version: 2.26.0\n  status: in-progress\n"
                                "  work-items:\n    - id: PN-1\n      repo: qe_suit\n"
                                "      sequence: 1\n      title: Scope\n      qa_epic:\n"
                                "      branch:\n", encoding="utf-8")
            client = FakeClient()
            self.assertEqual(apply(preview(manifest), client)[0]["qa_epic"], "QA-200")
            self.assertTrue(any(method == "POST" and path.endswith("/issue")
                                for method, path, _ in client.calls))

    def test_pending_epic_rejects_populated_branch_before_jira(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text("release:\n  version: test\n  status: in-progress\n"
                                "  work-items:\n    - id: PN-1\n      repo: qe_suit\n"
                                "      sequence: 1\n      qa_epic:\n"
                                "      branch: feature/old\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "leave branch empty"):
                preview(manifest)

    def test_long_summary_stops_before_creating_any_issue(self):
        class FakeClient:
            def __init__(self):
                self.calls = []

            def call(self, method, path, body=None):
                self.calls.append((method, path))
                if path.endswith("issueLinkType"):
                    return {"issueLinkTypes": [{"name": "Test", "outward": "tests",
                                                "inward": "is tested by"}]}
                if path.endswith("/project/QA/versions"):
                    return [{"id": "1", "name": "test"}]
                return {}

        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text("release:\n  version: test\n  status: in-progress\n"
                                "  work-items:\n    - id: PIN-1\n      repo: qe_suit\n"
                                "      sequence: 1\n      title: Short\n      qa_epic:\n"
                                "      branch:\n    - id: PIN-2\n      repo: qe_suit\n"
                                "      sequence: 2\n      title: " + "X" * 255 + "\n"
                                "      qa_epic:\n      branch:\n", encoding="utf-8")
            client = FakeClient()
            with self.assertRaisesRegex(ValueError, "summary exceeds 255 characters for PIN-2"):
                apply(preview(manifest), client)
            self.assertFalse(any(path.endswith("/issue") for method, path in client.calls))

    def test_manifest_update_preserves_other_text(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text("# Release\nrelease:\n  version: test\n"
                                "  work-items:\n    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n"
                                "      qa_epic: # pending\n      branch: feature/foo\n"
                                "    - id: PIN-2\n      repo: pn-b2b-client\n      sequence: 1\n      branch: feature/bar\n",
                                encoding="utf-8")
            changed = update_manifest(manifest, [
                {"work_item": "PIN-1", "sequence": 1, "qa_epic": "QA-123"},
                {"work_item": "PIN-2", "sequence": 1, "qa_epic": "QA-124"}])
            self.assertTrue(changed)
            self.assertEqual(manifest.read_text(encoding="utf-8"),
                             "# Release\nrelease:\n  version: test\n"
                             "  work-items:\n    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n"
                             "      qa_epic: QA-123 # pending\n      branch: feature/foo\n"
                             "    - id: PIN-2\n      repo: pn-b2b-client\n      sequence: 1\n      qa_epic: QA-124\n"
                             "      branch: feature/bar\n")

    def test_branch_update_preserves_existing_epic_without_branch(self):
        from epic_generator import fill_manifest_field

        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            original = ("release:\n  work-items:\n"
                        "    - id: PIN-1\n      sequence: 1\n      qa_epic: QA-123\n"
                        "    - id: PIN-2\n      sequence: 1\n      qa_epic: QA-124\n")
            manifest.write_text(original, encoding="utf-8")
            self.assertTrue(fill_manifest_field(manifest, [
                {"work_item": "PIN-2", "sequence": 1, "branch": "feature/QA-124"}
            ], "branch"))
            self.assertEqual(manifest.read_text(encoding="utf-8"),
                             original.replace("      qa_epic: QA-124\n",
                                              "      branch: feature/QA-124\n"
                                              "      qa_epic: QA-124\n"))

    def test_manifest_update_accepts_uppercase_yaml_null(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text("release:\n  work-items:\n    - id: PIN-1\n"
                                "      sequence: 1\n      qa_epic: NULL\n"
                                "      branch: Null\n", encoding="utf-8")
            self.assertTrue(update_manifest(manifest, [{"work_item": "PIN-1",
                                                        "sequence": 1, "qa_epic": "QA-123"}]))
            self.assertIn("qa_epic: QA-123", manifest.read_text())
            from epic_generator import fill_manifest_field
            self.assertTrue(fill_manifest_field(manifest, [{"work_item": "PIN-1",
                                                            "sequence": 1,
                                                            "branch": "feature/QA-123"}], "branch"))

    def test_manifest_update_accepts_quoted_empty_fields(self):
        from epic_generator import fill_manifest_field

        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text("release:\n  work-items:\n    - id: PIN-1\n"
                                "      sequence: 1\n      qa_epic: \"\"\n"
                                "      branch: ''\n", encoding="utf-8")
            self.assertTrue(update_manifest(manifest, [{"work_item": "PIN-1",
                                                        "sequence": 1, "qa_epic": "QA-123"}]))
            self.assertTrue(fill_manifest_field(manifest, [{"work_item": "PIN-1",
                                                            "sequence": 1,
                                                            "branch": "feature/QA-123"}], "branch"))
            self.assertIn("qa_epic: QA-123", manifest.read_text())
            self.assertIn("branch: feature/QA-123", manifest.read_text())

    def test_reconciliation_rejects_wrong_link_direction(self):
        class FakeClient:
            def call(self, method, path, body=None):
                if path.endswith("issueLinkType"):
                    return {"issueLinkTypes": [{"name": "Test", "outward": "tests",
                                                "inward": "is tested by"}]}
                if path.endswith("/project/QA/versions"):
                    return [{"id": "20001", "name": "test"}]
                if path.endswith("search/jql"):
                    return {"issues": [{"key": "QA-123", "fields": {
                        "customfield_10648": {"value": "INTEROP"}}}]}
                if "?fields=project,issuetype,labels,issuelinks" in path:
                    return {"key": "QA-123", "fields": {
                        "project": {"key": "QA"}, "issuetype": {"id": "17878"},
                        "customfield_10648": {"value": "INTEROP"},
                        "labels": ["release-test-PIN-1-1"],
                        "issuelinks": [{"type": {"name": "Test"},
                                        "inwardIssue": {"key": "PIN-1"}}]}}
                return {}

        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text("release:\n  version: test\n  status: in-progress\n"
                                "  work-items:\n    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n"
                                "      title: Scope\n      qa_epic:\n      branch:\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "wrong way"):
                apply(preview(manifest), FakeClient())

    def test_manifest_update_rejects_populated_key(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            content = ("release:\n  work-items:\n    - id: PIN-1\n"
                       "      sequence: 1\n      qa_epic: QA-123\n")
            manifest.write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "already populated"):
                update_manifest(manifest, [{"work_item": "PIN-1", "sequence": 1,
                                            "qa_epic": "QA-124"}])
            self.assertEqual(manifest.read_text(encoding="utf-8"), content)

    def test_missing_fix_version_blocks_creation(self):
        class FakeClient:
            def __init__(self):
                self.calls = []

            def call(self, method, path, body=None):
                self.calls.append((method, path))
                if path.endswith("issueLinkType"):
                    return {"issueLinkTypes": [
                        {"name": "Test", "outward": "tests", "inward": "is tested by"}]}
                if path.endswith("/project/QA/versions"):
                    return [{"id": "20001", "name": "other"}]
                return {}

        with tempfile.TemporaryDirectory() as directory:
            manifest = self.manifest_path(directory)
            manifest.write_text("release:\n  version: 2.26.0\n  status: in-progress\n"
                                "  work-items:\n    - id: PIN-1\n      repo: pn-b2b-client\n      sequence: 1\n      qa_epic:\n      branch:\n",
                                encoding="utf-8")
            requests = preview(manifest)
        client = FakeClient()
        with self.assertRaisesRegex(ValueError, "Fix version '2.26.0' must already exist"):
            apply(requests, client)
        self.assertEqual(len(client.calls), 2)


if __name__ == "__main__":
    unittest.main()
