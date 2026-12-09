import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from branch_activity import BranchActivity, UNAVAILABLE
from recap import run


class BranchActivityTest(unittest.TestCase):
    def test_push_day_and_author_day_are_distinct(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory) / 'origin'
            checkout = Path(directory) / 'checkout'
            repo.mkdir()

            def git(repo, *args):
                return run('git', '-C', str(repo), *args)

            def commit(day, content):
                (repo / 'test.feature').write_text(content)
                git(repo, 'add', 'test.feature')
                git(repo, '-c', 'user.name=QE', '-c', 'user.email=qe@example.com',
                    'commit', '--date', f'2026-12-{day:02d}T12:00:00+01:00', '-m', 'Test')
                return git(repo, 'rev-parse', 'HEAD').strip()

            git(repo, 'init')
            base = commit(8, 'Feature: Base\n')
            run('git', 'clone', '--single-branch', repo.as_uri(), str(checkout))
            git(repo, 'switch', '-c', 'feature/QA-123')
            older = commit(9, 'Feature: Updated\n')
            today = commit(10, 'Feature: Updated\nScenario: New\n')
            git(repo, 'branch', 'feature/older', older)
            commit(10, 'Feature: Updated\nScenario: New\nScenario: Beyond the event\n')
            with self.assertRaises(ValueError):
                git(checkout, 'cat-file', '-e', today)
            refs = git(checkout, 'for-each-ref')

            def event(branch, before, after, stamp='2026-12-09T23:30:00Z'):
                return {'ref': f'refs/heads/{branch}', 'activity_type': 'push',
                        'timestamp': stamp, 'before': before, 'after': after}

            push = event('feature/QA-123', base, today)
            api = Mock(return_value=json.dumps([[push, event('feature/older', base, older)],
                                               [push, event('ignored', base, today, '2026-12-09T22:59:59Z')]]))
            tracked_git = Mock(wraps=git)
            activity = BranchActivity(api, tracked_git, lambda _: checkout,
                                      datetime.fromisoformat('2026-12-10T17:20:00+01:00'))
            self.addCleanup(activity.close)
            self.assertEqual(activity.summarize('qe_suit', 'feature/QA-123'),
                             'Push oggi · 1 commit di oggi, 1 precedente · Gherkin oggi sì · +1 / −0 righe oggi')
            self.assertEqual(activity.summarize('qe_suit', 'feature/older'),
                             'Push oggi · 1 commit di giorni precedenti · +0 / −0 righe oggi')
            self.assertEqual(activity.summarize('qe_suit', 'ignored'), 'Nessun push oggi sul branch')
            self.assertEqual(git(checkout, 'for-each-ref'), refs)
            self.assertFalse((checkout / '.git' / 'FETCH_HEAD').exists())
            with self.assertRaises(ValueError):
                git(checkout, 'cat-file', '-e', today)
            fetches = [call for call in tracked_git.call_args_list if call.args[1] == 'fetch']
            self.assertEqual(len(fetches), 1)
            self.assertEqual(fetches[0].args[-1], 'refs/heads/feature/QA-123')
            temporary_repo = fetches[0].args[0]
            self.assertNotEqual(temporary_repo, checkout)
            activity.close()
            self.assertFalse(temporary_repo.exists())
            api.assert_called_once()

    def test_api_failure_is_cached_and_does_not_report_no_push(self):
        api = Mock(side_effect=ValueError('API unavailable'))
        activity = BranchActivity(api, Mock(), Mock())
        self.assertEqual(activity.summarize('qe_suit', 'feature/QA-1'), UNAVAILABLE)
        self.assertEqual(activity.summarize('qe_suit', 'feature/QA-2'), UNAVAILABLE)
        api.assert_called_once()

    def test_creation_without_baseline_does_not_hide_other_branches(self):
        now = datetime.fromisoformat('2026-12-10T17:20:00+01:00')
        creation = {'ref': 'refs/heads/new', 'activity_type': 'branch_creation',
                    'timestamp': now.isoformat(), 'before': '0' * 40, 'after': 'a' * 40}
        deletion = dict(creation, ref='refs/heads/deleted', activity_type='branch_deletion',
                        before='a' * 40, after='0' * 40)
        git = Mock()
        activity = BranchActivity(Mock(return_value=json.dumps([[creation, deletion]])),
                                  git, Mock(), now)
        self.assertEqual(activity.summarize('qe_suit', 'new'),
                         'Push oggi · dettaglio dei commit non verificabile')
        self.assertEqual(activity.summarize('qe_suit', 'deleted'), 'Nessun push oggi sul branch')
        git.assert_not_called()

    def test_unexpected_api_shape_is_not_treated_as_an_empty_day(self):
        activity = BranchActivity(Mock(return_value='{}'), Mock(), Mock())
        self.assertEqual(activity.summarize('qe_suit', 'feature/QA-1'), UNAVAILABLE)
