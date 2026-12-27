from datetime import datetime
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from recap import Recap
from branch_activity import BranchActivity
from contributor_activity import contributor_summary
from schedule import Schedule
from slack_payload import release_threads


class ContributorActivityTest(unittest.TestCase):
    now = datetime.fromisoformat('2026-12-22T17:16:00+01:00')

    def setUp(self):
        self.items = [dict(id=f'PN-{n}', qa_epic=f'QA-{n}', size=1, repo='qe_suit',
                           resources=[dict(name='Chiara Tomei', role='TM')]) for n in range(1, 4)]
        self.rows = [['Risorsa', '18/12/26', '21/12/26', '22/12/26'],
                     ['Chiara Tomei', 'PN-3', '', 'PN-1 PN-2']]
        self.events = {'pn-b2b-client': [], 'qe_suit': []}
        def api(*args):
            repo = args[-1].split('/')[2]
            if self.events[repo] is None:
                raise ValueError('no access')
            return json.dumps([self.events[repo]])
        self.git = Mock(return_value='b' * 40)
        self.activity = BranchActivity(Mock(side_effect=api), self.git, lambda name: name, self.now)
        self.addCleanup(self.activity.close)

    def push(self, day=22, user='chiaratomei', kind='push', ref='other'):
        return dict(ref=f'refs/heads/{ref}', actor=dict(login=user), activity_type=kind,
                    timestamp=f'2026-12-{day}T08:00:00Z', before='a' * 40, after='b' * 40)

    def schedule(self):
        return Schedule(self.rows, today=self.now.date())

    def summary(self):
        return '\n'.join(contributor_summary(self.schedule(), self.activity, self.items))

    def test_multiple_planned_items_count_once_and_skip_unplanned_dates(self):
        self.events['qe_suit'].append(self.push(user='another', ref='feature/QA-1'))
        text = self.summary()
        self.assertIn('🟠 Contributi non rilevati oggi', text)
        self.assertNotIn('🔴', text)
        self.assertEqual(text.count('Chiara Tomei'), 1)
        self.assertIn('**Chiara Tomei** · QA-1, QA-2', text)
        self.assertNotIn('QA-3', text)
        self.assertEqual(self.activity.run.call_count, 2)

    def test_other_repository_unrelated_branch_counts(self):
        self.events['pn-b2b-client'].append(self.push())
        self.assertIn('🟢', self.summary())
        self.assertEqual(self.git.call_args.args[0], 'pn-b2b-client')

    def test_push_on_another_task_before_recap_is_enough(self):
        before = self.push(ref='feature/QA-2')
        after = self.push(ref='feature/QA-1')
        before['timestamp'] = '2026-12-22T16:15:19Z'
        after['timestamp'] = '2026-12-22T16:29:26Z'
        self.events['qe_suit'] = [before, after]
        self.assertIn('🟢', self.summary())
        self.assertEqual(self.activity.summarize('qe_suit', 'feature/QA-1'), 'Nessun push oggi sul branch')

    def test_unverified_person_does_not_trigger_green_or_red(self):
        self.events['qe_suit'].append(self.push())
        self.rows.append(['Unknown', '', '', 'PN-2'])
        self.items[1]['resources'].append(dict(name='Unknown'))
        text = self.summary()
        self.assertIn('incompleta per **1 su 2**', text)
        self.assertNotIn('🟢', text)
        self.assertNotIn('🔴', text)

    def test_yesterday_push_is_ignored_and_only_daily_activity_requested(self):
        previous = self.push()
        previous['timestamp'] = '2026-12-21T22:59:59Z'
        self.events['qe_suit'].append(previous)
        self.assertIn('🟠 Contributi non rilevati oggi', self.summary())
        self.git.assert_not_called()
        self.assertEqual(self.activity.run.call_count, 2)
        for call in self.activity.run.call_args_list:
            self.assertIn('time_period=day', call.args[-1])

    def test_italian_midnight_is_included(self):
        event = self.push()
        event['timestamp'] = '2026-12-21T23:00:00Z'
        self.events['qe_suit'].append(event)
        self.assertIn('🟢', self.summary())

    def test_no_false_absence_if_api_fails_or_identity_is_unknown(self):
        self.events['qe_suit'] = None
        self.rows.append(['Unknown', '', '', 'PN-2'])
        self.items[1]['resources'].append(dict(name='Unknown'))
        text = self.summary()
        self.assertIn('incompleta per **2 su 2**', text)
        self.assertNotIn('🟢', text)
        self.assertNotIn('🔴', text)

    def test_missing_commit_data_is_unknown(self):
        self.events['qe_suit'].append(self.push())
        self.git.side_effect = ValueError('object unavailable')
        self.assertIn('incompleta', self.summary())

    def test_no_execution_or_zero_effort(self):
        self.items[0]['size'] = 0
        self.rows[1][-1] = 'PN-1 Ex-PN-2'
        self.assertEqual(self.summary(), '')
        self.activity.run.assert_not_called()

    def test_creation_and_merge_without_new_commits_do_not_count(self):
        self.events['qe_suit'] = [self.push(kind='branch_creation'), self.push()]
        self.git.return_value = ''
        self.assertIn('🟠', self.summary())
        self.assertIn('refs/remotes/origin/develop..' + 'b' * 40, self.git.call_args_list[0].args)

    def test_release_thread_counts_repository_and_branch_alerts_only_once(self):
        recap = Recap(Path.cwd(), schedule=self.schedule())
        recap.github = True
        recap.branch_activity = self.activity
        self.items[2]['strategies'] = ['NRT TM STANDARD']
        recap.jira_statuses['QA-1'] = dict(category='done', name='Completata')
        with (patch.object(recap, 'branch_status', return_value='Presente'),
              patch.object(recap, 'pr_status', return_value='PR in Draft. [Leggi PR](https://example.org)'),
              patch('recap.sdp_link', return_value='SDP: assente')):
            report = '\n'.join(recap.release_lines('send', Path('1.yaml'),
                             {'status': 'in-progress', 'work-items': self.items}))
        thread, = release_threads(report)
        pl = report.split('Principal Lead · Riepilogo release')[1]
        self.assertIn('Contributi non rilevati oggi', pl)
        self.assertIn('Attività completate da verificare', pl)
        self.assertIn('Criticità: **1**', thread['root'])
