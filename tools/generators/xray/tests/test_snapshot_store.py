import json
import unittest
from unittest.mock import Mock, patch

from snapshot_store import (PROPERTY_LIMIT, SNAPSHOT, load_snapshot, property_path,
                            save_snapshot)
from sync import synchronize


class SnapshotStoreTests(unittest.TestCase):
    def setUp(self):
        self.properties = {}
        self.path = property_path("123")
        self.jira = Mock()
        self.jira.call.side_effect = self.request
        self.large = {str(10000000 + i): f"{i:032x}" for i in range(700)}

    def request(self, method, path, body=None):
        if method == "GET":
            return {"value": self.properties[path]}
        self.assertEqual(method, "PUT")
        self.assertLessEqual(len(json.dumps(body).encode("utf-8")), PROPERTY_LIMIT)
        self.properties[path] = body
        return {}

    def issue(self):
        return {"id": "123", "properties": {SNAPSHOT: self.properties[self.path]}}

    def test_large_snapshot_round_trip_and_shrink_to_legacy_format(self):
        self.assertGreater(len(json.dumps({"tests": self.large}).encode()), PROPERTY_LIMIT)
        save_snapshot(self.jira, "123", {}, self.large, None)
        self.assertEqual(self.jira.call.call_args.args[1], self.path)
        self.assertEqual(load_snapshot(self.jira, self.issue()), (self.large, "a"))
        changed = dict(self.large, extra="a" * 32)
        save_snapshot(self.jira, "123", self.large, changed, "a")
        self.assertEqual(load_snapshot(self.jira, self.issue()), (changed, "b"))
        self.jira.reset_mock()
        save_snapshot(self.jira, "123", changed, changed, "b")
        self.jira.call.assert_not_called()
        small = {"42": "abc"}
        save_snapshot(self.jira, "123", changed, small, "b")
        self.assertEqual(self.properties[self.path], {"tests": small})
        self.assertEqual(load_snapshot(self.jira, self.issue()), (small, None))

    def test_interrupted_write_keeps_previous_snapshot_readable(self):
        save_snapshot(self.jira, "123", {}, self.large, None)

        def fail_second_block(method, path, body):
            if path.endswith("-b-1"):
                raise RuntimeError("interrupted")
            return self.request(method, path, body)

        self.jira.call.side_effect = fail_second_block
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            save_snapshot(self.jira, "123", self.large, dict(self.large, extra="changed"), "a")
        self.jira.call.side_effect = self.request
        self.assertEqual(load_snapshot(self.jira, self.issue()), (self.large, "a"))

    def test_corruption_stops_sync_before_mutations(self):
        save_snapshot(self.jira, "123", {}, self.large, None)
        self.properties[self.path + "-a-0"] = {"data": "YWJj"}
        jira, xray = Mock(), Mock()
        jira.call.side_effect = [{"issues": [self.issue()]}, {"issues": []},
                                 self.request("GET", self.path + "-a-0"),
                                 self.request("GET", self.path + "-a-1")]
        with self.assertRaisesRegex(ValueError, "checksum"):
            synchronize(jira, xray, {"qa_epic": "QA-123", "tests": []}, "SEND", False)
        xray.assert_not_called()
        self.assertTrue(all(c.args[0] == "GET" or c.args[1].endswith("/search/jql")
                            for c in jira.call.call_args_list))

    def test_invalid_capacity_stops_before_creating_tests(self):
        jira, xray = Mock(), Mock()
        jira.call.return_value = {"issues": []}
        with patch("snapshot_store.BLOCK_BYTES", 25000), self.assertRaisesRegex(ValueError, "capacity"):
            synchronize(jira, xray, {"qa_epic": "QA-123", "tests": [{}]}, "SEND", False)
        xray.assert_not_called()
        self.assertTrue(all(c.args[1].endswith("/search/jql") for c in jira.call.call_args_list))

    def test_paginated_sync_retries_after_second_block_failure_without_rewriting_test(self):
        from io import BytesIO
        from sync import JiraClient, scenario_label

        ids = list(self.large)
        group = {"qa_epic": "QA-1", "summary": "Manual", "tests": [
            {"scenario_id": i, "summary": f"[{i}] Test", "steps": [
                {"action": "Check", "data": [], "expected_result": "Old"}]} for i in ids]}
        fields = {"status": {"id": "11742", "name": "Da completare"}, "customfield_10648": {"value": "SEND"}}
        fields["issuelinks"] = [{"type": {"name": "Relates"}, "outwardIssue": {"key": "QA-1"}}]
        issues = [{"id": i, "key": f"QA-{i}", "fields": {
            **fields, "summary": f"[{i}] Test", "labels": [scenario_label(i)]}} for i in ids]
        writes, mutations, reads = [], [], []
        results = dict.fromkeys(ids, "Old")
        fail_once = {self.path + "-b-1"}

        def transport(req, timeout):
            path = req.full_url.removeprefix(client.base)
            if path.endswith("/search/jql"):
                query = json.loads(req.data)
                if 'issuetype = "Test Set"' in query["jql"]:
                    self.assertEqual(query["properties"], [SNAPSHOT])
                    issue = self.issue() if self.path in self.properties else {"id": "123"}
                    issue.update(key="QA-123", fields={**fields, "summary": "Manual"})
                    response = {"issues": [issue]}
                else:
                    start = int(query.get("nextPageToken", 0))
                    end = start + query["maxResults"]
                    response = {"issues": issues[start:end]}
                    if end < len(ids):
                        response["nextPageToken"] = str(end)
            elif path.endswith("?fields=status"):
                response = {"fields": fields}
            elif req.get_method() == "PUT":
                self.assertTrue(path.startswith(self.path))
                self.assertLessEqual(len(req.data), PROPERTY_LIMIT)
                writes.append(len(req.data))
                if path in fail_once:
                    fail_once.remove(path)
                    raise RuntimeError("interrupted")
                self.properties[path] = json.loads(req.data)
                return BytesIO()
            else:
                response = self.request("GET", path)
            return BytesIO(json.dumps(response).encode())

        def xray(query, variables):
            if "getTestSet" in query:
                start = variables["start"]
                return {"getTestSet": {"tests": {"total": len(ids), "results": [
                    {"issueId": i} for i in ids[start:start + 100]]}}}
            key = variables["id"]
            if "getTest(" in query:
                reads.append(key)
                return {"getTest": {"testType": {"name": "Manual"}, "steps": [
                    {"id": key, "action": "Check", "data": "", "result": results[key]}]}}
            self.assertIn("updateTestStep", query)
            mutations.append(key)
            results[key] = variables["step"]["result"]
            return {"updateTestStep": {"warnings": []}}

        client = JiraClient("0" * 36, "mock")
        with patch("integrations.jira.request.urlopen", side_effect=transport):
            synchronize(client, xray, group, "SEND", False)
            self.assertEqual(len(reads), 700)
            self.assertEqual(self.properties[self.path]["blocks"], 2)
            reads.clear()
            group["tests"][-1]["steps"][0]["expected_result"] = "New"
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                synchronize(client, xray, group, "SEND", False)
            self.assertEqual(self.properties[self.path]["slot"], "a")
            synchronize(client, xray, group, "SEND", False)
            self.assertEqual(self.properties[self.path]["slot"], "b")
            self.assertEqual(reads, [ids[-1], ids[-1]])
            self.assertEqual(mutations, [ids[-1]])
            writes.clear()
            reads.clear()
            synchronize(client, xray, group, "SEND", False)
            self.assertEqual((writes, reads, mutations), ([], [], [ids[-1]]))
