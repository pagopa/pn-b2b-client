import os
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from jira_status import read_statuses


class JiraStatusTest(unittest.TestCase):
    @patch.dict(os.environ, {'JIRA_CLOUD_ID': '11111111-1111-1111-1111-111111111111', 'JIRA_API_TOKEN': 'test-token'})
    @patch('jira_status.requests.get')
    def test_reads_category_and_deduplicates(self, get):
        get.return_value = Mock(status_code=200)
        get.return_value.json.return_value = {'fields': {'status': {'name': 'Closed', 'statusCategory': {'key': 'done'}}}}
        result = read_statuses(['QA-123', 'QA-123', 'invalid'])
        self.assertEqual(result, {'QA-123': {'name': 'Closed', 'category': 'done'}})
        get.assert_called_once()
        self.assertFalse(get.call_args.kwargs['allow_redirects'])

    @patch.dict(os.environ, {'JIRA_CLOUD_ID': '11111111-1111-1111-1111-111111111111', 'JIRA_API_TOKEN': 'test-token'})
    @patch('jira_status.requests.get')
    def test_failed_or_malformed_response_is_unavailable(self, get):
        for response in (Mock(status_code=403), Mock(status_code=200)):
            response.json.return_value = {'fields': {'status': None}}
            get.return_value = response
            self.assertEqual(read_statuses(['QA-123']), {'QA-123': None})

    @patch.dict(os.environ, {}, clear=True)
    @patch('jira_status.requests.get')
    def test_missing_credentials_do_not_call_jira(self, get):
        self.assertEqual(read_statuses(['QA-123']), {'QA-123': None})
        get.assert_not_called()
