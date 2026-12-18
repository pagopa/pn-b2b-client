import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from pst_generator.pr_sources import pr_source, resolve_pr_sources


class PullRequestSourcesTests(unittest.TestCase):
    @patch("pst_generator.pr_sources.pr_source")
    def test_closed_pr_uses_develop_without_losing_other_open_prs(self, resolve):
        repo = Path("/checkout")
        configured = {
            "QA-1": [("", "feature/QA-1"), ("qe_suit", "feature/QA-2")],
            "QA-2": [("", "feature/QA-1"), ("qe_suit", "feature/QA-2")],
        }
        resolve.side_effect = [
            ("develop", "merged", False),
            ("feature/QA-2", "open", True),
        ]

        sources = resolve_pr_sources(repo, configured)

        self.assertEqual(sources, {
            "QA-1": [("", "develop"), ("qe_suit", "feature/QA-2")],
            "QA-2": [("", "develop"), ("qe_suit", "feature/QA-2")],
        })
        self.assertEqual(resolve.call_count, 2)

    def test_matching_pr_can_be_on_the_second_page(self):
        branch = "feature/QA-1"
        first = io.BytesIO(json.dumps([{"head": {"repo": None, "ref": branch}}]).encode())
        first.headers = {"Link": '<https://api.github.com/example?page=2>; rel="next"'}
        second = io.BytesIO(json.dumps([{"head": {
            "repo": {"full_name": "pagopa/pn-b2b-client"}, "ref": branch, "sha": "current",
        }}]).encode())
        second.headers = {}
        with (
            patch.dict("os.environ", {"GITHUB_TOKEN": "mock"}),
            patch("pst_generator.pr_sources.urlopen", side_effect=[first, second]) as request,
            patch("pst_generator.pr_sources.subprocess.check_output", return_value="current\n"),
        ):
            self.assertEqual(pr_source(Path("/checkout/pn-b2b-client"), "", branch),
                             (branch, "current", True))
        self.assertEqual(request.call_count, 2)
        self.assertIn("page=2", request.call_args.args[0].full_url)

    def test_reviews_keep_only_latest_effective_decisions(self):
        from pst_generator.pr_sources import approved_reviewers
        reviews = [{'user': {'login': login}, 'state': state} for login, state in [
            ('anna', 'APPROVED'), ('anna', 'COMMENTED'),
            ('luca', 'APPROVED'), ('luca', 'CHANGES_REQUESTED'),
            ('vera', 'APPROVED'), ('vera', 'DISMISSED'),
            ('paolo', 'CHANGES_REQUESTED'), ('paolo', 'APPROVED')]]
        profiles = {'anna': 'Anna Example'}
        with (patch('pst_generator.pr_sources.github_pages', return_value=reviews),
              patch.dict('os.environ', {'QE_SUIT_TOKEN': 'mock'}),
              patch('pst_generator.pr_sources.urlopen', side_effect=OSError)):
            self.assertEqual(approved_reviewers(('qe_suit', 12), profiles), ['Anna Example', 'paolo'])

    def test_merged_pr_after_branch_removal(self):
        head = {'repo': {'full_name': 'pagopa/qe_suit'}, 'ref': 'feature/QA-1'}
        closed = [{'head': head, 'number': 9, 'merged_at': None},
                  {'head': head, 'number': 8, 'merged_at': '2026-12-10'}]
        pulls = {}
        with (patch('pst_generator.pr_sources.github_pages', side_effect=[[], closed]),
              patch('pst_generator.pr_sources.subprocess.check_output', return_value='integrated')):
            result = pr_source(Path('/checkout'), 'qe_suit', head['ref'], pulls=pulls)
        self.assertEqual(result, ('develop', 'integrated', False))
        self.assertEqual(pulls['qe_suit', head['ref']], ('qe_suit', 8))

    def test_latest_merge_can_be_on_a_later_page(self):
        from pst_generator.pr_sources import find_pull
        head = {'repo': {'full_name': 'pagopa/qe_suit'}, 'ref': 'feature/QA-1'}
        first = io.BytesIO(json.dumps([
            {'head': head, 'number': 10, 'merged_at': '2026-12-10T09:00:00Z'}
        ]).encode())
        first.headers = {'Link': '<https://api.github.com/example?page=2>; rel="next"'}
        second = io.BytesIO(json.dumps([
            {'head': head, 'number': 9, 'merged_at': '2026-12-10T10:00:00Z'},
            {'head': head, 'number': 8, 'merged_at': '2026-12-09T15:00:00Z'},
            {'head': head, 'number': 7, 'merged_at': None}
        ]).encode())
        second.headers = {}
        with (patch.dict('os.environ', {'QE_SUIT_TOKEN': 'mock'}),
              patch('pst_generator.pr_sources.urlopen', side_effect=[first, second])):
            self.assertEqual(find_pull('qe_suit', head['ref'], 'closed')['number'], 9)
