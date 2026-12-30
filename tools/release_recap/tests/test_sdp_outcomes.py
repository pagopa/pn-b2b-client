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
            self.assertIn('--paginate', args)
            self.assertIn('--slurp', args)
            jobs = [dict(id=i, run_attempt=2, head_sha='a' * 40, status='completed', conclusion='failure')
                    for i in self.records]
            return json.dumps([{'workflow_runs': jobs[i:i + 100]} for i in range(0, len(jobs), 100)])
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

    @patch('sdp_outcomes.time.sleep')
    def test_scheduled_recap_waits_for_sdp_even_after_manual_success(self, sleep):
        manual = dict(id=555, event='workflow_dispatch', status='completed', conclusion='success',
                      run_attempt=2, head_sha='b' * 40)
        self.records[555] = None
        daily = dict(manual, id=123, event='schedule', conclusion='failure')
        notices = []
        with patch('sdp_outcomes.workflow_runs', side_effect=[
                [manual], [manual, dict(daily, status='in_progress')], [manual, daily]]):
            outcomes = latest_failures(self.fake_gh, scheduled=True, notices=notices)
        self.assertIn(self.file, outcomes)
        self.assertEqual(sleep.call_count, 2)
        self.assertEqual(notices, [])

    @patch('recap.sdp_link', return_value='SDP: [Apri SDP](https://example.org/sdp)')
    def test_scheduled_timeout_is_visible_in_slack_without_claiming_failure(self, _):
        for jobs in ([], [dict(event='schedule', status='queued')]):
            recap = Recap(Path.cwd())
            with (patch('sdp_outcomes.workflow_runs', return_value=jobs),
                  patch('sdp_outcomes.time.monotonic', side_effect=[0, 120]),
                  patch('sdp_outcomes.time.sleep') as sleep):
                recap.sdp_failures = latest_failures(self.fake_gh, scheduled=True, notices=recap.sdp_notices)
            sleep.assert_not_called()
            lines = recap.release_lines('send', Path(self.file), {'status': 'execution', 'work-items': []})
            thread, = release_threads('\n'.join(lines))
            self.assertIn('non ancora disponibile', thread['root'])
            self.assertNotIn('aggiornamento fallito', thread['root'])
            self.assertNotIn('Prima dello stand-up', thread['root'])

    @patch('sdp_outcomes.time.sleep')
    def test_manual_recap_never_waits(self, sleep):
        with patch('sdp_outcomes.workflow_runs', return_value=[dict(event='schedule', status='queued')]):
            self.assertEqual(latest_failures(self.fake_gh), {})
        sleep.assert_not_called()

    def test_empty_successful_scheduled_report_has_no_warning(self):
        self.records[123] = []
        job = dict(id=123, event='schedule', status='completed', conclusion='success',
                   run_attempt=2, head_sha='a' * 40)
        notices = []
        with patch('sdp_outcomes.workflow_runs', return_value=[job]):
            self.assertEqual(latest_failures(self.fake_gh, scheduled=True, notices=notices), {})
        self.assertEqual(notices, [])

    def test_missing_scheduled_artifact_warns_instead_of_assuming_preview(self):
        self.records[123] = None
        job = dict(id=123, event='schedule', status='completed', conclusion='failure',
                   run_attempt=2, head_sha='a' * 40)
        notices = []
        with patch('sdp_outcomes.workflow_runs', return_value=[job]), patch('sys.stderr'):
            self.assertEqual(latest_failures(self.fake_gh, scheduled=True, notices=notices), {})
        self.assertIn('incompleta', notices[0])

    def test_failure_after_first_hundred_runs_is_reported(self):
        self.records = {i: None for i in range(223, 123, -1)}
        self.records[123] = [self.failure]
        self.assertIn('actions/runs/123', latest_failures(self.fake_gh)[self.file][1])

    @patch('recap.sdp_link', return_value='SDP: link non disponibile.')
    def test_shared_epic_reports_all_affected_items_and_owners(self, _):
        recap = Recap(Path.cwd())
        self.failure.update(key='QA-18290', file='releases/interop/2.25.0.yaml')
        recap.sdp_failures = latest_failures(self.fake_gh)
        items = [dict(id=key, qa_epic=epic, strategies=['NRT TM STANDARD'], resources=[{'name': name}])
                 for key, epic, name in [('PIN-10841', 'QA-18290', 'Alice'),
                                         ('PIN-10875', 'QA-18290', 'Bob'),
                                         ('PIN-10876', 'QA-18291', 'Carol')]]
        lines = recap.release_lines('interop', Path('2.25.0.yaml'), {'status': 'execution', 'work-items': items})
        thread, = release_threads('\n'.join(lines))
        root = thread['root']
        for text in ['PIN-10841', 'Alice', 'PIN-10875', 'Bob']:
            self.assertIn(text, root)
        self.assertNotIn('PIN-10876', root)
        self.assertNotIn('Carol', root)
        self.assertEqual(root.count('Work item · '), 2)
        payload(root, 'C0CNVGFFP8T')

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
