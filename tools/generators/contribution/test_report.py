from collections import Counter
from datetime import date
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import report as r
import notify

DAY = date(2026, 12, 17)
START, END = r.bounds(DAY)
A, B = r.SUPPORTED


class ReportTest(unittest.TestCase):
    def test_release_scope(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'send'
            folder.mkdir()
            for status in ('planned', 'closed', 'draft', 'execution', 'in-progress'):
                (folder / f'{status}.yaml').write_text(f'''
release:
  status: {status}
  work-items:
    - id: PN-1
      qa_epic: QA-2
      branch: feature/special
      repos: [pn-b2b-client, qe_suit]
    - id: PN-3
      repo: qe_suit
''')
            index = r.index_releases(Path(tmp))
        for repo in (A, B):
            self.assertEqual(index[repo, 'QA-2'], {'SEND ' + s for s in r.ACTIVE})
            self.assertEqual(index[repo, 'PN-1'], index[repo, 'refs/heads/feature/special'])
        self.assertNotIn((A, 'PN-3'), index)

    def test_duplicate_epic_stops_report_before_collecting_events(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        folder = root / 'releases/send'
        folder.mkdir(parents=True)
        (folder / 'broken.yaml').write_text(
            'release:\n  status: in-progress\n  work-items:\n'
            '    - id: PN-1\n      qa_epic: QA-1\n      qa_epic: QA-2\n')
        with (patch.object(r, 'ROOT', root), patch.object(r, 'commits') as commits,
              patch.object(r, 'pull_events') as pulls, patch.object(r, 'read_issue_statuses') as jira):
            with self.assertRaisesRegex(ValueError, r'broken\.yaml: Chiave YAML duplicata: qa_epic'):
                r.generate(DAY, {A: root, B: root})
            commits.assert_not_called()
            pulls.assert_not_called()
            jira.assert_not_called()

    def test_issue_extraction_preserves_numeric_suffixes(self):
        self.assertEqual(r.ISSUE.findall('feature/QA-0002 PIN-001 PN-0 X1PN-3 PN-4abc'),
                         ['QA-0002', 'PIN-001', 'PN-0'])

    def test_classification(self):
        event = r.Event(A, 'alice', 'commit', 'sha', ('QA-3',))
        self.assertEqual(r.category(event, {}, {}), 'Jira non verificabile')
        self.assertEqual(r.category(event, {}, {'QA-3': {'name': 'Open'}}), 'Out of Release')
        self.assertEqual(r.category(r.Event(A, 'alice', 'commit', 'sha', ()), {}, {}), 'Untracked')

    def test_cross_repo_totals(self):
        events = [r.Event(repo, 'alice', 'commit', 'same', ('QA-2',), '', 4, 2) for repo in (A, B)]
        events.append(r.Event(B, 'bob', 'Review', '11', ('QA-2',)))
        text = r.render(DAY, events, {(repo, 'QA-2'): {'SEND 1'} for repo in (A, B)}, {}, {})
        self.assertEqual(text.count('👤 alice'), 1)
        self.assertIn('2 commit · +8 / −4', text)
        self.assertIn('👤 bob', text)
        self.assertIn('qe_suit/pull/11', text)
        self.assertEqual(text.count('In Release · SEND 1'), 3)

    @patch('report.github', return_value=[])
    @patch('report.git', return_value='')
    def test_empty_day(self, git, api):
        text = r.generate(DAY, {A: '.', B: '.'})
        self.assertIn('Nessuna attività', text)
        self.assertEqual(api.call_count, 2)
        self.assertTrue(all('pulls?' in call.args[1] for call in api.call_args_list))

    @patch('report.github', side_effect=ValueError('API unavailable'))
    def test_failure_is_not_empty(self, api):
        with self.assertRaises(ValueError):
            list(r.pull_events(A, START, END, Counter()))

    @patch('report.github')
    def test_review_date_and_distinct_reviewers(self, api):
        now = '2026-12-16T23:10:00Z'
        old = '2026-12-16T22:59:59Z'
        pr = dict(number=7, updated_at=now, created_at=old, merged_at=None,
                  head={'ref': 'feature/QA-2'}, title='test', user={'login': 'alice'})
        reviews = [dict(submitted_at=stamp, user={'login': user})
                   for user, stamp in [('alice', now), ('bob', now), ('bob', now),
                                       ('robot[bot]', now), ('joe', old), ('sue', '2026-12-17T23:00:00Z')]]
        api.side_effect = [[pr], reviews]
        self.assertEqual(list(r.pull_events(B, START, END, Counter())),
                         [r.Event(B, 'bob', 'Review', '7', ('QA-2',), 'feature/QA-2')])

    @patch('report.github')
    def test_open_and_merge_without_commit(self, api):
        stamp = START.isoformat()
        api.side_effect = [[dict(number=9, updated_at=stamp, created_at=stamp, merged_at=stamp,
                                 head={'ref': 'fix'}, title='[QA-11]', user={'login': 'bob'})], []]
        events = list(r.pull_events(A, START, END, Counter()))
        self.assertEqual([e.kind for e in events], ['PR aperta', 'PR integrata'])
        self.assertEqual(events[0].keys, ('QA-11',))

    @patch('report.github', side_effect=[list(range(100)), [100]])
    def test_pagination(self, api):
        self.assertEqual(len(list(r.pages(B, 'pulls/7/reviews'))), 101)
        self.assertIn('?per_page=100&page=2', api.call_args.args[1])

    @patch('report.github')
    def test_batch_authors(self, api):
        api.return_value = {'data': {'repository': {f'c{i}': {'author': {'user': {'login': 'alice'}}}
                                                     for i in range(50)}}}
        result = r.authors(A, [f'{i:040x}' for i in range(51)])
        self.assertEqual(len(result), 51)
        self.assertEqual(api.call_count, 2)

    @patch('report.authors', side_effect=lambda repo, shas: dict.fromkeys(shas, 'alice'))
    def test_git_dedup_and_midnight(self, authors):
        with TemporaryDirectory() as tmp:
            r.git(tmp, 'init', '-q')
            for i, stamp in enumerate((START, END)):
                Path(tmp, 'sample').write_text(f'{i}\n')
                r.git(tmp, 'add', 'sample')
                with patch.dict(os.environ, GIT_AUTHOR_DATE=stamp.isoformat(), GIT_COMMITTER_DATE=stamp.isoformat()):
                    r.git(tmp, '-c', 'user.name=Alice', '-c', 'user.email=a@example.org',
                          '-c', 'commit.gpgsign=false', 'commit', '-qm', 'test: [QA-11]')
            for branch in ('develop', 'feature/QA-11'):
                r.git(tmp, 'update-ref', 'refs/remotes/origin/' + branch, 'HEAD')
            events = list(r.commits(A, tmp, START, END, Counter()))
            self.assertEqual(len(events), 1)
            self.assertEqual((events[0].added, events[0].removed), (1, 0))

    def test_dst(self):
        for day, hours in [(date(2026, 3, 29), 23), (date(2026, 10, 25), 25)]:
            start, end = r.bounds(day)
            self.assertEqual(end.timestamp() - start.timestamp(), hours * 3600)

    @patch('notify.time.sleep')
    @patch('notify.send', return_value='1.001')
    def test_slack_thread(self, send, sleep):
        events = [r.Event(A, 'alice', 'commit', 'sha', ()), r.Event(B, 'bob', 'Review', '7', ())]
        markdown = r.render(DAY, events, {}, {}, {'Chiavi Jira non verificabili': 1})
        notify.publish(markdown, 'C12345678', 'fake')
        root, reply = send.call_args_list
        self.assertEqual(root.args[0], '# Generate Contribution Report · 2026-12-17 · Europe/Rome\n\n'
                         'pn-b2b-client + qe_suit · Contributor 2 · Commit 1 · '
                         'PR aperte nel giorno 0 · PR integrate 0 · Review 1')
        self.assertNotIn('thread_ts', root.kwargs)
        self.assertEqual(reply.kwargs['thread_ts'], '1.001')
        self.assertEqual(root.args[0] + '\n\n' + reply.args[0], markdown)

    @patch('notify.time.sleep')
    @patch('notify.send', side_effect=['1.001', '1.002', '1.003'])
    def test_long_report_replies_share_root(self, send, sleep):
        markdown = r.render(DAY, [], {}, {}, {}) + ('\n\n' + 'x' * 2000) * 20
        notify.publish(markdown, 'C12345678', 'fake')
        self.assertEqual([c.kwargs.get('thread_ts') for c in send.call_args_list], [None, '1.001', '1.001'])
        self.assertEqual('\n\n'.join(c.args[0] for c in send.call_args_list), markdown)

    @patch('notify.time.sleep')
    @patch('notify.send', return_value='1.001')
    def test_empty_day_thread(self, send, sleep):
        notify.publish(r.render(DAY, [], {}, {}, {}), 'C12345678', 'fake')
        send.assert_called_with('Nessuna attività rilevata nei due repository.', 'C12345678', 'fake',
                                thread_ts='1.001')
