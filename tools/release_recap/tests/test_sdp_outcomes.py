"""SDP outcomes through to Slack, offline."""
from datetime import datetime, timedelta
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from recap import Recap
from sdp_outcomes import latest_failures
from sdp_diagnostics import ROME
from slack_payload import release_threads, payload


class OutcomesTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime.now(ROME).replace(hour=17, minute=7)
        self.file = 'releases/send/GA27Q1.A.yaml'
        self.failure = dict(file=self.file, failed=True, source='Jira', key='QA-20234',
                            http=404, time=self.now.isoformat())
        self.records = {123: [self.failure]}

    def fake_gh(self, *args):
        if args[1] == 'api':
            return json.dumps({'workflow_runs': [
                dict(id=i, run_attempt=2, head_sha='a' * 40, status='completed', conclusion='failure')
                for i in self.records]})
        rid = int(args[3])
        self.assertEqual(args[-1], f'sdp-results-{rid}-2')
        if self.records[rid] is None:
            raise ValueError('no valid artifacts found to download')
        folder = Path(args[args.index('--dir') + 1])
        (folder / 'sdp-results.jsonl').write_text('\n'.join(map(json.dumps, self.records[rid])))

    @patch('recap.sdp_link', return_value='SDP: [Apri SDP](https://example.org/sdp)')
    def test_only_affected_release_has_alert_even_for_nrt(self, _):
        recap = Recap(Path.cwd())
        recap.sdp_failures = latest_failures(self.fake_gh)
        item = dict(id='PN-21882', qa_epic='QA-20234', strategies=['NRT TM AD-HOC'],
                    resources=[{'name': 'Alice Example'}])
        release = {'status': 'in-progress', 'work-items': [item]}
        lines = recap.release_lines('send', Path(self.file), release)
        lines += recap.release_lines('interop', Path('GA27Q1.A.yaml'), release)
        send, interop = release_threads('\n'.join(lines))
        for text in ['HTTP 404', 'QA-20234', 'PN-21882', 'Alice Example', '17:07',
                     'actions/runs/123', 'potrebbe non essere aggiornato']:
            self.assertIn(text, send['root'])
        self.assertNotIn('Prima dello stand-up', send['root'])
        self.assertNotIn('HTTP 404', interop['root'])
        self.assertIn('Prima dello stand-up', interop['root'])
        payload(send['root'], 'C0CNVGFFP8T')

    def test_latest_success_clears_only_its_release_regardless_of_order(self):
        recovery = dict(self.failure, failed=False, time=(self.now + timedelta(minutes=1)).isoformat())
        self.records = {125: [recovery], 124: None, 123: [self.failure,
                        dict(self.failure, file='releases/interop/2.26.0.yaml')]}
        self.assertEqual(list(latest_failures(self.fake_gh)), ['releases/interop/2.26.0.yaml'])

    def test_yesterday_and_unavailable_data_do_not_create_alerts(self):
        self.failure['time'] = (self.now - timedelta(days=1)).isoformat()
        self.assertEqual(latest_failures(self.fake_gh), {})
        self.records = {123: [{}]}
        with patch('sys.stderr'):
            self.assertEqual(latest_failures(self.fake_gh), {})
