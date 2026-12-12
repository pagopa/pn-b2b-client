from pathlib import Path
import unittest
from unittest.mock import patch

from pst_generator.pr_sources import resolve_pr_sources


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
