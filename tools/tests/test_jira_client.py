"""Offline checks for the Jira operations shared by release generators."""
import json
import unittest
from unittest.mock import Mock, patch
from urllib.error import URLError

from tools.integrations.jira import JiraClient


class JiraClientTest(unittest.TestCase):
    @patch("tools.integrations.jira.request.urlopen")
    def test_issue_read_and_update_use_same_cloud_and_credentials(self, open_url):
        read = Mock(return_value={"fields": {"summary": " Title "}})
        client = JiraClient("00000000-0000-0000-0000-000000000000", "mock", read=read)
        path = "/rest/api/3/issue/QA-1"
        self.assertEqual(client.get_issue("QA-1").summary, "Title")
        read.assert_called_once_with(client.base + path + "?fields=summary", "mock")

        open_url.return_value.__enter__.return_value.read.return_value = b""
        body = {"fields": {"summary": "Updated"}}
        self.assertEqual(client.call("PUT", path, body), {})
        req = open_url.call_args.args[0]
        open_url.assert_called_once_with(req, timeout=30)
        self.assertEqual(req.full_url, client.base + path)
        self.assertEqual(req.get_method(), "PUT")
        self.assertEqual(req.get_header("Authorization"), "Bearer mock")
        self.assertEqual(json.loads(req.data), body)

    @patch("tools.integrations.jira.request.urlopen", side_effect=URLError("timeout"))
    def test_create_is_not_retried_after_uncertain_result(self, open_url):
        client = JiraClient("00000000-0000-0000-0000-000000000000", "mock")
        with self.assertRaisesRegex(RuntimeError, "POST /rest/api/3/issue failed"):
            client.call("POST", "/rest/api/3/issue", {"fields": {}})
        open_url.assert_called_once()
